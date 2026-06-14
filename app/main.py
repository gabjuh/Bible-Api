import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from .aliases import lookup_book
from .db import fetch_headings, fetch_verses
from .parser import parse_reference, parse_verse_spec
from .registry import get_translation, list_translations, load_translations


@asynccontextmanager
async def lifespan(app: FastAPI):
    await load_translations()
    yield


app = FastAPI(
    title="Bible API",
    description=(
        "Self-hosted REST API for Bible translations in multiple languages. "
        "Supports flexible multilingual verse reference parsing: "
        "`John 3:16`, `1. Mose 1:1`, `100. Zsolt 1`, `Joh 3,16` and more."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


def _fmt_reference(long_name: str, chapter: int, verses: list[int] | None) -> str:
    if not verses:
        return f"{long_name} {chapter}"
    if len(verses) == 1:
        return f"{long_name} {chapter}:{verses[0]}"
    if verses == list(range(verses[0], verses[-1] + 1)):
        return f"{long_name} {chapter}:{verses[0]}-{verses[-1]}"
    return f"{long_name} {chapter}:{','.join(str(v) for v in verses)}"


async def _resolve_and_fetch(
    translation: str,
    book_input: str,
    chapter: int,
    verse_spec: str | None,
    raw: bool,
    headings: bool,
) -> dict:
    t0 = time.monotonic()

    trans = get_translation(translation)
    if trans is None:
        raise HTTPException(
            404,
            f"Translation '{translation}' not found. "
            "GET /v1/translations for available codes.",
        )

    cid = lookup_book(book_input)
    if cid is None:
        raise HTTPException(404, f"Book '{book_input}' not recognized.")

    book_meta = trans["books_by_canonical"].get(cid)
    if book_meta is None:
        raise HTTPException(
            404,
            f"Book '{book_input}' is not present in translation '{translation}'.",
        )

    verses: list[int] | None = None
    if verse_spec:
        verses = parse_verse_spec(verse_spec)
        if verses is None:
            raise HTTPException(
                400,
                f"Cannot parse verse spec '{verse_spec}'. "
                "Use: '1', '1-3', '1,2,3', '1-5'.",
            )

    rows = await fetch_verses(translation, book_meta["db_number"], chapter, verses, raw)
    if rows is None:
        raise HTTPException(500, "Database error.")
    if not rows:
        loc = f"{book_input} {chapter}" + (f":{verse_spec}" if verse_spec else "")
        raise HTTPException(404, f"No verses found for {loc} in '{translation}'.")

    actual_verses = [r["verse"] for r in rows]
    result: dict = {
        "translation": trans["code"],
        "language": trans["language"],
        "book": {
            "number": book_meta["db_number"],
            "short_name": book_meta["short_name"],
            "long_name": book_meta["long_name"],
        },
        "chapter": chapter,
        "reference": _fmt_reference(
            book_meta["long_name"], chapter, actual_verses if verse_spec else None
        ),
        "verses": rows,
        "meta": {
            "verse_count": len(rows),
            "query_ms": round((time.monotonic() - t0) * 1000),
        },
    }

    if headings:
        result["headings"] = await fetch_headings(
            translation, book_meta["db_number"], chapter
        )

    return result


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/", tags=["Info"])
async def root():
    return {
        "name": "Bible API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "translations": "/v1/translations",
            "books": "/v1/{translation}/books",
            "chapter": "/v1/{translation}/{book}/{chapter}",
            "verses": "/v1/{translation}/{book}/{chapter}/{verses}",
            "passage": "/v1/passage?t={translation}&ref={reference}",
        },
    }


@app.get("/health", tags=["Info"])
async def health():
    return {"status": "ok", "translations": len(list_translations())}


@app.get("/v1/translations", tags=["Translations"])
async def translations_list():
    """List all loaded Bible translations."""
    return {"translations": list_translations()}


@app.get("/v1/{translation}/books", tags=["Translations"])
async def books_list(translation: str):
    """Return all books for a translation, with their names in that language."""
    trans = get_translation(translation)
    if trans is None:
        raise HTTPException(404, f"Translation '{translation}' not found.")
    return {
        "translation": trans["code"],
        "language": trans["language"],
        "description": trans["description"],
        "books": [
            {
                "number": b["db_number"],
                "short_name": b["short_name"],
                "long_name": b["long_name"],
            }
            for b in trans["books"]
        ],
    }


@app.get("/v1/{translation}/{book}/{chapter}", tags=["Passages"])
async def get_chapter(
    translation: str,
    book: str,
    chapter: int,
    raw: bool = Query(False, description="Return raw markup text"),
    headings: bool = Query(False, description="Include section headings"),
):
    """
    Return an entire chapter.

    **Book** can be any recognized alias:
    `Gen`, `Genesis`, `1Mose`, `1. Mose`, `1Móz`, `Teremtés` all work for Genesis.
    """
    return await _resolve_and_fetch(translation, book, chapter, None, raw, headings)


@app.get("/v1/{translation}/{book}/{chapter}/{verses}", tags=["Passages"])
async def get_verses(
    translation: str,
    book: str,
    chapter: int,
    verses: str,
    raw: bool = Query(False, description="Return raw markup text"),
    headings: bool = Query(False, description="Include section headings"),
):
    """
    Return specific verse(s).

    **Verse formats:**
    - Single: `16`
    - Range: `16-17` or `16-20`
    - List: `16,17,18`
    """
    return await _resolve_and_fetch(translation, book, chapter, verses, raw, headings)


@app.get("/v1/passage", tags=["Passages"])
async def get_passage(
    t: str = Query(..., description="Translation code, e.g. `KJV+`, `KB`, `S'00`"),
    ref: str = Query(
        ...,
        description=(
            "Flexible reference string. Examples: "
            "`John 3:16`, `John 3:16-17`, `1. Mose 1:1`, "
            "`I. Kor 13:4`, `100. Zsolt 1`, `Joh 3,16`"
        ),
    ),
    raw: bool = Query(False, description="Return raw markup text"),
    headings: bool = Query(False, description="Include section headings"),
):
    """
    Parse a freeform Bible reference and return the matching passage.

    This endpoint accepts the widest variety of reference formats across
    English, German, and Hungarian (and any other language whose book names
    appear in the loaded translations).
    """
    cid, chapter, verses = parse_reference(ref)

    if cid is None:
        raise HTTPException(400, f"Cannot parse reference '{ref}'.")
    if chapter is None:
        raise HTTPException(
            400, f"Reference '{ref}' is missing a chapter number."
        )

    trans = get_translation(t)
    if trans is None:
        raise HTTPException(404, f"Translation '{t}' not found.")

    book_meta = trans["books_by_canonical"].get(cid)
    if book_meta is None:
        raise HTTPException(
            404, f"Parsed book not present in translation '{t}'."
        )

    t0 = time.monotonic()
    rows = await fetch_verses(t, book_meta["db_number"], chapter, verses, raw)

    if rows is None:
        raise HTTPException(500, "Database error.")
    if not rows:
        raise HTTPException(404, f"No verses found for reference '{ref}' in '{t}'.")

    actual_verses = [r["verse"] for r in rows]
    result: dict = {
        "translation": trans["code"],
        "language": trans["language"],
        "book": {
            "number": book_meta["db_number"],
            "short_name": book_meta["short_name"],
            "long_name": book_meta["long_name"],
        },
        "chapter": chapter,
        "reference": _fmt_reference(
            book_meta["long_name"], chapter, actual_verses if verses else None
        ),
        "verses": rows,
        "meta": {
            "verse_count": len(rows),
            "query_ms": round((time.monotonic() - t0) * 1000),
            "parsed_from": ref,
        },
    }

    if headings:
        result["headings"] = await fetch_headings(t, book_meta["db_number"], chapter)

    return result

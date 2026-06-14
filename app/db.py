import re

import aiosqlite

from .registry import get_translation

_STRONG_RE = re.compile(r'<S>\d+</S>')
_NOTE_RE = re.compile(r'<n>(.*?)</n>', re.DOTALL)
_TAG_RE = re.compile(r'<[^>]+/?>')


def _clean(text: str) -> str:
    text = _STRONG_RE.sub("", text)
    text = _NOTE_RE.sub(r" [\1]", text)
    text = _TAG_RE.sub("", text)
    return " ".join(text.split())


async def fetch_verses(
    translation_code: str,
    db_book_number: int,
    chapter: int,
    verses: list[int] | None,
    raw: bool = False,
) -> list[dict] | None:
    """
    Return list of {verse, text} dicts, or None on error.
    verses=None fetches the whole chapter.
    """
    trans = get_translation(translation_code)
    if trans is None:
        return None

    async with aiosqlite.connect(trans["db_path"]) as db:
        db.row_factory = aiosqlite.Row

        if verses is None:
            sql = (
                "SELECT verse, text FROM verses "
                "WHERE book_number=? AND chapter=? ORDER BY verse"
            )
            params: tuple = (db_book_number, chapter)
        else:
            placeholders = ",".join("?" * len(verses))
            sql = (
                f"SELECT verse, text FROM verses "
                f"WHERE book_number=? AND chapter=? AND verse IN ({placeholders}) "
                f"ORDER BY verse"
            )
            params = (db_book_number, chapter, *verses)

        async with db.execute(sql, params) as cur:
            rows = await cur.fetchall()

    if not rows:
        return []

    return [
        {"verse": r["verse"], "text": r["text"] if raw else _clean(r["text"])}
        for r in rows
    ]


async def fetch_headings(
    translation_code: str,
    db_book_number: int,
    chapter: int,
) -> list[dict]:
    """Return section headings for a chapter from the stories table."""
    trans = get_translation(translation_code)
    if trans is None:
        return []

    async with aiosqlite.connect(trans["db_path"]) as db:
        db.row_factory = aiosqlite.Row
        sql = (
            "SELECT verse, title FROM stories "
            "WHERE book_number=? AND chapter=? ORDER BY verse, order_if_several"
        )
        async with db.execute(sql, (db_book_number, chapter)) as cur:
            rows = await cur.fetchall()

    return [{"verse": r["verse"], "title": r["title"]} for r in rows]

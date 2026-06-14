import os
import zipfile
from pathlib import Path

import aiosqlite

from .aliases import add_dynamic_alias, db_number_to_canonical

BIBLES_DIR = Path(os.environ.get("BIBLES_DIR", "/app/bibles"))
ZIPS_DIR = Path(os.environ.get("ZIPS_DIR", "/app/zips"))

_registry: dict[str, dict] = {}


def get_translation(code: str) -> dict | None:
    return _registry.get(code)


def list_translations() -> list[dict]:
    return [
        {
            "code": v["code"],
            "description": v["description"],
            "language": v["language"],
            "book_count": len(v["books"]),
        }
        for v in _registry.values()
    ]


def _extract_zips() -> None:
    BIBLES_DIR.mkdir(parents=True, exist_ok=True)
    for zip_path in sorted(ZIPS_DIR.glob("*")):
        if zip_path.suffix.lower() != ".zip":
            continue
        try:
            with zipfile.ZipFile(zip_path) as z:
                for entry in z.namelist():
                    if entry.lower().endswith((".sqlite3", ".db")):
                        dest = BIBLES_DIR / Path(entry).name
                        if not dest.exists():
                            data = z.read(entry)
                            dest.write_bytes(data)
                            print(f"Extracted: {dest.name}")
        except Exception as exc:
            print(f"Warning: could not extract {zip_path.name}: {exc}")


async def _load_db(db_path: Path) -> None:
    code = db_path.stem
    try:
        async with aiosqlite.connect(db_path) as db:
            db.row_factory = aiosqlite.Row

            info: dict[str, str] = {}
            async with db.execute("SELECT name, value FROM info") as cur:
                async for row in cur:
                    info[row["name"]] = row["value"]

            books: list[dict] = []
            async with db.execute(
                "SELECT book_number, short_name, long_name FROM books ORDER BY book_number"
            ) as cur:
                async for row in cur:
                    db_num = int(row["book_number"])
                    cid = db_number_to_canonical(db_num)
                    if cid is None:
                        continue
                    book = {
                        "db_number": db_num,
                        "canonical_id": cid,
                        "short_name": row["short_name"],
                        "long_name": row["long_name"],
                    }
                    books.append(book)
                    add_dynamic_alias(row["short_name"], cid)
                    add_dynamic_alias(row["long_name"], cid)

        _registry[code] = {
            "code": code,
            "db_path": str(db_path),
            "description": info.get("description", code),
            "language": info.get("language", "unknown"),
            "chapter_string": info.get("chapter_string", "Chapter"),
            "chapter_string_ps": info.get("chapter_string_ps", "Psalm"),
            "books": books,
            "books_by_canonical": {b["canonical_id"]: b for b in books},
            "books_by_db": {b["db_number"]: b for b in books},
        }
        print(f"Loaded: {code} ({info.get('language', '?')}) — {len(books)} books")
    except Exception as exc:
        print(f"Warning: could not load {db_path.name}: {exc}")


async def load_translations() -> None:
    _extract_zips()
    patterns = ["*.SQLite3", "*.sqlite3", "*.db"]
    seen: set[Path] = set()
    for pat in patterns:
        for db_path in sorted(BIBLES_DIR.glob(pat)):
            if db_path not in seen:
                seen.add(db_path)
                await _load_db(db_path)

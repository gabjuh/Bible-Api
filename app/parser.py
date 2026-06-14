"""
Verse reference parser supporting multiple languages and formats.

Supported formats (non-exhaustive):
  John 3:16          standard colon
  John 3:16-17       verse range
  John 3:16,17       verse list
  John 3:16-20       range
  Jn 3               whole chapter
  Joh 3,16           German comma separator
  Ps 100.1           dot separator
  1. Mose 1:1        German dotted ordinal
  I. Mose 1:1        Roman ordinal
  1Kor 13:4          run-together prefix
  100. Zsolt 1       Hungarian psalm-first (chapter before name)
  100 Zsoltár 1      same
  Psalm 100:1        standard Psalm reference
"""

import re
from .aliases import lookup_book

PSALM_NAMES = re.compile(
    r'^(?:psalm(?:en)?|zsolt(?:ár)?|pss?)$', re.IGNORECASE
)

# Matches: "100. Zsolt 1", "100 Zsoltár 1", "100. Psalm 1"
_PSALM_FIRST = re.compile(
    r'^(\d+)\s*\.?\s*(psalm(?:en)?|zsolt(?:ár)?|pss?)\s+(\d[\d,\-–—]*)$',
    re.IGNORECASE,
)
# Psalm-first without verse: "100. Zsolt", "100 Psalm"
_PSALM_FIRST_NV = re.compile(
    r'^(\d+)\s*\.?\s*(psalm(?:en)?|zsolt(?:ár)?|pss?)$',
    re.IGNORECASE,
)

# Character classes for book name letters (Latin + accented)
_BK = r"[A-Za-zÀ-ÖØ-öø-ÿÁáÉéÍíÓóÖöŐőÚúÜüŰűÄäÖöÜü\'\.]"

# Ordinal prefix (digit or roman numeral, optional dot/space)
_ORD = r'(\d+|[IVX]+)\s*\.?\s*'

# Book word(s)
_BK_WORD = _BK + "+"
_BK_PHRASE = _BK_WORD + r'(?:\s+' + _BK_WORD + r'){0,3}'

# Numbered book pattern: "1 Cor 13:4", "1. Kor 13:4", "I. Kor 13:4", "1Kor 13:4"
_NUM_BOOK = re.compile(
    r'^' + _ORD + r'(' + _BK_PHRASE + r')\s+(.+)$'
)
# Plain book (1–4 words) + rest
_PLAIN_BOOK = re.compile(
    r'^(' + _BK_PHRASE + r')\s+(.+)$'
)

_RANGE_SEP = re.compile(r'[-–—]')
_LIST_SEP = ','


def parse_verse_spec(spec: str) -> list[int] | None:
    """Parse '16', '16-17', '16,17', '16-20' → sorted int list. None = whole chapter."""
    spec = spec.strip()
    if not spec:
        return None
    if _RANGE_SEP.search(spec):
        parts = _RANGE_SEP.split(spec, 1)
        try:
            start, end = int(parts[0].strip()), int(parts[1].strip())
            return list(range(start, end + 1))
        except ValueError:
            return None
    if _LIST_SEP in spec:
        try:
            return sorted({int(v.strip()) for v in spec.split(_LIST_SEP) if v.strip()})
        except ValueError:
            return None
    try:
        return [int(spec)]
    except ValueError:
        return None


def _split_chapter_verse(rest: str) -> tuple[int | None, list[int] | None]:
    """
    Split 'rest' (after book name) into (chapter, verses).
    Handles: '3:16', '3,16', '3.16', '3:16-17', '3'
    """
    rest = rest.strip()
    # Find first separator between digits
    m = re.search(r'(\d+)\s*[:\.,]\s*(\d.*)', rest)
    if m:
        try:
            chapter = int(m.group(1))
        except ValueError:
            return None, None
        verses = parse_verse_spec(m.group(2))
        return chapter, verses
    # No separator — just chapter
    try:
        return int(rest), None
    except ValueError:
        return None, None


def parse_reference(ref: str) -> tuple[int | None, int | None, list[int] | None]:
    """
    Parse a Bible reference string.
    Returns (canonical_book_id, chapter, verses) where verses=None means whole chapter.
    Returns (None, None, None) on failure.
    """
    ref = ref.strip()

    # 1. Psalm-first with verse: "100. Zsolt 1", "100 Psalm 1"
    m = _PSALM_FIRST.match(ref)
    if m:
        chapter = int(m.group(1))
        verses = parse_verse_spec(m.group(3))
        return 19, chapter, verses  # 19 = Psalms

    # 2. Psalm-first without verse: "100. Zsolt", "100 Psalm"
    m = _PSALM_FIRST_NV.match(ref)
    if m:
        return 19, int(m.group(1)), None

    # 3. Numbered prefix: "1 Cor 13:4", "1. Mose 1:1", "I. Kor 13:4", "1Kor 13:4"
    m = _NUM_BOOK.match(ref)
    if m:
        prefix = m.group(1)
        book_part = m.group(2)
        rest = m.group(3)
        candidate = f"{prefix} {book_part}"
        cid = lookup_book(candidate)
        if cid:
            chapter, verses = _split_chapter_verse(rest)
            return cid, chapter, verses

    # 4. Plain book name: "John 3:16", "Genesis 1", "Zsoltárok könyve 23:1"
    # Try longest match first (up to 4 words)
    m = _PLAIN_BOOK.match(ref)
    if m:
        book_part = m.group(1)
        rest = m.group(2)
        # Try successively shorter book names to find a match
        words = book_part.split()
        for n in range(len(words), 0, -1):
            candidate = " ".join(words[:n])
            cid = lookup_book(candidate)
            if cid:
                remaining = " ".join(words[n:]) + (" " + rest if rest else "")
                chapter, verses = _split_chapter_verse(remaining.strip())
                return cid, chapter, verses

    # 5. Just a book name (no chapter) — not useful for verse lookup but parse it
    cid = lookup_book(ref)
    if cid:
        return cid, None, None

    return None, None, None

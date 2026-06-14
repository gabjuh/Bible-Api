# Bible API

Self-hosted REST API for Bible translations. Reads SQLite databases in theWord/MySword format, serves them over HTTP with flexible multilingual verse reference parsing.

Runs in Docker, always restarts automatically. Drop new Bible ZIP files in and they're available on next restart — no code changes needed.

---

## Features

- **Multilingual book names** — English, German, Hungarian (and any language in the loaded translations)
- **Flexible reference parsing** — `John 3:16`, `1. Mose 1:1`, `I. Kor 13:4`, `100. Zsolt 1`, `Joh 3,16`
- **Verse ranges** — `John 3:16-17`, `John 3:16,17,18`, `John 3:16-20`
- **Whole chapters** — omit verse to get the full chapter
- **Book aliases** — `Genesis` = `Gen` = `1 Moses` = `1 Mose` = `1. Mose` = `I. Mose` = `1Móz` = `Teremtés`
- **Clean text output** — markup stripped by default; `?raw=true` for original
- **Section headings** — `?headings=true` includes chapter section titles
- **Auto-discovery** — add ZIPs to `zips/` folder, restart container
- **Swagger UI** at `/docs`
- **OpenAPI JSON** at `/openapi.json`
- **CORS enabled** for all origins

---

## Supported Translations (example)

| Code | Language | Description |
|------|----------|-------------|
| `KB` | Hungarian | Károli Biblia 1908 |
| `KJV+` | English | King James Version with Strong's numbers |
| `NKJV` | English | New King James Version 1982 |
| `S'00` | German | Schlachter 2000 |
| `TNIV` | English | Today's New International Version 2005 |

Translation codes come from the SQLite filename (without extension). Add any theWord/MySword-format SQLite Bible — it will be auto-detected.

---

## Quick Start

### 1. Add Bible files

Place ZIP files (containing `.SQLite3` databases) in the `zips/` folder:

```
Bible-Api/
└── zips/
    ├── KB.zip
    ├── KJV+.zip
    └── MyNewBible.zip
```

Or place extracted `.SQLite3` files directly in `bibles/`.

### 2. Run with Docker Compose

```bash
docker compose up -d
```

The container extracts ZIPs on startup, then starts the API on port **7777**.

### 3. Try it

```bash
# List translations
curl http://localhost:7777/v1/translations

# John 3:16 (KJV)
curl "http://localhost:7777/v1/KJV%2B/John/3/16"

# Genesis chapter 1 (Hungarian)
curl "http://localhost:7777/v1/KB/1M%C3%B3z/1"

# Freeform reference
curl "http://localhost:7777/v1/passage?t=KJV%2B&ref=John+3:16-17"
```

---

## API Reference

Base URL: `http://your-host:7777`

### `GET /`
API info and endpoint map.

### `GET /health`
Health check. Returns `{"status": "ok", "translations": N}`.

### `GET /v1/translations`
List all loaded translations.

```json
{
  "translations": [
    {"code": "KJV+", "description": "King James Version...", "language": "en", "book_count": 66},
    {"code": "KB",   "description": "Karoli Bible 1908",    "language": "hu", "book_count": 66}
  ]
}
```

### `GET /v1/{translation}/books`
Book list for a translation, with names in that language.

```json
{
  "translation": "KB",
  "language": "hu",
  "books": [
    {"number": 10, "short_name": "1Móz", "long_name": "Mózes első könyve a teremtésről"},
    ...
  ]
}
```

### `GET /v1/{translation}/{book}/{chapter}`
Entire chapter.

Query params:
- `raw=true` — raw markup text
- `headings=true` — include section headings

```bash
curl "http://localhost:7777/v1/KJV%2B/Gen/1"
curl "http://localhost:7777/v1/KJV%2B/Gen/1?headings=true"
```

### `GET /v1/{translation}/{book}/{chapter}/{verses}`
Specific verse(s).

| Verse format | Meaning |
|---|---|
| `16` | verse 16 |
| `16-17` | verses 16 through 17 |
| `16,17,18` | verses 16, 17, and 18 |
| `16-20` | verses 16 through 20 |

```bash
curl "http://localhost:7777/v1/KJV%2B/John/3/16"
curl "http://localhost:7777/v1/KJV%2B/John/3/16-17"
curl "http://localhost:7777/v1/NKJV/Ps/100/1"
```

### `GET /v1/passage?t={translation}&ref={reference}`
Freeform reference parser. Accepts the widest variety of formats.

```bash
# Standard
curl "http://localhost:7777/v1/passage?t=KJV%2B&ref=John+3:16"

# Verse range
curl "http://localhost:7777/v1/passage?t=KJV%2B&ref=John+3:16-17"

# German comma separator
curl "http://localhost:7777/v1/passage?t=S%2700&ref=Joh+3,16"

# German "1. Mose" = Genesis
curl "http://localhost:7777/v1/passage?t=S%2700&ref=1.+Mose+1:1"

# Hungarian "1Móz" = Genesis
curl "http://localhost:7777/v1/passage?t=KB&ref=1M%C3%B3z+1:1"

# Psalm with chapter-first format (Hungarian/German)
curl "http://localhost:7777/v1/passage?t=KB&ref=100.+Zsolt+1"

# Standard Psalm
curl "http://localhost:7777/v1/passage?t=KJV%2B&ref=Psalm+100:1"

# Roman ordinal
curl "http://localhost:7777/v1/passage?t=KJV%2B&ref=I.+Cor+13:4-7"
```

---

## Response Format

```json
{
  "translation": "KJV+",
  "language": "en",
  "book": {
    "number": 500,
    "short_name": "Jhn",
    "long_name": "John"
  },
  "chapter": 3,
  "reference": "John 3:16-17",
  "verses": [
    {"verse": 16, "text": "For God so loved the world, that he gave his only begotten Son..."},
    {"verse": 17, "text": "For God sent not his Son into the world to condemn the world..."}
  ],
  "meta": {
    "verse_count": 2,
    "query_ms": 3
  }
}
```

With `?headings=true`:
```json
{
  ...
  "headings": [
    {"verse": 1, "title": "The New Birth"},
    {"verse": 14, "title": "God's Love for the World"}
  ]
}
```

With `?raw=true` the text contains original markup:
```
"<J>For<S>1063</S> God<S>2316</S> so<S>3779</S> loved<S>25</S>...</J>"
```

---

## Book Aliases

Book names are resolved via a canonical alias table covering English, German, Hungarian, and OSIS abbreviations. Any book name that appears in a loaded translation's database is also automatically registered.

### Examples

| Input | Resolves to |
|---|---|
| `Genesis`, `Gen`, `Ge`, `Gn` | Genesis |
| `1 Moses`, `1Moses`, `1 Mose`, `1. Mose`, `I. Mose`, `I Mose`, `1Mo` | Genesis |
| `1Móz`, `1. Móz`, `1 Mózes`, `Teremtés`, `Mózes első könyve` | Genesis |
| `Exodus`, `Exo`, `Ex`, `2 Mose`, `2. Mose`, `2Móz`, `Kivonulás` | Exodus |
| `Psalm`, `Psalms`, `Ps`, `Zsolt`, `Zsoltár`, `Psalmen` | Psalms |
| `John`, `Jhn`, `Jn`, `Joh`, `Johannes`, `János` | John |
| `1 Cor`, `1Cor`, `1. Kor`, `I. Kor`, `1Kor`, `1 Korinther` | 1 Corinthians |
| `Rev`, `Revelation`, `Jel`, `Jelenések`, `Offenbarung` | Revelation |

Book names are case-insensitive. Dots and spaces around ordinals are ignored.

### Psalm-first Format

Hungarian and German often place the chapter (Psalm) number *before* the book name:

```
100. Zsolt 1    →  Psalm 100:1
100 Zsoltár 1   →  Psalm 100:1
100. Psalm 1    →  Psalm 100:1
```

The parser detects these automatically.

---

## Adding a New Translation

1. Place the `.zip` (containing a `.SQLite3` file in theWord/MySword format) in the `zips/` folder
2. Restart the container: `docker compose restart`

The translation code will be the filename without extension (e.g. `ESV.zip` → code `ESV`).

Alternatively, place the `.SQLite3` file directly in `bibles/` — no restart needed for initial extraction, but the API process must restart to pick it up.

---

## Text Markup

theWord/MySword Bibles embed markup in verse text. By default the API strips all markup and returns clean prose. Use `?raw=true` to get the original.

| Tag | Meaning | Default behavior |
|---|---|---|
| `<S>1234</S>` | Strong's concordance number | removed |
| `<J>...</J>` | Red letters (Jesus' words) | tags removed, text kept |
| `<n>...</n>` | Inline note | tags replaced with `[note text]` |
| `<pb/>`, `<CM/>` | Paragraph/formatting markers | removed |
| `<f>[†]</f>` | Footnote reference | tags removed |

---

## Configuration

Environment variables (set in `docker-compose.yml`):

| Variable | Default | Description |
|---|---|---|
| `PORT` | `7777` | HTTP port |
| `WORKERS` | `4` | Uvicorn worker processes |
| `BIBLES_DIR` | `/app/bibles` | Path to SQLite files |
| `ZIPS_DIR` | `/app/zips` | Path to ZIP files |

---

## Development

Run locally without Docker (requires Python 3.11+):

```bash
pip install -r requirements.txt
BIBLES_DIR=./bibles ZIPS_DIR=./zips uvicorn app.main:app --port 7777 --reload
```

Extract ZIPs manually first:
```bash
mkdir -p bibles
unzip -n zips/KB.zip -d bibles/
unzip -n "zips/KJV+.zip" -d bibles/
# etc.
```

---

## Database Format

Compatible with **theWord** and **MySword** Bible module format:

- `info(name, value)` — metadata key/value pairs
- `books(book_number, short_name, long_name, book_color)` — book list (number = canonical position × 10)
- `verses(book_number, chapter, verse, text)` — verse text
- `stories(book_number, chapter, verse, order_if_several, title)` — section headings

Book number mapping: Genesis=10, Exodus=20, … Revelation=730 (canonical index × 10).

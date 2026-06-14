import re

# Canonical book IDs 1-66. SQLite book_number = canonical_id * 10.
# Aliases are lowercase; normalization handles ordinals and spacing.

STATIC_ALIASES: dict[int, list[str]] = {
    1: [  # Genesis
        "genesis", "gen", "ge", "gn",
        "1 moses", "1moses", "first moses",
        "1 mose", "1mose", "1. mose", "i mose", "i. mose", "1mo",
        "erstes buch mose", "das erste buch mose", "1 mos",
        "1 móz", "1móz", "1. móz", "1 mózes", "i mózes", "i. mózes",
        "mózes első könyve a teremtésről", "mózes első könyve", "teremtés",
    ],
    2: [  # Exodus
        "exodus", "exo", "ex", "exod",
        "2 moses", "2moses", "second moses",
        "2 mose", "2mose", "2. mose", "ii mose", "ii. mose", "2mo",
        "das zweite buch mose", "zweites buch mose",
        "2 móz", "2móz", "2. móz", "ii mózes", "ii. mózes",
        "mózes második könyve", "kivonulás",
    ],
    3: [  # Leviticus
        "leviticus", "lev", "le", "lv",
        "3 moses", "3moses", "third moses",
        "3 mose", "3mose", "3. mose", "iii mose", "iii. mose", "3mo",
        "das dritte buch mose", "drittes buch mose",
        "3 móz", "3móz", "3. móz", "iii mózes",
        "mózes harmadik könyve", "leviták",
    ],
    4: [  # Numbers
        "numbers", "num", "nu", "nm",
        "4 moses", "4moses",
        "4 mose", "4mose", "4. mose", "iv mose", "iv. mose", "4mo",
        "das vierte buch mose", "viertes buch mose",
        "4 móz", "4móz", "4. móz", "iv mózes",
        "mózes negyedik könyve", "számok",
    ],
    5: [  # Deuteronomy
        "deuteronomy", "deut", "deu", "dt",
        "5 moses", "5moses",
        "5 mose", "5mose", "5. mose", "v mose", "v. mose", "5mo",
        "das fünfte buch mose", "fünftes buch mose",
        "5 móz", "5móz", "5. móz", "v mózes",
        "mózes ötödik könyve", "törvény",
    ],
    6: [  # Joshua
        "joshua", "josh", "jos",
        "józs", "józsué könyve", "józsué",
        "josua",
    ],
    7: [  # Judges
        "judges", "judg", "jdg", "jg",
        "bir", "birák könyve", "birák",
        "richter",
    ],
    8: ["ruth", "rut", "ruth könyve"],
    9: [  # 1 Samuel
        "1 samuel", "1samuel", "1sam", "1sa",
        "i samuel", "i. samuel",
        "1 sám", "1sám", "i sám", "i. sám",
        "sámuel első könyve",
        "1 samuel",
    ],
    10: [  # 2 Samuel
        "2 samuel", "2samuel", "2sam", "2sa",
        "ii samuel", "ii. samuel",
        "2 sám", "2sám", "ii sám",
        "sámuel második könyve",
    ],
    11: [  # 1 Kings
        "1 kings", "1kings", "1kgs", "1ki",
        "i kings", "i. kings",
        "1 kir", "1kir", "i kir",
        "a királyokról írt i könyv", "királyok első könyve",
        "1 könige",
    ],
    12: [  # 2 Kings
        "2 kings", "2kings", "2kgs", "2ki",
        "ii kings",
        "2 kir", "2kir", "ii kir",
        "a királyokról írt ii könyv",
        "2 könige",
    ],
    13: [  # 1 Chronicles
        "1 chronicles", "1chronicles", "1chr", "1ch",
        "i chronicles",
        "1 krón", "1krón", "i krón",
        "krónika i könyve", "krónika első könyve",
        "1 chronik",
    ],
    14: [  # 2 Chronicles
        "2 chronicles", "2chronicles", "2chr", "2ch",
        "ii chronicles",
        "2 krón", "2krón", "ii krón",
        "krónika ii könyve",
        "2 chronik",
    ],
    15: [  # Ezra
        "ezra", "ezr",
        "ezsdr", "eszdrás könyve", "eszdrás",
        "esra",
    ],
    16: [  # Nehemiah
        "nehemiah", "neh",
        "nehémiás könyve", "nehémiás",
        "nehemia",
    ],
    17: [  # Esther
        "esther", "est", "esth",
        "eszt", "eszter könyve", "eszter",
        "ester",
    ],
    18: [  # Job
        "job", "jb",
        "jób", "jób könyve",
        "hiob",
    ],
    19: [  # Psalms
        "psalm", "psalms", "ps", "pss", "psa",
        "zsolt", "zsoltár", "zsoltárok könyve",
        "psalmen",
    ],
    20: [  # Proverbs
        "proverbs", "prov", "pro", "prv",
        "péld", "bölcs salamonnak példabeszédei", "példabeszédek",
        "sprüche",
    ],
    21: [  # Ecclesiastes
        "ecclesiastes", "eccl", "ecc", "qoh",
        "préd", "a prédikátor salamon könyve", "prédikátor",
        "prediger",
    ],
    22: [  # Song of Solomon
        "song", "song of solomon", "song of songs", "sos", "ss", "cant",
        "ének.én", "ének éneke", "salamon énekek éneke", "énekek éneke",
        "hohelied",
    ],
    23: [  # Isaiah
        "isaiah", "isa",
        "ésa", "ésaiás próféta könyve", "ésaiás",
        "jesaja",
    ],
    24: [  # Jeremiah
        "jeremiah", "jer",
        "jeremiás próféta könyve", "jeremiás",
        "jeremia",
    ],
    25: [  # Lamentations
        "lamentations", "lam",
        "sir", "jeremiás siralmai", "siralmai",
        "klagelieder",
    ],
    26: [  # Ezekiel
        "ezekiel", "ezek",
        "ezék", "ezékiel próféta könyve", "ezékiel",
        "hesekiel",
    ],
    27: [  # Daniel
        "daniel", "dan",
        "dán", "dániel próféta könyve", "dániel",
    ],
    28: [  # Hosea
        "hosea", "hos",
        "hós", "hóseás próféta könyve", "hóseás",
    ],
    29: [  # Joel
        "joel", "jl",
        "jóel", "jóel próféta könyve",
    ],
    30: [  # Amos
        "amos",
        "ámós", "ámós próféta könyve",
    ],
    31: [  # Obadiah
        "obadiah", "obad",
        "abd", "abdiás próféta könyve", "abdiás",
        "obadja",
    ],
    32: [  # Jonah
        "jonah", "jon",
        "jón", "jónás próféta könyve", "jónás",
        "jona",
    ],
    33: [  # Micah
        "micah", "mic",
        "mik", "mikeás próféta könyve", "mikeás",
        "micha",
    ],
    34: [  # Nahum
        "nahum", "nah",
        "náh", "náhum próféta könyve", "náhum",
    ],
    35: [  # Habakkuk
        "habakkuk", "hab",
        "habakuk próféta könyve", "habakuk",
    ],
    36: [  # Zephaniah
        "zephaniah", "zeph", "zep",
        "sof", "sofóniás próféta könyve", "sofóniás",
        "zefanja",
    ],
    37: [  # Haggai
        "haggai", "hag",
        "agg", "aggeus próféta könyve", "aggeus",
    ],
    38: [  # Zechariah
        "zechariah", "zech",
        "zak", "zakariás próféta könyve", "zakariás",
        "sacharja",
    ],
    39: [  # Malachi
        "malachi", "mal",
        "malak", "malakiás próféta könyve", "malakiás",
        "maleachi",
    ],
    40: [  # Matthew
        "matthew", "matt", "mat", "mt",
        "mát", "a máté írása szerint való szent evangyéliom", "máté",
        "matthäus",
    ],
    41: [  # Mark
        "mark", "mrk", "mk",
        "márk", "a márk írása szerint való szent evangyéliom", "márk evangéliuma",
        "markus",
    ],
    42: [  # Luke
        "luke", "luk", "lk",
        "a lukács írása szerint való szent evangyéliom", "lukács",
        "lukas",
    ],
    43: [  # John
        "john", "jhn", "jn",
        "ján", "a jános írása szerint való szent evangyéliom", "jános",
        "joh", "johannes",
    ],
    44: [  # Acts
        "acts", "act",
        "csel", "az apostolok cselekedetei",
        "apostelgeschichte",
    ],
    45: [  # Romans
        "romans", "rom",
        "róm", "pál apostolnak a rómabeliekhez írt levele",
        "römer",
    ],
    46: [  # 1 Corinthians
        "1 corinthians", "1corinthians", "1cor", "1co",
        "i corinthians",
        "1 kor", "1kor", "i kor",
        "pál apostolnak a korinthusbeliekhez írt első levele",
        "1 korinther",
    ],
    47: [  # 2 Corinthians
        "2 corinthians", "2corinthians", "2cor", "2co",
        "ii corinthians",
        "2 kor", "2kor", "ii kor",
        "pál apostolnak a korinthusbeliekhez írt második levele",
        "2 korinther",
    ],
    48: [  # Galatians
        "galatians", "gal",
        "pál apostolnak a galátziabeliekhez írt levele",
        "galater",
    ],
    49: [  # Ephesians
        "ephesians", "eph",
        "eféz", "pál apostolnak az efézusbeliekhez írt levele",
        "epheser",
    ],
    50: [  # Philippians
        "philippians", "phil", "php",
        "fil", "pál apostolnak a filippibeliekhez írt levele",
        "philipper",
    ],
    51: [  # Colossians
        "colossians", "col",
        "kol", "pál apostolnak a kolossébeliekhez írt levele",
        "kolosser",
    ],
    52: [  # 1 Thessalonians
        "1 thessalonians", "1thessalonians", "1thess", "1th",
        "i thessalonians",
        "1 thess", "1thess",
        "pál apostolnak a thessalonikabeliekhez írott első levele",
        "1 thessalonicher",
    ],
    53: [  # 2 Thessalonians
        "2 thessalonians", "2thessalonians", "2thess", "2th",
        "ii thessalonians",
        "2 thess", "2thess",
        "pál apostolnak a thessalonikabeliekhez írott második levele",
        "2 thessalonicher",
    ],
    54: [  # 1 Timothy
        "1 timothy", "1timothy", "1tim", "1ti",
        "i timothy",
        "1 tim", "1tim",
        "pál apostolnak timótheushoz írt első levele",
        "1 timotheus",
    ],
    55: [  # 2 Timothy
        "2 timothy", "2timothy", "2tim", "2ti",
        "ii timothy",
        "2 tim", "2tim",
        "pál apostolnak timótheushoz írt második levele",
        "2 timotheus",
    ],
    56: [  # Titus
        "titus", "tit",
        "pál apostolnak titushoz írt levele",
    ],
    57: [  # Philemon
        "philemon", "phlm", "phm",
        "filem", "pál apostolnak filemonhoz írt levele",
    ],
    58: [  # Hebrews
        "hebrews", "heb",
        "zsid", "a zsidókhoz írt levél",
        "hebräer",
    ],
    59: [  # James
        "james", "jas",
        "jak", "jakab apostolnak közönséges levele",
        "jakobus",
    ],
    60: [  # 1 Peter
        "1 peter", "1peter", "1pet", "1pe",
        "i peter",
        "1 pét", "1pét", "i pét",
        "péter apostolnak közönséges első levele",
        "1 petrus",
    ],
    61: [  # 2 Peter
        "2 peter", "2peter", "2pet", "2pe",
        "ii peter",
        "2 pét", "2pét",
        "péter apostolnak közönséges második levele",
        "2 petrus",
    ],
    62: [  # 1 John
        "1 john", "1john", "1jhn", "1jn",
        "i john",
        "1 ján", "1ján", "i ján",
        "jános apostolnak közönséges első levele",
        "1 johannes",
    ],
    63: [  # 2 John
        "2 john", "2john", "2jhn", "2jn",
        "2 ján", "2ján",
        "2 johannes",
    ],
    64: [  # 3 John
        "3 john", "3john", "3jhn", "3jn",
        "3 ján", "3ján",
        "3 johannes",
    ],
    65: [  # Jude
        "jude", "jud",
        "júd", "júdás apostolnak közönséges levele",
        "judas",
    ],
    66: [  # Revelation
        "revelation", "rev", "re", "apoc",
        "jel", "jános apostolnak mennyei jelenésekről való könyve", "jelenések",
        "offenbarung",
    ],
}

# theWord/MySword book numbering has gaps reserved for deuterocanonical books.
# The 66 Protestant canon books map to these specific db numbers:
CANONICAL_TO_DB: dict[int, int] = {
    1: 10, 2: 20, 3: 30, 4: 40, 5: 50,        # Genesis–Deuteronomy
    6: 60, 7: 70, 8: 80, 9: 90, 10: 100,       # Joshua–2 Samuel
    11: 110, 12: 120, 13: 130, 14: 140,         # 1 Kings–2 Chronicles
    15: 150, 16: 160,                            # Ezra, Nehemiah
    17: 190,                                     # Esther  (170=Tobit, 180=Judith)
    18: 220,                                     # Job     (200, 210 = deuterocanon)
    19: 230, 20: 240, 21: 250, 22: 260,         # Psalms–Song of Solomon
    23: 290,                                     # Isaiah  (270=Wisdom, 280=Sirach)
    24: 300, 25: 310,                            # Jeremiah, Lamentations
    26: 330,                                     # Ezekiel (320=Baruch)
    27: 340, 28: 350, 29: 360, 30: 370,         # Daniel–Amos
    31: 380, 32: 390, 33: 400, 34: 410,         # Obadiah–Nahum
    35: 420, 36: 430, 37: 440, 38: 450,         # Habakkuk–Zechariah
    39: 460,                                     # Malachi
    40: 470, 41: 480, 42: 490, 43: 500,         # Matthew–John
    44: 510, 45: 520, 46: 530, 47: 540,         # Acts–2 Corinthians
    48: 550, 49: 560, 50: 570, 51: 580,         # Galatians–Colossians
    52: 590, 53: 600, 54: 610, 55: 620,         # 1Thess–2 Timothy
    56: 630, 57: 640, 58: 650, 59: 660,         # Titus–James
    60: 670, 61: 680, 62: 690, 63: 700,         # 1 Peter–2 John
    64: 710, 65: 720, 66: 730,                  # 3 John, Jude, Revelation
}
DB_TO_CANONICAL: dict[int, int] = {v: k for k, v in CANONICAL_TO_DB.items()}

_alias_map: dict[str, int] = {}

_ROMAN_PREFIX = re.compile(r'^(iii|ii|iv|vi|vii|viii|i|v)[\.\s]+', re.IGNORECASE)
_NUM_PREFIX = re.compile(r'^(\d+)[\.\s]+')


def normalize(s: str) -> str:
    s = s.lower().strip()
    # Roman ordinals at start → arabic digits
    m = _ROMAN_PREFIX.match(s)
    if m:
        roman = m.group(1).lower()
        mapping = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5",
                   "vi": "6", "vii": "7", "viii": "8"}
        s = mapping.get(roman, roman) + " " + s[m.end():]
    # Numeric ordinal: "1." → "1"
    m2 = _NUM_PREFIX.match(s)
    if m2:
        s = m2.group(1) + " " + s[m2.end():]
    return " ".join(s.split())


def _build():
    for cid, aliases in STATIC_ALIASES.items():
        for alias in aliases:
            n = normalize(alias)
            _alias_map.setdefault(n, cid)
            _alias_map.setdefault(n.replace(" ", ""), cid)


_build()


def add_dynamic_alias(name: str, canonical_id: int) -> None:
    n = normalize(name)
    if n:
        _alias_map.setdefault(n, canonical_id)
        _alias_map.setdefault(n.replace(" ", ""), canonical_id)


def lookup_book(name: str) -> int | None:
    n = normalize(name)
    return _alias_map.get(n) or _alias_map.get(n.replace(" ", ""))


def db_number_to_canonical(db_number: int) -> int | None:
    return DB_TO_CANONICAL.get(db_number)

import os
import re
import csv
import json
import unicodedata
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import praw
from dotenv import load_dotenv


SUBREDDIT = "GameSale"
POST_LIMIT = 100
OUTPUT_FILE = "gamesale_items.csv"
AMBIGUOUS_OUTPUT_FILE = "gamesale_ambiguous_items.csv"
REVIEW_OUTPUT_FILE = "gamesale_review_items.csv"
DEAL_CANDIDATES_OUTPUT_FILE = "gamesale_deal_candidates.csv"
PLATFORM_CONFLICT_OUTPUT_FILE = "gamesale_platform_conflicts.csv"
TRUE_AMBIGUOUS_OUTPUT_FILE = "gamesale_true_ambiguous_items.csv"
CONTEXT_CONFLICT_OUTPUT_FILE = "gamesale_context_conflicts.csv"
UNKNOWN_PLATFORM_OUTPUT_FILE = "gamesale_unknown_platform_items.csv"
ITEM_TYPE_REVIEW_OUTPUT_FILE = "gamesale_item_type_review.csv"
MERCH_COLLECTIBLES_OUTPUT_FILE = "gamesale_merch_collectibles.csv"
BUNDLE_DECOMPOSITION_OUTPUT_FILE = "gamesale_bundle_decompositions.csv"
RUN_SUMMARY_JSON_FILE = "gamesale_run_summary.json"
RUN_SUMMARY_CSV_FILE = "gamesale_run_summary.csv"

DB_FILE = "gamesale_marketplace.db"


PLATFORM_ALIASES = {
    "Android": {
        "slug": "android",
        "aliases": [
            "android",
            "android handheld",
            "retroid",
        ],
    },
    "PC": {
        "slug": "pc",
        "aliases": [
            "pc",
            "windows",
            "computer",
        ],
    },
    "Nintendo 64": {
        "slug": "n64",
        "aliases": [
            "n64",
            "nintendo 64",
            "nintendo64",
            "n64 console",
            "n64 system",
        ],
    },
    "Nintendo GameCube": {
        "slug": "gamecube",
        "aliases": [
            "gamecube",
            "game cube",
            "gc",
            "gcn",
            "ngc",
        ],
    },
    "Nintendo Switch 2": {
        "slug": "switch2",
        "aliases": [
            "switch 2",
            "nintendo switch 2",
            "switch2",
            "nintendo switch2",
        ],
    },
    "Nintendo Switch": {
        "slug": "switch",
        "aliases": [
            "switch",
            "nintendo switch",
            "switch oled",
            "switch lite",
        ],
    },
    "Nintendo Wii": {
        "slug": "wii",
        "aliases": [
            "wii",
            "nintendo wii",
        ],
    },
    "Nintendo Wii U": {
        "slug": "wiiu",
        "aliases": [
            "wii u",
            "wiiu",
            "nintendo wii u",
            "nintendo wiiu",
        ],
    },
    "Game Boy": {
        "slug": "gb",
        "aliases": [
            "game boy",
            "gameboy",
            "dmg",
        ],
    },
    "Game Boy Color": {
        "slug": "gbc",
        "aliases": [
            "game boy color",
            "gameboy color",
            "gbc",
        ],
    },
    "Game Boy Advance": {
        "slug": "gba",
        "aliases": [
            "game boy advance",
            "gameboy advance",
            "gba",
            "gba sp",
        ],
    },
    "Nintendo DS": {
        "slug": "ds",
        "aliases": [
            "ds",
            "nintendo ds",
            "nds",
            "ds lite",
            "dsi",
        ],
    },
    "Nintendo 3DS": {
        "slug": "3ds",
        "aliases": [
            "3ds",
            "nintendo 3ds",
            "new 3ds",
            "2ds",
            "new 2ds",
        ],
    },
    "NES": {
        "slug": "nes",
        "aliases": [
            "nes",
            "nintendo entertainment system",
        ],
    },
    "SNES": {
        "slug": "snes",
        "aliases": [
            "snes",
            "super nintendo",
            "super nintendo entertainment system",
        ],
    },
    "PlayStation": {
        "slug": "ps1",
        "aliases": [
            "ps1",
            "psx",
            "playstation",
            "playstation 1",
            "psone",
            "ps one",
        ],
    },
    "PlayStation 2": {
        "slug": "ps2",
        "aliases": [
            "ps2",
            "playstation 2",
        ],
    },
    "PlayStation 3": {
        "slug": "ps3",
        "aliases": [
            "ps3",
            "playstation 3",
        ],
    },
    "PlayStation 4": {
        "slug": "ps4",
        "aliases": [
            "ps4",
            "playstation 4",
        ],
    },
    "PlayStation 5": {
        "slug": "ps5",
        "aliases": [
            "ps5",
            "playstation 5",
        ],
    },
    "PSP": {
        "slug": "psp",
        "aliases": [
            "psp",
            "playstation portable",
        ],
    },
    "PS Vita": {
        "slug": "vita",
        "aliases": [
            "vita",
            "ps vita",
            "playstation vita",
        ],
    },
    "Xbox": {
        "slug": "xbox",
        "aliases": [
            "xbox",
            "original xbox",
            "og xbox",
        ],
    },
    "Xbox 360": {
        "slug": "xbox360",
        "aliases": [
            "xbox 360",
            "360",
        ],
    },
    "Xbox One": {
        "slug": "xboxone",
        "aliases": [
            "xbox one",
            "xbone",
        ],
    },
    "Xbox Series X/S": {
        "slug": "xbox-series",
        "aliases": [
            "series x",
            "series s",
            "xbox series x",
            "xbox series s",
            "xbox series",
        ],
    },
    "Sega Genesis": {
        "slug": "genesis",
        "aliases": [
            "genesis",
            "gensis",
            "sega genesis",
            "sega gensis",
            "mega drive",
        ],
    },
    "Sega Dreamcast": {
        "slug": "dreamcast",
        "aliases": [
            "dreamcast",
            "sega dreamcast",
        ],
    },
    "Sega Saturn": {
        "slug": "saturn",
        "aliases": [
            "saturn",
            "sega saturn",
        ],
    },
}


KNOWN_PRODUCT_HINTS = {
    # Hardware / platform-specific devices
    "steam deck": "PC",
    "steam deck oled": "PC",
    "ps portal": "PlayStation 5",
    "playstation portal": "PlayStation 5",
    "dualsense": "PlayStation 5",
    "dual sense": "PlayStation 5",
    "joy-con": "Nintendo Switch",
    "joycon": "Nintendo Switch",
    "joy cons": "Nintendo Switch",
    "switch dock": "Nintendo Switch",

    # Nintendo Switch common titles
    "tears of the kingdom": "Nintendo Switch",
    "breath of the wild": "Nintendo Switch",
    "super mario odyssey": "Nintendo Switch",
    "mario kart 8 deluxe": "Nintendo Switch",
    "super smash bros ultimate": "Nintendo Switch",
    "animal crossing new horizons": "Nintendo Switch",
    "pokemon scarlet": "Nintendo Switch",
    "pokemon violet": "Nintendo Switch",
    "pokemon sword": "Nintendo Switch",
    "pokemon shield": "Nintendo Switch",
    "kirby air riders": "Nintendo Switch",
    "donkey kong bananza": "Nintendo Switch",
    "iconoclast": "Nintendo Switch",
    "celeste": "Nintendo Switch",
    "pokemon legends arceus": "Nintendo Switch",
    "xenoblade chronicles 2": "Nintendo Switch",
    "xenoblade chronicles 3": "Nintendo Switch",
    "xenoblade chronicles definitive edition": "Nintendo Switch",
    "metroid dread": "Nintendo Switch",
    "luigi's mansion 3": "Nintendo Switch",
    "luigis mansion 3": "Nintendo Switch",

    # Nintendo 3DS / DS common titles
    "majora's mask 3d": "Nintendo 3DS",
    "majoras mask 3d": "Nintendo 3DS",
    "ocarina of time 3d": "Nintendo 3DS",
    "a link between worlds": "Nintendo 3DS",
    "pokemon moon": "Nintendo 3DS",
    "pokemon sun": "Nintendo 3DS",
    "pokemon ultra moon": "Nintendo 3DS",
    "pokemon ultra sun": "Nintendo 3DS",
    "pokemon x": "Nintendo 3DS",
    "pokemon y": "Nintendo 3DS",
    "pokemon black": "Nintendo DS",
    "pokemon white": "Nintendo DS",
    "pokemon platinum": "Nintendo DS",
    "pokemon diamond": "Nintendo DS",
    "pokemon pearl": "Nintendo DS",
    "heartgold": "Nintendo DS",
    "soul silver": "Nintendo DS",
    "soulsilver": "Nintendo DS",

    # Retro Nintendo common titles
    "ocarina of time": "Nintendo 64",
    "mario kart 64": "Nintendo 64",
    "super mario 64": "Nintendo 64",
    "goldeneye 007": "Nintendo 64",
    "harvest moon friends of mineral town": "Game Boy Advance",
    "pokemon emerald": "Game Boy Advance",
    "pokemon ruby": "Game Boy Advance",
    "pokemon sapphire": "Game Boy Advance",
    "pokemon fire red": "Game Boy Advance",
    "pokemon firered": "Game Boy Advance",
    "pokemon leaf green": "Game Boy Advance",
    "pokemon leafgreen": "Game Boy Advance",
    "pokemon crystal": "Game Boy Color",
    "pokemon gold": "Game Boy Color",
    "pokemon silver": "Game Boy Color",

    # PlayStation common titles
    "silent hill 2": "PlayStation 2",
    "silent hill 3": "PlayStation 2",
    "silent hill 4": "PlayStation 2",
    "metal gear solid 2": "PlayStation 2",
    "metal gear solid 3": "PlayStation 2",
    "god of war ragnarok": "PlayStation 5",
    "spider-man 2": "PlayStation 5",
    "marvel's spider-man 2": "PlayStation 5",
    "spider man 2": "PlayStation 5",
    "spiderman 2": "PlayStation 5",
    "demon's souls": "PlayStation 5",
    "demons souls": "PlayStation 5",

    # Xbox common titles
    "halo combat evolved": "Xbox",
    "halo 2": "Xbox",
    "halo 3": "Xbox 360",
    "gears of war": "Xbox 360",

    # Common multi-platform / ambiguous rows seen in r/GameSale tables.
    # These remain LOW confidence because they are fallback hints only.
    # Explicit table/header/section/item platform context always wins first.
    "borderlands 3": "PlayStation 4",
    "borderlands goty": "PlayStation 4",
    "borderlands game of the year": "PlayStation 4",
    "resident evil vii": "PlayStation 4",
    "resident evil 7": "PlayStation 4",
    "resident evil biohazard": "PlayStation 4",
    "payday 2": "PlayStation 4",
    "tiny tina's wonderlands": "PlayStation 5",
    "tiny tinas wonderlands": "PlayStation 5",
    "final fantasy 7 rebirth": "PlayStation 5",
    "final fantasy vii rebirth": "PlayStation 5",
    "ff7 rebirth": "PlayStation 5",
    "retroid pocket": "Android",
    "retroid pocket classic": "Android",

    # Call of Duty rows seen as remaining unknowns in recent output.
    # These are LOW-priority product hints only; explicit row/table/section context still wins.
    "call of duty advanced warfare": "PlayStation 4",
    "call of duty infinite warfare": "PlayStation 4",
    "call of duty wwii": "PlayStation 4",
    "call of duty ghosts": "PlayStation 4",
    "call of duty modern warfare 3": "PlayStation 3",
    "silent hill 4 the room": "PlayStation 2",
    "silent hill 4 the room soundtrack": "PlayStation 2",
    "marvels spider-man 2": "PlayStation 5",
    "marvels spider man 2": "PlayStation 5",
    "borderlands goty edition": "PlayStation 4",
    "resident evil vii biohazard": "PlayStation 4",
    "call of duty black ops 7": "PlayStation 5",

    "saros": "PlayStation 5",
    "riffmaster": "PlayStation 5",
    "pokemon ranger shadows of almia": "Nintendo DS",
    "kingdom hearts 358/2 days": "Nintendo DS",
    "kingdom hearts ii": "PlayStation 2",
    "kingdom hearts 2": "PlayStation 2",
    "pokemon pearl version": "Nintendo DS",
    "iconoclast": "Nintendo Switch",
    "celeste": "Nintendo Switch",
    "ea sports fc 26": "Nintendo Switch 2",
    "fc 26": "Nintendo Switch 2",
    "madden 26": "Nintendo Switch 2",
    "kirby air riders": "Nintendo Switch 2",
    "donkey kong bananza": "Nintendo Switch 2",

}


# Product titles that are known to exist on multiple systems.
# These should NOT force a platform. They only populate possible_systems and
# mark system_confidence as ambiguous when no row/table/section/title context
# identifies the exact platform.
AMBIGUOUS_PRODUCT_HINTS = {
    "call of duty black ops 7": [
        "PlayStation 4",
        "PlayStation 5",
        "Xbox One",
        "Xbox Series X/S",
        "PC",
    ],

    "borderlands the handsome collection": [
        "PlayStation 4",
        "Xbox One",
        "Nintendo Switch",
        "PC",
    ],
    "call of duty black ops iii": [
        "PlayStation 3",
        "PlayStation 4",
        "Xbox 360",
        "Xbox One",
        "PC",
    ],
    "call of duty black ops 3": [
        "PlayStation 3",
        "PlayStation 4",
        "Xbox 360",
        "Xbox One",
        "PC",
    ],
    "call of duty black ops 4": [
        "PlayStation 4",
        "Xbox One",
        "PC",
    ],
    "call of duty black ops": [
        "PlayStation 3",
        "Xbox 360",
        "PC",
        "Nintendo Wii",
    ],
    "call of duty black ops 2": [
        "PlayStation 3",
        "Xbox 360",
        "PC",
        "Nintendo Wii U",
    ],
    "call of duty black ops ii": [
        "PlayStation 3",
        "Xbox 360",
        "PC",
        "Nintendo Wii U",
    ],
    "crash bandicoot the wrath of cortex": [
        "PlayStation 2",
        "Nintendo GameCube",
        "Xbox",
    ],
    "teenage mutant ninja turtles 2 battle nexus": [
        "PlayStation 2",
        "Nintendo GameCube",
        "Xbox",
    ],
    "teen titans": [
        "PlayStation 2",
        "Nintendo GameCube",
        "Xbox",
    ],
    "the amazing spider-man": [
        "PlayStation 3",
        "Xbox 360",
        "Nintendo Wii",
        "Nintendo 3DS",
        "Nintendo DS",
        "PS Vita",
    ],
    "spider-man": [
        "PlayStation",
        "PlayStation 2",
        "Nintendo 64",
        "Nintendo GameCube",
        "Xbox",
        "PS Vita",
    ],
    "anthem": [
        "PlayStation 4",
        "Xbox One",
        "PC",
    ],
}

# def get_reddit_client():
#     load_dotenv(".env")

#     return praw.Reddit(
#         client_id=os.getenv("REDDIT_CLIENT_ID"),
#         client_secret=os.getenv("REDDIT_CLIENT_SECRET"),
#         user_agent=os.getenv("REDDIT_USER_AGENT"),
#     )

def get_reddit_client():
    env_path = Path(__file__).resolve().parent / ".env"
    load_dotenv(env_path)

    client_id = (os.getenv("REDDIT_CLIENT_ID") or "").strip()
    client_secret = (os.getenv("REDDIT_CLIENT_SECRET") or "").strip()
    user_agent = (os.getenv("REDDIT_USER_AGENT") or "gamesale-scraper/1.0 by u/YOUR_REDDIT_USERNAME").strip()

    print("Loaded .env from:", env_path)
    print("Client ID present:", bool(client_id), "length:", len(client_id))
    print("Client secret present:", bool(client_secret), "length:", len(client_secret))
    print("User agent:", user_agent)

    if not client_id or not client_secret:
        raise RuntimeError("Missing REDDIT_CLIENT_ID or REDDIT_CLIENT_SECRET in .env")

    reddit = praw.Reddit(
        client_id=client_id,
        client_secret=client_secret,
        user_agent=user_agent,
        timeout=20,
    )
    reddit.read_only = True
    return reddit


def parse_title(title):
    pattern = re.compile(
        r"^\s*\[(?P<region>[^\]]+)\]\s*"
        r"\[H\]\s*(?P<have>.*?)\s*"
        r"\[W\]\s*(?P<want>.*)\s*$",
        re.IGNORECASE,
    )

    match = pattern.search(title)

    if not match:
        return {
            "region": "",
            "have": "",
            "want": "",
            "title_parse_ok": False,
        }

    return {
        "region": match.group("region").strip(),
        "have": match.group("have").strip(),
        "want": match.group("want").strip(),
        "title_parse_ok": True,
    }


def normalize_text_for_matching(text):
    # Normalize diacritics before matching/slugging so titles like
    # "Pokémon" become "pokemon" instead of "pok mon". This improves
    # known-product hints and canonical IDs without changing display titles.
    text = unicodedata.normalize("NFKD", str(text))
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9+/\s-]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def alias_matches_text(alias, text):
    alias = normalize_text_for_matching(alias)
    text = normalize_text_for_matching(text)

    if not alias or not text:
        return False

    return re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9])", text) is not None


def count_platform_matches(text):
    matched_systems = set()

    for system, data in PLATFORM_ALIASES.items():
        for alias in data["aliases"]:
            if alias_matches_text(alias, text):
                matched_systems.add(system)

    return matched_systems


# Extra platform labels that commonly appear as standalone table category cells,
# but should not be treated as normal title/item aliases.
# Example: | Steam | Steam Deck OLED 512GB | Loose | $600 |
TABLE_PLATFORM_CELL_ALIASES = {
    "steam": "PC",
    "steam games": "PC",
    "switch 2": "Nintendo Switch 2",
    "nintendo switch 2": "Nintendo Switch 2",
}


def detect_table_platform_cell(cell):
    """
    Detects a clean standalone platform/category cell in markdown tables.

    This is stricter than alias_matches_text(). It requires the whole cell to
    normalize to a known platform label or table-only alias. That prevents item
    names like "Wii Music" from being mistaken for a platform just because they
    contain the word "Wii".
    """
    cleaned = clean_table_cell(cell)
    cleaned = strip_section_suffix_words(cleaned)
    normalized = normalize_text_for_matching(cleaned)

    if not normalized:
        return None

    word_count = len(re.findall(r"\b\w+\b", normalized))

    # Keep platform cells short and category-like.
    if word_count > 5:
        return None

    exact_matches = []

    if normalized in TABLE_PLATFORM_CELL_ALIASES:
        system = TABLE_PLATFORM_CELL_ALIASES[normalized]
        exact_matches.append({
            "system": system,
            "system_slug": get_platform_alias_slug(system),
            "matched_platform_alias": normalized,
        })

    for system, data in PLATFORM_ALIASES.items():
        for alias in data["aliases"]:
            if normalize_text_for_matching(alias) == normalized:
                exact_matches.append({
                    "system": system,
                    "system_slug": data["slug"],
                    "matched_platform_alias": alias,
                })

    unique_systems = {match["system"] for match in exact_matches}

    if len(unique_systems) != 1:
        return None

    # Prefer the first exact match; they all point to the same system.
    return exact_matches[0]


def get_platform_alias_slug(system):
    data = PLATFORM_ALIASES.get(system, {})
    return data.get("slug", "")


def detect_known_product_hint(*texts):
    """
    Low-priority fallback platform inference from known product names.

    This is intentionally used only after normal platform detection fails,
    so explicit row/table/header/title platform context always wins.
    """
    combined = " ".join(text for text in texts if text)
    normalized = normalize_text_for_matching(combined)

    if not normalized:
        return None

    matches = []

    for product_hint, system in KNOWN_PRODUCT_HINTS.items():
        if alias_matches_text(product_hint, normalized):
            matches.append({
                "system": system,
                "system_slug": get_platform_alias_slug(system),
                "matched_platform_alias": product_hint,
                "score": len(product_hint),
            })

    if not matches:
        return None

    # Prefer the longest/specific hint.
    return sorted(matches, key=lambda item: item["score"], reverse=True)[0]


def detect_ambiguous_product_hint(*texts):
    """
    Detects known multi-platform product names without guessing a platform.

    This runs only after explicit platform detection fails. It preserves the
    row for review and future canonical-product matching while avoiding false
    platform assignments for games released on several systems.
    """
    combined = " ".join(text for text in texts if text)
    normalized = normalize_text_for_matching(combined)

    if not normalized:
        return None

    matches = []

    # Evaluate longer, more specific titles first so "black ops iii" does
    # not get captured by the shorter "black ops" ambiguity hint.
    sorted_hints = sorted(
        AMBIGUOUS_PRODUCT_HINTS.items(),
        key=lambda item: len(normalize_text_for_matching(item[0])),
        reverse=True,
    )

    for product_hint, possible_systems in sorted_hints:
        if alias_matches_text(product_hint, normalized):
            matches.append({
                "matched_platform_alias": product_hint,
                "possible_systems": possible_systems,
                "score": len(normalize_text_for_matching(product_hint)),
            })

    if not matches:
        return None

    return sorted(matches, key=lambda item: item["score"], reverse=True)[0]


SECTION_HEADER_SUFFIX_WORDS = [
    "games",
    "game",
    "consoles",
    "console",
    "systems",
    "system",
    "accessories",
    "controllers",
    "controller",
    "handhelds",
    "handheld",
    "hardware",
    "software",
    "carts",
    "cartridges",
    "cartridge",
    "discs",
    "disc",
    "misc",
    "stuff",
    "items",
    "for sale",
]

SECTION_HEADER_REJECT_PHRASES = [
    "shipping",
    "paypal",
    "venmo",
    "cashapp",
    "cash app",
    "prices",
    "price",
    "timestamp",
    "timestamps",
    "photos",
    "pictures",
    "pics",
    "note",
    "notes",
    "bundle deal",
    "bundle pricing",
    "sold",
    "pending",
    "trade",
    "trades",
    "want",
    "looking for",
    "local pickup",
    "discount",
    "discounts",
    "offer",
    "offers",
]

SECTION_CONTEXT_RESET_HEADERS = {
    "shipping",
    "payment",
    "payments",
    "notes",
    "note",
    "timestamps",
    "timestamp",
    "photos",
    "pictures",
    "sold",
    "pending",
    "wants",
    "want",
    "trades",
    "trade",
}


TABLE_CONTEXT_RESET_PATTERNS = [
    r"^-{3,}$",
    r"^_{3,}$",
    r"^={3,}$",
    r"^\*{3,}$",
    r"^\s*(sold|pending|shipping|payment|payments|notes?|timestamps?|photos?|pictures?|wants?|trades?)\s*[:\-]?\s*$",
]

CONDITION_PATTERNS = [
    ("sealed", [r"\bsealed\b", r"\bfactory\s+sealed\b", r"\bnew\s*/?\s*sealed\b", r"\bnew\s+sealed\b", r"\bnis\b", r"\bnib\b"]),
    ("cover art only", [r"\bback\s+cover\s+art\s+only\b", r"\bcover\s+art\s+only\b", r"\bartwork\s+only\b", r"\bno\s+game\b"]),
    ("insert only", [r"\binsert\s*only\b", r"\binsert\s*/\s*[a-z0-9]+\b", r"\binserts?\b"]),
    ("case/manual only", [r"\bcase\s*(?:/|and|\+)\s*manual\b", r"\bbox\s*(?:/|and|\+)\s*manual\b"]),
    ("box only", [r"\bbox\s+only\b", r"\bcase\s+only\b", r"\bcase\s+and\s+art\b"]),
    ("manual only", [r"\bmanual\s+only\b", r"\binstructions?\s+only\b"]),
    ("CIB", [r"\bcib\b", r"\bcomplete\s+in\s+box\b", r"\bcomplete\b"]),
    ("loose", [r"\bloose\b", r"\bcart\s+only\b", r"\bcartridge\s+only\b", r"\bdisc\s+only\b", r"\bgame\s+only\b", r"\bjewel\s+case\s*\+\s*disc\b", r"\bcase\s*\+\s*disc\b", r"\bdisc\s*\+\s*case\b"]),
    ("used", [r"\bused\b"]),
    ("new", [r"\bbrand\s+new\b", r"\bnew\b"]),
]

COMPLETENESS_PATTERNS = [
    ("sealed", [r"\bsealed\b", r"\bfactory\s+sealed\b", r"\bnib\b", r"\bnis\b"]),
    ("cover art only", [r"\bback\s+cover\s+art\s+only\b", r"\bcover\s+art\s+only\b", r"\bartwork\s+only\b", r"\bno\s+game\b"]),
    ("insert only", [r"\binsert\s*only\b", r"\binsert\s*/\s*[a-z0-9]+\b", r"\binserts?\b"]),
    ("case/manual only", [r"\bcase\s*(?:/|and|\+)\s*manual\b", r"\bbox\s*(?:/|and|\+)\s*manual\b"]),
    ("complete", [r"\bcib\b", r"\bcomplete\s+in\s+box\b", r"\bcomplete\b"]),
    ("loose", [r"\bloose\b", r"\bcart\s+only\b", r"\bcartridge\s+only\b", r"\bdisc\s+only\b", r"\bgame\s+only\b", r"\bjewel\s+case\s*\+\s*disc\b", r"\bcase\s*\+\s*disc\b", r"\bdisc\s*\+\s*case\b"]),
    ("box only", [r"\bbox\s+only\b", r"\bcase\s+only\b"]),
    ("manual only", [r"\bmanual\s+only\b"]),
]

EDITION_PATTERNS = [
    ("Player's Choice", [r"\bplayer'?s\s+choice\b"]),
    ("Greatest Hits", [r"\bgreatest\s+hits\b", r"\bgh\b"]),
    ("Platinum Hits", [r"\bplatinum\s+hits\b"]),
    ("Nintendo Selects", [r"\bnintendo\s+selects\b"]),
    ("Not For Resale", [r"\bnot\s+for\s+resale\b", r"\bnfr\b"]),
    ("Collector's Edition", [r"\bcollector'?s\s+edition\b", r"\bcollectors\s+edition\b", r"\bce\b"]),
    ("Limited Edition", [r"\blimited\s+edition\b", r"\ble\b"]),
]



def strip_section_suffix_words(text):
    """
    Removes common marketplace section suffixes so these all normalize better:
    - PS4 Games
    - Xbox 360 Consoles
    - Nintendo WiiU Accessories
    """
    cleaned = text.strip()

    changed = True
    while changed:
        changed = False

        for suffix in SECTION_HEADER_SUFFIX_WORDS:
            pattern = rf"\b{re.escape(suffix)}\b\s*$"

            if re.search(pattern, cleaned, re.IGNORECASE):
                cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE).strip(" -:|/\\")
                changed = True

    return cleaned.strip()


def clean_section_header_text(line):
    """
    Normalizes likely section headers like:
    - ## N64
    - GameCube:
    - [PS2]
    - **Nintendo Wii U Games**
    - | PS4 | Game | Price |
    """
    cleaned = clean_markdown_link(line.strip())

    # Convert simple table/header rows into searchable text.
    if "|" in cleaned and not is_price_line(cleaned):
        cells = [clean_table_cell(part) for part in cleaned.strip().strip("|").split("|")]
        cells = [cell for cell in cells if cell]
        cleaned = " ".join(cells)

    cleaned = re.sub(r"^\s*[#>*•\-–—]+\s*", "", cleaned)
    cleaned = re.sub(r"^[\[\(\{]+\s*", "", cleaned)
    cleaned = re.sub(r"\s*[\]\)\}]+$", "", cleaned)
    cleaned = cleaned.replace("**", "")
    cleaned = cleaned.replace("__", "")
    cleaned = cleaned.replace("~~", "")
    cleaned = cleaned.strip(" -:|!#>•*–—[](){}")
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = strip_section_suffix_words(cleaned)
    return cleaned.strip()


def is_section_context_reset_header(line):
    """
    Detects non-item headers that should stop platform inheritance.
    Example: after a PS4 section, a 'Shipping' header should not let PS4
    leak into shipping/payment lines.
    """
    cleaned = clean_section_header_text(line).lower()
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" -:|/")

    if not cleaned:
        return False

    return cleaned in SECTION_CONTEXT_RESET_HEADERS



def is_table_context_reset_line(line):
    """
    Stops table/header platform inheritance when Reddit formatting moves into
    a new unrelated block. This prevents a table/platform context from leaking
    too far into shipping notes, new sections, separators, or prose.
    """
    raw = line.strip()
    cleaned = clean_section_header_text(raw).lower()
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" -:|/")

    if not raw:
        return True

    if is_markdown_table_separator(raw):
        return False

    if any(re.search(pattern, cleaned, re.IGNORECASE) for pattern in TABLE_CONTEXT_RESET_PATTERNS):
        return True

    if is_section_context_reset_header(raw):
        return True

    return False


def normalize_by_patterns(*texts, pattern_groups):
    combined_raw = " ".join(text for text in texts if text)
    combined_normalized = normalize_text_for_matching(combined_raw)

    if not combined_raw and not combined_normalized:
        return "", ""

    # Search both raw and normalized text. Raw preserves apostrophes/slashes,
    # normalized catches punctuation/spacing variations.
    haystacks = [combined_raw, combined_normalized]

    for label, patterns in pattern_groups:
        for pattern in patterns:
            if any(re.search(pattern, haystack, re.IGNORECASE) for haystack in haystacks):
                return label, pattern

    return "", ""



ITEM_TYPE_PATTERNS = [
    ("console", [
        r"\bconsole\b", r"\bsystem\b", r"\bslim\b", r"\boled\b", r"\blite\b",
        r"\bhandheld\b", r"\bsp\b", r"\b2ds\b", r"\b3ds\b", r"\bds lite\b",
        r"\bw/\b.*\b(sd|hdd|picofly|picoboot|xstation|fenrir|rgh|opl|fmcb)\b",
    ]),
    ("controller", [
        r"\bcontroller\b", r"\bcontrollers\b", r"\bjoy[-\s]?con\b", r"\bjoycons\b",
        r"\bdualsense\b", r"\bdual sense\b", r"\bwiimote\b", r"\bwii remote\b",
        r"\briffmaster\b", r"\bfightstick\b", r"\barcade stick\b",
    ]),
    ("accessory", [
        r"\bdock\b", r"\bcharger\b", r"\bcharging\b", r"\bcable\b", r"\badapter\b",
        r"\bmemory card\b", r"\bexpansion pak\b", r"\brumble pak\b", r"\brumble pack\b",
        r"\bgame shark\b", r"\bgameshark\b", r"\blink cable\b", r"\bcase\b",
        r"\bcover plate\b", r"\bstylus\b", r"\bstand\b", r"\bheadset\b",
    ]),
    ("strategy_guide", [
        r"\bstrategy guide\b", r"\bguide book\b", r"\bprima guide\b",
        r"\bofficial guide\b", r"\bplayers guide\b", r"\bplayer's guide\b",
        r"\bwalkthrough\b",
    ]),
    ("soundtrack", [
        r"\bsoundtrack\b", r"\bost\b", r"\bcd soundtrack\b", r"\bmusic cd\b",
    ]),
    ("artbook", [
        r"\bartbook\b", r"\bart book\b", r"\bvisual book\b", r"\bconcept art\b",
    ]),
    ("amiibo", [
        r"\bamiibo\b",
    ]),
    ("collectible", [
        r"\bstatue\b", r"\bfigure\b", r"\bfigurine\b", r"\bplush\b", r"\bplushie\b",
        r"\bpin\b", r"\bpins\b", r"\bposter\b", r"\bsticker\b", r"\bstickers\b",
        r"\bkeychain\b", r"\bkey chain\b", r"\bcoin\b", r"\bcoins\b",
        r"\bcollector'?s item\b", r"\bcollectible\b", r"\bmemorabilia\b",
    ]),
    ("apparel", [
        r"\bshirt\b", r"\bt[-\s]?shirt\b", r"\bhoodie\b", r"\bhat\b", r"\bcap\b",
        r"\bbeanie\b", r"\bjacket\b", r"\bjersey\b", r"\bapparel\b",
    ]),
    ("merch", [
        r"\bmerch\b", r"\bmerchandise\b", r"\bswag\b", r"\bpromo item\b",
        r"\bpromotional\b", r"\bconvention\b", r"\bclub nintendo\b",
    ]),
    ("manual", [
        r"\bmanual only\b", r"\binstruction manual\b", r"\binstructions\b",
    ]),
    ("box_or_case", [
        r"\bbox only\b", r"\bcase only\b", r"\bcover art only\b", r"\bartwork only\b",
        r"\bcase and art\b", r"\bno game\b",
    ]),
    ("digital_code", [
        r"\bdigital code\b", r"\bdownload code\b", r"\bdigital game\b",
        r"\bes?hop code\b", r"\bpsn code\b", r"\bxbox code\b",
    ]),
    ("bundle_or_lot", [
        r"\bbundle\b", r"\blot\b", r"\bcollection\b", r"\bset of\b",
        r"\bmega lot\b", r"\bmerch lot\b",
    ]),
    ("game", [
        r"\bcib\b", r"\bloose\b", r"\bsealed\b", r"\bdisc only\b",
        r"\bcart only\b", r"\bcartridge only\b", r"\bcomplete in box\b",
        r"\bgame\b", r"\bgames\b",
    ]),
]

COLLECTIBLE_CATEGORY_PATTERNS = [
    ("apparel", [r"\bshirt\b", r"\bt[-\s]?shirt\b", r"\bhoodie\b", r"\bhat\b", r"\bcap\b", r"\bbeanie\b", r"\bjacket\b", r"\bjersey\b"]),
    ("stickers", [r"\bsticker\b", r"\bstickers\b", r"\bdecal\b", r"\bdecals\b"]),
    ("poster_art", [r"\bposter\b", r"\bprint\b", r"\bart print\b", r"\blithograph\b"]),
    ("figure_statue", [r"\bfigure\b", r"\bfigurine\b", r"\bstatue\b", r"\bplush\b", r"\bplushie\b"]),
    ("pin_keychain", [r"\bpin\b", r"\bpins\b", r"\bkeychain\b", r"\bkey chain\b"]),
    ("soundtrack", [r"\bsoundtrack\b", r"\bost\b", r"\bmusic cd\b"]),
    ("guide_book", [r"\bstrategy guide\b", r"\bguide book\b", r"\bprima guide\b", r"\bofficial guide\b"]),
    ("artbook", [r"\bartbook\b", r"\bart book\b", r"\bvisual book\b"]),
    ("amiibo", [r"\bamiibo\b"]),
    ("promo_merch", [r"\bmerch\b", r"\bmerchandise\b", r"\bpromo\b", r"\bpromotional\b", r"\bclub nintendo\b", r"\bconvention\b"]),
]

NON_PLATFORM_ITEM_TYPES = {
    "merch",
    "apparel",
    "collectible",
    "soundtrack",
    "strategy_guide",
    "artbook",
    "amiibo",
}

def first_pattern_match(text, pattern_groups):
    normalized = normalize_text_for_matching(text)

    for label, patterns in pattern_groups:
        for pattern in patterns:
            if re.search(pattern, normalized, re.IGNORECASE):
                return label, pattern

    return "", ""


def looks_like_console_with_accessory_bundle(text):
    """Prefer console classification for rows that start as hardware bundles.

    Examples:
    - Xbox Original + 2 controllers & Cables
    - NES w/ two controllers, power supply, RF unit
    - Xbox 360 S w/ Kinect, power brick, controller

    Without this override, controller/accessory keywords can incorrectly win
    even though the sellable parent is a console bundle.
    """
    normalized = normalize_text_for_matching(text)

    if not normalized:
        return False

    platform_start_patterns = [
        r"^(?:nes|snes|n64|nintendo 64|gamecube|game cube|wii|wii u|wiiu|switch|nintendo switch)\b",
        r"^(?:game boy|gameboy|game boy color|gameboy color|game boy advance|gameboy advance|gba|gba sp|ds|3ds|2ds)\b",
        r"^(?:ps1|ps2|ps3|ps4|ps5|psx|playstation|playstation 1|playstation 2|playstation 3|playstation 4|playstation 5)\b",
        r"^(?:xbox|xbox original|original xbox|og xbox|xbox 360|xbox one|xbox series)\b",
        r"^(?:genesis|gensis|sega genesis|sega gensis|dreamcast|sega dreamcast|saturn|sega saturn)\b",
    ]
    accessory_terms = [
        "controller", "controllers", "cable", "cables", "cord", "cords",
        "power supply", "power cord", "power brick", "rf unit", "av cable",
        "hdmi", "kinect", "memory card", "adapter", "adapters", "dock",
        "charger", "game", "games",
    ]
    connector_present = bool(re.search(r"(?:\s\+\s|\bw/\b|\bwith\b|\bincludes?\b|\bcomes with\b)", normalized, re.IGNORECASE))

    return (
        connector_present
        and any(re.search(pattern, normalized, re.IGNORECASE) for pattern in platform_start_patterns)
        and any(term in normalized for term in accessory_terms)
    )


def classify_item_type(item_name="", raw_line="", table_condition="", table_category=""):
    """
    Classifies marketplace row type separately from platform.

    This prevents the parser from treating merch/apparel/stickers/guides as
    failed game rows. It also gives future pricing logic a safer grouping key.
    """
    combined = " ".join(
        str(value) for value in [item_name, table_condition, table_category, raw_line]
        if value
    )

    if looks_like_console_with_accessory_bundle(combined):
        item_type = "console"
        item_type_match = "console_with_accessory_bundle_override"
    else:
        item_type, item_type_match = first_pattern_match(combined, ITEM_TYPE_PATTERNS)

    # Retail game titles such as Borderlands: The Handsome Collection are not
    # marketplace bundles/lots. Keep them as games even when "collection" matches.
    if item_type == "bundle_or_lot" and is_collection_title_item_type_override(combined):
        item_type = "game"
        item_type_match = "known_collection_title_game_override"

    collectible_category, collectible_match = first_pattern_match(combined, COLLECTIBLE_CATEGORY_PATTERNS)

    if not item_type:
        # If it has a price and no obvious merch/accessory signal, default to game.
        item_type = "game"
        item_type_match = "default_game_assumption"

    if not collectible_category and item_type in {"merch", "apparel", "collectible", "soundtrack", "strategy_guide", "artbook", "amiibo"}:
        collectible_category = item_type
        collectible_match = "item_type_default"

    return {
        "item_type": item_type,
        "item_type_match": item_type_match,
        "collectible_category": collectible_category,
        "collectible_match": collectible_match,
    }

def normalize_item_metadata(item_name="", raw_line="", table_condition="", table_category=""):
    """
    Adds standardized condition/completeness/edition fields for future pricing.
    Keeps original text intact while creating normalized columns that are safer
    for grouping and historical price comparisons.
    """
    condition_normalized, condition_match = normalize_by_patterns(
        table_condition,
        item_name,
        raw_line,
        pattern_groups=CONDITION_PATTERNS,
    )
    completeness_normalized, completeness_match = normalize_by_patterns(
        table_condition,
        item_name,
        raw_line,
        pattern_groups=COMPLETENESS_PATTERNS,
    )
    edition_normalized, edition_match = normalize_by_patterns(
        item_name,
        raw_line,
        table_category,
        pattern_groups=EDITION_PATTERNS,
    )

    return {
        "condition_normalized": condition_normalized,
        "completeness_normalized": completeness_normalized,
        "edition_normalized": edition_normalized,
        "condition_match": condition_match,
        "completeness_match": completeness_match,
        "edition_match": edition_match,
    }

CANONICAL_TITLE_CLEANUP_PATTERNS = [
    # Marketplace quantity / status / usage phrases.
    r"\bnever\s+used\b",
    r"\blightly\s+used\b",
    r"\bgently\s+used\b",
    r"\btested\s+working\b",
    r"\btested\b",
    r"\bworking\b",
    r"\beach\b",

    # Sealed / new condition text. Do not remove bare "new" because it can be
    # part of real titles such as "New Super Mario Bros".
    r"\bbrand\s+new\b",
    r"\bnew\s*/\s*sealed\b",
    r"\bnew\s+sealed\b",
    r"\bfactory\s+sealed\b",
    r"\bsealed\b",

    # Completeness / packaging text.
    r"\bcomplete\s+in\s+box\b",
    r"\bcib\b",
    r"\bloose\b",
    r"\bbox\s+only\b",
    r"\bcase\s+only\b",
    r"\bmanual\s+only\b",
    r"\bdisc\s+only\b",
    r"\bcart\s+only\b",
    r"\bcartridge\s+only\b",
    r"\bgame\s+only\b",
    r"\bcover\s+art\s+only\b",
    r"\bback\s+cover\s+art\s+only\b",
    r"\bno\s+game\b",
    r"\binsert\s*only\b",
    r"\bused\b",
    r"\bsold\b",
    r"\bpending\b",
    r"\bdigital\s+game\b",
    r"\bdigital\s+code\b",
    r"\bdownload\s+code\b",

    # Common suffixes that were leaking into canonical_product_id.
    r"\bwith\s+manual\b",
    r"\bw/?\s*manual\b",
    r"\bwith\s+box\b",
    r"\bw/?\s*box\b",
    r"\bwith\s+case\b",
    r"\bw/?\s*case\b",
    r"\bsteel\s*book\s+only\b",
    r"\bsteelbook\s+only\b",
    r"\bsteel\s*book\b",
    r"\bsteelbook\b",
    r"\bcase\s*(?:and|&)\s*disc\b",
    r"\bcase\s*\+\s*disc\b",
    r"\bjewel\s+case\s*\+\s*disc\b",
    r"\bdisc\s*\+\s*case\b",
]

CANONICAL_EDITION_CLEANUP_PATTERNS = [
    r"\bplayer'?s\s+choice\b",
    r"\bgreatest\s+hits\b",
    r"\bplatinum\s+hits\b",
    r"\bnintendo\s+selects\b",
    r"\bnot\s+for\s+resale\b",
    r"\bnfr\b",
    r"\bcollector'?s\s+edition\b",
    r"\blimited\s+edition\b",
]


def slugify_for_id(text):
    """
    Creates stable lowercase IDs for grouping rows across reposts.
    Example: "The Legend of Zelda: Ocarina of Time" -> "the_legend_of_zelda_ocarina_of_time".
    """
    text = normalize_text_for_matching(text)
    text = text.replace("+", " plus ")
    text = re.sub(r"[^a-z0-9]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("_")
    return text


def clean_title_for_canonical_id(item_name):
    """
    Produces a conservative canonical title string from the parsed item name.

    This intentionally does NOT remove ambiguous words like "new" globally,
    because they can be part of real titles such as "New Super Mario Bros".
    It only removes common marketplace condition/completeness tags when they
    appear as separate tokens or trailing parenthetical/bracketed metadata.
    """
    title = clean_item_name(item_name)

    # Remove trailing parenthetical/bracketed marketplace metadata only when it
    # clearly looks like condition/edition text, not normal title subtitles.
    def strip_metadata_group(match):
        content = match.group(1)
        normalized = normalize_text_for_matching(content)
        metadata_words = [
            "cib", "complete", "loose", "sealed", "used", "manual",
            "box", "case", "disc", "cart", "cartridge", "greatest hits",
            "player choice", "players choice", "not for resale", "nfr",
            "limited edition", "collector edition", "collectors edition",
            "brand new", "steelbook", "steel book", "with manual",
            "with box", "with case", "case and disc", "case disc",
            "digital game", "digital code", "download code",
            "ps5", "ps4", "ps3", "ps2", "ps1", "xbox",
            "xbox one", "xbox 360", "switch", "switch 2",
            "nintendo switch", "nintendo switch 2",
        ]
        if any(word in normalized for word in metadata_words):
            return " "
        return match.group(0)

    title = re.sub(r"\(([^)]{1,50})\)", strip_metadata_group, title)
    title = re.sub(r"\[([^\]]{1,50})\]", strip_metadata_group, title)

    # Remove standalone condition / edition phrases.
    for pattern in CANONICAL_TITLE_CLEANUP_PATTERNS + CANONICAL_EDITION_CLEANUP_PATTERNS:
        title = re.sub(pattern, " ", title, flags=re.IGNORECASE)

    # Remove common separator leftovers from cleaned metadata.
    title = re.sub(r"\s+[-/|+]\s*$", " ", title)
    title = re.sub(r"^\s*[-/|+]\s+", " ", title)
    title = re.sub(r"\s*[-/|+]\s*(?:only)?\s*$", " ", title, flags=re.IGNORECASE)
    title = re.sub(r"\s+", " ", title).strip(" -:/|+,")

    return title or clean_item_name(item_name)




def remove_redundant_platform_from_canonical_title(title, parsed_item):
    """
    Removes redundant platform words from canonical titles when the parsed row
    already has that exact platform in structured fields.

    Examples:
    - "Riffmaster PS5 never used" -> "Riffmaster"
    - "Darksiders Switch sealed" -> "Darksiders"

    It intentionally avoids touching hardware rows that begin with the platform,
    such as "Switch OLED W/ PicoFly" or "PS2 W/ 8TB HDD".
    """
    system = parsed_item.get("system", "")
    system_slug = parsed_item.get("system_slug", "")
    system_source = parsed_item.get("system_source", "")
    item_name = parsed_item.get("item_name", "")

    if not title or not system:
        return title

    hardware_phrases = [
        r"\bw/\b",
        r"\bwith\b",
        r"\bconsole\b",
        r"\bsystem\b",
        r"\boled\b",
        r"\blite\b",
        r"\bslim\b",
        r"\bcontroller\b",
        r"\bhandheld\b",
        r"\btb\b",
        r"\bgb\b",
        r"\bsd\b",
        r"\bhdd\b",
        r"\bpicofly\b",
        r"\bpicoboot\b",
        r"\brgh\b",
        r"\bxstation\b",
        r"\bfenrir\b",
    ]

    item_lower = item_name.lower()

    if any(re.search(pattern, item_lower, re.IGNORECASE) for pattern in hardware_phrases):
        if system_source != "known_product_hint":
            return title

    aliases = []
    platform_data = PLATFORM_ALIASES.get(system, {})
    aliases.extend(platform_data.get("aliases", []))

    slug_aliases = {
        "switch": ["switch", "nintendo switch"],
        "switch2": ["switch 2", "nintendo switch 2"],
        "ps5": ["ps5", "playstation 5"],
        "ps4": ["ps4", "playstation 4"],
        "ps3": ["ps3", "playstation 3"],
        "ps2": ["ps2", "playstation 2"],
        "ps1": ["ps1", "psx", "playstation"],
        "vita": ["vita", "ps vita"],
        "ds": ["ds", "nintendo ds"],
        "3ds": ["3ds", "nintendo 3ds"],
        "n64": ["n64", "nintendo 64"],
        "gamecube": ["gamecube", "game cube"],
        "wii": ["wii"],
        "wiiu": ["wii u", "wiiu"],
        "xbox360": ["xbox 360", "360"],
        "xboxone": ["xbox one"],
    }
    aliases.extend(slug_aliases.get(system_slug, []))
    aliases = sorted(set(a for a in aliases if a), key=len, reverse=True)

    cleaned = title

    for alias in aliases:
        alias_norm = normalize_text_for_matching(alias)
        if not alias_norm:
            continue

        cleaned_norm = normalize_text_for_matching(cleaned)

        cleaned_norm = re.sub(
            rf"^\s*{re.escape(alias_norm)}\s*[-:/|]*\s+",
            " ",
            cleaned_norm,
            flags=re.IGNORECASE,
        )
        cleaned_norm = re.sub(
            rf"\s+[-:/|]*\s*{re.escape(alias_norm)}\s*$",
            " ",
            cleaned_norm,
            flags=re.IGNORECASE,
        )

        cleaned = cleaned_norm

    cleaned = re.sub(r"\s+", " ", cleaned).strip(" -:/|+,")

    if cleaned and len(cleaned) >= 3:
        return cleaned

    return title

def build_canonical_product_data(parsed_item):
    """
    Adds stable product identity fields without overclaiming exact platform.

    Rules:
    - If exact platform is detected, canonical_product_id uses system_slug.
    - If platform is ambiguous, canonical_product_id uses an ambiguous_ prefix
      and keeps possible_systems for review.
    - If platform is unknown, canonical_product_id uses an unknown_ prefix.

    This is intentionally a generated identity layer, not a full external
    product database. It is safe for grouping/repost detection and can later be
    replaced or upgraded by a curated canonical product DB.
    """
    item_name = parsed_item.get("item_name", "")
    system_slug = parsed_item.get("system_slug", "")
    system_confidence = parsed_item.get("system_confidence", "")
    system_source = parsed_item.get("system_source", "")
    matched_platform_alias = parsed_item.get("matched_platform_alias", "")
    possible_systems = parsed_item.get("possible_systems", "")

    canonical_title = clean_title_for_canonical_id(item_name)
    canonical_title = remove_redundant_platform_from_canonical_title(canonical_title, parsed_item)
    title_slug = slugify_for_id(canonical_title)

    if not title_slug:
        return {
            "canonical_product_id": "",
            "canonical_title": "",
            "canonical_platform_scope": "",
            "canonical_match_confidence": "none",
            "canonical_match_source": "missing_title_slug",
        }

    if system_slug:
        canonical_product_id = f"{system_slug}_{title_slug}"
        canonical_platform_scope = parsed_item.get("system", "")
        canonical_match_confidence = "medium"
        canonical_match_source = f"generated_from_{system_source or 'platform_context'}"
    elif system_confidence == "ambiguous":
        canonical_product_id = f"ambiguous_{title_slug}"
        canonical_platform_scope = possible_systems
        canonical_match_confidence = "low"
        canonical_match_source = f"generated_from_ambiguous_hint:{matched_platform_alias}"
    else:
        canonical_product_id = f"unknown_{title_slug}"
        canonical_platform_scope = ""
        canonical_match_confidence = "low"
        canonical_match_source = "generated_without_platform"

    return {
        "canonical_product_id": canonical_product_id,
        "canonical_title": canonical_title,
        "canonical_platform_scope": canonical_platform_scope,
        "canonical_match_confidence": canonical_match_confidence,
        "canonical_match_source": canonical_match_source,
    }



def is_likely_header_shape(line, cleaned):
    """
    Header detection should be permissive about formatting but conservative
    about long prose. This catches Reddit/markdown section styles without
    treating ordinary paragraphs as platform headers.
    """
    raw = line.strip()

    if not cleaned:
        return False

    if is_markdown_table_separator(raw):
        return False

    if is_price_line(raw):
        return False

    if len(cleaned) > 80:
        return False

    word_count = len(re.findall(r"\b\w+\b", cleaned))

    if word_count > 9:
        return False

    explicit_header_patterns = [
        r"^#{1,6}\s+",
        r"^\*\*.+\*\*$",
        r"^__.+__$",
        r"^\[.+\]$",
        r"^\(.+\)$",
        r".+:\s*$",
        r"^[-–—*•]\s+",
        r"^>\s+",
    ]

    if any(re.search(pattern, raw) for pattern in explicit_header_patterns):
        return True

    # Short standalone lines like 'PS4 Games' or 'Nintendo WiiU'.
    if word_count <= 5 and not re.search(r"[.!?]", cleaned):
        return True

    # Non-price markdown table header rows can carry platform context.
    if "|" in raw and not is_price_line(raw):
        return True

    return False


def detect_section_platform_header(line):
    """
    Detects platform section headers in Reddit posts.

    Upgrade notes:
    - supports markdown headers (#/##/###)
    - supports bold headers (**PS4**)
    - supports bracket headers ([PS2])
    - supports colon headers (Xbox 360 Games:)
    - supports table/header rows without prices
    - strips suffixes like Games, Consoles, Accessories, Systems

    It intentionally stays conservative so normal paragraphs do not become
    platform context.
    """
    cleaned = clean_section_header_text(line)
    lowered = cleaned.lower()

    if not is_likely_header_shape(line, cleaned):
        return ""

    if any(phrase in lowered for phrase in SECTION_HEADER_REJECT_PHRASES):
        return ""

    # Avoid treating full sentences as headers.
    if any(marker in cleaned for marker in [". ", "! ", "? "]):
        return ""

    matches = count_platform_matches(cleaned)

    if len(matches) == 1:
        return cleaned

    # Sometimes a table header contains both platform and generic columns.
    # Example: | PS4 | Game | Condition | Price |
    if "|" in line and not is_price_line(line):
        cells = [clean_table_cell(part) for part in line.strip().strip("|").split("|")]

        for cell in cells:
            cell_cleaned = strip_section_suffix_words(cell)
            cell_matches = count_platform_matches(cell_cleaned)

            if len(cell_matches) == 1:
                return cell_cleaned

    return ""


def is_safe_table_category_platform_text(text):
    """
    Returns True only when table_category looks like a short category/platform
    cell, not a long description cell.

    This prevents rows like:
    | Nintendo Wii System | Backwards compatible with GameCube... | $40 |
    from being misclassified as GameCube because the description cell contains
    the word GameCube.
    """
    cleaned = clean_table_cell(text)
    normalized = normalize_text_for_matching(cleaned)

    if not normalized:
        return False

    if detect_table_platform_cell(cleaned):
        return True

    word_count = len(re.findall(r"\b\w+\b", normalized))

    if len(cleaned) > 55 or word_count > 6:
        return False

    description_markers = [
        "available",
        "compatible",
        "condition",
        "comes with",
        "includes",
        "included",
        "present",
        "missing",
        "works",
        "tested",
        "flaps",
        "screen protector",
    ]

    if any(marker in normalized for marker in description_markers):
        return False

    return len(count_platform_matches(cleaned)) == 1

STRONG_KNOWN_PRODUCT_HINTS = {
    "payday 2",
    "call of duty modern warfare 3",
    "call of duty ghosts",
    "call of duty wwii",
    "call of duty infinite warfare",
    "call of duty advanced warfare",
    "tiny tinas wonderlands",
    "tiny tina's wonderlands",
    "resident evil biohazard",
    "resident evil 7",
    "resident evil vii biohazard",
    "resident evil vii",
    "borderlands 3",
    "borderlands goty edition",
    "borderlands goty",
    "spider-man 2",
    "spider man 2",
    "marvel's spider-man 2",
    "marvels spider man 2",
    "marvels spider-man 2",
    "silent hill 4 the room soundtrack",
    "silent hill 4 the room",
    "silent hill 4",
    "saros",
    "ea sports fc 26",
    "fc 26",
    "madden 26",
    "kirby air riders",
    "donkey kong bananza",
    "riffmaster",
    "pokemon ranger shadows of almia",
    "kingdom hearts 358/2 days",
    "kingdom hearts ii",
    "kingdom hearts 2",
    "pokemon pearl version",
    "pokemon sword",
    "iconoclast",
    "celeste",
}

# These product hints are useful when there is no exact row/section platform,
# but they should NOT override clear explicit context because the titles exist
# on multiple systems or are commonly sold across platforms.
CONTEXT_SENSITIVE_PRODUCT_HINTS = {
    "borderlands 3",
    "borderlands goty",
    "borderlands goty edition",
    "borderlands game of the year",
    "resident evil vii",
    "resident evil 7",
    "resident evil biohazard",
    "resident evil vii biohazard",
    "payday 2",
    "call of duty advanced warfare",
    "call of duty infinite warfare",
    "call of duty wwii",
    "call of duty ghosts",
    "call of duty modern warfare 3",
}




NINTENDO_NON_PLATFORM_COLLECTIBLE_TERMS = [
    "amiibo",
]


def should_ignore_weak_platform_context_for_item(item_name):
    """Prevent leaked section/table/title platform context on Nintendo collectibles.

    Example: a PS4/SNES section header should not assign PS4/SNES to
    "Full set of Fire Emblem Amiibo". These rows are better left unknown
    or resolved by explicit item/table platform context later.
    """
    normalized = normalize_text_for_matching(item_name)
    return any(term in normalized for term in NINTENDO_NON_PLATFORM_COLLECTIBLE_TERMS)

def detect_platform(item_name, raw_line="", title_have="", table_category="", section_context="", table_platform_context=""):
    """
    Detects normalized marketplace platform/system metadata.

    Important rule:
    title_have is only used when it clearly references exactly one platform.
    This prevents multi-platform titles from misclassifying individual rows.

    Weighted source priority:
    - table_category is strongest for markdown table rows
    - item_name is next
    - section_context is next for section/header grouped posts
    - raw_line is next
    - title_have is only used if it has one clear platform
    """
    candidates = []

    # If a markdown table category cell is a clean standalone platform, trust
    # it strongly. This catches cells like "Steam" without making "steam" a
    # global item/title alias that could create false positives.
    table_platform_match = detect_table_platform_cell(table_category)

    if table_platform_match:
        candidates.append({
            "system": table_platform_match["system"],
            "system_slug": table_platform_match["system_slug"],
            "score": 90,
            "system_source": "table_category",
            "matched_platform_alias": table_platform_match["matched_platform_alias"],
        })

    title_platform_matches = count_platform_matches(title_have)
    use_title_context = len(title_platform_matches) == 1

    ignore_weak_context = should_ignore_weak_platform_context_for_item(item_name)

    if ignore_weak_context:
        # For amiibo/Nintendo collectible rows, do not let surrounding section
        # headers like PS4/SNES leak into platform assignment. Only explicit
        # item-name or exact table-category context should count.
        sources = [
            ("item_name", item_name, 60),
        ]
    else:
        sources = [
            ("table_platform_context", table_platform_context, 82),
            ("item_name", item_name, 60),
            ("section_context", section_context, 55),
            ("raw_line", raw_line, 45),
        ]

    # Only use table_category as a platform signal when it looks like a short
    # platform/category cell. Long description cells often mention another
    # console in prose and should not override the actual item name.
    if is_safe_table_category_platform_text(table_category):
        sources.insert(1, ("table_category", table_category, 70))

    if use_title_context and not ignore_weak_context:
        sources.append(("title_have", title_have, 25))

    # Strong item-name product hints should beat weak title-level context.
    # This fixes rows like "Saros" or "Kirby Air Riders" where the exact item
    # title is more reliable than a broad post title such as "Switch games".
    # However, some fallback hints are context-sensitive multi-platform guesses
    # and must not override a clear section/table platform.
    item_product_hint = detect_known_product_hint(item_name)
    if item_product_hint:
        matched_hint = item_product_hint["matched_platform_alias"]
        explicit_context_systems = set()

        for context_text in [table_platform_context, section_context]:
            context_matches = count_platform_matches(context_text)
            if len(context_matches) == 1:
                explicit_context_systems.update(context_matches)

        if is_safe_table_category_platform_text(table_category):
            table_category_matches = count_platform_matches(table_category)
            if len(table_category_matches) == 1:
                explicit_context_systems.update(table_category_matches)

        should_add_hint = True
        if (
            matched_hint in CONTEXT_SENSITIVE_PRODUCT_HINTS
            and len(explicit_context_systems) == 1
            and item_product_hint["system"] not in explicit_context_systems
        ):
            should_add_hint = False

        if should_add_hint:
            candidates.append({
                "system": item_product_hint["system"],
                "system_slug": item_product_hint["system_slug"],
                "score": 78 if matched_hint in STRONG_KNOWN_PRODUCT_HINTS else 64,
                "system_source": "known_product_hint",
                "matched_platform_alias": matched_hint,
                "confidence_override": "high" if matched_hint in STRONG_KNOWN_PRODUCT_HINTS else "low",
            })

    for system, data in PLATFORM_ALIASES.items():
        for alias in data["aliases"]:
            for source_name, source_text, weight in sources:
                if alias_matches_text(alias, source_text):
                    candidates.append({
                        "system": system,
                        "system_slug": data["slug"],
                        "score": weight + min(len(alias), 20),
                        "system_source": source_name,
                        "matched_platform_alias": alias,
                    })

    if not candidates:
        ambiguous_hint = detect_ambiguous_product_hint(
            item_name,
            raw_line,
            table_category,
            section_context,
            table_platform_context,
        )

        if ambiguous_hint:
            return {
                "system": "",
                "system_slug": "",
                "system_confidence": "ambiguous",
                "system_source": "ambiguous_product_hint",
                "matched_platform_alias": ambiguous_hint["matched_platform_alias"],
                "possible_systems": "; ".join(ambiguous_hint["possible_systems"]),
            }

        product_hint = detect_known_product_hint(
            item_name,
            raw_line,
            table_category,
            section_context,
            table_platform_context,
        )

        if product_hint:
            known_hint_confidence = (
                "medium"
                if product_hint["matched_platform_alias"] in STRONG_KNOWN_PRODUCT_HINTS
                else "low"
            )

            return {
                "system": product_hint["system"],
                "system_slug": product_hint["system_slug"],
                "system_confidence": known_hint_confidence,
                "system_source": "known_product_hint",
                "matched_platform_alias": product_hint["matched_platform_alias"],
                "possible_systems": "",
            }

        return {
            "system": "",
            "system_slug": "",
            "system_confidence": "unknown",
            "system_source": "",
            "matched_platform_alias": "",
            "possible_systems": "",
        }

    best = sorted(candidates, key=lambda item: item["score"], reverse=True)[0]

    # Guard against leaked section/title platform context. If a known ambiguous
    # multi-platform title does not include the chosen weak-context platform,
    # do not force a wrong system; mark it ambiguous for review instead.
    ambiguity_for_item = detect_ambiguous_product_hint(item_name)
    if (
        ambiguity_for_item
        and best.get("system_source") in {"section_context", "title_have"}
        and best.get("system") not in ambiguity_for_item["possible_systems"]
    ):
        return {
            "system": "",
            "system_slug": "",
            "system_confidence": "ambiguous",
            "system_source": "ambiguous_product_hint_conflict_guard",
            "matched_platform_alias": ambiguity_for_item["matched_platform_alias"],
            "possible_systems": "; ".join(ambiguity_for_item["possible_systems"]),
        }

    if ignore_weak_context and best.get("system_source") not in {"item_name", "table_category", "known_product_hint"}:
        return {
            "system": "",
            "system_slug": "",
            "system_confidence": "unknown",
            "system_source": "weak_context_ignored_for_collectible",
            "matched_platform_alias": "",
            "possible_systems": "",
        }

    score = best["score"]

    if best.get("confidence_override"):
        confidence = best["confidence_override"]
    elif score >= 70:
        confidence = "high"
    elif score >= 45:
        confidence = "medium"
    else:
        confidence = "low"

    return {
        "system": best["system"],
        "system_slug": best["system_slug"],
        "system_confidence": confidence,
        "system_source": best["system_source"],
        "matched_platform_alias": best["matched_platform_alias"],
        "possible_systems": "",
    }


def split_body_lines(body):
    lines = []

    for line in body.splitlines():
        cleaned = line.strip()

        if not cleaned:
            continue

        lines.append(cleaned)

    return lines


def merge_multiline_price_entries(lines):
    merged = []
    i = 0

    while i < len(lines):
        current = lines[i].strip()

        if i + 1 < len(lines):
            next_line = lines[i + 1].strip()

            if re.match(r"^\$+\s*\d+(?:\.\d{2})?$", next_line):
                merged.append(f"{current} {next_line}")
                i += 2
                continue

        merged.append(current)
        i += 1

    return merged


def is_price_line(line):
    return bool(re.search(r"\$\s*\d+(?:\.\d{2})?", line, re.IGNORECASE))


def contains_inline_shipping_note(line):
    lowered = line.lower().strip()
    lowered = re.sub(r"\s+", " ", lowered)

    inline_patterns = [
        r"\badd\s+\$+\s*\d+(?:\.\d{2})?\s+for\s+shipping\b",
        r"\badd\s+\$+\s*\d+(?:\.\d{2})?\s+shipping\b",
        r"\bplease\s+add\s+\$+\s*\d+(?:\.\d{2})?\b",
        r"\bbuyer\s+pays\s+shipping\b",
        r"\bshipping\s+is\s+not\s+included\b",
        r"\bshipping\s+not\s+included\b",
        r"\bshipping\s+will\s+be\s+added\b",
    ]

    return any(
        re.search(pattern, lowered, re.IGNORECASE)
        for pattern in inline_patterns
    )


def is_transaction_price_line(line):
    lowered = line.lower().strip()
    lowered = re.sub(r"\s+", " ", lowered)

    transaction_patterns = [
        r"^(i[’']?m|im|i am)\s+asking\b.*\$+\s*\d+",
        r"^asking\b.*\$+\s*\d+",
        r"^(i[’']?d|id|i would)\s+like\b.*\$+\s*\d+",
        r"^looking\s+for\b.*\$+\s*\d+",
        r"^paypal\s+goods\b.*\$+\s*\d+",
        r"^goods\s+and\s+services\b.*\$+\s*\d+",
        r"^paypal\s+g&s\b.*\$+\s*\d+",
        r"^buy\s+\d+\b.*\$+\s*\d+\s+off\b",
        r"^buy\s+\d+\s*[-:]\s*\$+\s*\d+\s+off\b",
        r"^\$+\s*\d+\s+off\b",
    ]

    return any(
        re.search(pattern, lowered, re.IGNORECASE)
        for pattern in transaction_patterns
    )


def is_intro_or_paragraph_price_line(line):
    lowered = line.lower().strip()
    lowered = re.sub(r"\s+", " ", lowered)

    intro_starts = [
        "hi ",
        "hi,",
        "hi!",
        "hi there",
        "hello ",
        "hello,",
        "hello!",
        "hey ",
        "hey,",
        "hey!",
        "thanks for looking",
        "please read",
        "anything over",
        "orders over",
        "purchases over",
        "prices are",
        "all prices",
        "shipping info",
    ]

    if any(lowered.startswith(pattern) for pattern in intro_starts):
        return True

    paragraph_shipping_patterns = [
        r"\banything\s+over\s+\$+\s*\d+.*\b(ship|shipping|shipped|free)\b",
        r"\borders?\s+over\s+\$+\s*\d+.*\b(ship|shipping|shipped|free)\b",
        r"\bpurchases?\s+over\s+\$+\s*\d+.*\b(ship|shipping|shipped|free)\b",
        r"\bfree\s+shipping\s+over\s+\$+\s*\d+",
        r"\bship\s+free\s+over\s+\$+\s*\d+",
    ]

    if any(re.search(pattern, lowered, re.IGNORECASE) for pattern in paragraph_shipping_patterns):
        return True

    sentence_markers = [". ", "! ", "? "]
    intro_words = ["i have", "i'm selling", "im selling", "for sale", "variety of", "feel free", "please"]

    if any(marker in lowered for marker in sentence_markers):
        if any(word in lowered for word in intro_words) and re.search(r"\$+\s*\d+", lowered):
            return True

    return False


def is_long_description_item_name(item_name):
    cleaned = item_name.strip()
    lowered = cleaned.lower()
    word_count = len(re.findall(r"\b\w+\b", cleaned))

    if len(cleaned) >= 95:
        return True

    if word_count >= 16:
        return True

    sentence_markers = [". ", "! ", "? "]
    description_phrases = [
        " it ",
        " this ",
        " comes with ",
        " has ",
        " works ",
        " condition ",
        " in great ",
        " in good ",
        " no issues",
        " see pics",
        " pictures",
        " timestamps",
    ]

    if any(marker in cleaned for marker in sentence_markers):
        if any(phrase in lowered for phrase in description_phrases):
            return True

    return False


def is_non_item_price_line(line):
    lowered = line.lower().strip()
    lowered = re.sub(r"\s+", " ", lowered)

    if contains_inline_shipping_note(line):
        return True

    if is_transaction_price_line(line):
        return True

    if is_intro_or_paragraph_price_line(line):
        return True

    starts_with_patterns = [
        "shipping is",
        "shipping not included",
        "shipping included",
        "shipping charges",
        "shipping charge",
        "shipping cost",
        "shipping costs",
        "shipping -",
        "shipping:",
        "add for shipping",
        "add shipping",
        "add $",
        "please add",
        "buyer pays shipping",
        "paypal fee",
        "paypal fees",
        "fees are",
        "minimum purchase",
        "minimum order",
        "free shipping on",
        "local pickup only",
    ]

    if any(lowered.startswith(pattern) for pattern in starts_with_patterns):
        return True

    non_item_regex_patterns = [
        r"^\$+\s*\d+(?:\.\d{2})?\s+shipping\b",
        r"^\$+\s*\d+(?:\.\d{2})?\s+for\s+shipping\b",
        r"^\$+\s*\d+(?:\.\d{2})?\s+shipped\b",
        r"^\$+\s*\d+(?:\.\d{2})?\s+shipping\s+for\b",
        r"^shipping\s*[-:]?\s*\$+\s*\d+",
        r"^shipping\s+charges?\s*[:\-]?",
        r"^shipping\s+costs?\s*[:\-]?",
        r"^add\s+\$+\s*\d+.*shipping",
        r"^please\s+add\s+\$+\s*\d+",
        r"^or\s+\$+\s*\d+.*\bfor both\b",
        r"^or\s+\$+\s*\d+.*\bfor all\b",
        r"^take\s+both\s+for\s+\$+\s*\d+",
        r"^take\s+all\s+for\s+\$+\s*\d+",
        r"^\$+\s*\d+.*\bfor both\b",
        r"^\$+\s*\d+.*\bfor all\b",
    ]

    return any(
        re.search(pattern, lowered, re.IGNORECASE)
        for pattern in non_item_regex_patterns
    )


def clean_markdown_link(text):
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return text


def clean_item_name(item_name):
    item_name = item_name.strip()
    item_name = clean_markdown_link(item_name)

    # Normalize seller labels like "Item 5:" before long-description scoring
    # and canonical ID generation. The raw_line keeps the original text for audit.
    item_name = re.sub(r"^\s*item\s*#?\s*\d+[\).:\-–—]+\s*", "", item_name, flags=re.IGNORECASE)

    item_name = item_name.replace("\\-", "")
    item_name = item_name.replace("*", "")
    item_name = item_name.replace("_", "")
    item_name = item_name.replace("~", "")

    # Remove common leading list/bullet/formatting junk without
    # damaging real item names.
    item_name = re.sub(r"^\s*[!#>•*\-–—]+\s*", "", item_name)
    item_name = re.sub(r"^\s*[\)\(\[\]{}]+\s*", "", item_name)
    item_name = re.sub(r"^\s*\d+[\.)]\s+", "", item_name)
    item_name = re.sub(r"^\s*[!#>•*\-–—\)\(\[\]{}]+\s*", "", item_name)

    item_name = item_name.strip("|")
    item_name = item_name.strip(" -:|!#>•*–—")

    # Only remove unmatched wrapping brackets, not valid title parentheses.
    # Example preserved: Army Men (1998)
    if item_name.startswith("(") and not item_name.endswith(")"):
        item_name = item_name[1:].strip()

    if item_name.endswith(")") and item_name.count("(") < item_name.count(")"):
        item_name = item_name[:-1].strip()

    item_name = re.sub(r"\s+", " ", item_name)

    return item_name.strip()


def clean_table_cell(cell):
    cell = cell.strip()
    cell = clean_markdown_link(cell)

    cell = cell.replace("*", "")
    cell = cell.replace("_", "")
    cell = cell.replace("~", "")
    cell = cell.strip(" -:|")
    cell = re.sub(r"\s+", " ", cell)

    return cell.strip()


def is_markdown_table_separator(line):
    cleaned = line.strip().strip("|").strip()

    if not cleaned:
        return False

    parts = [part.strip() for part in cleaned.split("|")]

    if len(parts) < 2:
        return False

    return all(
        re.fullmatch(r":?-{3,}:?", part) is not None
        for part in parts
    )


def looks_like_markdown_table_row(line):
    if "|" not in line:
        return False

    if is_markdown_table_separator(line):
        return False

    if not is_price_line(line):
        return False

    parts = [part.strip() for part in line.strip().strip("|").split("|")]

    return len(parts) >= 2



def looks_like_non_price_table_header(line):
    """
    Detects markdown table/header rows that do not contain prices.

    Examples:
    | Game | Condition | Price |
    | PS4 | Game | Condition | Price |
    | Platform | Item | Price |
    """
    if "|" not in line:
        return False

    if is_markdown_table_separator(line):
        return False

    if is_price_line(line):
        return False

    cells = [clean_table_cell(part) for part in line.strip().strip("|").split("|")]
    cells = [cell for cell in cells if cell]

    return len(cells) >= 2


def parse_table_header_cells(line):
    if not looks_like_non_price_table_header(line):
        return []

    cells = [clean_table_cell(part) for part in line.strip().strip("|").split("|")]
    return [cell for cell in cells if cell]


def detect_table_header_platform_context(line):
    """
    Detects platform context from a non-price markdown table/header row.

    This is separate from item-row parsing. It lets rows below a table header
    inherit context when the header itself contains the platform.

    Examples:
    | PS4 | Game | Condition | Price | -> PS4
    | Xbox 360 Games | Title | Price | -> Xbox 360
    """
    cells = parse_table_header_cells(line)

    if not cells:
        return "", ""

    # Prefer exact standalone platform cells first.
    for cell in cells:
        platform_match = detect_table_platform_cell(cell)

        if platform_match:
            return cell, "table_header_platform_cell"

    # Then allow a conservative platform header phrase such as "PS4 Games".
    for cell in cells:
        cleaned = strip_section_suffix_words(cell)
        matches = count_platform_matches(cleaned)

        if len(matches) == 1:
            return cleaned, "table_header_platform_phrase"

    return "", ""


def format_table_header_context(line):
    cells = parse_table_header_cells(line)

    if not cells:
        return ""

    return " | ".join(cells)

def cell_is_platform_only(cell):
    """
    Returns True only when a table cell is a clean standalone platform/category
    label, not an item title that merely contains a platform word.

    Good platform cells:
    - Steam
    - Switch 2
    - PS4
    - Xbox 360
    - Nintendo 64

    Not platform-only:
    - Wii Music
    - Nintendo Land
    - Game Boy Camera
    """
    return detect_table_platform_cell(cell) is not None


def looks_like_condition_cell(cell):
    lowered = clean_table_cell(cell).lower()

    condition_patterns = [
        r"\bcib\b",
        r"\bloose\b",
        r"\bsealed\b",
        r"\bnew\b",
        r"\bused\b",
    r"\bsold\b",
    r"\bpending\b",
        r"\bcomplete\b",
        r"\bbox\s*only\b",
        r"\bmanual\s*only\b",
        r"\bcase\s*only\b",
        r"\bdisc\s*only\b",
        r"\bcart\s*only\b",
        r"\bcartridge\s*only\b",
        r"\bcover\s+art\s+only\b",
        r"\bback\s+cover\s+art\s+only\b",
        r"\bno\s+game\b",
        r"\binserts?\b",
        r"\bjewel\s+case\s*\+\s*disc\b",
        r"\bcase\s*\+\s*disc\b",
    ]

    return any(re.search(pattern, lowered, re.IGNORECASE) for pattern in condition_patterns)


def choose_table_item_index(parts, price_index):
    """
    Chooses the most likely item-name column in a markdown table row.

    Previous behavior always used parts[0]. That breaks rows like:
    | Steam | Steam Deck OLED 512GB | Loose | $600 |

    New behavior:
    - if first non-price cell is platform-only and another cell exists, use the
      next non-price cell as item_name
    - otherwise keep the first non-price cell as item_name
    """
    non_price_indexes = [
        index for index, part in enumerate(parts)
        if index != price_index
    ]

    if not non_price_indexes:
        return None

    first_index = non_price_indexes[0]

    if cell_is_platform_only(parts[first_index]) and len(non_price_indexes) >= 2:
        return non_price_indexes[1]

    return first_index


def parse_markdown_table_row(line, table_header_context="", table_platform_context=""):
    if not looks_like_markdown_table_row(line):
        return None

    parts = [
        clean_table_cell(part)
        for part in line.strip().strip("|").split("|")
    ]

    parts = [part for part in parts if part]

    if len(parts) < 2:
        return None

    price_index = None
    price_value = None

    for index, part in enumerate(parts):
        match = re.search(r"\$\s*(\d+(?:\.\d{2})?)", part)

        if match:
            price_index = index
            price_value = float(match.group(1))
            break

    if price_index is None:
        return None

    item_index = choose_table_item_index(parts, price_index)

    if item_index is None:
        return None

    item_name = clean_item_name(parts[item_index])

    if not item_name or is_bad_item_name(item_name):
        return None

    table_category = ""
    table_condition = ""
    table_platform = ""
    table_parse_strategy = "first_column_item"
    table_context_source = ""

    non_price_parts = [
        part for index, part in enumerate(parts)
        if index != price_index
    ]

    if item_index != 0:
        table_parse_strategy = "platform_first_item_second"
        table_platform = parts[0]
        table_category = parts[0]
        table_context_source = "row_platform_first_cell"
    elif len(non_price_parts) >= 2:
        table_category = non_price_parts[1]

    # Pick condition from the remaining non-price, non-item cells. Prefer an
    # obvious condition-looking cell; otherwise preserve the old fallback.
    remaining_metadata = [
        part for index, part in enumerate(parts)
        if index not in {price_index, item_index}
    ]

    for part in remaining_metadata:
        if looks_like_condition_cell(part):
            table_condition = part
            break

    if not table_condition:
        if item_index != 0 and len(remaining_metadata) >= 2:
            table_condition = remaining_metadata[1]
        elif item_index == 0 and len(non_price_parts) >= 3:
            table_condition = non_price_parts[2]

    if not table_platform and table_platform_context:
        table_platform = table_platform_context
        table_context_source = "table_platform_context"

    return {
        "item_name": item_name,
        "price": price_value,
        "price_position": "table",
        "table_category": table_category,
        "table_condition": table_condition,
        "table_columns": " | ".join(parts),
        "table_platform": table_platform,
        "table_parse_strategy": table_parse_strategy,
        "table_header_context": table_header_context,
        "table_platform_context": table_platform_context,
        "table_context_source": table_context_source,
    }


def is_bad_item_name(item_name):
    lowered = item_name.lower().strip()
    lowered = re.sub(r"\s+", " ", lowered)

    exact_bad_names = {
        "shipping",
        "shipping included",
        "shipping not included",
        "shipping charges",
        "shipping charge",
        "shipping cost",
        "shipping costs",
        "paypal fee",
        "paypal fees",
        "fee",
        "fees",
        "or",
        "obo",
        "asking",
        "im asking",
        "i'm asking",
        "i am asking",
        "looking for",
        "would like",
        "paypal goods",
        "goods and services",
        "buy 2",
        "buy 3",
        "buy 4",
        "buy 5",
    }

    if lowered in exact_bad_names:
        return True

    bad_start_patterns = [
        "shipping ",
        "shipping-",
        "shipping:",
        "add shipping",
        "add for shipping",
        "please add",
        "paypal fee",
        "paypal fees",
        "or ",
        "take both",
        "take all",
        "asking",
        "im asking",
        "i'm asking",
        "i am asking",
        "looking for",
        "would like",
        "paypal goods",
        "goods and services",
        "buy 2",
        "buy 3",
        "buy 4",
        "buy 5",
        "hi there",
        "hello",
        "hey",
        "anything over",
        "orders over",
        "purchases over",
        "prices are",
        "all prices",
    ]

    return any(lowered.startswith(pattern) for pattern in bad_start_patterns)



def trim_descriptive_item_name(item_name):
    """
    Conservative cleanup for non-table lines where a seller writes a full
    sentence before the price.

    Examples:
    - "Pokemon Gold Battery was replaced ... : $70" -> "Pokemon Gold"
    - "Switch OLED ... Comes with ... Asking $425" -> "Switch OLED Kamikaze modded"

    The raw_line remains unchanged for audit/debugging.
    """
    cleaned = clean_item_name(item_name)
    lowered = cleaned.lower()

    # First remove trailing seller/price language that can be captured before
    # the dollar sign.
    cleaned = re.sub(r"\b(?:asking|ask|price)\s*$", "", cleaned, flags=re.IGNORECASE).strip(" -:|.,")
    lowered = cleaned.lower()

    description_cut_patterns = [
        r"\s+battery\s+(?:was\s+)?(?:replaced|changed)\b",
        r"\s+also\s+in\s+\w+\s+condition\b",
        r"\s+in\s+(?:good|great|excellent|fair|poor)\s+condition\b",
        r"\s+is\s+in\s+\w+\s+condition\b",
        r"\s+comes\s+with\b",
        r"\s+includes\b",
        r"\s+has\s+(?:the\s+)?(?:original|always|a|an)\b",
        r"\s+works\s+(?:great|well|perfectly)?\b",
    ]

    for pattern in description_cut_patterns:
        match = re.search(pattern, cleaned, re.IGNORECASE)
        if match and match.start() >= 3:
            candidate = cleaned[:match.start()].strip(" -:|.,")
            if len(candidate) >= 4:
                return candidate

    # If it is clearly sentence-like, keep the first sentence when it is a
    # plausible product title and the rest is descriptive prose.
    if is_long_description_item_name(cleaned):
        first_sentence = re.split(r"(?<=[.!?])\s+", cleaned, maxsplit=1)[0].strip(" -:|.,")
        if 4 <= len(first_sentence) <= 70:
            return first_sentence

    return cleaned

def extract_price_data(line, table_header_context="", table_platform_context=""):
    if is_non_item_price_line(line):
        return None

    table_parsed = parse_markdown_table_row(line, table_header_context, table_platform_context)

    if table_parsed:
        return table_parsed

    item_first_pattern = re.compile(
        r"^(?P<item>.+?)\s*(?:[:\-]\s*)?\$+\s*(?P<price>\d+(?:\.\d{2})?)",
        re.IGNORECASE
    )

    price_first_pattern = re.compile(
        r"^\$+\s*(?P<price>\d+(?:\.\d{2})?)\s*(?:[:\-]\s*)?(?P<item>.+)$",
        re.IGNORECASE
    )

    match = item_first_pattern.search(line)
    price_first = False

    if not match:
        match = price_first_pattern.search(line)
        price_first = True

    if not match:
        return None

    item_name = clean_item_name(match.group("item"))
    if not price_first:
        item_name = trim_descriptive_item_name(item_name)
    price = float(match.group("price"))

    if not item_name:
        return None

    if is_bad_item_name(item_name):
        return None

    return {
        "item_name": item_name,
        "price": price,
        "price_position": "first" if price_first else "last",
        "table_category": "",
        "table_condition": "",
        "table_columns": "",
        "table_platform": "",
        "table_parse_strategy": "non_table",
        "table_header_context": table_header_context,
        "table_platform_context": table_platform_context,
        "table_context_source": "",
    }


def analyze_parser_quality(parsed_item):
    item_name = parsed_item.get("item_name", "").strip()
    raw_line = parsed_item.get("raw_line", "").strip()
    price_position = parsed_item.get("price_position", "")
    table_category = parsed_item.get("table_category", "").strip()
    table_condition = parsed_item.get("table_condition", "").strip()
    system = parsed_item.get("system", "").strip()
    system_confidence = parsed_item.get("system_confidence", "").strip()
    item_type = parsed_item.get("item_type", "").strip()
    collectible_category = parsed_item.get("collectible_category", "").strip()
    system_source = parsed_item.get("system_source", "").strip()
    matched_platform_alias = parsed_item.get("matched_platform_alias", "").strip().lower()

    lowered_name = item_name.lower()
    lowered_line = raw_line.lower()

    warnings = []
    flags = []
    score = 100

    generic_exact_names = {
        "fc",

        "asking",
        "bundle",
        "lot",
        "everything",
        "all",
        "both",
        "games",
        "game",
        "console",
        "system",
        "accessories",
        "misc",
        "miscellaneous",
        "items",
        "item",
    }

    generic_phrase_patterns = [
        r"^asking\b",
        r"^bundle\b",
        r"^lot\b",
        r"^everything\b",
        r"^all\b",
        r"^both\b",
        r"\bfor everything\b",
        r"\bfor all\b",
        r"\bfor both\b",
        r"\bbundle price\b",
        r"\bobo\b",
        r"^(i[’']?m|im|i am)\s+asking\b",
        r"^looking\s+for\b",
        r"^would\s+like\b",
        r"^paypal\s+goods\b",
        r"^goods\s+and\s+services\b",
        r"^buy\s+\d+\b",
    ]

    bundle_words = [
        "bundle",
        "lot",
        "everything",
        "take all",
        "take both",
        "all games",
        "all items",
    ]

    condition_words = [
        "cib",
        "loose",
        "sealed",
        "new",
        "used",
        "complete",
        "manual",
        "box",
        "case",
    ]

    if not item_name:
        warnings.append("missing_item_name")
        flags.append("bad_parse")
        score -= 70

    
    known_short_valid_titles = {
        "fc 26",
        "saros",
        "anthem",
    }

    if lowered_name in known_short_valid_titles:
        score += 8


    if lowered_name in known_short_valid_titles:
        pass
    elif len(item_name) <= 3:
        warnings.append("very_short_item_name")
        flags.append("needs_review")
        score -= 35
    elif len(item_name) <= 6:
        warnings.append("short_item_name")
        flags.append("needs_review")
        score -= 20

    if is_long_description_item_name(item_name):
        warnings.append("long_description_item_name")
        flags.append("needs_review")
        score -= 45

    if is_intro_or_paragraph_price_line(raw_line):
        warnings.append("intro_or_paragraph_price_line")
        flags.append("likely_non_item")
        score -= 70

    if lowered_name in generic_exact_names:
        warnings.append("generic_item_name")
        flags.append("needs_review")
        score -= 45

    if any(re.search(pattern, lowered_name) for pattern in generic_phrase_patterns):
        warnings.append("generic_or_bundle_phrase")
        flags.append("possible_bundle")
        score -= 30

    if is_transaction_price_line(raw_line):
        warnings.append("transaction_or_offer_line")
        flags.append("likely_non_item")
        score -= 70

    if re.search(r"\basking\s+\$+\s*\d+", lowered_line) and len(item_name) > 60:
        warnings.append("description_before_asking_price")
        flags.append("needs_review")
        score -= 35

    if any(word in lowered_line for word in bundle_words):
        flags.append("possible_bundle")
        score -= 10

    if price_position == "first":
        # Price-first rows are usually noisier, but a simple line with a
        # strong known product hint should not require review by itself.
        if system_source == "known_product_hint" and matched_platform_alias in STRONG_KNOWN_PRODUCT_HINTS:
            score -= 2
        else:
            warnings.append("price_first_parse")
            flags.append("needs_review")
            score -= 10

    if price_position == "table":
        flags.append("table_row")

        if not table_category and not table_condition:
            warnings.append("table_row_missing_metadata")
            score -= 10
        else:
            score += 5

    if "|" in raw_line and price_position != "table":
        warnings.append("possible_table_parse_issue")
        flags.append("needs_review")
        score -= 25

    if re.search(r"^[\W_]+$", item_name):
        warnings.append("item_name_only_symbols")
        flags.append("bad_parse")
        score -= 70

    if re.search(r"\b(shipping|paypal fee|fees|minimum purchase|minimum order)\b", lowered_name):
        warnings.append("possible_non_item_text")
        flags.append("needs_review")
        score -= 35

    if any(word in lowered_line for word in condition_words):
        flags.append("condition_context_present")
        score += 3

    if system:
        flags.append("platform_context_present")

        if system_confidence == "high":
            score += 8
        elif system_confidence == "medium":
            score += 4
        else:
            matched_platform_alias = parsed_item.get("matched_platform_alias", "").strip().lower()
            system_source = parsed_item.get("system_source", "").strip()
            # Low-confidence platform is expected for weak fallback inference.
            # Keep review noise lower when the row has a clean title and the
            # platform came from a deliberately curated strong product hint.
            if not (system_source == "known_product_hint" and matched_platform_alias in STRONG_KNOWN_PRODUCT_HINTS):
                warnings.append("low_confidence_platform")
                flags.append("needs_review")
                score -= 3
    elif system_confidence == "ambiguous":
        warnings.append("ambiguous_platform_context")
        flags.append("needs_review")
        score -= 5
    else:
        if item_type in NON_PLATFORM_ITEM_TYPES:
            flags.append("non_platform_collectible_or_merch")
            score += 2
        else:
            warnings.append("missing_platform_context")
            score -= 8

    score = max(0, min(100, score))

    if score >= 80:
        confidence = "high"
    elif score >= 55:
        confidence = "medium"
    else:
        confidence = "low"

    return {
        "parser_confidence": confidence,
        "parser_warnings": "; ".join(sorted(set(warnings))),
        "parser_flags": "; ".join(sorted(set(flags))),
        "parser_score": score,
    }




BUNDLE_KEYWORDS = [
    "bundle",
    "lot",
    "lots",
    "collection",
    "set of",
    "includes",
    "included",
    "comes with",
    "included with",
]

# Words/phrases that often appeared in false bundle decompositions.
# These are condition/details, not separate sellable children.
BUNDLE_FALSE_POSITIVE_PHRASES = [
    "new/sealed",
    "new / sealed",
    "loose/good",
    "loose / good",
    "good shape",
    "complete all extras",
    "complete, all extras",
    "has english",
    "jp import",
    "japan import",
    "english",
    "all extras",
]


# Game titles that contain words like "Collection" but are single sellable products,
# not bundle parents. This prevents rows such as "Borderlands: The Handsome
# Collection" and "Metal Gear Solid HD Collection" from being decomposed as lots.
KNOWN_NON_BUNDLE_COLLECTION_TITLES = {
    "assassin s creed rebel collection",
    "assassins creed rebel collection",
    "assassin creed rebel collection",
    "borderlands the handsome collection",
    "silent hill hd collection",
    "ps3 silent hill hd collection",
    "go go kokopolo anniversary collection",
    "go! go! kokopolo anniversary collection",
    "konami gb collection vol 3",
    "konami gb collection vol. 3",
    "ratchet and clank collection",
    "ratchet & clank collection",
    "ratchet and clank 2 game bundle",
    "ratchet and clank 3 game bundle",
    "castlevania anniversary collection",
    "contra anniversary collection",
    "devil may cry hd collection",
    "disney classic games collection",
    "god of war collection",
    "god of war origins collection",
    "jak and daxter collection",
    "the jak and daxter collection",
    "sly collection",
    "the sly collection",
    "nioh collection",
    "assassin s creed ezio collection",
    "assassins creed ezio collection",
    "assassin creed ezio collection",
    "metal gear solid 1 master collection",
    "metal gear solid master collection vol 1",
    "metal gear solid master collection volume 1",
    "grand theft auto the trilogy the definitive edition",
    "kingdom hearts hd 1 5 remix",
    "kingdom hearts hd 2 5 remix",
    "kingdom hearts hd 1 5 2 5 remix",
    "mega man legacy collection",
    "mega man zero zx legacy collection",
    "mega man zero/zx legacy collection",
    "mega man x legacy collection",
    "metal gear solid hd collection",
    "metal gear solid master collection",
    "namco museum collection",
    "ninja gaiden master collection",
    "phoenix wright ace attorney trilogy",
    "sega genesis classics",
    "sonic origins plus",
    "spyro reignited trilogy",
    "tmnt the cowabunga collection",
    "uncharted the nathan drake collection",
    "uncharted legacy of thieves collection",
}


def remove_parenthetical_bundle_notes(text):
    """Remove parenthetical/bracket notes before bundle splitting.

    Parentheses frequently contain condition/completeness notes like
    "(Box, game, and some inserts, but no manual)". Splitting inside those
    notes creates false child items, so bundle detection/decomposition should
    evaluate only the main visible listing text.
    """
    text = str(text or "")
    text = re.sub(r"\([^)]*\)", " ", text)
    text = re.sub(r"\[[^\]]*\]", " ", text)
    text = re.sub(r"\{[^}]*\}", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def is_ultra_short_bundle_candidate(parsed_item):
    item_name = str(parsed_item.get("item_name", "") or "")
    raw_line = str(parsed_item.get("raw_line", "") or "")
    core = re.sub(r"[^a-z0-9]", "", normalize_text_for_matching(item_name))

    if len(core) >= 3:
        return False

    # One/two character rows like "N", "C", or "B" are usually table debris
    # or parser fragments, not real bundle parents.
    if not has_explicit_bundle_language(raw_line):
        return True

    return False


def is_known_non_bundle_collection_title(text):
    normalized = normalize_text_for_matching(remove_parenthetical_bundle_notes(text))
    if not normalized:
        return False

    normalized = normalized.replace("&", " and ")
    normalized = re.sub(r"\s+", " ", normalized).strip()

    for title in KNOWN_NON_BUNDLE_COLLECTION_TITLES:
        title_norm = normalize_text_for_matching(title)
        if not title_norm:
            continue
        if normalized == title_norm:
            return True
        # Allow condition/platform suffixes around a known collection title.
        if re.search(rf"(?<![a-z0-9]){re.escape(title_norm)}(?![a-z0-9])", normalized):
            return True

    return False





def is_collection_title_item_type_override(text):
    """Return True when a retail game title contains Collection/Trilogy/etc.

    These are single sellable products and should be classified as games, not
    bundle_or_lot, even though the word "collection" appears in the title.
    """
    return is_known_non_bundle_collection_title(text)


def has_strong_bundle_or_lot_language(text):
    """Require true bundle/lot wording for accessory/controller decomposition.

    Accessory/controller description rows often contain commas and terms like
    multitap/arcade stick, but they are not decomposable lots unless the seller
    explicitly says bundle/lot/set/take all.
    """
    normalized = normalize_text_for_matching(remove_parenthetical_bundle_notes(text))
    if not normalized:
        return False
    strong_patterns = [
        r"\bbundle\b",
        r"\blot\b",
        r"\blots\b",
        r"\bset\s+of\b",
        r"\btake\s+all\b",
        r"\btake\s+both\b",
        r"\bfor\s+everything\b",
        r"\bwhole\s+lot\b",
    ]
    return any(re.search(pattern, normalized, re.IGNORECASE) for pattern in strong_patterns)

def is_ultra_short_item_name(text):
    """Reject one/two-character parser debris before bundle logic promotes it."""
    core = re.sub(r"[^a-z0-9]", "", normalize_text_for_matching(text))
    return len(core) < 3


def is_modded_or_storage_hardware_text(text):
    """Detect hardware/storage/modded console strings that should not be split on + or /.

    Examples:
    - Switch OLED W/ PicoFly +128GB
    - PS1 W/ xStation +1TB SD
    - PS2 W/ 8TB HDD/FMCB/HDD Adapter
    """
    normalized = normalize_text_for_matching(text)
    if not normalized:
        return False

    hardware_markers = [
        r"\bw/\b", r"\bwith\b", r"\bconsole\b", r"\bsystem\b", r"\boled\b", r"\bslim\b",
        r"\bpicofly\b", r"\bpicoboot\b", r"\bxstation\b", r"\bfenrir\b", r"\brgh\b",
        r"\bfmcb\b", r"\bopl\b", r"\bhdd\b", r"\bsd\b", r"\btb\b", r"\bgb\b",
        r"\bhdd adapter\b", r"\bmemory card\b",
    ]
    storage_or_mod = [
        r"\+\s*\d+\s*(gb|tb)\b",
        r"\b\d+\s*(gb|tb)\b",
        r"\b(picofly|picoboot|xstation|fenrir|rgh|fmcb|opl|hdd|sd)\b",
        r"/\s*(fmcb|hdd|sd|opl|adapter)\b",
    ]
    return (
        any(re.search(pattern, normalized, re.IGNORECASE) for pattern in hardware_markers)
        and any(re.search(pattern, normalized, re.IGNORECASE) for pattern in storage_or_mod)
    )


def has_comma_separated_accessory_list(text):
    """Only decompose hardware 'with/includes' rows when they contain a real accessory list."""
    raw = remove_parenthetical_bundle_notes(text)
    if raw.count(",") < 1:
        return False

    normalized = normalize_text_for_matching(raw)
    accessory_terms = [
        "controller", "controllers", "cord", "cords", "cable", "cables", "adapter", "adapters",
        "dock", "charger", "memory card", "sd card", "expansion pak", "rumble pak", "game",
        "games", "manual", "case", "box",
    ]
    return any(term in normalized for term in accessory_terms)

# Treat these as title words, not bundle connectors. This prevents false splits like:
# - Hakuoki Chronicles of Wind & Blossom
# - Super Mario Party Jamboree + Jamboree TV
# - Dusk Index: Gion (jp import, has English)
BUNDLE_CONNECTOR_PATTERN = re.compile(
    r"\s*(?:,\s+|\s+\+\s+|\s+and\s+|\s+includes?\s+|\s+included\s+|\s+comes\s+with\s+)\s*",
    re.IGNORECASE,
)

BUNDLE_CHILD_STOPWORDS = {
    "bundle",
    "lot",
    "collection",
    "set",
    "console",
    "system",
    "games",
    "game",
    "controller",
    "controllers",
    "accessories",
    "everything",
    "all",
    "both",
    "misc",
    "miscellaneous",
    "new",
    "sealed",
    "loose",
    "good shape",
    "complete",
    "all extras",
}

BUNDLE_HARDWARE_WITH_CONNECTORS = [
    r"\bwith\b",
    r"\bw/\b",
    r"\bincludes?\b",
    r"\bincluded\b",
    r"\bcomes\s+with\b",
]

BUNDLE_EXPLICIT_PATTERNS = [
    r"\bbundle\b",
    r"\blot\b",
    r"\blots\b",
    r"\bcollection\b",
    r"\bset\s+of\b",
    r"\btake\s+all\b",
    r"\btake\s+both\b",
    r"\bfor\s+everything\b",
    r"\bfor\s+all\b",
    r"\bfor\s+both\b",
]


def has_explicit_bundle_language(text):
    if is_known_non_bundle_collection_title(text):
        return False

    normalized = normalize_text_for_matching(remove_parenthetical_bundle_notes(text))
    return any(re.search(pattern, normalized, re.IGNORECASE) for pattern in BUNDLE_EXPLICIT_PATTERNS)


def has_hardware_bundle_connector(parsed_item):
    combined = " ".join(
        str(parsed_item.get(key, ""))
        for key in ["item_name", "raw_line", "table_category", "table_condition"]
        if parsed_item.get(key, "")
    )
    normalized = normalize_text_for_matching(combined)
    item_type = parsed_item.get("item_type", "")

    if item_type not in {"console", "controller", "accessory", "bundle_or_lot"}:
        return False

    # Modded/storage hardware often uses + or / as technical notation, not as
    # child separators. Do not promote these unless there is an actual comma
    # accessory list like "console with controller, cables, game".
    if is_modded_or_storage_hardware_text(combined):
        return has_comma_separated_accessory_list(combined)

    if not any(re.search(pattern, normalized, re.IGNORECASE) for pattern in BUNDLE_HARDWARE_WITH_CONNECTORS):
        return False

    # Hardware rows with "with/w/" need a real accessory list before decomposition.
    if re.search(r"\b(?:with|w/)\b", normalized, re.IGNORECASE):
        return has_comma_separated_accessory_list(combined)

    return True


def looks_like_bundle_false_positive(text):
    normalized = normalize_text_for_matching(text)

    if not normalized:
        return True

    if any(phrase in normalized for phrase in BUNDLE_FALSE_POSITIVE_PHRASES):
        return True

    # Reject URLs and long prose fragments before they become child items.
    if re.search(r"https?://|www\.", str(text or ""), re.IGNORECASE):
        return True

    prose_fragment_patterns = [
        r"\b(?:picture|pictures|timestamp|timestamps|link|url|google photos|imgur)\b",
        r"\b(?:adapter|adapters).*\b(?:black|blue|green|red|clear|purple|white|yellow|orange)\b.*\b(?:see|picture|link|url)\b",
        r"^item\s*\d+\s*[:.-]",
        r"\b(?:color|colors|colours)\b",
    ]
    if any(re.search(pattern, str(text or ""), re.IGNORECASE) for pattern in prose_fragment_patterns):
        return True

    # Pure condition/completeness chunks are not children.
    condition_only_patterns = [
        r"^(new|sealed|new sealed|loose|used|complete|cib)$",
        r"^(good|great|excellent|poor|fair)\s+(shape|condition)$",
        r"^(case|manual|box|disc|cart|cartridge)\s+only$",
        r"^all\s+extras$",
    ]
    if any(re.search(pattern, normalized, re.IGNORECASE) for pattern in condition_only_patterns):
        return True

    # Parenthetical description fragments are not child products.
    if re.search(r"\b(has|have|with)\s+english\b", normalized):
        return True

    return False


def count_clean_bundle_children_from_text(text):
    split_text = remove_parenthetical_bundle_notes(text)
    parts = [part for part in BUNDLE_CONNECTOR_PATTERN.split(str(split_text or "")) if part and part.strip()]
    clean_parts = []

    for part in parts:
        child = clean_bundle_child_name(part)
        normalized = normalize_text_for_matching(child)
        if not normalized:
            continue
        if normalized in BUNDLE_CHILD_STOPWORDS:
            continue
        if looks_like_bundle_false_positive(child):
            continue
        if detect_table_platform_cell(child):
            continue
        if len(child) < 3 or len(child) > 80:
            continue
        if is_bad_item_name(child):
            continue
        clean_parts.append(child)

    return len(clean_parts)


def is_vague_bundle_transaction_sentence(text):
    """Reject sentence-level deal/transaction notes from bundle export.

    These lines mention lots/all/everything, but they are not actual parent
    item rows with decomposable children.
    """
    normalized = normalize_text_for_matching(remove_parenthetical_bundle_notes(text))

    if not normalized:
        return False

    vague_patterns = [
        r"^(?:would|i would|i d|id|i can|can|will)\s+take\s+\$?\s*\d+.*\b(?:whole lot|lot|all|everything)\b",
        r"^take\s+\$?\s*\d+.*\b(?:whole lot|lot|all|everything)\b",
        r"^all\s+\d+\s+(?:are|is)\s+(?:tested|working|tested and working|in working condition)",
        r"^all\s+\d+.*\b(?:tested|working condition|work)\b",
        r"^(?:would|i would|i d|id)\s+do\s+\$?\s*\d+.*\b(?:for\s+)?(?:all|everything|the lot|whole lot)\b",
        r"^\$?\s*\d+\s+(?:for|takes?)\s+(?:the\s+)?(?:whole\s+)?lot\b",
    ]

    if any(re.search(pattern, normalized, re.IGNORECASE) for pattern in vague_patterns):
        return True

    # Long prose with lot/all wording and no clear child separators is usually
    # a note like "Would take $150 for the whole lot."
    if re.search(r"\b(?:whole lot|everything|take all|for all)\b", normalized):
        child_count = count_clean_bundle_children_from_text(text)
        if child_count < 2:
            return True

    return False




def is_bad_bundle_source_text(text):
    """Reject source rows that are descriptions/URLs instead of bundle parents."""
    raw = str(text or "")
    normalized = normalize_text_for_matching(raw)

    if not normalized:
        return True

    if re.search(r"https?://|www\.", raw, re.IGNORECASE):
        return True

    if len(raw) > 180:
        return True

    bad_patterns = [
        r"^item\s*\d+\s*[:.-].*\b(?:adapter|adapters|color|colors|picture|link|url)\b",
        r"\b(?:google photos|imgur|timestamp|timestamps|see pics|see pictures)\b",
    ]
    return any(re.search(pattern, normalized, re.IGNORECASE) for pattern in bad_patterns)

def is_likely_bundle_row(parsed_item):
    """
    Conservative bundle detector.

    Only marks a row as a bundle when there is explicit bundle/lot/set language,
    hardware + includes/with language, or 3+ clean child-like parts. This avoids
    false positives from normal titles containing commas, slashes, '+', '&', or
    'and'.
    """
    combined = " ".join(
        str(parsed_item.get(key, ""))
        for key in ["item_name", "raw_line", "table_category", "table_condition"]
        if parsed_item.get(key, "")
    )
    normalized = normalize_text_for_matching(combined)

    if not normalized:
        return False

    if is_bad_bundle_source_text(combined):
        return False

    if is_vague_bundle_transaction_sentence(combined):
        return False

    if is_ultra_short_bundle_candidate(parsed_item) or is_ultra_short_item_name(parsed_item.get("item_name", "")):
        return False

    if is_known_non_bundle_collection_title(combined):
        return False

    if is_modded_or_storage_hardware_text(combined) and not has_comma_separated_accessory_list(combined):
        return False

    # Accessory/controller description rows can contain several comma-separated
    # parts, but they should not become bundle decompositions unless the seller
    # explicitly uses bundle/lot/set language.
    if parsed_item.get("item_type") in {"accessory", "controller"} and not has_strong_bundle_or_lot_language(combined):
        return False

    if is_long_description_item_name(parsed_item.get("item_name", "")) and not has_explicit_bundle_language(combined):
        return False

    # item_type == bundle_or_lot is only a hint. The earlier classifier may mark
    # single retail "Collection" titles as bundle_or_lot, so require explicit
    # bundle language or verified hardware/accessory context before promoting.
    if parsed_item.get("item_type") == "bundle_or_lot" and has_explicit_bundle_language(combined):
        return True

    if has_explicit_bundle_language(combined):
        return True

    if has_hardware_bundle_connector(parsed_item):
        return True

    # Separator-only decomposition requires 3+ clean child candidates.
    # This prevents ordinary titles like "Hakuoki Chronicles of Wind & Blossom"
    # and condition notes like "New/Sealed" from becoming bundle rows.
    clean_child_count = count_clean_bundle_children_from_text(parsed_item.get("item_name", ""))
    if clean_child_count >= 3 and bool(re.search(r"\$\s*\d+", combined)):
        return True

    return False


def clean_bundle_child_name(child_name):
    child_name = clean_markdown_link(str(child_name or ""))
    child_name = re.sub(r"\([^)]*(?:jp import|japan import|has english|english|complete|extras|condition)[^)]*\)", " ", child_name, flags=re.IGNORECASE)
    child_name = re.sub(r"\[[^\]]*(?:jp import|japan import|has english|english|complete|extras|condition)[^\]]*\]", " ", child_name, flags=re.IGNORECASE)
    child_name = re.sub(r"\$\s*\d+(?:\.\d{2})?", " ", child_name)
    child_name = re.sub(r"\b(?:bundle|lot|collection|set)\b\s*(?:of)?", " ", child_name, flags=re.IGNORECASE)
    child_name = re.sub(r"\b(?:includes?|included|comes with)\b", " ", child_name, flags=re.IGNORECASE)
    child_name = clean_item_name(child_name)
    child_name = trim_descriptive_item_name(child_name)
    child_name = re.sub(r"\s+", " ", child_name).strip(" -:/|+,()[]{}")
    return child_name


def extract_bundle_child_names(parsed_item):
    """
    Best-effort child extraction for true bundle/listing rows.

    The extractor now only runs after conservative bundle detection and filters
    condition fragments, parenthetical notes, and normal title connectors.
    """
    source_text = parsed_item.get("raw_line") or parsed_item.get("item_name", "")
    item_name = parsed_item.get("item_name", "")

    combined_for_guards = " ".join(str(parsed_item.get(key, "")) for key in ["item_name", "raw_line"] if parsed_item.get(key, ""))
    if is_bad_bundle_source_text(combined_for_guards):
        return []
    if is_modded_or_storage_hardware_text(combined_for_guards) and not has_comma_separated_accessory_list(combined_for_guards):
        return []
    if parsed_item.get("item_type") in {"accessory", "controller"} and not has_strong_bundle_or_lot_language(combined_for_guards):
        return []

    candidate_texts = []
    connector_match = re.search(r"\b(?:includes?|included|comes\s+with|with|w/)\b", source_text, re.IGNORECASE)
    if connector_match:
        # For hardware rows, only split the connector tail if it looks like a
        # comma-separated accessory list. This prevents "W/ xStation +1TB SD"
        # from becoming fake children.
        if parsed_item.get("item_type") in {"console", "controller", "accessory"} and not has_comma_separated_accessory_list(source_text):
            return []
        candidate_texts.append(source_text[connector_match.end():])
    candidate_texts.append(item_name)

    children = []
    seen = set()

    for text in candidate_texts:
        text = remove_parenthetical_bundle_notes(text)
        text = re.sub(r"\$\s*\d+(?:\.\d{2})?", " ", str(text or ""))
        parts = [part for part in BUNDLE_CONNECTOR_PATTERN.split(text) if part and part.strip()]

        for part in parts:
            child = clean_bundle_child_name(part)
            normalized = normalize_text_for_matching(child)

            if not normalized:
                continue
            if normalized in BUNDLE_CHILD_STOPWORDS:
                continue
            if looks_like_bundle_false_positive(child):
                continue
            if detect_table_platform_cell(child):
                continue
            if len(child) < 3:
                continue
            if len(child) > 80:
                continue
            if is_bad_item_name(child):
                continue
            if normalized in seen:
                continue

            seen.add(normalized)
            children.append(child)

    parent_norm = normalize_text_for_matching(item_name)
    children = [child for child in children if normalize_text_for_matching(child) != parent_norm]

    # A non-explicit separator-only row should have 3+ children, otherwise it is
    # probably a normal game title or condition note.
    if not has_explicit_bundle_language(source_text) and not has_hardware_bundle_connector(parsed_item):
        if len(children) < 3:
            return []

    return children[:12]


def get_historical_median_for_child(conn, canonical_product_id, condition_normalized=""):
    if not canonical_product_id:
        return None

    cur = conn.cursor()
    cur.execute(
        """
        SELECT price
        FROM historical_prices
        WHERE canonical_product_id = ?
          AND (? = '' OR condition_normalized = ?)
        ORDER BY created_utc ASC
        """,
        (canonical_product_id, condition_normalized or "", condition_normalized or ""),
    )
    prices = sorted(float(row["price"]) for row in cur.fetchall() if row["price"] is not None)

    if not prices:
        return None

    midpoint = len(prices) // 2
    if len(prices) % 2:
        return round(prices[midpoint], 2)

    return round((prices[midpoint - 1] + prices[midpoint]) / 2, 2)


def build_bundle_decomposition(row, conn=None):
    """
    Adds parent/child bundle fields for reviewable lot economics.

    This is intentionally conservative: it does not create separate inventory
    rows yet. It exports candidate child names, child canonical IDs, estimated
    historical values when available, and a simple bundle-vs-children delta.
    """
    is_bundle = is_likely_bundle_row(row)
    child_names = extract_bundle_child_names(row) if is_bundle else []
    child_records = []
    estimated_values = []

    for child_name in child_names:
        platform_data = detect_platform(
            item_name=child_name,
            raw_line=row.get("raw_line", ""),
            title_have=row.get("have", ""),
            table_category=row.get("table_category", ""),
            section_context=row.get("section_context", ""),
            table_platform_context=row.get("table_platform_context", ""),
        )
        child_context = {**row, **platform_data, "item_name": child_name}
        canonical_data = build_canonical_product_data(child_context)
        child_value = None

        if conn is not None:
            child_value = get_historical_median_for_child(
                conn,
                canonical_data.get("canonical_product_id", ""),
                row.get("condition_normalized", ""),
            )
            if child_value is not None:
                estimated_values.append(child_value)

        child_records.append({
            "name": child_name,
            "canonical_product_id": canonical_data.get("canonical_product_id", ""),
            "system": platform_data.get("system", ""),
            "system_confidence": platform_data.get("system_confidence", ""),
            "estimated_median_value": child_value if child_value is not None else "",
        })

    estimated_total = round(sum(estimated_values), 2) if estimated_values else ""
    price_delta = ""
    price_delta_pct = ""

    if estimated_total not in ("", 0) and row.get("price") not in ("", None):
        price_delta = round(float(row.get("price")) - float(estimated_total), 2)
        price_delta_pct = round((price_delta / float(estimated_total)) * 100, 2)

    if not is_bundle:
        confidence = "none"
        notes = "not_bundle_candidate"
    elif len(child_records) >= 2:
        confidence = "medium"
        notes = "exportable_bundle_with_multiple_children"
    elif len(child_records) >= 1:
        confidence = "low"
        notes = "limited_children_not_exported"
    else:
        confidence = "low"
        notes = "no_clean_children_not_exported"

    return {
        "bundle_parent_id": row.get("row_fingerprint", ""),
        "is_bundle_candidate": is_bundle,
        "bundle_child_count": len(child_records),
        "bundle_child_names": "; ".join(record["name"] for record in child_records),
        "bundle_child_canonical_ids": "; ".join(record["canonical_product_id"] for record in child_records),
        "bundle_child_systems": "; ".join(record["system"] for record in child_records if record["system"]),
        "bundle_child_estimated_values": "; ".join(
            str(record["estimated_median_value"])
            for record in child_records
            if record["estimated_median_value"] not in ("", None)
        ),
        "bundle_estimated_child_value_total": estimated_total,
        "bundle_price_delta_vs_children": price_delta,
        "bundle_price_delta_pct_vs_children": price_delta_pct,
        "bundle_decomposition_confidence": confidence,
        "bundle_decomposition_notes": notes,
        "bundle_export_eligible": bool(is_bundle and len(child_records) >= 2 and confidence not in {"", "none", "low"}),
        "bundle_child_records_json": json.dumps(child_records, ensure_ascii=False),
    }




def calculate_bundle_export_eligible(row):
    """Separate broad bundle review candidates from export-worthy decompositions.

    is_bundle_candidate can remain True for review/debugging even when a row has
    only one weak child or is merely explicit lot language. The dedicated bundle
    decomposition export should only include rows with 2+ clean children and
    usable confidence.
    """
    if not row.get("is_bundle_candidate"):
        return False

    combined = " ".join(str(row.get(key, "")) for key in ["item_name", "raw_line"] if row.get(key, ""))
    if is_bad_bundle_source_text(combined):
        return False

    if is_vague_bundle_transaction_sentence(combined):
        return False

    if is_known_non_bundle_collection_title(combined):
        return False

    if row.get("item_type") in {"accessory", "controller"} and not has_strong_bundle_or_lot_language(combined):
        return False

    if parse_int_or_zero(row.get("bundle_child_count")) < 2:
        return False

    if str(row.get("bundle_decomposition_confidence", "")).strip().lower() in {"", "none", "low"}:
        return False

    if is_ultra_short_item_name(row.get("item_name", "")):
        return False

    return True


def is_exportable_bundle_decomposition(row):
    # Backwards-compatible wrapper used by existing export code.
    return bool(row.get("bundle_export_eligible")) or calculate_bundle_export_eligible(row)

def enrich_rows_with_bundle_decomposition(item_rows, db_path=DB_FILE):
    """Adds bundle decomposition fields after historical data is available."""
    conn = init_database(db_path)

    try:
        for row in item_rows:
            row.update(build_bundle_decomposition(row, conn))
            row["bundle_export_eligible"] = calculate_bundle_export_eligible(row)

            if row.get("is_bundle_candidate"):
                existing_flags = row.get("parser_flags", "")
                flag_parts = [part.strip() for part in existing_flags.split(";") if part.strip()]
                if "bundle_candidate" not in flag_parts:
                    flag_parts.append("bundle_candidate")
                if row.get("bundle_export_eligible") and "bundle_decomposed" not in flag_parts:
                    flag_parts.append("bundle_decomposed")
                row["parser_flags"] = "; ".join(sorted(set(flag_parts)))
    finally:
        conn.close()

    return item_rows




CONDITION_VALUE_WEIGHTS = {
    "sealed": 1.40,
    "new": 1.20,
    "CIB": 1.00,
    "complete": 1.00,
    "used": 0.85,
    "loose": 0.70,
    "case/manual only": 0.35,
    "box only": 0.30,
    "manual only": 0.20,
    "insert only": 0.15,
    "cover art only": 0.10,
}


def get_condition_weight(condition_normalized="", completeness_normalized=""):
    """
    Conservative condition multiplier for future valuation.

    This does not claim market value. It only gives the historical layer a
    consistent way to compare loose/CIB/sealed rows later.
    """
    condition = (condition_normalized or "").strip()
    completeness = (completeness_normalized or "").strip()

    if condition in CONDITION_VALUE_WEIGHTS:
        return CONDITION_VALUE_WEIGHTS[condition]

    if completeness in CONDITION_VALUE_WEIGHTS:
        return CONDITION_VALUE_WEIGHTS[completeness]

    return 1.00


def init_database(db_path=DB_FILE):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS posts (
            post_id TEXT PRIMARY KEY,
            post_title TEXT,
            seller TEXT,
            url TEXT,
            created_utc TEXT,
            region TEXT,
            have TEXT,
            want TEXT,
            title_parse_ok INTEGER,
            first_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
            last_seen_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS canonical_products (
            canonical_product_id TEXT PRIMARY KEY,
            canonical_title TEXT,
            canonical_platform_scope TEXT,
            system TEXT,
            system_slug TEXT,
            first_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
            last_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
            seen_count INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS sellers (
            seller TEXT PRIMARY KEY,
            first_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
            last_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
            item_count INTEGER DEFAULT 0,
            post_count INTEGER DEFAULT 0
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS historical_prices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            canonical_product_id TEXT,
            seller TEXT,
            price REAL,
            condition_normalized TEXT,
            completeness_normalized TEXT,
            item_type TEXT,
            collectible_category TEXT,
            condition_weight REAL,
            post_id TEXT,
            url TEXT,
            created_utc TEXT,
            item_name TEXT,
            parser_confidence TEXT,
            parser_score REAL,
            row_fingerprint TEXT UNIQUE,
            seen_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS items (
            row_fingerprint TEXT PRIMARY KEY,
            canonical_product_id TEXT,
            item_name TEXT,
            price REAL,
            seller TEXT,
            post_id TEXT,
            url TEXT,
            created_utc TEXT,
            system TEXT,
            system_slug TEXT,
            condition_normalized TEXT,
            completeness_normalized TEXT,
            item_type TEXT,
            collectible_category TEXT,
            parser_confidence TEXT,
            parser_score REAL,
            raw_line TEXT,
            inserted_at TEXT DEFAULT CURRENT_TIMESTAMP,
            last_seen_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS parser_failures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id TEXT,
            seller TEXT,
            url TEXT,
            created_utc TEXT,
            line_index INTEGER,
            raw_line TEXT,
            failure_type TEXT,
            seen_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cur.execute("CREATE INDEX IF NOT EXISTS idx_hist_canonical ON historical_prices(canonical_product_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_hist_seller_product ON historical_prices(seller, canonical_product_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_items_post ON items(post_id)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_items_seller_product ON items(seller, canonical_product_id)")

    def ensure_column_exists(table_name, column_name, column_type):
        existing_columns = {
            row[1] for row in cur.execute(f"PRAGMA table_info({table_name})").fetchall()
        }

        if column_name not in existing_columns:
            cur.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_type}")

    ensure_column_exists("items", "item_type", "TEXT")
    ensure_column_exists("items", "collectible_category", "TEXT")
    ensure_column_exists("historical_prices", "item_type", "TEXT")
    ensure_column_exists("historical_prices", "collectible_category", "TEXT")

    bundle_columns = {
        "bundle_parent_id": "TEXT",
        "is_bundle_candidate": "INTEGER",
        "bundle_export_eligible": "INTEGER",
        "bundle_child_count": "INTEGER",
        "bundle_child_names": "TEXT",
        "bundle_child_canonical_ids": "TEXT",
        "bundle_child_systems": "TEXT",
        "bundle_child_estimated_values": "TEXT",
        "bundle_estimated_child_value_total": "REAL",
        "bundle_price_delta_vs_children": "REAL",
        "bundle_price_delta_pct_vs_children": "REAL",
        "bundle_decomposition_confidence": "TEXT",
        "bundle_decomposition_notes": "TEXT",
        "bundle_child_records_json": "TEXT",
    }

    for column_name, column_type in bundle_columns.items():
        ensure_column_exists("items", column_name, column_type)
        ensure_column_exists("historical_prices", column_name, column_type)

    conn.commit()
    return conn


def build_row_fingerprint(row):
    key_parts = [
        row.get("post_id", ""),
        str(row.get("line_index", "")),
        row.get("canonical_product_id", ""),
        row.get("seller", ""),
        str(row.get("price", "")),
        normalize_text_for_matching(row.get("item_name", "")),
    ]
    return slugify_for_id(" ".join(key_parts))


def get_price_history_snapshot(conn, canonical_product_id, seller="", condition_normalized=""):
    """Returns historical metrics before the current run is inserted."""
    if not canonical_product_id:
        return {
            "historical_price_count": 0,
            "historical_median_price": "",
            "historical_lowest_price": "",
            "historical_highest_price": "",
            "seller_repeat_count": 0,
            "seller_repeat_seen": False,
            "days_since_last_seen": "",
            "is_repost_candidate": False,
            "price_delta_vs_median": "",
            "price_delta_pct_vs_median": "",
        }

    cur = conn.cursor()
    cur.execute(
        """
        SELECT price, seller, created_utc
        FROM historical_prices
        WHERE canonical_product_id = ?
          AND (? = '' OR condition_normalized = ?)
        ORDER BY created_utc ASC
        """,
        (canonical_product_id, condition_normalized or "", condition_normalized or ""),
    )
    rows = cur.fetchall()

    prices = sorted(float(row["price"]) for row in rows if row["price"] is not None)
    count = len(prices)

    if count == 0:
        return {
            "historical_price_count": 0,
            "historical_median_price": "",
            "historical_lowest_price": "",
            "historical_highest_price": "",
            "seller_repeat_count": 0,
            "seller_repeat_seen": False,
            "days_since_last_seen": "",
            "is_repost_candidate": False,
            "price_delta_vs_median": "",
            "price_delta_pct_vs_median": "",
        }

    midpoint = count // 2
    if count % 2:
        median = prices[midpoint]
    else:
        median = (prices[midpoint - 1] + prices[midpoint]) / 2

    seller_repeat_count = sum(1 for row in rows if row["seller"] == seller)
    seller_repeat_seen = seller_repeat_count > 0

    last_created = None
    for row in reversed(rows):
        if row["created_utc"]:
            last_created = row["created_utc"]
            break

    days_since_last_seen = ""
    if last_created:
        try:
            previous_dt = datetime.fromisoformat(last_created.replace("Z", "+00:00"))
            now_dt = datetime.now(timezone.utc)
            days_since_last_seen = max(0, (now_dt - previous_dt).days)
        except ValueError:
            days_since_last_seen = ""

    return {
        "historical_price_count": count,
        "historical_median_price": round(median, 2),
        "historical_lowest_price": round(min(prices), 2),
        "historical_highest_price": round(max(prices), 2),
        "seller_repeat_count": seller_repeat_count,
        "seller_repeat_seen": seller_repeat_seen,
        "days_since_last_seen": days_since_last_seen,
        "is_repost_candidate": seller_repeat_seen,
        "price_delta_vs_median": "",
        "price_delta_pct_vs_median": "",
    }


def enrich_rows_with_historical_data(item_rows, db_path=DB_FILE):
    """
    Adds historical/repost fields before saving the current run.

    Run order matters: this checks existing database history first, then the
    caller inserts the new rows. That makes price_count and repost fields useful
    during the very next run.
    """
    conn = init_database(db_path)

    try:
        for row in item_rows:
            row["condition_weight"] = get_condition_weight(
                row.get("condition_normalized", ""),
                row.get("completeness_normalized", ""),
            )
            row["row_fingerprint"] = build_row_fingerprint(row)

            snapshot = get_price_history_snapshot(
                conn,
                row.get("canonical_product_id", ""),
                row.get("seller", ""),
                row.get("condition_normalized", ""),
            )

            median = snapshot.get("historical_median_price", "")
            price = row.get("price", "")
            if median not in ("", 0) and price not in ("", None):
                delta = float(price) - float(median)
                snapshot["price_delta_vs_median"] = round(delta, 2)
                snapshot["price_delta_pct_vs_median"] = round((delta / float(median)) * 100, 2)

            row.update(snapshot)

            if row.get("seller_repeat_seen"):
                existing_flags = row.get("parser_flags", "")
                flag_parts = [part.strip() for part in existing_flags.split(";") if part.strip()]
                if "seller_repeat_seen" not in flag_parts:
                    flag_parts.append("seller_repeat_seen")
                row["parser_flags"] = "; ".join(sorted(set(flag_parts)))
    finally:
        conn.close()

    return item_rows


def save_items_to_sqlite(item_rows, db_path=DB_FILE):
    if not item_rows:
        print("No item rows to save to SQLite.")
        return

    conn = init_database(db_path)
    cur = conn.cursor()

    try:
        for row in item_rows:
            row_fingerprint = row.get("row_fingerprint") or build_row_fingerprint(row)
            row["row_fingerprint"] = row_fingerprint

            cur.execute(
                """
                INSERT INTO posts (
                    post_id, post_title, seller, url, created_utc, region, have, want, title_parse_ok,
                    first_seen_at, last_seen_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                ON CONFLICT(post_id) DO UPDATE SET
                    post_title = excluded.post_title,
                    seller = excluded.seller,
                    url = excluded.url,
                    created_utc = excluded.created_utc,
                    region = excluded.region,
                    have = excluded.have,
                    want = excluded.want,
                    title_parse_ok = excluded.title_parse_ok,
                    last_seen_at = CURRENT_TIMESTAMP
                """,
                (
                    row.get("post_id", ""),
                    row.get("post_title", ""),
                    row.get("seller", ""),
                    row.get("url", ""),
                    row.get("created_utc", ""),
                    row.get("region", ""),
                    row.get("title_have", ""),
                    row.get("title_want", ""),
                    1 if row.get("title_parse_ok") else 0,
                ),
            )

            cur.execute(
                """
                INSERT INTO canonical_products (
                    canonical_product_id, canonical_title, canonical_platform_scope, system, system_slug,
                    first_seen_at, last_seen_at, seen_count
                ) VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 1)
                ON CONFLICT(canonical_product_id) DO UPDATE SET
                    canonical_title = excluded.canonical_title,
                    canonical_platform_scope = excluded.canonical_platform_scope,
                    system = excluded.system,
                    system_slug = excluded.system_slug,
                    last_seen_at = CURRENT_TIMESTAMP,
                    seen_count = seen_count + 1
                """,
                (
                    row.get("canonical_product_id", ""),
                    row.get("canonical_title", ""),
                    row.get("canonical_platform_scope", ""),
                    row.get("system", ""),
                    row.get("system_slug", ""),
                ),
            )

            cur.execute(
                """
                INSERT INTO sellers (seller, first_seen_at, last_seen_at, item_count, post_count)
                VALUES (?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP, 1, 1)
                ON CONFLICT(seller) DO UPDATE SET
                    last_seen_at = CURRENT_TIMESTAMP,
                    item_count = item_count + 1
                """,
                (row.get("seller", ""),),
            )

            cur.execute(
                """
                INSERT INTO items (
                    row_fingerprint, canonical_product_id, item_name, price, seller, post_id, url,
                    created_utc, system, system_slug, condition_normalized, completeness_normalized,
                    item_type, collectible_category, parser_confidence, parser_score, raw_line,
                    bundle_parent_id, is_bundle_candidate, bundle_export_eligible, bundle_child_count, bundle_child_names,
                    bundle_child_canonical_ids, bundle_child_systems, bundle_child_estimated_values,
                    bundle_estimated_child_value_total, bundle_price_delta_vs_children,
                    bundle_price_delta_pct_vs_children, bundle_decomposition_confidence,
                    bundle_decomposition_notes, bundle_child_records_json,
                    inserted_at, last_seen_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                ON CONFLICT(row_fingerprint) DO UPDATE SET
                    price = excluded.price,
                    parser_confidence = excluded.parser_confidence,
                    parser_score = excluded.parser_score,
                    raw_line = excluded.raw_line,
                    bundle_parent_id = excluded.bundle_parent_id,
                    is_bundle_candidate = excluded.is_bundle_candidate,
                    bundle_export_eligible = excluded.bundle_export_eligible,
                    bundle_child_count = excluded.bundle_child_count,
                    bundle_child_names = excluded.bundle_child_names,
                    bundle_child_canonical_ids = excluded.bundle_child_canonical_ids,
                    bundle_child_systems = excluded.bundle_child_systems,
                    bundle_child_estimated_values = excluded.bundle_child_estimated_values,
                    bundle_estimated_child_value_total = excluded.bundle_estimated_child_value_total,
                    bundle_price_delta_vs_children = excluded.bundle_price_delta_vs_children,
                    bundle_price_delta_pct_vs_children = excluded.bundle_price_delta_pct_vs_children,
                    bundle_decomposition_confidence = excluded.bundle_decomposition_confidence,
                    bundle_decomposition_notes = excluded.bundle_decomposition_notes,
                    bundle_child_records_json = excluded.bundle_child_records_json,
                    last_seen_at = CURRENT_TIMESTAMP
                """,
                (
                    row_fingerprint,
                    row.get("canonical_product_id", ""),
                    row.get("item_name", ""),
                    row.get("price", None),
                    row.get("seller", ""),
                    row.get("post_id", ""),
                    row.get("url", ""),
                    row.get("created_utc", ""),
                    row.get("system", ""),
                    row.get("system_slug", ""),
                    row.get("condition_normalized", ""),
                    row.get("completeness_normalized", ""),
                    row.get("item_type", ""),
                    row.get("collectible_category", ""),
                    row.get("parser_confidence", ""),
                    row.get("parser_score", None),
                    row.get("raw_line", ""),
                    row.get("bundle_parent_id", ""),
                    1 if row.get("is_bundle_candidate") else 0,
                    1 if row.get("bundle_export_eligible") else 0,
                    parse_int_or_zero(row.get("bundle_child_count")),
                    row.get("bundle_child_names", ""),
                    row.get("bundle_child_canonical_ids", ""),
                    row.get("bundle_child_systems", ""),
                    row.get("bundle_child_estimated_values", ""),
                    row.get("bundle_estimated_child_value_total") or None,
                    row.get("bundle_price_delta_vs_children") or None,
                    row.get("bundle_price_delta_pct_vs_children") or None,
                    row.get("bundle_decomposition_confidence", ""),
                    row.get("bundle_decomposition_notes", ""),
                    row.get("bundle_child_records_json", ""),
                ),
            )

            cur.execute(
                """
                INSERT OR IGNORE INTO historical_prices (
                    canonical_product_id, seller, price, condition_normalized, completeness_normalized,
                    item_type, collectible_category, condition_weight, post_id, url, created_utc, item_name, parser_confidence,
                    parser_score, row_fingerprint, bundle_parent_id, is_bundle_candidate, bundle_export_eligible, bundle_child_count,
                    bundle_child_names, bundle_child_canonical_ids, bundle_child_systems, bundle_estimated_child_value_total,
                    bundle_price_delta_vs_children, bundle_price_delta_pct_vs_children, bundle_decomposition_confidence,
                    bundle_decomposition_notes, bundle_child_records_json, seen_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
                """,
                (
                    row.get("canonical_product_id", ""),
                    row.get("seller", ""),
                    row.get("price", None),
                    row.get("condition_normalized", ""),
                    row.get("completeness_normalized", ""),
                    row.get("item_type", ""),
                    row.get("collectible_category", ""),
                    row.get("condition_weight", 1.0),
                    row.get("post_id", ""),
                    row.get("url", ""),
                    row.get("created_utc", ""),
                    row.get("item_name", ""),
                    row.get("parser_confidence", ""),
                    row.get("parser_score", None),
                    row_fingerprint,
                    row.get("bundle_parent_id", ""),
                    1 if row.get("is_bundle_candidate") else 0,
                    1 if row.get("bundle_export_eligible") else 0,
                    parse_int_or_zero(row.get("bundle_child_count")),
                    row.get("bundle_child_names", ""),
                    row.get("bundle_child_canonical_ids", ""),
                    row.get("bundle_child_systems", ""),
                    row.get("bundle_estimated_child_value_total") or None,
                    row.get("bundle_price_delta_vs_children") or None,
                    row.get("bundle_price_delta_pct_vs_children") or None,
                    row.get("bundle_decomposition_confidence", ""),
                    row.get("bundle_decomposition_notes", ""),
                    row.get("bundle_child_records_json", ""),
                ),
            )

        conn.commit()
    finally:
        conn.close()

    print(f"Saved {len(item_rows)} item rows to SQLite database {db_path}")

def build_parser_events(parsed_item, parser_quality):
    """
    Builds a compact audit trail for how each row was parsed/enriched.

    This is useful for debugging future parser runs because it explains which
    signals were used instead of only showing the final system/confidence.
    """
    events = []

    def add_event(event):
        if event and event not in events:
            events.append(event)

    system = parsed_item.get("system", "").strip()
    system_source = parsed_item.get("system_source", "").strip()
    system_confidence = parsed_item.get("system_confidence", "").strip()
    price_position = parsed_item.get("price_position", "").strip()
    table_parse_strategy = parsed_item.get("table_parse_strategy", "").strip()
    table_header_context = parsed_item.get("table_header_context", "").strip()
    table_platform_context = parsed_item.get("table_platform_context", "").strip()
    table_context_source = parsed_item.get("table_context_source", "").strip()
    table_category = parsed_item.get("table_category", "").strip()
    table_condition = parsed_item.get("table_condition", "").strip()
    section_context = parsed_item.get("section_context", "").strip()
    matched_platform_alias = parsed_item.get("matched_platform_alias", "").strip()
    possible_systems = parsed_item.get("possible_systems", "").strip()
    condition_normalized = parsed_item.get("condition_normalized", "").strip()
    completeness_normalized = parsed_item.get("completeness_normalized", "").strip()
    edition_normalized = parsed_item.get("edition_normalized", "").strip()
    canonical_product_id = parsed_item.get("canonical_product_id", "").strip()
    canonical_title = parsed_item.get("canonical_title", "").strip()
    canonical_match_confidence = parsed_item.get("canonical_match_confidence", "").strip()
    item_type = parsed_item.get("item_type", "").strip()
    collectible_category = parsed_item.get("collectible_category", "").strip()

    if price_position == "table":
        add_event("parsed_markdown_table_row")
    elif price_position == "first":
        add_event("parsed_price_first_line")
    elif price_position == "last":
        add_event("parsed_item_first_line")

    if table_parse_strategy:
        add_event(f"table_strategy_{table_parse_strategy}")

    if table_header_context:
        add_event("used_table_header_context")

    if table_platform_context:
        add_event("used_table_platform_context")

    if table_context_source:
        add_event(f"table_context_source_{table_context_source}")

    if table_category:
        add_event("table_category_present")

    if table_condition:
        add_event("table_condition_present")

    if condition_normalized:
        add_event("condition_normalized")

    if completeness_normalized:
        add_event("completeness_normalized")

    if edition_normalized:
        add_event("edition_normalized")

    if section_context:
        add_event("section_context_present")

    if canonical_product_id:
        add_event("canonical_product_id_generated")

    if canonical_title:
        add_event("canonical_title_generated")

    if canonical_match_confidence:
        add_event(f"canonical_confidence_{canonical_match_confidence}")

    if item_type:
        add_event(f"item_type_{item_type}")

    if collectible_category:
        add_event(f"collectible_category_{collectible_category}")

    if system_source:
        add_event(f"platform_source_{system_source}")

    if matched_platform_alias:
        add_event("matched_platform_alias_present")

    if possible_systems:
        add_event("possible_systems_present")

    if system:
        add_event("platform_detected")
    elif system_confidence == "ambiguous":
        add_event("ambiguous_platform_context")
    else:
        add_event("missing_platform_context")

    if system_confidence:
        add_event(f"platform_confidence_{system_confidence}")

    parser_confidence = parser_quality.get("parser_confidence", "").strip()
    if parser_confidence:
        add_event(f"parser_confidence_{parser_confidence}")

    warnings = parser_quality.get("parser_warnings", "").strip()
    if warnings:
        for warning in [item.strip() for item in warnings.split(";") if item.strip()]:
            add_event(f"warning_{warning}")

    flags = parser_quality.get("parser_flags", "").strip()
    if flags:
        for flag in [item.strip() for item in flags.split(";") if item.strip()]:
            add_event(f"flag_{flag}")

    return "; ".join(events)

def parse_items_from_post(post, parsed_title):
    body_lines = split_body_lines(post.selftext)
    body_lines = merge_multiline_price_entries(body_lines)

    item_rows = []
    failed_lines = []
    ignored_price_lines = []
    current_section_context = ""
    current_table_header_context = ""
    current_table_platform_context = ""
    current_table_context_source = ""

    created_utc = datetime.fromtimestamp(
        post.created_utc,
        tz=timezone.utc
    ).isoformat()

    seller = str(post.author) if post.author else "[deleted]"
    url = f"https://reddit.com{post.permalink}"

    for line_index, line in enumerate(body_lines):
        # Reset table context when the post moves into a clearly unrelated block.
        # Section context is intentionally preserved unless the line is a known
        # reset header, because normal item lines may still inherit section headers.
        if is_table_context_reset_line(line) and not looks_like_markdown_table_row(line):
            current_table_header_context = ""
            current_table_platform_context = ""
            current_table_context_source = ""

        if not is_price_line(line):
            if is_section_context_reset_header(line):
                current_section_context = ""
                current_table_header_context = ""
                current_table_platform_context = ""
                current_table_context_source = ""
                continue

            if looks_like_non_price_table_header(line):
                current_table_header_context = format_table_header_context(line)
                detected_table_platform, table_context_source = detect_table_header_platform_context(line)

                if detected_table_platform:
                    current_table_platform_context = detected_table_platform
                    current_table_context_source = table_context_source
                    current_section_context = detected_table_platform

                continue

            detected_section = detect_section_platform_header(line)

            if detected_section:
                current_section_context = detected_section
                current_table_header_context = ""
                current_table_platform_context = detected_section
                current_table_context_source = "section_context"
            elif current_table_header_context or current_table_platform_context:
                # A normal non-table line between a header/table and future prices
                # usually means the markdown table block has ended.
                current_table_header_context = ""
                current_table_platform_context = ""
                current_table_context_source = ""

            continue

        parsed = extract_price_data(line, current_table_header_context, current_table_platform_context)

        if parsed:
            platform_data = detect_platform(
                item_name=parsed["item_name"],
                raw_line=line,
                title_have=parsed_title.get("have", ""),
                table_category=parsed.get("table_category", ""),
                section_context=current_section_context,
                table_platform_context=current_table_platform_context,
            )

            parsed_with_context = {
                **parsed,
                **platform_data,
                "section_context": current_section_context,
                "table_header_context": current_table_header_context,
                "table_platform_context": current_table_platform_context,
                "table_context_source": current_table_context_source,
                "raw_line": line,
                "line_index": line_index,
            }

            normalized_metadata = normalize_item_metadata(
                item_name=parsed.get("item_name", ""),
                raw_line=line,
                table_condition=parsed.get("table_condition", ""),
                table_category=parsed.get("table_category", ""),
            )

            item_type_data = classify_item_type(
                item_name=parsed.get("item_name", ""),
                raw_line=line,
                table_condition=parsed.get("table_condition", ""),
                table_category=parsed.get("table_category", ""),
            )

            parsed_with_context = {
                **parsed_with_context,
                **normalized_metadata,
                **item_type_data,
            }

            canonical_product_data = build_canonical_product_data(parsed_with_context)

            parsed_with_context = {
                **parsed_with_context,
                **canonical_product_data,
            }

            parser_quality = analyze_parser_quality(parsed_with_context)
            parser_events = build_parser_events(parsed_with_context, parser_quality)

            item_rows.append({
                "post_id": post.id,
                "title": post.title,
                "region": parsed_title["region"],
                "have": parsed_title["have"],
                "want": parsed_title["want"],
                "title_parse_ok": parsed_title["title_parse_ok"],
                "seller": seller,
                "created_utc": created_utc,
                "url": url,
                "score": post.score,
                "num_comments": post.num_comments,

                "item_name": parsed["item_name"],
                "price": parsed["price"],
                "price_position": parsed["price_position"],

                "canonical_product_id": canonical_product_data["canonical_product_id"],
                "canonical_title": canonical_product_data["canonical_title"],
                "canonical_platform_scope": canonical_product_data["canonical_platform_scope"],
                "canonical_match_confidence": canonical_product_data["canonical_match_confidence"],
                "canonical_match_source": canonical_product_data["canonical_match_source"],

                "system": platform_data["system"],
                "system_slug": platform_data["system_slug"],
                "system_confidence": platform_data["system_confidence"],
                "system_source": platform_data["system_source"],
                "matched_platform_alias": platform_data["matched_platform_alias"],
                "possible_systems": platform_data.get("possible_systems", ""),
                "section_context": current_section_context,

                "table_category": parsed.get("table_category", ""),
                "table_condition": parsed.get("table_condition", ""),
                "condition_normalized": normalized_metadata["condition_normalized"],
                "completeness_normalized": normalized_metadata["completeness_normalized"],
                "edition_normalized": normalized_metadata["edition_normalized"],
                "condition_match": normalized_metadata["condition_match"],
                "completeness_match": normalized_metadata["completeness_match"],
                "edition_match": normalized_metadata["edition_match"],
                "item_type": parsed_with_context.get("item_type", ""),
                "item_type_match": parsed_with_context.get("item_type_match", ""),
                "collectible_category": parsed_with_context.get("collectible_category", ""),
                "collectible_match": parsed_with_context.get("collectible_match", ""),
                "table_columns": parsed.get("table_columns", ""),
                "table_platform": parsed.get("table_platform", ""),
                "table_parse_strategy": parsed.get("table_parse_strategy", ""),
                "table_header_context": parsed.get("table_header_context", current_table_header_context),
                "table_platform_context": parsed.get("table_platform_context", current_table_platform_context),
                "table_context_source": parsed.get("table_context_source", current_table_context_source),

                "parser_confidence": parser_quality["parser_confidence"],
                "parser_warnings": parser_quality["parser_warnings"],
                "parser_flags": parser_quality["parser_flags"],
                "parser_score": parser_quality["parser_score"],
                "parser_events": parser_events,

                "raw_line": line,
                "line_index": line_index,
            })

        elif is_non_item_price_line(line):
            ignored_price_lines.append(line)
        else:
            failed_lines.append(line)

    return item_rows, ignored_price_lines, failed_lines


def fetch_recent_items(reddit):
    subreddit = reddit.subreddit(SUBREDDIT)
    all_item_rows = []

    total_posts = 0
    parsed_titles = 0
    total_items = 0
    total_table_items = 0
    total_ignored = 0
    total_failed = 0

    for post in subreddit.new(limit=POST_LIMIT):
        total_posts += 1

        parsed_title = parse_title(post.title)

        if parsed_title["title_parse_ok"]:
            parsed_titles += 1

        item_rows, ignored_price_lines, failed_lines = parse_items_from_post(
            post,
            parsed_title
        )

        all_item_rows.extend(item_rows)

        total_items += len(item_rows)
        total_table_items += sum(
            1 for item in item_rows
            if item["price_position"] == "table"
        )
        total_ignored += len(ignored_price_lines)
        total_failed += len(failed_lines)

        print("\nPOST:")
        print(post.title)
        print("=" * 60)

        print("\nPARSED ITEM ROWS:")
        for item in item_rows:
            print({
                "item_name": item["item_name"],
                "price": item["price"],
                "canonical_product_id": item.get("canonical_product_id", ""),
                "canonical_title": item.get("canonical_title", ""),
                "canonical_match_confidence": item.get("canonical_match_confidence", ""),
                "system": item["system"],
                "system_slug": item["system_slug"],
                "system_confidence": item["system_confidence"],
                "system_source": item["system_source"],
                "matched_platform_alias": item["matched_platform_alias"],
                "possible_systems": item.get("possible_systems", ""),
                "section_context": item.get("section_context", ""),
                "price_position": item["price_position"],
                "table_category": item["table_category"],
                "table_condition": item["table_condition"],
                "condition_normalized": item.get("condition_normalized", ""),
                "completeness_normalized": item.get("completeness_normalized", ""),
                "edition_normalized": item.get("edition_normalized", ""),
                "table_platform": item.get("table_platform", ""),
                "table_parse_strategy": item.get("table_parse_strategy", ""),
                "table_header_context": item.get("table_header_context", ""),
                "table_platform_context": item.get("table_platform_context", ""),
                "table_context_source": item.get("table_context_source", ""),
                "parser_confidence": item["parser_confidence"],
                "parser_warnings": item["parser_warnings"],
                "parser_flags": item["parser_flags"],
                "parser_score": item["parser_score"],
                "parser_events": item.get("parser_events", ""),
                "seller": item["seller"],
                "raw_line": item["raw_line"],
            })

        print("\nIGNORED PRICE LINES:")
        for line in ignored_price_lines:
            print(line)

        print("\nFAILED PRICE LINES:")
        for line in failed_lines:
            print(line)

        print("\nPOST PARSE STATS:")
        print(f"Parsed items: {len(item_rows)}")
        print(
            "Parsed table items: "
            f"{sum(1 for item in item_rows if item['price_position'] == 'table')}"
        )
        print(f"Ignored price lines: {len(ignored_price_lines)}")
        print(f"Failed price lines: {len(failed_lines)}")
        print("=" * 60)

    print("\nOVERALL STATS:")
    print(f"Posts scanned: {total_posts}")
    print(f"Titles parsed successfully: {parsed_titles}/{total_posts}")
    print(f"Total item rows created: {total_items}")
    print(f"Total table item rows created: {total_table_items}")
    print(f"Total ignored price lines: {total_ignored}")
    print(f"Total failed price lines: {total_failed}")

    return all_item_rows


def save_items_to_csv(item_rows):
    if not item_rows:
        print("No item rows found.")
        return

    fieldnames = item_rows[0].keys()

    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(item_rows)

    print(f"Saved {len(item_rows)} item rows to {OUTPUT_FILE}")


def write_rows_to_csv(filename, rows, fieldnames):
    """
    Writes a focused review/export CSV while preserving the same schema as the
    main output file. Empty files are still created with headers so downstream
    workflows can rely on their presence.
    """
    with open(filename, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Saved {len(rows)} rows to {filename}")


def parse_float_or_none(value):
    if value in (None, ""):
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def parse_int_or_zero(value):
    if value in (None, ""):
        return 0

    try:
        return int(float(value))
    except (TypeError, ValueError):
        return 0




def count_rows_by_field(item_rows, field):
    counts = {}

    for row in item_rows:
        value = str(row.get(field, "")).strip() or "[blank]"
        counts[value] = counts.get(value, 0) + 1

    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


def build_run_summary(item_rows):
    """
    Builds a compact health snapshot for each scraper run.

    This is useful once the parser is mostly stable because it lets you quickly
    see whether a run produced new parser debt, platform unknowns, conflict rows,
    or historical deal candidates without opening every CSV manually.
    """
    summary = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_rows": len(item_rows),
        "parser_confidence_counts": count_rows_by_field(item_rows, "parser_confidence"),
        "system_confidence_counts": count_rows_by_field(item_rows, "system_confidence"),
        "system_source_counts": count_rows_by_field(item_rows, "system_source"),
        "price_position_counts": count_rows_by_field(item_rows, "price_position"),
        "item_type_counts": count_rows_by_field(item_rows, "item_type"),
        "collectible_category_counts": count_rows_by_field(item_rows, "collectible_category"),
        "rows_needing_parser_review": 0,
        "unknown_platform_rows": 0,
        "ambiguous_rows": 0,
        "true_ambiguous_rows": 0,
        "context_conflict_rows": 0,
        "deal_candidate_rows": 0,
        "high_parser_confidence_pct": 0.0,
        "known_platform_pct": 0.0,
    }

    for row in item_rows:
        parser_confidence = str(row.get("parser_confidence", "")).strip().lower()
        parser_flags = str(row.get("parser_flags", "")).lower()
        system_confidence = str(row.get("system_confidence", "")).strip().lower()
        system_source = str(row.get("system_source", "")).lower()
        possible_systems = str(row.get("possible_systems", "")).strip()

        if (
            parser_confidence != "high"
            or "bad_parse" in parser_flags
            or "likely_non_item" in parser_flags
            or system_confidence == "unknown"
        ):
            summary["rows_needing_parser_review"] += 1

        if system_confidence == "unknown":
            summary["unknown_platform_rows"] += 1

        if system_confidence == "ambiguous" or possible_systems:
            summary["ambiguous_rows"] += 1

            if "conflict_guard" in system_source:
                summary["context_conflict_rows"] += 1
            else:
                summary["true_ambiguous_rows"] += 1

        historical_count = parse_int_or_zero(row.get("historical_price_count"))
        delta_pct = parse_float_or_none(row.get("price_delta_pct_vs_median"))

        if (
            historical_count >= 2
            and delta_pct is not None
            and delta_pct <= -20
            and parser_confidence in {"high", "medium"}
            and system_confidence not in {"unknown", "ambiguous"}
        ):
            summary["deal_candidate_rows"] += 1

    if item_rows:
        summary["high_parser_confidence_pct"] = round(
            100 * summary["parser_confidence_counts"].get("high", 0) / len(item_rows),
            2,
        )

        known_platform_count = len(item_rows) - summary["unknown_platform_rows"] - summary["ambiguous_rows"]
        summary["known_platform_pct"] = round(
            100 * known_platform_count / len(item_rows),
            2,
        )

    return summary


def save_run_summary(item_rows):
    summary = build_run_summary(item_rows)

    with open(RUN_SUMMARY_JSON_FILE, "w", encoding="utf-8") as file:
        json.dump(summary, file, indent=2, ensure_ascii=False)

    flat_rows = []

    for key, value in summary.items():
        if isinstance(value, dict):
            for sub_key, sub_value in value.items():
                flat_rows.append({
                    "metric": key,
                    "value": sub_key,
                    "count": sub_value,
                })
        else:
            flat_rows.append({
                "metric": key,
                "value": value,
                "count": "",
            })

    with open(RUN_SUMMARY_CSV_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["metric", "value", "count"])
        writer.writeheader()
        writer.writerows(flat_rows)

    print(f"Saved run summary to {RUN_SUMMARY_JSON_FILE}")
    print(f"Saved run summary CSV to {RUN_SUMMARY_CSV_FILE}")
    print(
        "RUN HEALTH: "
        f"{summary['total_rows']} rows | "
        f"{summary['high_parser_confidence_pct']}% high parser confidence | "
        f"{summary['unknown_platform_rows']} unknown | "
        f"{summary['true_ambiguous_rows']} true ambiguous | "
        f"{summary['context_conflict_rows']} context conflicts | "
        f"{summary['deal_candidate_rows']} deal candidates"
    )


def save_review_exports(item_rows):
    """
    Creates focused CSVs for the next improvement loop.

    Main CSV stays complete.
    These helper files make it faster to review:
    - all ambiguous rows
    - true title ambiguity rows
    - likely inherited-context conflicts
    - unknown-platform rows
    - rows that still need parser review
    - rows that look under historical median price
    """
    if not item_rows:
        return

    fieldnames = item_rows[0].keys()

    ambiguous_rows = [
        row for row in item_rows
        if str(row.get("system_confidence", "")).strip().lower() == "ambiguous"
        or str(row.get("possible_systems", "")).strip()
    ]

    platform_conflict_rows = [
        row for row in item_rows
        if "conflict_guard" in str(row.get("system_source", "")).lower()
    ]

    true_ambiguous_rows = [
        row for row in ambiguous_rows
        if "conflict_guard" not in str(row.get("system_source", "")).lower()
    ]

    context_conflict_rows = platform_conflict_rows

    unknown_platform_rows = [
        row for row in item_rows
        if str(row.get("system_confidence", "")).strip().lower() == "unknown"
    ]

    # Keep review_items focused on actual parser/unknown issues. Intentional
    # ambiguity now lives in the ambiguous exports, and context leakage now lives
    # in the conflict exports.
    review_rows = [
        row for row in item_rows
        if str(row.get("parser_confidence", "")).strip().lower() != "high"
        or "bad_parse" in str(row.get("parser_flags", "")).lower()
        or "likely_non_item" in str(row.get("parser_flags", "")).lower()
        or str(row.get("system_confidence", "")).strip().lower() == "unknown"
    ]

    deal_candidate_rows = []

    for row in item_rows:
        historical_count = parse_int_or_zero(row.get("historical_price_count"))
        delta_pct = parse_float_or_none(row.get("price_delta_pct_vs_median"))
        parser_confidence = str(row.get("parser_confidence", "")).strip().lower()
        system_confidence = str(row.get("system_confidence", "")).strip().lower()

        if (
            historical_count >= 2
            and delta_pct is not None
            and delta_pct <= -20
            and parser_confidence in {"high", "medium"}
            and system_confidence not in {"unknown", "ambiguous"}
        ):
            deal_candidate_rows.append(row)

    write_rows_to_csv(AMBIGUOUS_OUTPUT_FILE, ambiguous_rows, fieldnames)
    write_rows_to_csv(TRUE_AMBIGUOUS_OUTPUT_FILE, true_ambiguous_rows, fieldnames)
    write_rows_to_csv(CONTEXT_CONFLICT_OUTPUT_FILE, context_conflict_rows, fieldnames)
    merch_collectible_rows = [
        row for row in item_rows
        if str(row.get("item_type", "")).strip().lower() in NON_PLATFORM_ITEM_TYPES
        or str(row.get("collectible_category", "")).strip()
    ]

    item_type_review_rows = [
        row for row in item_rows
        if not str(row.get("item_type", "")).strip()
        or str(row.get("item_type_match", "")).strip() == "default_game_assumption"
        and str(row.get("system_confidence", "")).strip().lower() in {"unknown", "low"}
    ]

    write_rows_to_csv(UNKNOWN_PLATFORM_OUTPUT_FILE, unknown_platform_rows, fieldnames)
    write_rows_to_csv(REVIEW_OUTPUT_FILE, review_rows, fieldnames)
    bundle_decomposition_rows = [
        row for row in item_rows
        if row.get("bundle_export_eligible")
    ]

    write_rows_to_csv(ITEM_TYPE_REVIEW_OUTPUT_FILE, item_type_review_rows, fieldnames)
    write_rows_to_csv(MERCH_COLLECTIBLES_OUTPUT_FILE, merch_collectible_rows, fieldnames)
    write_rows_to_csv(BUNDLE_DECOMPOSITION_OUTPUT_FILE, bundle_decomposition_rows, fieldnames)
    write_rows_to_csv(DEAL_CANDIDATES_OUTPUT_FILE, deal_candidate_rows, fieldnames)
    write_rows_to_csv(PLATFORM_CONFLICT_OUTPUT_FILE, platform_conflict_rows, fieldnames)


def main():
    reddit = get_reddit_client()
    item_rows = fetch_recent_items(reddit)
    item_rows = enrich_rows_with_historical_data(item_rows)
    item_rows = enrich_rows_with_bundle_decomposition(item_rows)
    save_items_to_csv(item_rows)
    save_review_exports(item_rows)
    save_items_to_sqlite(item_rows)


if __name__ == "__main__":
    main()
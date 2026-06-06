#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate per-language profanityphrase Django fixtures from open-source word lists."""

import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LANGUAGE_FIXTURE = ROOT / "src" / "languages" / "fixtures" / "languages" / "language.json"
OUTPUT_DIR = ROOT / "src" / "dictionaries" / "fixtures" / "dictionaries" / "profanity"
CACHE_DIR = Path(__file__).resolve().parent / ".profanity_cache"

START_PK = 806
PHRASE_LIMIT = 100
MAX_PHRASE_LEN = 50
TARGET_COUNT = 100

WASH_URL = "https://raw.githubusercontent.com/thisandagain/washyourmouthoutwithsoap/develop/data/build.json"
LDNOOBW_V1_URL = "https://raw.githubusercontent.com/LDNOOBW/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words/master/{code}"
LDNOOBW_V2_URL = "https://raw.githubusercontent.com/LDNOOBWV2/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words_V2/master/data/{code}.txt"
CSV_URL = "https://raw.githubusercontent.com/4troDev/profanity.csv/main/{filename}"
SUNBIRD_URL = "https://raw.githubusercontent.com/Sunbird-ALL/all-multilingual-profanity-filter/main/Badwords/badWords.json"
INDIAN_URL = "https://raw.githubusercontent.com/code-bhai/indian_swear_words/main/langugaes/{filename}"
HEBREW_GIST_URL = "https://gist.githubusercontent.com/Nimrod007/858064f4cf7e0d6f77c2/raw/HebrewSwear"

WASH_LOCALE_OVERRIDES = {
    "pb": "pt",
}

LDNOOBW_V1_OVERRIDES = {
    "pb": "pt",
    "nb": "no",
    "tl": "fil",
    "zt": "zh",
    "yue": "zh",
}

LDNOOBW_V2_OVERRIDES = {
    "pb": "pt",
    "nb": "no",
    "tl": "fil",
    "he": "yid",
    "zt": "zh",
    "yue": "zh",
}

CSV_FILES = {
    "ar": "Arabic.csv",
    "bn": "Bengali.csv",
    "zh": "Chinese_Mandarin.csv",
    "ur": "Urdu.csv",
    "fr": "French.csv",
    "de": "German.csv",
    "hi": "Hindi.csv",
    "ja": "Japanese.csv",
    "pt": "Portuguese.csv",
    "ru": "Russian.csv",
    "es": "Spanish.csv",
}

SUNBIRD_KEYS = {
    "gu": "gu",
    "hi": "hi",
}

INDIAN_FILES = {
    "bn": "bengali.txt",
    "gu": "gujrati.txt",
    "pa": "punjabi.txt",
    "ur": "urdu.txt",
}

IBW_FILES = {
    "bn": ["bangali.csv", "bangla.csv"],
    "gu": ["gujrati.csv"],
    "pa": ["punjabji.csv", "punjabji2.csv"],
    "ur": ["urdu.csv"],
}

IBW_URL = "https://raw.githubusercontent.com/viveks-codes/IBW-Dataset/master/_data/Languages/{filename}"

SUPPLEMENTAL_WASH_LOCALES = {
    "ky": ["uz", "ru"],
}

KYRGYZ_TERMS = [
    "am", "aram siydik", "eneng sigeyin", "enengdi sigeyin", "jindi", "jogol",
    "kanchyk", "kotok", "kotok ali", "kotok bash", "kotok cholpon", "kotok kumsa",
    "kumsa", "osurak", "sigil", "sigilgile", "tashak", "бля", "сука", "сиги",
    "сиге", "коток", "кот", "жинди", "канчык", "ташак", "ам", "арам",
]


def fetch_text(url):
    cache_path = CACHE_DIR / re.sub(r"[^\w.-]", "_", url)
    if cache_path.exists():
        return cache_path.read_text(encoding="utf-8")
    try:
        with urllib.request.urlopen(url, timeout=60) as response:
            data = response.read().decode("utf-8")
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"  WARN: fetch failed {url}: {exc}", file=sys.stderr)
        return None
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(data, encoding="utf-8")
    return data


def fetch_json(url):
    text = fetch_text(url)
    if text is None:
        return None
    return json.loads(text)


def normalize_phrase(phrase):
    phrase = phrase.strip().lower()
    phrase = re.sub(r"\s+", " ", phrase)
    return phrase


def is_valid_phrase(phrase):
    if not phrase:
        return False
    if len(phrase) > MAX_PHRASE_LEN:
        return False
    if phrase in {"...", "http", "game", "pk", "xxx"}:
        return False
    return True


def add_phrases(phrases, seen, items):
    for raw in items:
        if isinstance(raw, dict):
            raw = raw.get("match") or raw.get("phrase") or ""
        phrase = normalize_phrase(str(raw))
        if not is_valid_phrase(phrase):
            continue
        key = phrase.casefold()
        if key in seen:
            continue
        seen.add(key)
        phrases.append(phrase)


def parse_lines(text):
    if not text:
        return []
    lines = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if "," in line:
            parts = [part.strip() for part in line.split(",")]
            first = parts[0].lower()
            if first in {"phrase", "word", "profanity", "english"}:
                continue
            line = parts[0]
        lines.append(line)
    return lines


def load_languages():
    data = json.loads(LANGUAGE_FIXTURE.read_text(encoding="utf-8"))
    languages = []
    for entry in data:
        fields = entry["fields"]
        if fields["language_name"] == "English":
            continue
        languages.append({
            "pk": entry["pk"],
            "name": fields["language_name"],
            "code": fields["language_code"],
        })
    return languages


def collect_phrases(language_code, wash_data, sunbird_data):
    phrases = []
    seen = set()

    wash_locale = WASH_LOCALE_OVERRIDES.get(language_code, language_code)
    if wash_data and wash_locale in wash_data:
        add_phrases(phrases, seen, wash_data[wash_locale])

    for locale in SUPPLEMENTAL_WASH_LOCALES.get(language_code, []):
        if wash_data and locale in wash_data:
            add_phrases(phrases, seen, wash_data[locale])

    v2_code = LDNOOBW_V2_OVERRIDES.get(language_code, language_code)
    v2_text = fetch_text(LDNOOBW_V2_URL.format(code=v2_code))
    add_phrases(phrases, seen, parse_lines(v2_text))

    v1_code = LDNOOBW_V1_OVERRIDES.get(language_code, language_code)
    v1_text = fetch_text(LDNOOBW_V1_URL.format(code=v1_code))
    add_phrases(phrases, seen, parse_lines(v1_text))

    csv_file = CSV_FILES.get(language_code)
    if csv_file:
        csv_text = fetch_text(CSV_URL.format(filename=csv_file))
        add_phrases(phrases, seen, parse_lines(csv_text))

    sunbird_key = SUNBIRD_KEYS.get(language_code)
    if sunbird_data and sunbird_key and sunbird_key in sunbird_data:
        add_phrases(phrases, seen, sunbird_data[sunbird_key])

    indian_file = INDIAN_FILES.get(language_code)
    if indian_file:
        indian_text = fetch_text(INDIAN_URL.format(filename=indian_file))
        add_phrases(phrases, seen, parse_lines(indian_text))

    for ibw_file in IBW_FILES.get(language_code, []):
        ibw_text = fetch_text(IBW_URL.format(filename=ibw_file))
        add_phrases(phrases, seen, parse_lines(ibw_text))

    if language_code == "he":
        hebrew_text = fetch_text(HEBREW_GIST_URL)
        add_phrases(phrases, seen, parse_lines(hebrew_text))

    if language_code == "ky":
        add_phrases(phrases, seen, KYRGYZ_TERMS)

    return phrases[:TARGET_COUNT]


def build_fixture_records(phrases, language_pk, start_pk):
    records = []
    pk = start_pk
    for phrase in phrases:
        records.append({
            "model": "dictionaries.profanityphrase",
            "pk": pk,
            "fields": {
                "phrase": phrase,
                "language": language_pk,
            },
        })
        pk += 1
    return records, pk


def write_fixture(path, records):
    path.write_text(
        json.dumps(records, ensure_ascii=False, separators=(", ", ": ")),
        encoding="utf-8",
    )


def main():
    languages = load_languages()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Fetching shared source data...")
    wash_data = fetch_json(WASH_URL)
    sunbird_data = fetch_json(SUNBIRD_URL)

    next_pk = START_PK
    shortfalls = []
    all_pks = []

    for language in languages:
        name = language["name"]
        code = language["code"]
        language_pk = language["pk"]
        filename = f"{name}.json"
        output_path = OUTPUT_DIR / filename

        phrases = collect_phrases(code, wash_data, sunbird_data)
        if len(phrases) < TARGET_COUNT:
            shortfalls.append((name, code, len(phrases)))

        records, next_pk = build_fixture_records(phrases, language_pk, next_pk)
        write_fixture(output_path, records)
        all_pks.extend(record["pk"] for record in records)
        print(f"  {filename}: {len(records)} phrases (language pk {language_pk}, pk {records[0]['pk']}-{records[-1]['pk']})")

    expected_end = START_PK + (len(languages) * TARGET_COUNT) - 1
    if len(set(all_pks)) != len(all_pks):
        raise SystemExit("ERROR: duplicate pk values detected")
    if all_pks and (min(all_pks) != START_PK or max(all_pks) != next_pk - 1):
        raise SystemExit(f"ERROR: pk range mismatch ({min(all_pks)}-{max(all_pks)}, expected end {expected_end})")

    print(f"\nGenerated {len(languages)} files in {OUTPUT_DIR}")
    print(f"PK range: {START_PK}-{next_pk - 1} ({len(all_pks)} records)")

    if shortfalls:
        print("\nLanguages with fewer than 100 phrases:")
        for name, code, count in shortfalls:
            print(f"  - {name} ({code}): {count}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

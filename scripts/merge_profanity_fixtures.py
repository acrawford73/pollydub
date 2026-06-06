#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Merge per-language profanity fixtures into profanityphrase.json with PKs from 1."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MAIN_FIXTURE = ROOT / "src" / "dictionaries" / "fixtures" / "dictionaries" / "profanityphrase.json"
PROFANITY_DIR = ROOT / "src" / "dictionaries" / "fixtures" / "dictionaries" / "profanity"
LANGUAGE_FIXTURE = ROOT / "src" / "languages" / "fixtures" / "languages" / "language.json"


def main():
    languages = json.loads(LANGUAGE_FIXTURE.read_text(encoding="utf-8"))
    language_order = {entry["fields"]["language_name"]: entry["pk"] for entry in languages}

    existing = json.loads(MAIN_FIXTURE.read_text(encoding="utf-8"))
    english = [item for item in existing if item["fields"]["language"] == 1]
    other_existing = [item for item in existing if item["fields"]["language"] != 1]
    if other_existing:
        print(f"WARN: {len(other_existing)} non-English records in profanityphrase.json")

    per_language = []
    for path in sorted(PROFANITY_DIR.glob("*.json"), key=lambda p: language_order.get(p.stem, 9999)):
        data = json.loads(path.read_text(encoding="utf-8"))
        per_language.extend(data)
        language_pk = data[0]["fields"]["language"] if data else "n/a"
        print(f"  {path.name}: {len(data)} records (language pk {language_pk})")

    merged_fields = english + per_language
    merged = []
    for pk, item in enumerate(merged_fields, start=1):
        merged.append({
            "model": "dictionaries.profanityphrase",
            "pk": pk,
            "fields": item["fields"],
        })

    MAIN_FIXTURE.write_text(
        json.dumps(merged, ensure_ascii=False, separators=(", ", ": ")),
        encoding="utf-8",
    )

    pks = [item["pk"] for item in merged]
    print(f"\nEnglish records: {len(english)}")
    print(f"Per-language records: {len(per_language)}")
    print(f"Total merged: {len(merged)}")
    print(f"PK range: {min(pks)}-{max(pks)}")
    print(f"Unique PKs: {len(set(pks)) == len(pks)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

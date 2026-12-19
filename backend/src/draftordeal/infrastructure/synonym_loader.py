from __future__ import annotations

import json
from pathlib import Path


def load_synonym_map(path_str: str) -> dict[str, str]:
    path = Path(path_str)
    if not path.exists():
        raise FileNotFoundError(f"Synonym file not found: {path}")

    raw_data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(raw_data, dict):
        raise ValueError("Synonym JSON root must be an object mapping aliases to canonical terms.")

    normalized_map: dict[str, str] = {}
    for alias, canonical in raw_data.items():
        if not isinstance(alias, str) or not isinstance(canonical, str):
            continue
        clean_alias = alias.strip().lower()
        clean_canonical = canonical.strip().lower()
        if clean_alias and clean_canonical:
            normalized_map[clean_alias] = clean_canonical

    return normalized_map


def resolve_synonym(token: str, synonym_map: dict[str, str] | None) -> str:
    cleaned = token.strip().lower()
    if not cleaned or not synonym_map:
        return cleaned
    return synonym_map.get(cleaned, cleaned)

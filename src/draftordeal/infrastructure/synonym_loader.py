from __future__ import annotations

import json
from pathlib import Path

def _normalize_term(term: str) -> str:
    return " ".join(term.strip().lower().split())

def load_synonym_map(synonyms_path: str | Path) -> dict[str, str]:
    path = Path(synonyms_path)
    if not path.exists():
        raise FileNotFoundError(f"Synonyms file not found: {path}")
    
    raw_data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw_data, dict):
        raise ValueError("Synonyms JSON root must be a JSON object mapping canonical terms to list")
    
    synonym_to_canonical: dict[str, str] = {}
    
    for canonical_raw, aliases in raw_data.items():
        if not isinstance(canonical_raw, str):
            raise ValueError("Canonical synonym keys must be strings.")
        canonical = _normalize_term(canonical_raw)
        if not canonical:
            continue
        if not isinstance(aliases, list):
            raise ValueError(f"Aliases for '{canonical_raw}' must be a list.")
        
        synonym_to_canonical[canonical] = canonical
        
        for alias in aliases:
            if not isinstance(alias, str):
                raise ValueError(f"Alias in '{canonical_raw}' must be a string.")
            normalized_alias = _normalize_term(alias)
            if normalized_alias:
                synonym_to_canonical[normalized_alias] = canonical
    
    return synonym_to_canonical

def resolve_synonym(term: str, synonym_map: dict[str, str]) -> str:
    normalized = _normalize_term(term)
    if not normalized:
        return ""

    return synonym_map.get(normalized, normalized)


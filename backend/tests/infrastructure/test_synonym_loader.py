from __future__ import annotations

import json
from pathlib import Path

import pytest

from draftordeal.infrastructure.synonym_loader import load_synonym_map, resolve_synonym

def test_load_synonym_map_normalizes_canonical_and_aliases(tmp_path: Path) -> None:
    syn_file = tmp_path / "synonyms.json"
    syn_file.write_text(
        json.dumps(
            {
                "Python": ["py", "  Python 3  "],
                "PostgreSQL": ["postgres", "pg"],
            }
        ),
        encoding="utf-8",
    )
    
    syn_map = load_synonym_map(syn_file)
    
    assert syn_map["python"] == "python"
    assert syn_map["py"] == "python"
    assert syn_map["python 3"] == "python"
    assert syn_map["postgres"] == "postgresql"
    
def test_resolve_synonym_falls_back_to_normalized_term() -> None:
    syn_map = {"python": "python", "py": "python"}

    assert resolve_synonym("  PY  ", syn_map) == "python"
    assert resolve_synonym("  FastAPI  ", syn_map) == "fastapi"
    assert resolve_synonym("   ", syn_map) == ""


def test_load_synonym_map_raises_when_missing(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_synonym_map(tmp_path / "missing_synonyms.json")
    
    
  
    
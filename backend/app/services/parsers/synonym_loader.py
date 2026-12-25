"""Loader for versioned YAML/JSON parser synonym dictionaries."""
from pathlib import Path
from typing import Any, Dict, Optional

import yaml
from sqlalchemy.orm import Session

CONFIGS_DIR = Path(__file__).resolve().parent / "configs"


def normalize_test_name(name: str) -> str:
    return " ".join(name.strip().lower().replace(".", "").replace(":", "").split())


def load_yaml_config(config_filename: str) -> Dict[str, Any]:
    path = CONFIGS_DIR / config_filename
    with path.open("r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def build_synonym_map(
    config: Dict[str, Any],
    db: Optional[Session] = None,
) -> Dict[str, str]:
    """Build normalized synonym -> canonical_name lookup map.
    Combines versioned YAML defaults with any Admin-managed DB overrides.
    """
    mapping: Dict[str, str] = {}
    for test in config.get("tests", []):
        canonical = test["canonical_name"]
        mapping[normalize_test_name(canonical)] = canonical
        mapping[normalize_test_name(test.get("display_name", canonical))] = canonical
        for syn in test.get("synonyms", []):
            mapping[normalize_test_name(syn)] = canonical

    if db is not None:
        from app.db.models import CanonicalTest, ReportType, TestSynonym

        report_code = config.get("report_type")
        rt = db.query(ReportType).filter(ReportType.code == report_code).first()
        if rt:
            cts = db.query(CanonicalTest).filter(CanonicalTest.report_type_id == rt.id).all()
            for ct in cts:
                mapping[normalize_test_name(ct.canonical_name)] = ct.canonical_name
                syns = (
                    db.query(TestSynonym)
                    .filter(TestSynonym.canonical_test_id == ct.id)
                    .all()
                )
                for s in syns:
                    mapping[s.synonym_normalized] = ct.canonical_name
    return mapping

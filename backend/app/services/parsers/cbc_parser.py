"""CBC (Complete Blood Count) parser plugin."""
from typing import Optional
from sqlalchemy.orm import Session

from app.services.parsers.base import ConfigDrivenReportParser
from app.services.parsers.synonym_loader import build_synonym_map, load_yaml_config


class CBCParser(ConfigDrivenReportParser):
    def __init__(self, db: Optional[Session] = None) -> None:
        config = load_yaml_config("cbc.yaml")
        super().__init__(config=config, synonym_map=build_synonym_map(config, db=db))

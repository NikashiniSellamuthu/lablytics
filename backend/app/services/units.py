"""Unit preservation and explicit, tested conversion helpers.

Never silently assume or fabricate unit conversions.
Always store the exact printed unit; only convert when an explicit rule exists.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from app.services.parsers.synonym_loader import load_yaml_config


@dataclass(frozen=True)
class ConversionRule:
    canonical_name: Optional[str]
    from_unit: str
    to_unit: str
    multiplier: float
    offset: float = 0.0


def normalize_unit_symbol(unit: Optional[str]) -> str:
    if not unit:
        return ""
    return (
        unit.strip()
        .replace("μ", "u")
        .replace("µ", "u")
        .replace(" ", "")
        .lower()
    )


def load_conversion_rules() -> List[ConversionRule]:
    data = load_yaml_config("unit_conversions.yaml")
    rules: List[ConversionRule] = []
    for item in data.get("conversions", []):
        rules.append(
            ConversionRule(
                canonical_name=item.get("canonical_name"),
                from_unit=item["from_unit"],
                to_unit=item["to_unit"],
                multiplier=float(item["multiplier"]),
                offset=float(item.get("offset", 0.0)),
            )
        )
    return rules


def convert_value(
    value: float,
    from_unit: Optional[str],
    to_unit: Optional[str],
    canonical_name: Optional[str] = None,
    rules: Optional[List[ConversionRule]] = None,
) -> Tuple[Optional[float], bool, bool]:
    """Convert value from `from_unit` to `to_unit` using explicit rules only.

    Returns (converted_value_or_none, was_converted, is_unit_mismatch).
    """
    src = normalize_unit_symbol(from_unit)
    dst = normalize_unit_symbol(to_unit)

    if not src or not dst:
        return None, False, True
    if src == dst:
        return value, False, False

    rule_list = rules if rules is not None else load_conversion_rules()
    # Prefer analyte-specific rule over generic rule.
    best_generic: Optional[ConversionRule] = None
    for rule in rule_list:
        if normalize_unit_symbol(rule.from_unit) == src and normalize_unit_symbol(rule.to_unit) == dst:
            if rule.canonical_name and canonical_name and rule.canonical_name == canonical_name:
                return round(value * rule.multiplier + rule.offset, 4), True, False
            if rule.canonical_name is None:
                best_generic = rule

    if best_generic is not None:
        return round(value * best_generic.multiplier + best_generic.offset, 4), True, False

    # No explicit conversion exists -> flag UNIT_MISMATCH.
    return None, False, True

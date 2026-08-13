"""Attribute serialization helpers for Open-Meteo Solar Forecast."""

from datetime import date, datetime
from typing import Mapping


def serialize_periods_for_date(
    periods: Mapping[datetime, int | float], target_date: date
) -> dict[str, int | float]:
    """Serialize forecast periods for one local date with aware ISO keys."""
    return {
        interval_start.isoformat(): value
        for interval_start, value in periods.items()
        if interval_start.date() == target_date
    }

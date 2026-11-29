"""Ingest and parse alert/incident data from CSV and JSON files."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from soc_metrics.models import (
    Alert,
    AlertStatus,
    Incident,
    IncidentStatus,
    Severity,
)

# Supported timestamp formats for parsing
TIMESTAMP_FORMATS: list[str] = [
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%SZ",
    "%Y-%m-%d %H:%M:%S.%f",
    "%Y-%m-%dT%H:%M:%S.%f",
    "%m/%d/%Y %H:%M:%S",
    "%m/%d/%Y %H:%M",
]


def parse_timestamp(value: str) -> datetime:
    """Parse a timestamp string into a datetime object.

    Tries multiple common formats.

    Args:
        value: Timestamp string to parse.

    Returns:
        Parsed datetime object.

    Raises:
        ValueError: If the timestamp cannot be parsed.
    """
    value = value.strip()
    for fmt in TIMESTAMP_FORMATS:
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise ValueError(f"Unable to parse timestamp: {value!r}")


def _normalize_severity(value: str) -> Severity:
    """Normalize a severity string to the Severity enum."""
    return Severity(value.strip().lower())


def _normalize_alert_status(value: str) -> AlertStatus:
    """Normalize an alert status string to the AlertStatus enum."""
    return AlertStatus(value.strip().lower())


def _normalize_incident_status(value: str) -> IncidentStatus:
    """Normalize an incident status string to the IncidentStatus enum."""
    return IncidentStatus(value.strip().lower())


def _parse_alert_dict(data: dict[str, Any]) -> Alert:
    """Convert a raw dictionary into an Alert dataclass."""
    return Alert(
        alert_id=str(data["alert_id"]).strip(),
        timestamp=parse_timestamp(str(data["timestamp"])),
        source=str(data["source"]).strip(),
        severity=_normalize_severity(str(data["severity"])),
        title=str(data["title"]).strip(),
        status=_normalize_alert_status(str(data["status"])),
        analyst=str(data["analyst"]).strip(),
        event_time=parse_timestamp(str(data["event_time"])),
    )


def _parse_incident_dict(data: dict[str, Any]) -> Incident:
    """Convert a raw dictionary into an Incident dataclass."""
    alert_ids_raw = str(data.get("alert_ids", "")).strip()
    alert_ids = [aid.strip() for aid in alert_ids_raw.split(";") if aid.strip()]

    resolved_at_raw = str(data.get("resolved_at", "")).strip()
    resolved_at = parse_timestamp(resolved_at_raw) if resolved_at_raw else None

    return Incident(
        incident_id=str(data["incident_id"]).strip(),
        alert_ids=alert_ids,
        created_at=parse_timestamp(str(data["created_at"])),
        resolved_at=resolved_at,
        severity=_normalize_severity(str(data["severity"])),
        status=_normalize_incident_status(str(data["status"])),
        analyst=str(data["analyst"]).strip(),
        title=str(data["title"]).strip(),
    )


def load_alerts_csv(path: Path) -> list[Alert]:
    """Load alerts from a CSV file.

    Args:
        path: Path to the CSV file.

    Returns:
        List of parsed Alert objects.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If required columns are missing.
    """
    if not path.exists():
        raise FileNotFoundError(f"Alerts CSV file not found: {path}")

    alerts: list[Alert] = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        _validate_alert_columns(reader.fieldnames or [])
        for row in reader:
            alerts.append(_parse_alert_dict(row))

    return alerts


def load_alerts_json(path: Path) -> list[Alert]:
    """Load alerts from a JSON file.

    Args:
        path: Path to the JSON file.

    Returns:
        List of parsed Alert objects.

    Raises:
        FileNotFoundError: If the file does not exist.
    """
    if not path.exists():
        raise FileNotFoundError(f"Alerts JSON file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, dict) and "alerts" in data:
        data = data["alerts"]

    return [_parse_alert_dict(item) for item in data]


def load_incidents_csv(path: Path) -> list[Incident]:
    """Load incidents from a CSV file.

    Args:
        path: Path to the CSV file.

    Returns:
        List of parsed Incident objects.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If required columns are missing.
    """
    if not path.exists():
        raise FileNotFoundError(f"Incidents CSV file not found: {path}")

    incidents: list[Incident] = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        _validate_incident_columns(reader.fieldnames or [])
        for row in reader:
            incidents.append(_parse_incident_dict(row))

    return incidents


def load_incidents_json(path: Path) -> list[Incident]:
    """Load incidents from a JSON file.

    Args:
        path: Path to the JSON file.

    Returns:
        List of parsed Incident objects.

    Raises:
        FileNotFoundError: If the file does not exist.
    """
    if not path.exists():
        raise FileNotFoundError(f"Incidents JSON file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, dict) and "incidents" in data:
        data = data["incidents"]

    return [_parse_incident_dict(item) for item in data]


def load_alerts(path: Path) -> list[Alert]:
    """Load alerts from a CSV or JSON file based on extension.

    Args:
        path: Path to the data file.

    Returns:
        List of parsed Alert objects.

    Raises:
        ValueError: If the file format is not supported.
    """
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return load_alerts_csv(path)
    elif suffix == ".json":
        return load_alerts_json(path)
    else:
        raise ValueError(f"Unsupported file format: {suffix} (use .csv or .json)")


def load_incidents(path: Path) -> list[Incident]:
    """Load incidents from a CSV or JSON file based on extension.

    Args:
        path: Path to the data file.

    Returns:
        List of parsed Incident objects.

    Raises:
        ValueError: If the file format is not supported.
    """
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return load_incidents_csv(path)
    elif suffix == ".json":
        return load_incidents_json(path)
    else:
        raise ValueError(f"Unsupported file format: {suffix} (use .csv or .json)")


def _validate_alert_columns(columns: list[str] | tuple[str, ...]) -> None:
    """Validate that required alert columns are present."""
    required = {"alert_id", "timestamp", "severity", "status", "event_time"}
    present = {c.strip().lower() for c in columns}
    missing = required - present
    if missing:
        raise ValueError(f"Missing required alert columns: {', '.join(sorted(missing))}")


def _validate_incident_columns(columns: list[str] | tuple[str, ...]) -> None:
    """Validate that required incident columns are present."""
    required = {"incident_id", "created_at", "severity", "status"}
    present = {c.strip().lower() for c in columns}
    missing = required - present
    if missing:
        raise ValueError(
            f"Missing required incident columns: {', '.join(sorted(missing))}"
        )

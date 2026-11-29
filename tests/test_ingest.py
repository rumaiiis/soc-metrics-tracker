"""Tests for data ingestion and parsing."""

from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path

import pytest

from soc_metrics.ingest import (
    load_alerts,
    load_alerts_csv,
    load_alerts_json,
    load_incidents,
    load_incidents_csv,
    load_incidents_json,
    parse_timestamp,
)
from soc_metrics.models import AlertStatus, IncidentStatus, Severity


class TestParseTimestamp:
    def test_iso_format(self) -> None:
        result = parse_timestamp("2026-10-15T10:30:00")
        assert result == datetime(2026, 10, 15, 10, 30, 0)

    def test_space_separated_format(self) -> None:
        result = parse_timestamp("2026-10-15 10:30:00")
        assert result == datetime(2026, 10, 15, 10, 30, 0)

    def test_utc_z_format(self) -> None:
        result = parse_timestamp("2026-10-15T10:30:00Z")
        assert result == datetime(2026, 10, 15, 10, 30, 0)

    def test_invalid_raises(self) -> None:
        with pytest.raises(ValueError, match="Unable to parse"):
            parse_timestamp("not-a-date")

    def test_strips_whitespace(self) -> None:
        result = parse_timestamp("  2026-10-15T10:30:00  ")
        assert result == datetime(2026, 10, 15, 10, 30, 0)


class TestLoadAlerts:
    def test_load_alerts_csv(self, tmp_samples: dict) -> None:
        alerts = load_alerts_csv(tmp_samples["alerts"])
        assert len(alerts) == 200
        assert alerts[0].alert_id.startswith("ALT-")
        assert isinstance(alerts[0].severity, Severity)

    def test_load_alerts_json(self, tmp_path: Path) -> None:
        from soc_metrics.sample_data import generate_alerts, write_alerts_json

        alerts_data = generate_alerts(count=10, seed=42)
        json_path = tmp_path / "alerts.json"
        write_alerts_json(alerts_data, json_path)

        alerts = load_alerts_json(json_path)
        assert len(alerts) == 10

    def test_load_alerts_auto_csv(self, tmp_samples: dict) -> None:
        alerts = load_alerts(tmp_samples["alerts"])
        assert len(alerts) == 200

    def test_load_alerts_auto_json(self, tmp_path: Path) -> None:
        from soc_metrics.sample_data import generate_alerts, write_alerts_json

        alerts_data = generate_alerts(count=5, seed=42)
        json_path = tmp_path / "alerts.json"
        write_alerts_json(alerts_data, json_path)

        alerts = load_alerts(json_path)
        assert len(alerts) == 5

    def test_file_not_found(self) -> None:
        with pytest.raises(FileNotFoundError):
            load_alerts_csv(Path("/nonexistent/alerts.csv"))

    def test_unsupported_format(self, tmp_path: Path) -> None:
        txt_file = tmp_path / "alerts.txt"
        txt_file.write_text("data")
        with pytest.raises(ValueError, match="Unsupported"):
            load_alerts(txt_file)

    def test_missing_columns(self, tmp_path: Path) -> None:
        csv_path = tmp_path / "bad_alerts.csv"
        with open(csv_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["id", "name"])
            writer.writerow(["1", "test"])
        with pytest.raises(ValueError, match="Missing required"):
            load_alerts_csv(csv_path)


class TestLoadIncidents:
    def test_load_incidents_csv(self, tmp_samples: dict) -> None:
        incidents = load_incidents_csv(tmp_samples["incidents"])
        assert len(incidents) == 45
        assert incidents[0].incident_id.startswith("INC-")

    def test_load_incidents_json(self, tmp_path: Path) -> None:
        from soc_metrics.sample_data import (
            generate_alerts,
            generate_incidents,
            write_incidents_json,
        )

        alerts_data = generate_alerts(count=50, seed=42)
        incidents_data = generate_incidents(alerts_data, count=10, seed=43)
        json_path = tmp_path / "incidents.json"
        write_incidents_json(incidents_data, json_path)

        incidents = load_incidents_json(json_path)
        assert len(incidents) == 10

    def test_load_incidents_auto(self, tmp_samples: dict) -> None:
        incidents = load_incidents(tmp_samples["incidents"])
        assert len(incidents) == 45

    def test_incident_alert_ids_parsed(self, tmp_samples: dict) -> None:
        incidents = load_incidents_csv(tmp_samples["incidents"])
        # At least some incidents should have multiple alert IDs
        multi_alert = [i for i in incidents if len(i.alert_ids) > 1]
        assert len(multi_alert) > 0

    def test_resolved_at_none_for_open(self, tmp_samples: dict) -> None:
        incidents = load_incidents_csv(tmp_samples["incidents"])
        open_incidents = [
            i for i in incidents
            if i.status in (IncidentStatus.OPEN, IncidentStatus.INVESTIGATING)
        ]
        for inc in open_incidents:
            assert inc.resolved_at is None

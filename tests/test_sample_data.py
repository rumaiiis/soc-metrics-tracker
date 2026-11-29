"""Tests for synthetic sample data generation."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from soc_metrics.sample_data import (
    generate_alerts,
    generate_incidents,
    generate_sample_files,
    write_alerts_csv,
    write_alerts_json,
    write_incidents_csv,
    write_incidents_json,
)


class TestGenerateAlerts:
    def test_generates_correct_count(self) -> None:
        alerts = generate_alerts(count=50, seed=42)
        assert len(alerts) == 50

    def test_alert_fields_present(self) -> None:
        alerts = generate_alerts(count=1, seed=42)
        alert = alerts[0]
        required_keys = {
            "alert_id", "timestamp", "source", "severity",
            "title", "status", "analyst", "event_time",
        }
        assert required_keys.issubset(alert.keys())

    def test_alert_id_format(self) -> None:
        alerts = generate_alerts(count=10, seed=42)
        for alert in alerts:
            assert alert["alert_id"].startswith("ALT-")

    def test_severity_values_valid(self) -> None:
        valid = {"critical", "high", "medium", "low"}
        alerts = generate_alerts(count=100, seed=42)
        for alert in alerts:
            assert alert["severity"] in valid

    def test_reproducible_with_seed(self) -> None:
        alerts1 = generate_alerts(count=20, seed=123)
        alerts2 = generate_alerts(count=20, seed=123)
        assert alerts1 == alerts2

    def test_custom_date_range(self) -> None:
        start = datetime(2026, 11, 1, 0, 0, 0)
        end = datetime(2026, 11, 30, 23, 59, 59)
        alerts = generate_alerts(count=20, start_date=start, end_date=end, seed=42)
        for alert in alerts:
            ts = datetime.strptime(alert["timestamp"], "%Y-%m-%dT%H:%M:%S")
            assert start <= ts <= end


class TestGenerateIncidents:
    def test_generates_correct_count(self) -> None:
        alerts = generate_alerts(count=100, seed=42)
        incidents = generate_incidents(alerts, count=20, seed=43)
        assert len(incidents) == 20

    def test_incident_fields_present(self) -> None:
        alerts = generate_alerts(count=50, seed=42)
        incidents = generate_incidents(alerts, count=5, seed=43)
        incident = incidents[0]
        required_keys = {
            "incident_id", "alert_ids", "created_at",
            "severity", "status", "analyst", "title",
        }
        assert required_keys.issubset(incident.keys())

    def test_incident_id_format(self) -> None:
        alerts = generate_alerts(count=50, seed=42)
        incidents = generate_incidents(alerts, count=10, seed=43)
        for inc in incidents:
            assert inc["incident_id"].startswith("INC-")


class TestWriteFiles:
    def test_write_alerts_csv(self, tmp_path: Path) -> None:
        alerts = generate_alerts(count=10, seed=42)
        path = tmp_path / "alerts.csv"
        write_alerts_csv(alerts, path)
        assert path.exists()
        lines = path.read_text().strip().split("\n")
        assert len(lines) == 11  # header + 10 rows

    def test_write_incidents_csv(self, tmp_path: Path) -> None:
        alerts = generate_alerts(count=50, seed=42)
        incidents = generate_incidents(alerts, count=10, seed=43)
        path = tmp_path / "incidents.csv"
        write_incidents_csv(incidents, path)
        assert path.exists()
        lines = path.read_text().strip().split("\n")
        assert len(lines) == 11

    def test_write_alerts_json(self, tmp_path: Path) -> None:
        import json

        alerts = generate_alerts(count=10, seed=42)
        path = tmp_path / "alerts.json"
        write_alerts_json(alerts, path)
        assert path.exists()
        data = json.loads(path.read_text())
        assert len(data) == 10

    def test_write_incidents_json(self, tmp_path: Path) -> None:
        import json

        alerts = generate_alerts(count=50, seed=42)
        incidents = generate_incidents(alerts, count=10, seed=43)
        path = tmp_path / "incidents.json"
        write_incidents_json(incidents, path)
        assert path.exists()
        data = json.loads(path.read_text())
        assert len(data) == 10


class TestGenerateSampleFiles:
    def test_creates_both_files(self, tmp_path: Path) -> None:
        alerts_path, incidents_path = generate_sample_files(tmp_path, seed=42)
        assert alerts_path.exists()
        assert incidents_path.exists()
        assert alerts_path.name == "alerts.csv"
        assert incidents_path.name == "incidents.csv"

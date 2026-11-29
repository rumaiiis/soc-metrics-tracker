"""Tests for metrics export functionality."""

from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from soc_metrics.exporter import (
    export_csv,
    export_json,
    export_markdown,
    export_metrics,
)
from soc_metrics.metrics import compute_all_metrics
from soc_metrics.models import Alert, Incident


class TestExportJSON:
    def test_creates_valid_json(
        self,
        tmp_path: Path,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        output = tmp_path / "metrics.json"
        result = export_json(summary, output)
        assert result.exists()
        data = json.loads(result.read_text())
        assert "mttd_seconds" in data
        assert "mttr_seconds" in data
        assert "analyst_stats" in data

    def test_json_values_correct(
        self,
        tmp_path: Path,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        output = tmp_path / "metrics.json"
        export_json(summary, output)
        data = json.loads(output.read_text())
        assert data["total_alerts"] == 5
        assert data["total_incidents"] == 3


class TestExportCSV:
    def test_creates_valid_csv(
        self,
        tmp_path: Path,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        output = tmp_path / "metrics.csv"
        result = export_csv(summary, output)
        assert result.exists()
        with open(result) as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        assert len(rows) == 9  # 9 metric rows

    def test_csv_has_correct_columns(
        self,
        tmp_path: Path,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        output = tmp_path / "metrics.csv"
        export_csv(summary, output)
        with open(output) as f:
            reader = csv.DictReader(f)
            assert reader.fieldnames == ["metric", "value"]


class TestExportMarkdown:
    def test_creates_valid_markdown(
        self,
        tmp_path: Path,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        output = tmp_path / "metrics.md"
        result = export_markdown(summary, output)
        assert result.exists()
        content = result.read_text()
        assert "# SOC Metrics Report" in content
        assert "| Metric | Value |" in content

    def test_contains_analyst_table(
        self,
        tmp_path: Path,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        output = tmp_path / "metrics.md"
        export_markdown(summary, output)
        content = output.read_text()
        assert "Analyst Performance" in content


class TestExportMetrics:
    def test_json_format(
        self,
        tmp_path: Path,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        result = export_metrics(summary, tmp_path / "out.json", "json")
        assert result.exists()

    def test_csv_format(
        self,
        tmp_path: Path,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        result = export_metrics(summary, tmp_path / "out.csv", "csv")
        assert result.exists()

    def test_markdown_format(
        self,
        tmp_path: Path,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        result = export_metrics(summary, tmp_path / "out.md", "markdown")
        assert result.exists()

    def test_unsupported_format(
        self,
        tmp_path: Path,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        with pytest.raises(ValueError, match="Unsupported"):
            export_metrics(summary, tmp_path / "out.xml", "xml")

"""Tests for HTML dashboard generation."""

from __future__ import annotations

from pathlib import Path

from soc_metrics.dashboard import generate_dashboard_html, write_dashboard
from soc_metrics.metrics import compute_all_metrics
from soc_metrics.models import Alert, Incident, MetricsSummary, SOCMetrics


class TestGenerateDashboardHTML:
    def test_generates_valid_html(
        self,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        html = generate_dashboard_html(summary)
        assert "<!DOCTYPE html>" in html
        assert "<html" in html
        assert "</html>" in html

    def test_contains_metric_values(
        self,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        html = generate_dashboard_html(summary)
        assert "MTTD" in html
        assert "MTTR" in html
        assert "False Positive Rate" in html
        assert "SLA Compliance" in html

    def test_contains_dark_theme(
        self,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        html = generate_dashboard_html(summary)
        assert "#0d1117" in html  # dark background
        assert "#161b22" in html  # card background

    def test_contains_analyst_names(
        self,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        html = generate_dashboard_html(summary)
        assert "Alice Chen" in html

    def test_contains_svg_charts(
        self,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        html = generate_dashboard_html(summary)
        assert "<svg" in html

    def test_empty_data(self) -> None:
        summary = MetricsSummary(metrics=SOCMetrics())
        html = generate_dashboard_html(summary)
        assert "<!DOCTYPE html>" in html


class TestWriteDashboard:
    def test_writes_file(
        self,
        tmp_path: Path,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        output = tmp_path / "test_dashboard.html"
        result = write_dashboard(summary, output)
        assert result.exists()
        content = result.read_text()
        assert "SOC Metrics Dashboard" in content

    def test_creates_parent_dirs(
        self,
        tmp_path: Path,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        output = tmp_path / "subdir" / "nested" / "dashboard.html"
        result = write_dashboard(summary, output)
        assert result.exists()

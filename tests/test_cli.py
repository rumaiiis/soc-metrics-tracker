"""Tests for CLI interface."""

from __future__ import annotations

from pathlib import Path

from soc_metrics.cli import main


class TestCLIIngest:
    def test_ingest_success(self, tmp_samples: dict, capsys: object) -> None:
        result = main([
            "ingest",
            "--alerts", str(tmp_samples["alerts"]),
            "--incidents", str(tmp_samples["incidents"]),
        ])
        assert result == 0
        captured = capsys.readouterr()  # type: ignore[attr-defined]
        assert "Successfully ingested" in captured.out

    def test_ingest_missing_file(self, capsys: object) -> None:
        result = main([
            "ingest",
            "--alerts", "/nonexistent/alerts.csv",
            "--incidents", "/nonexistent/incidents.csv",
        ])
        assert result == 1


class TestCLIMetrics:
    def test_metrics_output(self, tmp_samples: dict, capsys: object) -> None:
        result = main([
            "metrics",
            "--alerts", str(tmp_samples["alerts"]),
            "--incidents", str(tmp_samples["incidents"]),
        ])
        assert result == 0
        captured = capsys.readouterr()  # type: ignore[attr-defined]
        assert "MTTD" in captured.out
        assert "MTTR" in captured.out


class TestCLIDashboard:
    def test_dashboard_generation(self, tmp_samples: dict, tmp_path: Path) -> None:
        output = tmp_path / "test_dash.html"
        result = main([
            "dashboard",
            "--alerts", str(tmp_samples["alerts"]),
            "--incidents", str(tmp_samples["incidents"]),
            "--output", str(output),
        ])
        assert result == 0
        assert output.exists()


class TestCLIExport:
    def test_export_json(self, tmp_samples: dict, tmp_path: Path) -> None:
        output = tmp_path / "metrics.json"
        result = main([
            "export",
            "--alerts", str(tmp_samples["alerts"]),
            "--incidents", str(tmp_samples["incidents"]),
            "--format", "json",
            "--output", str(output),
        ])
        assert result == 0

    def test_export_csv(self, tmp_samples: dict, tmp_path: Path) -> None:
        output = tmp_path / "metrics.csv"
        result = main([
            "export",
            "--alerts", str(tmp_samples["alerts"]),
            "--incidents", str(tmp_samples["incidents"]),
            "--format", "csv",
            "--output", str(output),
        ])
        assert result == 0


class TestCLIGenerateSamples:
    def test_generate_samples(self, tmp_path: Path, capsys: object) -> None:
        result = main([
            "generate-samples",
            "--output-dir", str(tmp_path / "gen_samples"),
        ])
        assert result == 0
        captured = capsys.readouterr()  # type: ignore[attr-defined]
        assert "Sample data generated" in captured.out


class TestCLIGeneral:
    def test_no_command_shows_help(self, capsys: object) -> None:
        result = main([])
        assert result == 0

    def test_version(self, capsys: object) -> None:
        try:
            main(["--version"])
        except SystemExit:
            pass
        captured = capsys.readouterr()  # type: ignore[attr-defined]
        assert "soc-metrics" in captured.out

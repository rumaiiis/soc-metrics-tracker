"""CLI interface for soc-metrics-tracker."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from soc_metrics import __version__
from soc_metrics.analyst_benchmark import compute_benchmarks, print_benchmark_report
from soc_metrics.dashboard import write_dashboard
from soc_metrics.exporter import export_metrics
from soc_metrics.handover import write_handover
from soc_metrics.ingest import load_alerts, load_incidents
from soc_metrics.metrics import compute_all_metrics
from soc_metrics.models import SLAConfig
from soc_metrics.sample_data import generate_sample_files
from soc_metrics.shift_coverage import analyze_coverage, print_coverage_report
from soc_metrics.trends import compute_trends, format_trend_table


def _build_parser() -> argparse.ArgumentParser:
    """Build the argument parser with subcommands."""
    parser = argparse.ArgumentParser(
        prog="soc-metrics",
        description="SOC performance metrics calculator and dashboard generator.",
        epilog=(
            "examples:\n"
            "  soc-metrics generate-samples -o samples/\n"
            "      Generate synthetic alert and incident CSV files\n\n"
            "  soc-metrics ingest --alerts alerts.csv --incidents incidents.csv\n"
            "      Validate and ingest data files without computing metrics\n\n"
            "  soc-metrics metrics --alerts alerts.csv --incidents incidents.csv\n"
            "      Compute and display MTTD, MTTR, FP rate, and SLA compliance\n\n"
            "  soc-metrics metrics --alerts a.csv --incidents i.csv --sla-hours 2.0\n"
            "      Use a stricter 2-hour SLA baseline for compliance calculation\n\n"
            "  soc-metrics dashboard --alerts a.csv --incidents i.csv -o report.html\n"
            "      Generate an HTML dashboard with charts and analyst leaderboard\n\n"
            "  soc-metrics export --alerts a.csv --incidents i.csv --format json -o metrics\n"
            "      Export metrics to JSON for downstream processing\n\n"
            "  soc-metrics export --alerts a.csv --incidents i.csv --format markdown\n"
            "      Export metrics as a Markdown table for documentation\n\n"
            "  soc-metrics export --alerts a.csv --incidents i.csv --format csv -o kpis\n"
            "      Export core KPI values to CSV\n"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"soc-metrics {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # --- ingest subcommand ---
    ingest_parser = subparsers.add_parser(
        "ingest",
        help="Ingest and validate alert/incident data files.",
    )
    ingest_parser.add_argument(
        "--alerts",
        type=Path,
        required=True,
        help="Path to alerts CSV or JSON file.",
    )
    ingest_parser.add_argument(
        "--incidents",
        type=Path,
        required=True,
        help="Path to incidents CSV or JSON file.",
    )

    # --- metrics subcommand ---
    metrics_parser = subparsers.add_parser(
        "metrics",
        help="Compute and display SOC metrics.",
    )
    metrics_parser.add_argument(
        "--alerts",
        type=Path,
        required=True,
        help="Path to alerts CSV or JSON file.",
    )
    metrics_parser.add_argument(
        "--incidents",
        type=Path,
        required=True,
        help="Path to incidents CSV or JSON file.",
    )
    metrics_parser.add_argument(
        "--sla-hours",
        type=float,
        default=4.0,
        help="Default SLA threshold in hours (default: 4.0).",
    )

    # --- dashboard subcommand ---
    dash_parser = subparsers.add_parser(
        "dashboard",
        help="Generate an HTML metrics dashboard.",
    )
    dash_parser.add_argument(
        "--alerts",
        type=Path,
        required=True,
        help="Path to alerts CSV or JSON file.",
    )
    dash_parser.add_argument(
        "--incidents",
        type=Path,
        required=True,
        help="Path to incidents CSV or JSON file.",
    )
    dash_parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path("dashboard.html"),
        help="Output HTML file path (default: dashboard.html).",
    )
    dash_parser.add_argument(
        "--sla-hours",
        type=float,
        default=4.0,
        help="Default SLA threshold in hours (default: 4.0).",
    )

    # --- export subcommand ---
    export_parser = subparsers.add_parser(
        "export",
        help="Export metrics to CSV, JSON, or Markdown.",
    )
    export_parser.add_argument(
        "--alerts",
        type=Path,
        required=True,
        help="Path to alerts CSV or JSON file.",
    )
    export_parser.add_argument(
        "--incidents",
        type=Path,
        required=True,
        help="Path to incidents CSV or JSON file.",
    )
    export_parser.add_argument(
        "--format",
        "-f",
        choices=["json", "csv", "markdown"],
        default="json",
        help="Export format (default: json).",
    )
    export_parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path("metrics_export"),
        help="Output file path (extension added based on format).",
    )
    export_parser.add_argument(
        "--sla-hours",
        type=float,
        default=4.0,
        help="Default SLA threshold in hours (default: 4.0).",
    )

    # --- trend subcommand ---
    trend_parser = subparsers.add_parser(
        "trend",
        help="Show metric trends over weekly or monthly intervals.",
    )
    trend_parser.add_argument(
        "--alerts",
        type=Path,
        required=True,
        help="Path to alerts CSV or JSON file.",
    )
    trend_parser.add_argument(
        "--incidents",
        type=Path,
        required=True,
        help="Path to incidents CSV or JSON file.",
    )
    trend_parser.add_argument(
        "--interval",
        choices=["weekly", "monthly"],
        default="weekly",
        help="Trend interval (default: weekly).",
    )
    trend_parser.add_argument(
        "--sla-hours",
        type=float,
        default=4.0,
        help="Default SLA threshold in hours (default: 4.0).",
    )

    # --- handover subcommand ---
    handover_parser = subparsers.add_parser(
        "handover",
        help="Generate a shift handover report.",
    )
    handover_parser.add_argument(
        "--alerts",
        type=Path,
        required=True,
        help="Path to alerts CSV or JSON file.",
    )
    handover_parser.add_argument(
        "--incidents",
        type=Path,
        required=True,
        help="Path to incidents CSV or JSON file.",
    )
    handover_parser.add_argument(
        "--output",
        "-o",
        type=Path,
        default=Path("handover.txt"),
        help="Output file path (default: handover.txt).",
    )
    handover_parser.add_argument(
        "--format",
        "-f",
        choices=["text", "html"],
        default="text",
        help="Report format (default: text).",
    )
    handover_parser.add_argument(
        "--shift-hours",
        type=int,
        default=8,
        help="Shift length in hours (default: 8).",
    )
    handover_parser.add_argument(
        "--shift-name",
        type=str,
        default="",
        help="Shift label (e.g. 'Night Shift').",
    )

    # --- sla-check subcommand ---
    sla_parser = subparsers.add_parser(
        "sla-check",
        help="Check for SLA breaches and near-misses.",
    )
    sla_parser.add_argument(
        "--incidents",
        type=Path,
        required=True,
        help="Path to incidents CSV or JSON file.",
    )
    sla_parser.add_argument(
        "--sla-hours",
        type=float,
        default=4.0,
        help="Default SLA threshold in hours (default: 4.0).",
    )
    sla_parser.add_argument(
        "--warn-pct",
        type=float,
        default=80.0,
        help="Warn when resolution time exceeds this percent of SLA (default: 80).",
    )

    # --- benchmark subcommand ---
    bench_parser = subparsers.add_parser(
        "benchmark",
        help="Compare analyst performance against team baselines.",
    )
    bench_parser.add_argument("--alerts", type=Path, required=True)
    bench_parser.add_argument("--incidents", type=Path, required=True)
    bench_parser.add_argument("--sla-hours", type=float, default=4.0)

    # --- coverage subcommand ---
    coverage_parser = subparsers.add_parser(
        "coverage",
        help="Analyze shift coverage and identify gaps in analyst availability.",
    )
    coverage_parser.add_argument("--alerts", type=Path, required=True)
    coverage_parser.add_argument("--incidents", type=Path, required=True)
    coverage_parser.add_argument("--shift-hours", type=int, default=8)

    # --- generate-samples subcommand ---
    sample_parser = subparsers.add_parser(
        "generate-samples",
        help="Generate synthetic sample data files.",
    )
    sample_parser.add_argument(
        "--output-dir",
        "-o",
        type=Path,
        default=Path("samples"),
        help="Output directory for sample files (default: samples/).",
    )
    sample_parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for reproducibility (default: 42).",
    )

    return parser


def _make_sla_config(sla_hours: float) -> SLAConfig:
    """Create an SLAConfig with proportional thresholds based on a base SLA."""
    return SLAConfig(
        critical_hours=sla_hours * 0.25,
        high_hours=sla_hours * 0.5,
        medium_hours=sla_hours,
        low_hours=sla_hours * 2.0,
    )


def _cmd_ingest(args: argparse.Namespace) -> int:
    """Handle the ingest subcommand."""
    try:
        alerts = load_alerts(args.alerts)
        incidents = load_incidents(args.incidents)
        print(f"Successfully ingested {len(alerts)} alerts and {len(incidents)} incidents.")
        print(f"  Alerts file: {args.alerts}")
        print(f"  Incidents file: {args.incidents}")
        return 0
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def _cmd_metrics(args: argparse.Namespace) -> int:
    """Handle the metrics subcommand."""
    try:
        alerts = load_alerts(args.alerts)
        incidents = load_incidents(args.incidents)
        sla_config = _make_sla_config(args.sla_hours)
        summary = compute_all_metrics(alerts, incidents, sla_config)
        m = summary.metrics

        print("=" * 50)
        print("  SOC Performance Metrics")
        print("=" * 50)
        print(f"  MTTD (Mean Time to Detect):  {m.mttd_minutes:.1f} minutes")
        print(f"  MTTR (Mean Time to Respond):  {m.mttr_hours:.1f} hours")
        print(f"  False Positive Rate:          {m.false_positive_rate:.1f}%")
        print(f"  Alert-to-Incident Ratio:      {m.alert_to_incident_ratio:.1f}:1")
        print(f"  Total Alerts:                 {m.total_alerts}")
        print(f"  Total Incidents:              {m.total_incidents}")
        print(f"  SLA Compliance Rate:          {m.sla_compliance_rate:.1f}%")
        print("=" * 50)

        if summary.analyst_stats:
            print("\n  Analyst Workload:")
            print(f"  {'Name':<20} {'Alerts':>8} {'Incidents':>10} {'SLA %':>8}")
            print("  " + "-" * 48)
            for stat in summary.analyst_stats:
                print(
                    f"  {stat.name:<20} {stat.alerts_handled:>8} "
                    f"{stat.incidents_handled:>10} "
                    f"{stat.sla_compliance_rate:>7.1f}%"
                )

        return 0
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def _cmd_dashboard(args: argparse.Namespace) -> int:
    """Handle the dashboard subcommand."""
    try:
        alerts = load_alerts(args.alerts)
        incidents = load_incidents(args.incidents)
        sla_config = _make_sla_config(args.sla_hours)
        summary = compute_all_metrics(alerts, incidents, sla_config)

        output = write_dashboard(summary, args.output)
        print(f"Dashboard generated: {output}")
        return 0
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def _cmd_export(args: argparse.Namespace) -> int:
    """Handle the export subcommand."""
    try:
        alerts = load_alerts(args.alerts)
        incidents = load_incidents(args.incidents)
        sla_config = _make_sla_config(args.sla_hours)
        summary = compute_all_metrics(alerts, incidents, sla_config)

        # Add appropriate extension if not present
        output_path = args.output
        ext_map = {"json": ".json", "csv": ".csv", "markdown": ".md"}
        expected_ext = ext_map.get(args.format, "")
        if expected_ext and not str(output_path).endswith(expected_ext):
            output_path = Path(str(output_path) + expected_ext)

        result = export_metrics(summary, output_path, args.format)
        print(f"Metrics exported to: {result}")
        return 0
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def _cmd_trend(args: argparse.Namespace) -> int:
    """Handle the trend subcommand."""
    try:
        alerts = load_alerts(args.alerts)
        incidents = load_incidents(args.incidents)
        sla_config = _make_sla_config(args.sla_hours)
        rows = compute_trends(alerts, incidents, sla_config, args.interval)
        print(format_trend_table(rows))
        return 0
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def _cmd_handover(args: argparse.Namespace) -> int:
    """Handle the handover subcommand."""
    try:
        alerts = load_alerts(args.alerts)
        incidents = load_incidents(args.incidents)
        output = write_handover(
            alerts, incidents, args.output,
            fmt=args.format,
            shift_hours=args.shift_hours,
            shift_name=args.shift_name,
        )
        print(f"Handover report written: {output}")
        return 0
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def _cmd_sla_check(args: argparse.Namespace) -> int:
    """Handle the sla-check subcommand."""
    try:
        incidents = load_incidents(args.incidents)
        sla_config = _make_sla_config(args.sla_hours)
        warn_fraction = args.warn_pct / 100.0

        breached = []
        at_risk = []

        for inc in incidents:
            if inc.resolution_time_seconds is None:
                continue
            threshold = sla_config.get_threshold_seconds(inc.severity)
            ratio = inc.resolution_time_seconds / threshold if threshold > 0 else 0

            if ratio > 1.0:
                breached.append((inc, ratio))
            elif ratio >= warn_fraction:
                at_risk.append((inc, ratio))

        print("=" * 60)
        print("  SLA Breach Report")
        print("=" * 60)

        if breached:
            print(f"\n  BREACHED ({len(breached)}):")
            for inc, ratio in sorted(breached, key=lambda x: -x[1]):
                hours = inc.resolution_time_seconds / 3600
                print(
                    f"    {inc.incident_id} [{inc.severity.value}] "
                    f"{hours:.1f}h resolution ({ratio:.0%} of SLA) "
                    f"-- {inc.title[:50]}"
                )
        else:
            print("\n  No SLA breaches found.")

        if at_risk:
            print(f"\n  AT RISK ({len(at_risk)}):")
            for inc, ratio in sorted(at_risk, key=lambda x: -x[1]):
                hours = inc.resolution_time_seconds / 3600
                print(
                    f"    {inc.incident_id} [{inc.severity.value}] "
                    f"{hours:.1f}h resolution ({ratio:.0%} of SLA) "
                    f"-- {inc.title[:50]}"
                )

        print("=" * 60)
        return 0
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def _cmd_benchmark(args: argparse.Namespace) -> int:
    """Handle the benchmark subcommand."""
    try:
        alerts = load_alerts(args.alerts)
        incidents = load_incidents(args.incidents)
        sla_config = _make_sla_config(args.sla_hours)
        report = compute_benchmarks(alerts, incidents, sla_config)
        print_benchmark_report(report)
        return 0
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def _cmd_coverage(args: argparse.Namespace) -> int:
    """Handle the coverage subcommand."""
    try:
        alerts = load_alerts(args.alerts)
        incidents = load_incidents(args.incidents)
        report = analyze_coverage(alerts, incidents, shift_hours=args.shift_hours)
        print_coverage_report(report)
        return 0
    except (FileNotFoundError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def _cmd_generate_samples(args: argparse.Namespace) -> int:
    """Handle the generate-samples subcommand."""
    alerts_path, incidents_path = generate_sample_files(args.output_dir, args.seed)
    print(f"Sample data generated:")
    print(f"  Alerts:    {alerts_path}")
    print(f"  Incidents: {incidents_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Entry point for the soc-metrics CLI."""
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    handlers = {
        "ingest": _cmd_ingest,
        "metrics": _cmd_metrics,
        "dashboard": _cmd_dashboard,
        "export": _cmd_export,
        "trend": _cmd_trend,
        "handover": _cmd_handover,
        "sla-check": _cmd_sla_check,
        "benchmark": _cmd_benchmark,
        "coverage": _cmd_coverage,
        "generate-samples": _cmd_generate_samples,
    }

    handler = handlers.get(args.command)
    if handler is None:
        parser.print_help()
        return 1

    return handler(args)


if __name__ == "__main__":
    sys.exit(main())

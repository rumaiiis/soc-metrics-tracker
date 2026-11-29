"""Export SOC metrics to CSV, JSON, and Markdown table formats."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from soc_metrics.models import MetricsSummary


def _summary_to_dict(summary: MetricsSummary) -> dict[str, Any]:
    """Convert a MetricsSummary to a serializable dictionary."""
    m = summary.metrics
    return {
        "mttd_seconds": round(m.mttd_seconds, 2),
        "mttd_minutes": round(m.mttd_minutes, 2),
        "mttr_seconds": round(m.mttr_seconds, 2),
        "mttr_hours": round(m.mttr_hours, 2),
        "false_positive_rate_pct": round(m.false_positive_rate, 2),
        "alert_to_incident_ratio": round(m.alert_to_incident_ratio, 2),
        "total_alerts": m.total_alerts,
        "total_incidents": m.total_incidents,
        "sla_compliance_rate_pct": round(m.sla_compliance_rate, 2),
        "alerts_by_severity": m.alerts_by_severity,
        "alerts_by_status": m.alerts_by_status,
        "incidents_by_severity": m.incidents_by_severity,
        "incidents_by_status": m.incidents_by_status,
        "sla_config": {
            "critical_hours": summary.sla_config.critical_hours,
            "high_hours": summary.sla_config.high_hours,
            "medium_hours": summary.sla_config.medium_hours,
            "low_hours": summary.sla_config.low_hours,
        },
        "period_start": (
            summary.period_start.isoformat() if summary.period_start else None
        ),
        "period_end": (
            summary.period_end.isoformat() if summary.period_end else None
        ),
        "report_generated_at": summary.report_generated_at.isoformat(),
        "analyst_stats": [
            {
                "name": s.name,
                "alerts_handled": s.alerts_handled,
                "incidents_handled": s.incidents_handled,
                "false_positives": s.false_positives,
                "avg_response_time_hours": s.avg_response_time_hours,
                "sla_compliance_rate_pct": s.sla_compliance_rate,
            }
            for s in summary.analyst_stats
        ],
    }


def export_json(summary: MetricsSummary, output_path: Path) -> Path:
    """Export metrics summary to a JSON file.

    Args:
        summary: MetricsSummary with all computed metrics.
        output_path: Path to write the JSON file.

    Returns:
        Path to the written file.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    data = _summary_to_dict(summary)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    return output_path


def export_csv(summary: MetricsSummary, output_path: Path) -> Path:
    """Export core metrics to a CSV file.

    Exports a flat table of key metric values.

    Args:
        summary: MetricsSummary with all computed metrics.
        output_path: Path to write the CSV file.

    Returns:
        Path to the written file.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    m = summary.metrics

    rows: list[dict[str, str]] = [
        {"metric": "MTTD (seconds)", "value": f"{m.mttd_seconds:.2f}"},
        {"metric": "MTTD (minutes)", "value": f"{m.mttd_minutes:.2f}"},
        {"metric": "MTTR (seconds)", "value": f"{m.mttr_seconds:.2f}"},
        {"metric": "MTTR (hours)", "value": f"{m.mttr_hours:.2f}"},
        {"metric": "False Positive Rate (%)", "value": f"{m.false_positive_rate:.2f}"},
        {
            "metric": "Alert-to-Incident Ratio",
            "value": f"{m.alert_to_incident_ratio:.2f}",
        },
        {"metric": "Total Alerts", "value": str(m.total_alerts)},
        {"metric": "Total Incidents", "value": str(m.total_incidents)},
        {
            "metric": "SLA Compliance Rate (%)",
            "value": f"{m.sla_compliance_rate:.2f}",
        },
    ]

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["metric", "value"])
        writer.writeheader()
        writer.writerows(rows)

    return output_path


def export_markdown(summary: MetricsSummary, output_path: Path) -> Path:
    """Export metrics to a Markdown table.

    Args:
        summary: MetricsSummary with all computed metrics.
        output_path: Path to write the Markdown file.

    Returns:
        Path to the written file.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    m = summary.metrics

    lines: list[str] = [
        "# SOC Metrics Report",
        "",
    ]

    if summary.period_start and summary.period_end:
        lines.append(
            f"**Period:** {summary.period_start.strftime('%Y-%m-%d %H:%M')} -- "
            f"{summary.period_end.strftime('%Y-%m-%d %H:%M')}"
        )
        lines.append("")

    lines.extend([
        "## Key Metrics",
        "",
        "| Metric | Value |",
        "|--------|-------|",
        f"| MTTD (Mean Time to Detect) | {m.mttd_minutes:.1f} minutes |",
        f"| MTTR (Mean Time to Respond) | {m.mttr_hours:.1f} hours |",
        f"| False Positive Rate | {m.false_positive_rate:.1f}% |",
        f"| Alert-to-Incident Ratio | {m.alert_to_incident_ratio:.1f}:1 |",
        f"| Total Alerts | {m.total_alerts} |",
        f"| Total Incidents | {m.total_incidents} |",
        f"| SLA Compliance Rate | {m.sla_compliance_rate:.1f}% |",
        "",
    ])

    if summary.analyst_stats:
        lines.extend([
            "## Analyst Performance",
            "",
            "| Analyst | Alerts | Incidents | FP | Avg Response | SLA % |",
            "|---------|--------|-----------|-----|-------------|-------|",
        ])
        for s in summary.analyst_stats:
            lines.append(
                f"| {s.name} | {s.alerts_handled} | {s.incidents_handled} | "
                f"{s.false_positives} | {s.avg_response_time_hours:.1f}h | "
                f"{s.sla_compliance_rate:.1f}% |"
            )
        lines.append("")

    if m.alerts_by_severity:
        lines.extend([
            "## Alerts by Severity",
            "",
            "| Severity | Count |",
            "|----------|-------|",
        ])
        for sev, count in sorted(m.alerts_by_severity.items()):
            lines.append(f"| {sev.title()} | {count} |")
        lines.append("")

    lines.append(
        f"*Report generated: {summary.report_generated_at.strftime('%Y-%m-%d %H:%M:%S')}*"
    )
    lines.append("")

    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def export_metrics(
    summary: MetricsSummary,
    output_path: Path,
    fmt: str = "json",
) -> Path:
    """Export metrics in the specified format.

    Args:
        summary: MetricsSummary with all computed metrics.
        output_path: Path to write the output file.
        fmt: Output format -- one of 'json', 'csv', 'markdown'.

    Returns:
        Path to the written file.

    Raises:
        ValueError: If the format is not supported.
    """
    exporters = {
        "json": export_json,
        "csv": export_csv,
        "markdown": export_markdown,
        "md": export_markdown,
    }

    fmt_lower = fmt.lower()
    if fmt_lower not in exporters:
        raise ValueError(
            f"Unsupported export format: {fmt!r}. "
            f"Use one of: {', '.join(sorted(set(exporters.keys())))}"
        )

    return exporters[fmt_lower](summary, output_path)

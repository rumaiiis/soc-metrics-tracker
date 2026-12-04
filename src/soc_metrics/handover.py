"""Generate shift handover reports for SOC team transitions."""

from __future__ import annotations

import html
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from soc_metrics.models import (
    Alert,
    AlertStatus,
    Incident,
    IncidentStatus,
    MetricsSummary,
    Severity,
    SLAConfig,
)


def _filter_by_window(
    alerts: list[Alert],
    incidents: list[Incident],
    hours: int = 8,
    end_time: Optional[datetime] = None,
) -> tuple[list[Alert], list[Incident]]:
    """Filter alerts and incidents to a time window."""
    if end_time is None:
        end_time = datetime.now()
    start_time = end_time - timedelta(hours=hours)

    filtered_alerts = [a for a in alerts if start_time <= a.timestamp <= end_time]
    filtered_incidents = [
        i for i in incidents
        if start_time <= i.created_at <= end_time
    ]
    return filtered_alerts, filtered_incidents


def generate_handover_text(
    alerts: list[Alert],
    incidents: list[Incident],
    shift_hours: int = 8,
    shift_name: str = "",
) -> str:
    """Generate a plain-text shift handover report.

    Args:
        alerts: All alerts in the dataset.
        incidents: All incidents in the dataset.
        shift_hours: Length of the shift in hours.
        shift_name: Optional shift label (e.g. "Night Shift").

    Returns:
        Formatted handover text.
    """
    shift_alerts, shift_incidents = _filter_by_window(alerts, incidents, shift_hours)

    open_incidents = [
        i for i in incidents
        if i.status in (IncidentStatus.OPEN, IncidentStatus.INVESTIGATING)
    ]
    critical_open = [i for i in open_incidents if i.severity == Severity.CRITICAL]
    high_open = [i for i in open_incidents if i.severity == Severity.HIGH]

    new_alerts = [a for a in shift_alerts if a.status == AlertStatus.NEW]
    triaged_alerts = [a for a in shift_alerts if a.status == AlertStatus.TRIAGED]

    title = f"Shift Handover Report"
    if shift_name:
        title += f" -- {shift_name}"

    lines = [
        "=" * 60,
        f"  {title}",
        f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"  Shift window: last {shift_hours} hours",
        "=" * 60,
        "",
        "SHIFT SUMMARY",
        f"  Alerts received:    {len(shift_alerts)}",
        f"  Alerts untriaged:   {len(new_alerts)}",
        f"  Alerts triaged:     {len(triaged_alerts)}",
        f"  Incidents created:  {len(shift_incidents)}",
        "",
        "OPEN INCIDENTS REQUIRING ATTENTION",
        f"  Critical: {len(critical_open)}",
        f"  High:     {len(high_open)}",
        f"  Total open: {len(open_incidents)}",
        "",
    ]

    if critical_open or high_open:
        lines.append("PRIORITY ITEMS:")
        for inc in critical_open + high_open:
            age_hours = (datetime.now() - inc.created_at).total_seconds() / 3600
            lines.append(
                f"  [{inc.severity.value.upper()}] {inc.incident_id} "
                f"-- {inc.title} (assigned: {inc.analyst}, age: {age_hours:.1f}h)"
            )
        lines.append("")

    if new_alerts:
        lines.append(f"UNTRIAGED ALERTS ({len(new_alerts)}):")
        for a in new_alerts[:10]:
            lines.append(
                f"  {a.alert_id} [{a.severity.value}] {a.title} "
                f"(source: {a.source})"
            )
        if len(new_alerts) > 10:
            lines.append(f"  ... and {len(new_alerts) - 10} more")
        lines.append("")

    lines.extend([
        "NOTES FOR INCOMING SHIFT:",
        "  - (add manual notes here)",
        "",
        "-" * 60,
    ])

    return "\n".join(lines)


def generate_handover_html(
    alerts: list[Alert],
    incidents: list[Incident],
    shift_hours: int = 8,
    shift_name: str = "",
) -> str:
    """Generate an HTML shift handover report."""
    shift_alerts, shift_incidents = _filter_by_window(alerts, incidents, shift_hours)

    open_incidents = [
        i for i in incidents
        if i.status in (IncidentStatus.OPEN, IncidentStatus.INVESTIGATING)
    ]
    critical_open = [i for i in open_incidents if i.severity == Severity.CRITICAL]
    high_open = [i for i in open_incidents if i.severity == Severity.HIGH]
    new_alerts = [a for a in shift_alerts if a.status == AlertStatus.NEW]

    title = "Shift Handover"
    if shift_name:
        title += f" -- {html.escape(shift_name)}"

    priority_rows = ""
    for inc in critical_open + high_open:
        age_hours = (datetime.now() - inc.created_at).total_seconds() / 3600
        sev_color = "#e74c3c" if inc.severity == Severity.CRITICAL else "#e67e22"
        priority_rows += f"""
        <tr>
          <td style="color:{sev_color};font-weight:bold;">{inc.severity.value.upper()}</td>
          <td>{html.escape(inc.incident_id)}</td>
          <td>{html.escape(inc.title)}</td>
          <td>{html.escape(inc.analyst)}</td>
          <td>{age_hours:.1f}h</td>
        </tr>"""

    untriaged_rows = ""
    for a in new_alerts[:15]:
        untriaged_rows += f"""
        <tr>
          <td>{html.escape(a.alert_id)}</td>
          <td>{html.escape(a.severity.value)}</td>
          <td>{html.escape(a.title)}</td>
          <td>{html.escape(a.source)}</td>
        </tr>"""

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{title}</title>
<style>
  body {{
    background: #0d1117; color: #e6edf3;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    padding: 24px; line-height: 1.6;
  }}
  .container {{ max-width: 900px; margin: 0 auto; }}
  h1 {{ color: #58a6ff; border-bottom: 1px solid #21262d; padding-bottom: 12px; }}
  h2 {{ color: #c9d1d9; margin-top: 24px; }}
  .stats-grid {{
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 16px 0;
  }}
  .stat-card {{
    background: #161b22; border: 1px solid #21262d; border-radius: 8px;
    padding: 16px; text-align: center;
  }}
  .stat-card .num {{ font-size: 28px; font-weight: bold; font-family: monospace; }}
  .stat-card .lbl {{ font-size: 11px; color: #8b949e; text-transform: uppercase; }}
  .critical {{ color: #e74c3c; }}
  .high {{ color: #e67e22; }}
  .warn {{ color: #f1c40f; }}
  table {{
    width: 100%; border-collapse: collapse; background: #161b22;
    border: 1px solid #21262d; border-radius: 6px; overflow: hidden;
  }}
  th {{ background: #0d1117; color: #8b949e; font-size: 11px; text-transform: uppercase; }}
  th, td {{ padding: 10px 14px; text-align: left; border-bottom: 1px solid #21262d; }}
  td {{ font-family: monospace; font-size: 13px; }}
  .footer {{ color: #484f58; font-size: 11px; margin-top: 32px; text-align: center; }}
</style>
</head>
<body>
<div class="container">
  <h1>{title}</h1>
  <p style="color:#8b949e;">
    Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} |
    Window: last {shift_hours} hours
  </p>

  <div class="stats-grid">
    <div class="stat-card">
      <div class="num">{len(shift_alerts)}</div>
      <div class="lbl">Alerts This Shift</div>
    </div>
    <div class="stat-card">
      <div class="num warn">{len(new_alerts)}</div>
      <div class="lbl">Untriaged</div>
    </div>
    <div class="stat-card">
      <div class="num critical">{len(critical_open)}</div>
      <div class="lbl">Critical Open</div>
    </div>
    <div class="stat-card">
      <div class="num high">{len(high_open)}</div>
      <div class="lbl">High Open</div>
    </div>
  </div>

  <h2>Priority Incidents</h2>
  <table>
    <thead><tr><th>Severity</th><th>ID</th><th>Title</th><th>Assigned</th><th>Age</th></tr></thead>
    <tbody>{priority_rows if priority_rows else '<tr><td colspan="5" style="color:#484f58;">No critical/high open incidents</td></tr>'}</tbody>
  </table>

  <h2>Untriaged Alerts</h2>
  <table>
    <thead><tr><th>ID</th><th>Severity</th><th>Title</th><th>Source</th></tr></thead>
    <tbody>{untriaged_rows if untriaged_rows else '<tr><td colspan="4" style="color:#484f58;">All alerts triaged</td></tr>'}</tbody>
  </table>

  <div class="footer">SOC Shift Handover -- soc-metrics-tracker</div>
</div>
</body>
</html>"""


def write_handover(
    alerts: list[Alert],
    incidents: list[Incident],
    output_path: Path,
    fmt: str = "text",
    shift_hours: int = 8,
    shift_name: str = "",
) -> Path:
    """Write a handover report to file."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if fmt == "html":
        content = generate_handover_html(alerts, incidents, shift_hours, shift_name)
    else:
        content = generate_handover_text(alerts, incidents, shift_hours, shift_name)

    output_path.write_text(content, encoding="utf-8")
    return output_path

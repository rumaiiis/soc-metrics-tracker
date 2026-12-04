"""Generate a dark-themed HTML dashboard for SOC metrics reporting."""

from __future__ import annotations

import html
import math
from pathlib import Path

from soc_metrics.models import MetricsSummary


def _severity_color(severity: str) -> str:
    """Return a CSS color for a severity level."""
    colors: dict[str, str] = {
        "critical": "#e74c3c",
        "high": "#e67e22",
        "medium": "#f1c40f",
        "low": "#3498db",
    }
    return colors.get(severity.lower(), "#95a5a6")


def _status_color(status: str) -> str:
    """Return a CSS color for a status value."""
    colors: dict[str, str] = {
        "new": "#3498db",
        "triaged": "#9b59b6",
        "closed": "#2ecc71",
        "false_positive": "#e74c3c",
        "open": "#e74c3c",
        "investigating": "#e67e22",
        "resolved": "#2ecc71",
    }
    return colors.get(status.lower(), "#95a5a6")


def _sla_gauge_color(rate: float) -> str:
    """Return a color for SLA compliance rate."""
    if rate >= 90:
        return "#2ecc71"
    elif rate >= 70:
        return "#f1c40f"
    elif rate >= 50:
        return "#e67e22"
    return "#e74c3c"


def _build_bar_chart_svg(
    data: dict[str, int],
    color_fn: callable,  # type: ignore[valid-type]
    width: int = 400,
    bar_height: int = 30,
    gap: int = 8,
) -> str:
    """Build an inline SVG bar chart.

    Args:
        data: Dictionary mapping labels to values.
        color_fn: Function that returns a CSS color for each label.
        width: Total SVG width.
        bar_height: Height of each bar.
        gap: Gap between bars.

    Returns:
        SVG markup string.
    """
    if not data:
        return "<p style='color: #888;'>No data available</p>"

    max_val = max(data.values()) if data.values() else 1
    label_width = 120
    chart_width = width - label_width - 60
    total_height = len(data) * (bar_height + gap) + gap

    lines: list[str] = []
    lines.append(
        f'<svg width="{width}" height="{total_height}" '
        f'xmlns="http://www.w3.org/2000/svg">'
    )

    y = gap
    for label, value in data.items():
        bar_width = int((value / max_val) * chart_width) if max_val > 0 else 0
        color = color_fn(label)
        escaped_label = html.escape(label.replace("_", " ").title())

        lines.append(
            f'  <text x="{label_width - 8}" y="{y + bar_height - 8}" '
            f'fill="#ccc" font-size="13" text-anchor="end" '
            f'font-family="monospace">{escaped_label}</text>'
        )
        lines.append(
            f'  <rect x="{label_width}" y="{y}" width="{bar_width}" '
            f'height="{bar_height - 4}" rx="4" fill="{color}" opacity="0.85"/>'
        )
        lines.append(
            f'  <text x="{label_width + bar_width + 6}" y="{y + bar_height - 8}" '
            f'fill="#eee" font-size="13" font-family="monospace">{value}</text>'
        )
        y += bar_height + gap

    lines.append("</svg>")
    return "\n".join(lines)


def _build_sla_gauge_svg(rate: float, size: int = 150) -> str:
    """Build an inline SVG gauge for SLA compliance.

    Args:
        rate: SLA compliance percentage (0-100).
        size: Diameter of the gauge.

    Returns:
        SVG markup string.
    """
    center = size // 2
    radius = center - 15
    circumference = 2 * 3.14159 * radius
    filled = (rate / 100) * circumference
    color = _sla_gauge_color(rate)

    return f"""<svg width="{size}" height="{size}" xmlns="http://www.w3.org/2000/svg">
  <circle cx="{center}" cy="{center}" r="{radius}"
    fill="none" stroke="#333" stroke-width="12"/>
  <circle cx="{center}" cy="{center}" r="{radius}"
    fill="none" stroke="{color}" stroke-width="12"
    stroke-dasharray="{filled:.1f} {circumference:.1f}"
    stroke-linecap="round"
    transform="rotate(-90 {center} {center})"/>
  <text x="{center}" y="{center + 6}" fill="#eee" font-size="22"
    text-anchor="middle" font-family="monospace" font-weight="bold">
    {rate:.1f}%
  </text>
</svg>"""


def _build_donut_chart_svg(
    data: dict[str, int],
    color_fn: callable,  # type: ignore[valid-type]
    size: int = 200,
    label: str = "",
) -> str:
    """Build an inline SVG donut chart with legend."""
    if not data or sum(data.values()) == 0:
        return "<p style='color: #888;'>No data</p>"

    total = sum(data.values())
    cx, cy, r = size // 2, size // 2, size // 2 - 20
    circumference = 2 * math.pi * r
    offset = 0
    slices = []
    legend = []

    for i, (label_text, value) in enumerate(data.items()):
        pct = value / total
        dash = pct * circumference
        color = color_fn(label_text)
        slices.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
            f'stroke="{color}" stroke-width="32" '
            f'stroke-dasharray="{dash:.1f} {circumference - dash:.1f}" '
            f'stroke-dashoffset="{-offset:.1f}" '
            f'transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += dash
        legend.append(
            f'<text x="{size + 10}" y="{28 + i * 20}" fill="{color}" '
            f'font-size="12" font-family="monospace">'
            f'● {label_text.replace("_", " ").title()} ({value})</text>'
        )

    center_text = label or str(total)
    return (
        f'<svg width="{size + 170}" height="{max(size, 28 + len(data) * 20)}" '
        f'xmlns="http://www.w3.org/2000/svg">'
        f'<circle cx="{cx}" cy="{cy}" r="{r - 16}" fill="#0d1117"/>'
        + "".join(slices)
        + f'<text x="{cx}" y="{cy + 6}" fill="#eee" font-size="18" '
        f'text-anchor="middle" font-family="monospace" font-weight="bold">'
        f'{center_text}</text>'
        + "".join(legend) + "</svg>"
    )


def _build_analyst_comparison_svg(
    analyst_stats: list,
    width: int = 500,
) -> str:
    """Build a grouped horizontal bar chart comparing analyst workload."""
    if not analyst_stats:
        return ""

    bar_h = 20
    group_gap = 16
    label_w = 120
    chart_w = width - label_w - 60
    total_h = len(analyst_stats) * (bar_h * 2 + group_gap) + 30

    max_val = max(
        max(s.alerts_handled, s.incidents_handled) for s in analyst_stats
    ) or 1

    lines = [
        f'<svg width="{width}" height="{total_h}" xmlns="http://www.w3.org/2000/svg">',
        f'<rect x="{label_w}" y="2" width="12" height="12" rx="2" fill="#3b82f6"/>',
        f'<text x="{label_w + 16}" y="13" fill="#8b949e" font-size="11" '
        f'font-family="monospace">Alerts</text>',
        f'<rect x="{label_w + 80}" y="2" width="12" height="12" rx="2" fill="#a855f7"/>',
        f'<text x="{label_w + 96}" y="13" fill="#8b949e" font-size="11" '
        f'font-family="monospace">Incidents</text>',
    ]

    y = 24
    for stat in analyst_stats:
        lines.append(
            f'<text x="{label_w - 8}" y="{y + bar_h}" fill="#ccc" '
            f'font-size="12" text-anchor="end" font-family="monospace">'
            f'{html.escape(stat.name[:14])}</text>'
        )
        a_w = int((stat.alerts_handled / max_val) * chart_w)
        i_w = int((stat.incidents_handled / max_val) * chart_w)

        lines.append(
            f'<rect x="{label_w}" y="{y}" width="{a_w}" height="{bar_h - 2}" '
            f'rx="3" fill="#3b82f6" opacity="0.85"/>'
            f'<text x="{label_w + a_w + 6}" y="{y + bar_h - 6}" fill="#eee" '
            f'font-size="11" font-family="monospace">{stat.alerts_handled}</text>'
        )
        lines.append(
            f'<rect x="{label_w}" y="{y + bar_h}" width="{i_w}" height="{bar_h - 2}" '
            f'rx="3" fill="#a855f7" opacity="0.85"/>'
            f'<text x="{label_w + i_w + 6}" y="{y + bar_h * 2 - 6}" fill="#eee" '
            f'font-size="11" font-family="monospace">{stat.incidents_handled}</text>'
        )
        y += bar_h * 2 + group_gap

    lines.append("</svg>")
    return "\n".join(lines)


def _build_sparkline_svg(values: list[float], width: int = 120, height: int = 32, color: str = "#58a6ff") -> str:
    """Build a tiny inline sparkline SVG from a list of values."""
    if len(values) < 2:
        return ""
    min_v = min(values)
    max_v = max(values)
    span = max_v - min_v if max_v != min_v else 1.0
    step = width / (len(values) - 1)
    points = []
    for i, v in enumerate(values):
        x = i * step
        y = height - 4 - ((v - min_v) / span) * (height - 8)
        points.append(f"{x:.1f},{y:.1f}")
    path = " ".join(points)
    return (
        f'<svg width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">'
        f'<polyline points="{path}" fill="none" stroke="{color}" '
        f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
        f'</svg>'
    )


def _build_kpi_gauge_svg(
    value: float,
    target: float,
    label: str,
    unit: str = "",
    lower_is_better: bool = False,
    size: int = 140,
) -> str:
    """Build a KPI gauge with target indicator and trend arrow."""
    center = size // 2
    radius = center - 18
    circumference = 2 * math.pi * radius

    if lower_is_better:
        pct = max(0, min(100, (1 - value / target) * 100)) if target > 0 else 0
        color = "#2ecc71" if value <= target else "#e74c3c"
    else:
        pct = max(0, min(100, (value / target) * 100)) if target > 0 else 0
        color = "#2ecc71" if value >= target else "#e74c3c"

    filled = (pct / 100) * circumference

    display_val = f"{value:.1f}{unit}" if unit else f"{value:.1f}"

    return f"""<svg width="{size}" height="{size + 24}" xmlns="http://www.w3.org/2000/svg">
  <circle cx="{center}" cy="{center}" r="{radius}" fill="none" stroke="#21262d" stroke-width="10"/>
  <circle cx="{center}" cy="{center}" r="{radius}" fill="none" stroke="{color}" stroke-width="10"
    stroke-dasharray="{filled:.1f} {circumference:.1f}" stroke-linecap="round"
    transform="rotate(-90 {center} {center})"/>
  <text x="{center}" y="{center - 2}" fill="#eee" font-size="16" text-anchor="middle"
    font-family="monospace" font-weight="bold">{display_val}</text>
  <text x="{center}" y="{center + 16}" fill="#8b949e" font-size="10" text-anchor="middle"
    font-family="monospace">target: {target:.1f}{unit}</text>
  <text x="{center}" y="{size + 16}" fill="#8b949e" font-size="11" text-anchor="middle"
    font-family="sans-serif">{html.escape(label)}</text>
</svg>"""


def _format_duration(seconds: float) -> str:
    """Format seconds into a human-readable duration string."""
    if seconds < 60:
        return f"{seconds:.0f}s"
    elif seconds < 3600:
        return f"{seconds / 60:.1f}m"
    else:
        return f"{seconds / 3600:.1f}h"


def generate_dashboard_html(summary: MetricsSummary) -> str:
    """Generate a complete dark-themed HTML dashboard.

    Args:
        summary: MetricsSummary with all computed metrics.

    Returns:
        Complete HTML document as a string.
    """
    m = summary.metrics

    period_text = "All time"
    if summary.period_start and summary.period_end:
        period_text = (
            f"{summary.period_start.strftime('%Y-%m-%d %H:%M')} -- "
            f"{summary.period_end.strftime('%Y-%m-%d %H:%M')}"
        )

    severity_chart = _build_bar_chart_svg(
        m.alerts_by_severity, _severity_color, width=450
    )
    status_chart = _build_bar_chart_svg(
        m.alerts_by_status, _status_color, width=450
    )
    severity_donut = _build_donut_chart_svg(
        m.alerts_by_severity, _severity_color, label="Alerts"
    )
    incident_severity_chart = _build_bar_chart_svg(
        m.incidents_by_severity, _severity_color, width=450
    )
    incident_status_chart = _build_bar_chart_svg(
        m.incidents_by_status, _status_color, width=450
    )
    sla_gauge = _build_sla_gauge_svg(m.sla_compliance_rate)
    analyst_comparison = _build_analyst_comparison_svg(summary.analyst_stats)

    mttd_gauge = _build_kpi_gauge_svg(
        m.mttd_minutes, summary.sla_config.medium_hours * 15,
        "MTTD", "m", lower_is_better=True,
    )
    mttr_gauge = _build_kpi_gauge_svg(
        m.mttr_hours, summary.sla_config.medium_hours,
        "MTTR", "h", lower_is_better=True,
    )
    fp_gauge = _build_kpi_gauge_svg(
        m.false_positive_rate, 25.0,
        "FP Rate", "%", lower_is_better=True,
    )
    sla_kpi_gauge = _build_kpi_gauge_svg(
        m.sla_compliance_rate, 90.0,
        "SLA Compliance", "%", lower_is_better=False,
    )

    # Build analyst leaderboard rows
    analyst_rows = ""
    for stat in summary.analyst_stats:
        compliance_color = _sla_gauge_color(stat.sla_compliance_rate)
        analyst_rows += f"""
        <tr>
          <td>{html.escape(stat.name)}</td>
          <td>{stat.alerts_handled}</td>
          <td>{stat.incidents_handled}</td>
          <td>{stat.false_positives}</td>
          <td>{stat.avg_response_time_hours:.1f}h</td>
          <td style="color: {compliance_color}; font-weight: bold;">
            {stat.sla_compliance_rate:.1f}%
          </td>
        </tr>"""

    report_time = summary.report_generated_at.strftime("%Y-%m-%d %H:%M:%S")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SOC Metrics Dashboard</title>
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  body {{
    background: #0d1117;
    color: #e6edf3;
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif;
    line-height: 1.6;
    padding: 24px;
    min-height: 100vh;
  }}
  .container {{ max-width: 1200px; margin: 0 auto; }}
  .header {{
    text-align: center;
    padding: 32px 0;
    border-bottom: 1px solid #21262d;
    margin-bottom: 32px;
  }}
  .header h1 {{
    font-size: 28px;
    color: #58a6ff;
    margin-bottom: 8px;
  }}
  .header .subtitle {{
    color: #8b949e;
    font-size: 14px;
  }}
  .metrics-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 16px;
    margin-bottom: 32px;
  }}
  .metric-card {{
    background: #161b22;
    border: 1px solid #21262d;
    border-radius: 8px;
    padding: 20px;
    text-align: center;
  }}
  .metric-card .label {{
    font-size: 12px;
    color: #8b949e;
    text-transform: uppercase;
    letter-spacing: 1px;
    margin-bottom: 8px;
  }}
  .metric-card .value {{
    font-size: 32px;
    font-weight: bold;
    color: #58a6ff;
    font-family: monospace;
  }}
  .metric-card .unit {{
    font-size: 13px;
    color: #8b949e;
    margin-top: 4px;
  }}
  .section {{
    margin-bottom: 32px;
  }}
  .section h2 {{
    font-size: 20px;
    color: #c9d1d9;
    margin-bottom: 16px;
    padding-bottom: 8px;
    border-bottom: 1px solid #21262d;
  }}
  .charts-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(460px, 1fr));
    gap: 24px;
  }}
  .chart-card {{
    background: #161b22;
    border: 1px solid #21262d;
    border-radius: 8px;
    padding: 20px;
  }}
  .chart-card h3 {{
    font-size: 15px;
    color: #8b949e;
    margin-bottom: 16px;
  }}
  .sla-section {{
    display: flex;
    align-items: center;
    gap: 32px;
    background: #161b22;
    border: 1px solid #21262d;
    border-radius: 8px;
    padding: 24px;
  }}
  .sla-info {{
    flex: 1;
  }}
  .sla-info p {{
    color: #8b949e;
    margin-bottom: 8px;
    font-size: 14px;
  }}
  .sla-info .threshold {{
    display: flex;
    justify-content: space-between;
    padding: 4px 0;
    border-bottom: 1px solid #21262d;
  }}
  .sla-info .threshold span:first-child {{
    text-transform: capitalize;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    background: #161b22;
    border: 1px solid #21262d;
    border-radius: 8px;
    overflow: hidden;
  }}
  th, td {{
    padding: 12px 16px;
    text-align: left;
    border-bottom: 1px solid #21262d;
  }}
  th {{
    background: #0d1117;
    color: #8b949e;
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 1px;
  }}
  td {{
    font-family: monospace;
    font-size: 14px;
  }}
  tr:hover td {{
    background: #1c2128;
  }}
  .footer {{
    text-align: center;
    padding: 24px 0;
    color: #484f58;
    font-size: 12px;
    border-top: 1px solid #21262d;
    margin-top: 32px;
  }}
  @media (max-width: 768px) {{
    .charts-grid {{
      grid-template-columns: 1fr;
    }}
    .sla-section {{
      flex-direction: column;
      text-align: center;
    }}
    .metrics-grid {{
      grid-template-columns: repeat(2, 1fr);
    }}
  }}
</style>
</head>
<body>
<div class="container">

  <div class="header">
    <h1>SOC Metrics Dashboard</h1>
    <div class="subtitle">
      Reporting Period: {html.escape(period_text)} |
      Generated: {report_time}
    </div>
  </div>

  <div class="metrics-grid">
    <div class="metric-card">
      <div class="label">Mean Time to Detect</div>
      <div class="value">{_format_duration(m.mttd_seconds)}</div>
      <div class="unit">MTTD</div>
    </div>
    <div class="metric-card">
      <div class="label">Mean Time to Respond</div>
      <div class="value">{_format_duration(m.mttr_seconds)}</div>
      <div class="unit">MTTR</div>
    </div>
    <div class="metric-card">
      <div class="label">False Positive Rate</div>
      <div class="value">{m.false_positive_rate:.1f}%</div>
      <div class="unit">of all alerts</div>
    </div>
    <div class="metric-card">
      <div class="label">Alert-to-Incident Ratio</div>
      <div class="value">{m.alert_to_incident_ratio:.1f}:1</div>
      <div class="unit">{m.total_alerts} alerts / {m.total_incidents} incidents</div>
    </div>
    <div class="metric-card">
      <div class="label">Total Alerts</div>
      <div class="value">{m.total_alerts}</div>
      <div class="unit">this period</div>
    </div>
    <div class="metric-card">
      <div class="label">Total Incidents</div>
      <div class="value">{m.total_incidents}</div>
      <div class="unit">this period</div>
    </div>
  </div>

  <div class="section">
    <h2>KPI Targets</h2>
    <div style="display:flex;justify-content:space-around;flex-wrap:wrap;background:#161b22;border:1px solid #21262d;border-radius:8px;padding:24px;">
      {mttd_gauge}
      {mttr_gauge}
      {fp_gauge}
      {sla_kpi_gauge}
    </div>
  </div>

  <div class="section">
    <h2>Alert Distribution</h2>
    <div class="charts-grid">
      <div class="chart-card">
        <h3>Severity Breakdown</h3>
        {severity_donut}
      </div>
      <div class="chart-card">
        <h3>By Severity</h3>
        {severity_chart}
      </div>
      <div class="chart-card">
        <h3>By Status</h3>
        {status_chart}
      </div>
    </div>
  </div>

  <div class="section">
    <h2>Incident Distribution</h2>
    <div class="charts-grid">
      <div class="chart-card">
        <h3>By Severity</h3>
        {incident_severity_chart}
      </div>
      <div class="chart-card">
        <h3>By Status</h3>
        {incident_status_chart}
      </div>
    </div>
  </div>

  <div class="section">
    <h2>SLA Compliance</h2>
    <div class="sla-section">
      {sla_gauge}
      <div class="sla-info">
        <p><strong>Overall SLA Compliance Rate</strong></p>
        <p>Percentage of incidents resolved within severity-based SLA thresholds:</p>
        <div class="threshold">
          <span style="color: {_severity_color('critical')};">Critical</span>
          <span>{summary.sla_config.critical_hours:.0f}h</span>
        </div>
        <div class="threshold">
          <span style="color: {_severity_color('high')};">High</span>
          <span>{summary.sla_config.high_hours:.0f}h</span>
        </div>
        <div class="threshold">
          <span style="color: {_severity_color('medium')};">Medium</span>
          <span>{summary.sla_config.medium_hours:.0f}h</span>
        </div>
        <div class="threshold">
          <span style="color: {_severity_color('low')};">Low</span>
          <span>{summary.sla_config.low_hours:.0f}h</span>
        </div>
      </div>
    </div>
  </div>

  <div class="section">
    <h2>Analyst Workload</h2>
    <div class="chart-card" style="margin-bottom:24px;">
      <h3>Alerts vs Incidents per Analyst</h3>
      {analyst_comparison}
    </div>
    <h2>Analyst Leaderboard</h2>
    <table>
      <thead>
        <tr>
          <th>Analyst</th>
          <th>Alerts</th>
          <th>Incidents</th>
          <th>False Positives</th>
          <th>Avg Response</th>
          <th>SLA Compliance</th>
        </tr>
      </thead>
      <tbody>
        {analyst_rows}
      </tbody>
    </table>
  </div>

  <div class="footer">
    SOC Metrics Dashboard -- Generated by soc-metrics-tracker
  </div>

</div>
</body>
</html>"""


def write_dashboard(summary: MetricsSummary, output_path: Path) -> Path:
    """Generate and write the HTML dashboard to a file.

    Args:
        summary: MetricsSummary with all computed metrics.
        output_path: Path to write the HTML file.

    Returns:
        Path to the written file.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    html_content = generate_dashboard_html(summary)
    output_path.write_text(html_content, encoding="utf-8")
    return output_path

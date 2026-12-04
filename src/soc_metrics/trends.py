"""Compute metric trends over weekly and monthly intervals."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from statistics import mean
from typing import Optional

from soc_metrics.metrics import (
    compute_false_positive_rate,
    compute_mttd,
    compute_mttr,
    compute_sla_compliance,
)
from soc_metrics.models import Alert, Incident, SLAConfig


def _iso_week_key(dt: datetime) -> str:
    year, week, _ = dt.isocalendar()
    return f"{year}-W{week:02d}"


def _month_key(dt: datetime) -> str:
    return dt.strftime("%Y-%m")


def _bucket_alerts(alerts: list[Alert], interval: str) -> dict[str, list[Alert]]:
    keyfn = _iso_week_key if interval == "weekly" else _month_key
    buckets: defaultdict[str, list[Alert]] = defaultdict(list)
    for a in alerts:
        buckets[keyfn(a.timestamp)].append(a)
    return dict(buckets)


def _bucket_incidents(incidents: list[Incident], interval: str) -> dict[str, list[Incident]]:
    keyfn = _iso_week_key if interval == "weekly" else _month_key
    buckets: defaultdict[str, list[Incident]] = defaultdict(list)
    for inc in incidents:
        buckets[keyfn(inc.created_at)].append(inc)
    return dict(buckets)


def compute_trends(
    alerts: list[Alert],
    incidents: list[Incident],
    sla_config: Optional[SLAConfig] = None,
    interval: str = "weekly",
) -> list[dict]:
    """Compute metrics per time bucket and return trend data.

    Returns a list of dicts sorted chronologically, each with:
        period, alert_count, incident_count, mttd_minutes, mttr_hours,
        fp_rate, sla_compliance, mttd_delta, mttr_delta, sla_delta
    """
    if sla_config is None:
        sla_config = SLAConfig()

    alert_buckets = _bucket_alerts(alerts, interval)
    incident_buckets = _bucket_incidents(incidents, interval)
    all_keys = sorted(set(alert_buckets.keys()) | set(incident_buckets.keys()))

    rows = []
    prev_mttd = None
    prev_mttr = None
    prev_sla = None

    for key in all_keys:
        bucket_alerts = alert_buckets.get(key, [])
        bucket_incidents = incident_buckets.get(key, [])

        mttd_sec = compute_mttd(bucket_alerts)
        mttr_sec = compute_mttr(bucket_incidents)
        fp_rate = compute_false_positive_rate(bucket_alerts)
        sla_rate = compute_sla_compliance(bucket_incidents, sla_config)

        mttd_min = mttd_sec / 60.0
        mttr_hr = mttr_sec / 3600.0

        mttd_delta = (mttd_min - prev_mttd) if prev_mttd is not None else 0.0
        mttr_delta = (mttr_hr - prev_mttr) if prev_mttr is not None else 0.0
        sla_delta = (sla_rate - prev_sla) if prev_sla is not None else 0.0

        rows.append({
            "period": key,
            "alert_count": len(bucket_alerts),
            "incident_count": len(bucket_incidents),
            "mttd_minutes": round(mttd_min, 1),
            "mttr_hours": round(mttr_hr, 2),
            "fp_rate": round(fp_rate, 1),
            "sla_compliance": round(sla_rate, 1),
            "mttd_delta": round(mttd_delta, 1),
            "mttr_delta": round(mttr_delta, 2),
            "sla_delta": round(sla_delta, 1),
        })

        prev_mttd = mttd_min
        prev_mttr = mttr_hr
        prev_sla = sla_rate

    return rows


def format_trend_table(rows: list[dict]) -> str:
    """Format trend data as an ASCII table for terminal output."""
    if not rows:
        return "No trend data available."

    header = (
        f"{'Period':<12} {'Alerts':>7} {'Incidents':>10} "
        f"{'MTTD':>8} {'delta':>7} "
        f"{'MTTR':>8} {'delta':>7} "
        f"{'SLA %':>7} {'delta':>7}"
    )
    sep = "-" * len(header)
    lines = [sep, header, sep]

    for r in rows:
        mttd_arrow = _arrow(r["mttd_delta"], invert=True)
        mttr_arrow = _arrow(r["mttr_delta"], invert=True)
        sla_arrow = _arrow(r["sla_delta"], invert=False)

        lines.append(
            f"{r['period']:<12} {r['alert_count']:>7} {r['incident_count']:>10} "
            f"{r['mttd_minutes']:>7.1f}m {mttd_arrow:>7} "
            f"{r['mttr_hours']:>7.2f}h {mttr_arrow:>7} "
            f"{r['sla_compliance']:>6.1f}% {sla_arrow:>7}"
        )

    lines.append(sep)
    return "\n".join(lines)


def _arrow(delta: float, invert: bool = False) -> str:
    """Return a directional indicator for a metric change.

    For MTTD/MTTR, lower is better (invert=True).
    For SLA, higher is better (invert=False).
    """
    if abs(delta) < 0.01:
        return "  --"
    if invert:
        return f" v{abs(delta):.1f}" if delta < 0 else f" ^{delta:.1f}"
    else:
        return f" ^{delta:.1f}" if delta > 0 else f" v{abs(delta):.1f}"

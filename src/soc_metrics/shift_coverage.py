"""Shift coverage analysis -- identifies gaps in analyst availability across time periods."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from soc_metrics.models import Alert, Incident, Severity


@dataclass
class ShiftSlot:
    start_hour: int
    end_hour: int
    day_of_week: str
    analysts_active: list[str]
    alerts_count: int
    incidents_count: int
    avg_response_minutes: float
    coverage_status: str


@dataclass
class CoverageGap:
    period: str
    hours: str
    alerts_unattended: int
    avg_delay_minutes: float
    severity: str


@dataclass
class CoverageReport:
    total_hours_analyzed: int
    shift_slots: list[ShiftSlot]
    coverage_gaps: list[CoverageGap]
    busiest_period: str
    quietest_period: str
    overall_coverage_rate: float
    recommendations: list[str]


DAYS_OF_WEEK = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

SHIFT_DEFINITIONS = [
    ("morning", 6, 14),
    ("afternoon", 14, 22),
    ("night", 22, 6),
]


def _get_shift_name(hour: int) -> str:
    for name, start, end in SHIFT_DEFINITIONS:
        if start < end:
            if start <= hour < end:
                return name
        else:
            if hour >= start or hour < end:
                return name
    return "unknown"


def _alert_response_minutes(alert: Alert) -> float:
    dt = alert.detection_time_seconds
    return dt / 60.0 if dt > 0 else 0.0


def analyze_coverage(
    alerts: list[Alert],
    incidents: list[Incident],
    shift_hours: int = 8,
) -> CoverageReport:
    hourly_alerts: dict[tuple[str, int], list[Alert]] = defaultdict(list)
    hourly_analysts: dict[tuple[str, int], set[str]] = defaultdict(set)

    for alert in alerts:
        dow = DAYS_OF_WEEK[alert.timestamp.weekday()]
        hour = alert.timestamp.hour
        key = (dow, hour)
        hourly_alerts[key].append(alert)
        if alert.analyst:
            hourly_analysts[key].add(alert.analyst)

    shift_slots = []
    for dow in DAYS_OF_WEEK:
        for shift_name, start, end in SHIFT_DEFINITIONS:
            if start < end:
                hours_range = range(start, end)
            else:
                hours_range = list(range(start, 24)) + list(range(0, end))

            slot_alerts = []
            slot_analysts = set()
            for h in hours_range:
                key = (dow, h)
                slot_alerts.extend(hourly_alerts.get(key, []))
                slot_analysts.update(hourly_analysts.get(key, set()))

            rts = [_alert_response_minutes(a) for a in slot_alerts]
            avg_rt = sum(rts) / max(len(rts), 1)

            slot_incidents = [
                inc for inc in incidents
                if inc.created_at.weekday() == DAYS_OF_WEEK.index(dow)
                and inc.created_at.hour in hours_range
            ]

            if not slot_analysts:
                status = "uncovered"
            elif len(slot_analysts) == 1:
                status = "minimal"
            else:
                status = "covered"

            shift_slots.append(ShiftSlot(
                start_hour=start,
                end_hour=end,
                day_of_week=dow,
                analysts_active=sorted(slot_analysts),
                alerts_count=len(slot_alerts),
                incidents_count=len(slot_incidents),
                avg_response_minutes=avg_rt,
                coverage_status=status,
            ))

    gaps = []
    for slot in shift_slots:
        if slot.coverage_status == "uncovered" and slot.alerts_count > 0:
            gaps.append(CoverageGap(
                period=f"{slot.day_of_week}",
                hours=f"{slot.start_hour:02d}:00-{slot.end_hour:02d}:00",
                alerts_unattended=slot.alerts_count,
                avg_delay_minutes=slot.avg_response_minutes,
                severity="high" if slot.alerts_count >= 5 else "medium",
            ))
        elif slot.coverage_status == "minimal" and slot.alerts_count >= 10:
            gaps.append(CoverageGap(
                period=f"{slot.day_of_week}",
                hours=f"{slot.start_hour:02d}:00-{slot.end_hour:02d}:00",
                alerts_unattended=0,
                avg_delay_minutes=slot.avg_response_minutes,
                severity="low",
            ))

    alert_counts = [(s.day_of_week, _get_shift_name(s.start_hour), s.alerts_count) for s in shift_slots]
    busiest = max(alert_counts, key=lambda x: x[2]) if alert_counts else ("N/A", "N/A", 0)
    quietest = min(alert_counts, key=lambda x: x[2]) if alert_counts else ("N/A", "N/A", 0)

    covered_slots = sum(1 for s in shift_slots if s.coverage_status != "uncovered")
    overall_coverage = covered_slots / max(len(shift_slots), 1)

    recommendations = []
    uncovered_nights = [
        g for g in gaps
        if g.hours.startswith("22") or g.hours.startswith("0")
    ]
    if uncovered_nights:
        recommendations.append("Add overnight analyst coverage -- alerts going unattended during night shifts")

    weekend_gaps = [
        g for g in gaps
        if g.period in ("Saturday", "Sunday")
    ]
    if weekend_gaps:
        recommendations.append("Weekend coverage gaps detected -- consider on-call rotation")

    high_load = [
        s for s in shift_slots
        if s.alerts_count >= 20 and len(s.analysts_active) <= 1
    ]
    if high_load:
        recommendations.append("High alert volume with single analyst -- add backup coverage")

    return CoverageReport(
        total_hours_analyzed=len(shift_slots) * 8,
        shift_slots=shift_slots,
        coverage_gaps=gaps,
        busiest_period=f"{busiest[0]} {busiest[1]} ({busiest[2]} alerts)",
        quietest_period=f"{quietest[0]} {quietest[1]} ({quietest[2]} alerts)",
        overall_coverage_rate=overall_coverage,
        recommendations=recommendations,
    )


def print_coverage_report(report: CoverageReport) -> None:
    print("=" * 70)
    print("  SHIFT COVERAGE ANALYSIS")
    print("=" * 70)
    print(f"  Overall coverage: {report.overall_coverage_rate:.0%}")
    print(f"  Busiest: {report.busiest_period}")
    print(f"  Quietest: {report.quietest_period}")

    if report.coverage_gaps:
        print(f"\n  Coverage gaps ({len(report.coverage_gaps)}):")
        for gap in report.coverage_gaps:
            print(
                f"    [{gap.severity.upper()}] {gap.period} {gap.hours}: "
                f"{gap.alerts_unattended} unattended alerts, "
                f"avg delay {gap.avg_delay_minutes:.1f}min"
            )

    print(f"\n  Shift detail:")
    print(f"  {'Day':<12} {'Shift':<10} {'Alerts':>7} {'Analysts':>9} {'Status':<10} {'Avg RT':>8}")
    print("  " + "-" * 60)
    for slot in report.shift_slots:
        if slot.alerts_count == 0 and slot.coverage_status == "uncovered":
            continue
        shift = _get_shift_name(slot.start_hour)
        print(
            f"  {slot.day_of_week:<12} {shift:<10} {slot.alerts_count:>7} "
            f"{len(slot.analysts_active):>9} {slot.coverage_status:<10} "
            f"{slot.avg_response_minutes:>7.1f}m"
        )

    if report.recommendations:
        print(f"\n  Recommendations:")
        for r in report.recommendations:
            print(f"    - {r}")

    print("=" * 70)

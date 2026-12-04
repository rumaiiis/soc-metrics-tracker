"""Analyst performance benchmarking -- compares individual vs team baselines."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import timedelta

from soc_metrics.models import Alert, AlertStatus, Incident, Severity, SLAConfig


@dataclass
class AnalystBenchmark:
    name: str
    alerts_handled: int
    incidents_handled: int
    avg_response_minutes: float
    median_response_minutes: float
    false_positive_rate: float
    sla_compliance: float
    escalation_rate: float
    grade: str
    score: float
    strengths: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)


@dataclass
class TeamBaseline:
    avg_response_minutes: float
    median_response_minutes: float
    avg_fp_rate: float
    avg_sla_compliance: float
    alerts_per_analyst: float
    incidents_per_analyst: float


@dataclass
class BenchmarkReport:
    team_baseline: TeamBaseline
    analyst_benchmarks: list[AnalystBenchmark]
    top_performer: str
    needs_attention: list[str]
    recommendations: list[str]


def _response_times(alerts: list[Alert]) -> list[float]:
    times = []
    for a in alerts:
        dt = a.detection_time_seconds
        if dt > 0:
            times.append(dt / 60.0)
    return sorted(times)


def _median(values: list[float]) -> float:
    if not values:
        return 0.0
    n = len(values)
    if n % 2 == 0:
        return (values[n // 2 - 1] + values[n // 2]) / 2
    return values[n // 2]


def _grade(score: float) -> str:
    if score >= 90:
        return "A"
    elif score >= 80:
        return "B"
    elif score >= 70:
        return "C"
    elif score >= 60:
        return "D"
    return "F"


def compute_benchmarks(
    alerts: list[Alert],
    incidents: list[Incident],
    sla_config: SLAConfig,
) -> BenchmarkReport:
    alerts_by_analyst: dict[str, list[Alert]] = defaultdict(list)
    incidents_by_analyst: dict[str, list[Incident]] = defaultdict(list)

    for a in alerts:
        if a.analyst:
            alerts_by_analyst[a.analyst].append(a)
    for inc in incidents:
        if inc.analyst:
            incidents_by_analyst[inc.analyst].append(inc)

    all_analysts = set(alerts_by_analyst.keys()) | set(incidents_by_analyst.keys())
    if not all_analysts:
        return BenchmarkReport(
            team_baseline=TeamBaseline(0, 0, 0, 0, 0, 0),
            analyst_benchmarks=[],
            top_performer="",
            needs_attention=[],
            recommendations=[],
        )

    all_response_times = _response_times(alerts)
    team_avg_rt = sum(all_response_times) / max(len(all_response_times), 1)
    team_median_rt = _median(all_response_times)

    total_fp = sum(1 for a in alerts if a.is_false_positive)
    team_fp_rate = total_fp / max(len(alerts), 1)

    sla_pass = 0
    sla_total = 0
    for inc in incidents:
        if inc.resolution_time_seconds is not None:
            threshold = sla_config.get_threshold_seconds(inc.severity)
            sla_total += 1
            if inc.resolution_time_seconds <= threshold:
                sla_pass += 1

    team_sla = sla_pass / max(sla_total, 1)

    baseline = TeamBaseline(
        avg_response_minutes=team_avg_rt,
        median_response_minutes=team_median_rt,
        avg_fp_rate=team_fp_rate,
        avg_sla_compliance=team_sla,
        alerts_per_analyst=len(alerts) / max(len(all_analysts), 1),
        incidents_per_analyst=len(incidents) / max(len(all_analysts), 1),
    )

    benchmarks = []
    for analyst in sorted(all_analysts):
        a_alerts = alerts_by_analyst.get(analyst, [])
        a_incidents = incidents_by_analyst.get(analyst, [])

        rts = _response_times(a_alerts)
        avg_rt = sum(rts) / max(len(rts), 1)
        med_rt = _median(rts)

        fp_count = sum(1 for a in a_alerts if a.is_false_positive)
        fp_rate = fp_count / max(len(a_alerts), 1)

        a_sla_pass = 0
        a_sla_total = 0
        for inc in a_incidents:
            if inc.resolution_time_seconds is not None:
                threshold = sla_config.get_threshold_seconds(inc.severity)
                a_sla_total += 1
                if inc.resolution_time_seconds <= threshold:
                    a_sla_pass += 1
        sla_comp = a_sla_pass / max(a_sla_total, 1)

        escalation_count = sum(
            1 for inc in a_incidents
            if inc.severity in (Severity.CRITICAL, Severity.HIGH)
        )
        esc_rate = escalation_count / max(len(a_incidents), 1)

        score = 0.0
        if team_avg_rt > 0:
            speed_score = min(100, (team_avg_rt / max(avg_rt, 0.1)) * 25)
        else:
            speed_score = 25.0
        score += speed_score

        volume_score = min(25, (len(a_alerts) / max(baseline.alerts_per_analyst, 1)) * 25)
        score += volume_score

        sla_score = sla_comp * 25
        score += sla_score

        fp_score = max(0, 25 - fp_rate * 100)
        score += fp_score

        score = min(100, score)

        strengths = []
        improvements = []

        if avg_rt < team_avg_rt * 0.8:
            strengths.append("Faster than team average response time")
        elif avg_rt > team_avg_rt * 1.5:
            improvements.append("Response time significantly above team average")

        if fp_rate < team_fp_rate * 0.5:
            strengths.append("Low false positive rate")
        elif fp_rate > team_fp_rate * 1.5:
            improvements.append("High false positive rate -- review triage accuracy")

        if sla_comp > team_sla * 1.1:
            strengths.append("Strong SLA compliance")
        elif sla_comp < team_sla * 0.8:
            improvements.append("SLA compliance below team baseline")

        if len(a_alerts) > baseline.alerts_per_analyst * 1.2:
            strengths.append("High alert throughput")

        benchmarks.append(AnalystBenchmark(
            name=analyst,
            alerts_handled=len(a_alerts),
            incidents_handled=len(a_incidents),
            avg_response_minutes=avg_rt,
            median_response_minutes=med_rt,
            false_positive_rate=fp_rate,
            sla_compliance=sla_comp,
            escalation_rate=esc_rate,
            grade=_grade(score),
            score=round(score, 1),
            strengths=strengths,
            improvements=improvements,
        ))

    benchmarks.sort(key=lambda b: b.score, reverse=True)

    top = benchmarks[0].name if benchmarks else ""
    needs_attention = [b.name for b in benchmarks if b.score < 60]

    recommendations = []
    if any(b.false_positive_rate > 0.3 for b in benchmarks):
        recommendations.append("Schedule triage calibration session for analysts with high FP rates")
    if any(b.sla_compliance < 0.7 for b in benchmarks):
        recommendations.append("Review workload distribution -- some analysts may be overloaded")
    if len(all_analysts) < 3 and len(alerts) > 500:
        recommendations.append("Consider adding headcount -- alert volume high for team size")

    return BenchmarkReport(
        team_baseline=baseline,
        analyst_benchmarks=benchmarks,
        top_performer=top,
        needs_attention=needs_attention,
        recommendations=recommendations,
    )


def print_benchmark_report(report: BenchmarkReport) -> None:
    print("=" * 70)
    print("  ANALYST PERFORMANCE BENCHMARKS")
    print("=" * 70)
    b = report.team_baseline
    print(f"  Team baseline:")
    print(f"    Avg response: {b.avg_response_minutes:.1f} min")
    print(f"    FP rate: {b.avg_fp_rate:.1%}")
    print(f"    SLA compliance: {b.avg_sla_compliance:.1%}")
    print(f"    Alerts/analyst: {b.alerts_per_analyst:.0f}")

    print(f"\n  {'Analyst':<18} {'Grade':>5} {'Score':>6} {'Alerts':>7} {'Avg RT':>8} {'FP%':>6} {'SLA%':>6}")
    print("  " + "-" * 60)
    for ab in report.analyst_benchmarks:
        print(
            f"  {ab.name:<18} {ab.grade:>5} {ab.score:>6.1f} "
            f"{ab.alerts_handled:>7} {ab.avg_response_minutes:>7.1f}m "
            f"{ab.false_positive_rate:>5.0%} {ab.sla_compliance:>5.0%}"
        )

    if report.top_performer:
        print(f"\n  Top performer: {report.top_performer}")
    if report.needs_attention:
        print(f"  Needs attention: {', '.join(report.needs_attention)}")

    if report.recommendations:
        print(f"\n  Recommendations:")
        for r in report.recommendations:
            print(f"    - {r}")

    print("=" * 70)

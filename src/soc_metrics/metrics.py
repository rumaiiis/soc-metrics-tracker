"""Compute SOC performance metrics from alert and incident data."""

from __future__ import annotations

from collections import Counter, defaultdict
from statistics import mean

from soc_metrics.models import (
    Alert,
    AnalystStats,
    Incident,
    MetricsSummary,
    SLAConfig,
    SOCMetrics,
)


def compute_mttd(alerts: list[Alert]) -> float:
    """Compute Mean Time to Detect (MTTD) in seconds.

    MTTD is the average time from event occurrence to alert creation.

    Args:
        alerts: List of Alert objects.

    Returns:
        MTTD in seconds, or 0.0 if no alerts.
    """
    detection_times = [a.detection_time_seconds for a in alerts]
    if not detection_times:
        return 0.0
    return mean(detection_times)


def compute_mttr(incidents: list[Incident]) -> float:
    """Compute Mean Time to Respond (MTTR) in seconds.

    MTTR is the average time from alert creation to incident resolution.
    Only resolved/closed incidents are included.

    Args:
        incidents: List of Incident objects.

    Returns:
        MTTR in seconds, or 0.0 if no resolved incidents.
    """
    resolution_times = [
        i.resolution_time_seconds
        for i in incidents
        if i.resolution_time_seconds is not None
    ]
    if not resolution_times:
        return 0.0
    return mean(resolution_times)


def compute_false_positive_rate(alerts: list[Alert]) -> float:
    """Compute the false positive rate as a percentage.

    Args:
        alerts: List of Alert objects.

    Returns:
        False positive rate as a percentage (0-100), or 0.0 if no alerts.
    """
    if not alerts:
        return 0.0
    fp_count = sum(1 for a in alerts if a.is_false_positive)
    return (fp_count / len(alerts)) * 100.0


def compute_alert_to_incident_ratio(
    alerts: list[Alert], incidents: list[Incident]
) -> float:
    """Compute the alert-to-incident ratio.

    Args:
        alerts: List of Alert objects.
        incidents: List of Incident objects.

    Returns:
        Ratio of total alerts to total incidents, or 0.0 if no incidents.
    """
    if not incidents:
        return 0.0
    return len(alerts) / len(incidents)


def compute_sla_compliance(
    incidents: list[Incident],
    sla_config: SLAConfig | None = None,
) -> float:
    """Compute the SLA compliance rate as a percentage.

    An incident is SLA-compliant if it was resolved within the SLA threshold
    for its severity level.

    Args:
        incidents: List of Incident objects.
        sla_config: SLA configuration thresholds. Defaults to standard config.

    Returns:
        SLA compliance rate as a percentage (0-100), or 0.0 if no resolved incidents.
    """
    if sla_config is None:
        sla_config = SLAConfig()

    resolved = [i for i in incidents if i.resolution_time_seconds is not None]
    if not resolved:
        return 0.0

    compliant = 0
    for incident in resolved:
        threshold = sla_config.get_threshold_seconds(incident.severity)
        resolution_time = incident.resolution_time_seconds
        if resolution_time is not None and resolution_time <= threshold:
            compliant += 1

    return (compliant / len(resolved)) * 100.0


def compute_analyst_stats(
    alerts: list[Alert],
    incidents: list[Incident],
    sla_config: SLAConfig | None = None,
) -> list[AnalystStats]:
    """Compute per-analyst performance statistics.

    Args:
        alerts: List of Alert objects.
        incidents: List of Incident objects.
        sla_config: SLA configuration thresholds.

    Returns:
        List of AnalystStats sorted by incidents handled (descending).
    """
    if sla_config is None:
        sla_config = SLAConfig()

    # Count alerts per analyst
    alerts_per_analyst: Counter[str] = Counter()
    fp_per_analyst: Counter[str] = Counter()
    for alert in alerts:
        alerts_per_analyst[alert.analyst] += 1
        if alert.is_false_positive:
            fp_per_analyst[alert.analyst] += 1

    # Count incidents and response times per analyst
    incidents_per_analyst: Counter[str] = Counter()
    response_times: defaultdict[str, list[float]] = defaultdict(list)
    sla_compliant: defaultdict[str, list[bool]] = defaultdict(list)

    for incident in incidents:
        incidents_per_analyst[incident.analyst] += 1
        if incident.resolution_time_seconds is not None:
            response_times[incident.analyst].append(incident.resolution_time_seconds)
            threshold = sla_config.get_threshold_seconds(incident.severity)
            sla_compliant[incident.analyst].append(
                incident.resolution_time_seconds <= threshold
            )

    # Build stats for all analysts
    all_analysts = set(alerts_per_analyst.keys()) | set(incidents_per_analyst.keys())
    stats: list[AnalystStats] = []

    for analyst in sorted(all_analysts):
        avg_response = 0.0
        if response_times[analyst]:
            avg_response = mean(response_times[analyst]) / 3600.0

        compliance = 0.0
        if sla_compliant[analyst]:
            compliance = (
                sum(1 for c in sla_compliant[analyst] if c)
                / len(sla_compliant[analyst])
            ) * 100.0

        stats.append(
            AnalystStats(
                name=analyst,
                alerts_handled=alerts_per_analyst.get(analyst, 0),
                incidents_handled=incidents_per_analyst.get(analyst, 0),
                false_positives=fp_per_analyst.get(analyst, 0),
                avg_response_time_hours=round(avg_response, 2),
                sla_compliance_rate=round(compliance, 1),
            )
        )

    # Sort by incidents handled descending
    stats.sort(key=lambda s: s.incidents_handled, reverse=True)
    return stats


def compute_severity_distribution(
    alerts: list[Alert],
) -> dict[str, int]:
    """Count alerts by severity level.

    Args:
        alerts: List of Alert objects.

    Returns:
        Dictionary mapping severity name to count.
    """
    counter: Counter[str] = Counter()
    for alert in alerts:
        counter[alert.severity.value] += 1
    return dict(counter)


def compute_status_distribution(
    alerts: list[Alert],
) -> dict[str, int]:
    """Count alerts by status.

    Args:
        alerts: List of Alert objects.

    Returns:
        Dictionary mapping status name to count.
    """
    counter: Counter[str] = Counter()
    for alert in alerts:
        counter[alert.status.value] += 1
    return dict(counter)


def compute_incident_severity_distribution(
    incidents: list[Incident],
) -> dict[str, int]:
    """Count incidents by severity level.

    Args:
        incidents: List of Incident objects.

    Returns:
        Dictionary mapping severity name to count.
    """
    counter: Counter[str] = Counter()
    for incident in incidents:
        counter[incident.severity.value] += 1
    return dict(counter)


def compute_incident_status_distribution(
    incidents: list[Incident],
) -> dict[str, int]:
    """Count incidents by status.

    Args:
        incidents: List of Incident objects.

    Returns:
        Dictionary mapping status name to count.
    """
    counter: Counter[str] = Counter()
    for incident in incidents:
        counter[incident.status.value] += 1
    return dict(counter)


def compute_all_metrics(
    alerts: list[Alert],
    incidents: list[Incident],
    sla_config: SLAConfig | None = None,
) -> MetricsSummary:
    """Compute all SOC metrics and return a complete summary.

    Args:
        alerts: List of Alert objects.
        incidents: List of Incident objects.
        sla_config: SLA configuration thresholds.

    Returns:
        MetricsSummary with all computed metrics.
    """
    if sla_config is None:
        sla_config = SLAConfig()

    soc_metrics = SOCMetrics(
        mttd_seconds=compute_mttd(alerts),
        mttr_seconds=compute_mttr(incidents),
        false_positive_rate=compute_false_positive_rate(alerts),
        alert_to_incident_ratio=compute_alert_to_incident_ratio(alerts, incidents),
        total_alerts=len(alerts),
        total_incidents=len(incidents),
        sla_compliance_rate=compute_sla_compliance(incidents, sla_config),
        alerts_by_severity=compute_severity_distribution(alerts),
        incidents_by_severity=compute_incident_severity_distribution(incidents),
        alerts_by_status=compute_status_distribution(alerts),
        incidents_by_status=compute_incident_status_distribution(incidents),
    )

    analyst_stats = compute_analyst_stats(alerts, incidents, sla_config)

    # Determine reporting period
    period_start = None
    period_end = None
    if alerts:
        timestamps = [a.timestamp for a in alerts]
        period_start = min(timestamps)
        period_end = max(timestamps)

    return MetricsSummary(
        metrics=soc_metrics,
        analyst_stats=analyst_stats,
        sla_config=sla_config,
        period_start=period_start,
        period_end=period_end,
    )

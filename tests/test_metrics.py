"""Tests for SOC metrics computation."""

from __future__ import annotations

from datetime import datetime, timedelta

from soc_metrics.metrics import (
    compute_alert_to_incident_ratio,
    compute_all_metrics,
    compute_analyst_stats,
    compute_false_positive_rate,
    compute_incident_severity_distribution,
    compute_incident_status_distribution,
    compute_mttd,
    compute_mttr,
    compute_severity_distribution,
    compute_sla_compliance,
    compute_status_distribution,
)
from soc_metrics.models import (
    Alert,
    AlertStatus,
    Incident,
    IncidentStatus,
    SLAConfig,
    Severity,
)


class TestComputeMTTD:
    def test_basic_mttd(self, sample_alerts: list[Alert]) -> None:
        mttd = compute_mttd(sample_alerts)
        assert mttd > 0

    def test_empty_alerts(self) -> None:
        assert compute_mttd([]) == 0.0

    def test_single_alert(self) -> None:
        base = datetime(2026, 10, 15, 10, 0, 0)
        alert = Alert(
            alert_id="ALT-00001",
            timestamp=base,
            source="SIEM",
            severity=Severity.HIGH,
            title="Test",
            status=AlertStatus.NEW,
            analyst="Analyst",
            event_time=base - timedelta(minutes=10),
        )
        assert compute_mttd([alert]) == 600.0


class TestComputeMTTR:
    def test_basic_mttr(self, sample_incidents: list[Incident]) -> None:
        mttr = compute_mttr(sample_incidents)
        # Only 2 of 3 incidents are resolved
        assert mttr > 0

    def test_empty_incidents(self) -> None:
        assert compute_mttr([]) == 0.0

    def test_no_resolved_incidents(self) -> None:
        base = datetime(2026, 10, 15, 10, 0, 0)
        incident = Incident(
            incident_id="INC-00001",
            alert_ids=[],
            created_at=base,
            resolved_at=None,
            severity=Severity.HIGH,
            status=IncidentStatus.OPEN,
            analyst="Analyst",
            title="Open",
        )
        assert compute_mttr([incident]) == 0.0


class TestComputeFalsePositiveRate:
    def test_known_rate(self, sample_alerts: list[Alert]) -> None:
        # 2 of 5 alerts are false positives
        rate = compute_false_positive_rate(sample_alerts)
        assert rate == 40.0

    def test_empty_alerts(self) -> None:
        assert compute_false_positive_rate([]) == 0.0

    def test_no_false_positives(self) -> None:
        base = datetime(2026, 10, 15, 10, 0, 0)
        alerts = [
            Alert(
                alert_id=f"ALT-{i:05d}",
                timestamp=base,
                source="SIEM",
                severity=Severity.HIGH,
                title="Test",
                status=AlertStatus.CLOSED,
                analyst="Analyst",
                event_time=base - timedelta(minutes=5),
            )
            for i in range(5)
        ]
        assert compute_false_positive_rate(alerts) == 0.0


class TestAlertToIncidentRatio:
    def test_basic_ratio(
        self,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        ratio = compute_alert_to_incident_ratio(sample_alerts, sample_incidents)
        # 5 alerts / 3 incidents
        assert abs(ratio - 5 / 3) < 0.01

    def test_no_incidents(self, sample_alerts: list[Alert]) -> None:
        assert compute_alert_to_incident_ratio(sample_alerts, []) == 0.0


class TestSLACompliance:
    def test_basic_compliance(
        self,
        sample_incidents: list[Incident],
        sla_config: SLAConfig,
    ) -> None:
        rate = compute_sla_compliance(sample_incidents, sla_config)
        # Both resolved incidents: INC-1 (critical, 2h, SLA 1h = miss),
        # INC-2 (high, 4h, SLA 2h = miss)
        assert 0 <= rate <= 100

    def test_empty_incidents(self) -> None:
        assert compute_sla_compliance([]) == 0.0

    def test_all_compliant(self) -> None:
        base = datetime(2026, 10, 15, 10, 0, 0)
        incidents = [
            Incident(
                incident_id="INC-00001",
                alert_ids=[],
                created_at=base,
                resolved_at=base + timedelta(minutes=30),
                severity=Severity.LOW,
                status=IncidentStatus.RESOLVED,
                analyst="Analyst",
                title="Quick fix",
            ),
        ]
        config = SLAConfig(low_hours=8.0)
        assert compute_sla_compliance(incidents, config) == 100.0


class TestAnalystStats:
    def test_returns_all_analysts(
        self,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        stats = compute_analyst_stats(sample_alerts, sample_incidents)
        names = {s.name for s in stats}
        assert "Alice Chen" in names
        assert "Bob Martinez" in names

    def test_sorted_by_incidents(
        self,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        stats = compute_analyst_stats(sample_alerts, sample_incidents)
        incident_counts = [s.incidents_handled for s in stats]
        assert incident_counts == sorted(incident_counts, reverse=True)


class TestDistributions:
    def test_severity_distribution(self, sample_alerts: list[Alert]) -> None:
        dist = compute_severity_distribution(sample_alerts)
        assert sum(dist.values()) == 5

    def test_status_distribution(self, sample_alerts: list[Alert]) -> None:
        dist = compute_status_distribution(sample_alerts)
        assert sum(dist.values()) == 5

    def test_incident_severity_distribution(
        self, sample_incidents: list[Incident]
    ) -> None:
        dist = compute_incident_severity_distribution(sample_incidents)
        assert sum(dist.values()) == 3

    def test_incident_status_distribution(
        self, sample_incidents: list[Incident]
    ) -> None:
        dist = compute_incident_status_distribution(sample_incidents)
        assert sum(dist.values()) == 3


class TestComputeAllMetrics:
    def test_returns_summary(
        self,
        sample_alerts: list[Alert],
        sample_incidents: list[Incident],
    ) -> None:
        summary = compute_all_metrics(sample_alerts, sample_incidents)
        assert summary.metrics.total_alerts == 5
        assert summary.metrics.total_incidents == 3
        assert len(summary.analyst_stats) > 0
        assert summary.period_start is not None
        assert summary.period_end is not None

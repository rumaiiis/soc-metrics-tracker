"""Tests for SOC metrics data models."""

from __future__ import annotations

from datetime import datetime, timedelta

from soc_metrics.models import (
    Alert,
    AlertStatus,
    AnalystStats,
    Incident,
    IncidentStatus,
    MetricsSummary,
    SLAConfig,
    SOCMetrics,
    Severity,
)


class TestSeverity:
    def test_severity_values(self) -> None:
        assert Severity.CRITICAL.value == "critical"
        assert Severity.HIGH.value == "high"
        assert Severity.MEDIUM.value == "medium"
        assert Severity.LOW.value == "low"

    def test_severity_from_string(self) -> None:
        assert Severity("critical") == Severity.CRITICAL
        assert Severity("low") == Severity.LOW


class TestAlert:
    def test_detection_time_seconds(self) -> None:
        base = datetime(2026, 10, 15, 10, 0, 0)
        alert = Alert(
            alert_id="ALT-00001",
            timestamp=base,
            source="SIEM",
            severity=Severity.HIGH,
            title="Test alert",
            status=AlertStatus.NEW,
            analyst="Test Analyst",
            event_time=base - timedelta(minutes=15),
        )
        assert alert.detection_time_seconds == 900.0

    def test_is_false_positive_true(self) -> None:
        base = datetime(2026, 10, 15, 10, 0, 0)
        alert = Alert(
            alert_id="ALT-00002",
            timestamp=base,
            source="SIEM",
            severity=Severity.LOW,
            title="FP alert",
            status=AlertStatus.FALSE_POSITIVE,
            analyst="Test Analyst",
            event_time=base - timedelta(minutes=5),
        )
        assert alert.is_false_positive is True

    def test_is_false_positive_false(self) -> None:
        base = datetime(2026, 10, 15, 10, 0, 0)
        alert = Alert(
            alert_id="ALT-00003",
            timestamp=base,
            source="SIEM",
            severity=Severity.MEDIUM,
            title="Real alert",
            status=AlertStatus.CLOSED,
            analyst="Test Analyst",
            event_time=base - timedelta(minutes=20),
        )
        assert alert.is_false_positive is False


class TestIncident:
    def test_resolution_time_resolved(self) -> None:
        base = datetime(2026, 10, 15, 10, 0, 0)
        incident = Incident(
            incident_id="INC-00001",
            alert_ids=["ALT-00001"],
            created_at=base,
            resolved_at=base + timedelta(hours=3),
            severity=Severity.HIGH,
            status=IncidentStatus.RESOLVED,
            analyst="Test Analyst",
            title="Test incident",
        )
        assert incident.resolution_time_seconds == 10800.0

    def test_resolution_time_none_when_unresolved(self) -> None:
        base = datetime(2026, 10, 15, 10, 0, 0)
        incident = Incident(
            incident_id="INC-00002",
            alert_ids=["ALT-00001"],
            created_at=base,
            resolved_at=None,
            severity=Severity.MEDIUM,
            status=IncidentStatus.OPEN,
            analyst="Test Analyst",
            title="Open incident",
        )
        assert incident.resolution_time_seconds is None

    def test_is_resolved(self) -> None:
        base = datetime(2026, 10, 15, 10, 0, 0)
        resolved = Incident(
            incident_id="INC-00003",
            alert_ids=[],
            created_at=base,
            resolved_at=base + timedelta(hours=1),
            severity=Severity.LOW,
            status=IncidentStatus.RESOLVED,
            analyst="Test Analyst",
            title="Resolved",
        )
        assert resolved.is_resolved is True

        closed = Incident(
            incident_id="INC-00004",
            alert_ids=[],
            created_at=base,
            resolved_at=base + timedelta(hours=2),
            severity=Severity.LOW,
            status=IncidentStatus.CLOSED,
            analyst="Test Analyst",
            title="Closed",
        )
        assert closed.is_resolved is True

    def test_is_not_resolved(self) -> None:
        base = datetime(2026, 10, 15, 10, 0, 0)
        incident = Incident(
            incident_id="INC-00005",
            alert_ids=[],
            created_at=base,
            resolved_at=None,
            severity=Severity.HIGH,
            status=IncidentStatus.INVESTIGATING,
            analyst="Test Analyst",
            title="Investigating",
        )
        assert incident.is_resolved is False


class TestSLAConfig:
    def test_default_thresholds(self) -> None:
        config = SLAConfig()
        assert config.critical_hours == 1.0
        assert config.high_hours == 2.0
        assert config.medium_hours == 4.0
        assert config.low_hours == 8.0

    def test_get_threshold_seconds(self) -> None:
        config = SLAConfig(critical_hours=1.0, high_hours=2.0)
        assert config.get_threshold_seconds(Severity.CRITICAL) == 3600.0
        assert config.get_threshold_seconds(Severity.HIGH) == 7200.0


class TestSOCMetrics:
    def test_mttd_minutes(self) -> None:
        metrics = SOCMetrics(mttd_seconds=600.0)
        assert metrics.mttd_minutes == 10.0

    def test_mttr_hours(self) -> None:
        metrics = SOCMetrics(mttr_seconds=7200.0)
        assert metrics.mttr_hours == 2.0


class TestAnalystStats:
    def test_defaults(self) -> None:
        stats = AnalystStats(name="Test Analyst")
        assert stats.alerts_handled == 0
        assert stats.incidents_handled == 0
        assert stats.false_positives == 0
        assert stats.avg_response_time_hours == 0.0
        assert stats.sla_compliance_rate == 0.0


class TestMetricsSummary:
    def test_creation(self) -> None:
        summary = MetricsSummary(metrics=SOCMetrics())
        assert summary.metrics.total_alerts == 0
        assert summary.analyst_stats == []
        assert summary.period_start is None

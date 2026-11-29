"""Data models for SOC metrics tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class Severity(str, Enum):
    """Alert and incident severity levels."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class AlertStatus(str, Enum):
    """Alert lifecycle status."""

    NEW = "new"
    TRIAGED = "triaged"
    CLOSED = "closed"
    FALSE_POSITIVE = "false_positive"


class IncidentStatus(str, Enum):
    """Incident lifecycle status."""

    OPEN = "open"
    INVESTIGATING = "investigating"
    RESOLVED = "resolved"
    CLOSED = "closed"


@dataclass
class Alert:
    """Represents a single security alert."""

    alert_id: str
    timestamp: datetime
    source: str
    severity: Severity
    title: str
    status: AlertStatus
    analyst: str
    event_time: datetime

    @property
    def detection_time_seconds(self) -> float:
        """Time from event occurrence to alert creation, in seconds."""
        return (self.timestamp - self.event_time).total_seconds()

    @property
    def is_false_positive(self) -> bool:
        """Whether the alert was classified as a false positive."""
        return self.status == AlertStatus.FALSE_POSITIVE


@dataclass
class Incident:
    """Represents a security incident composed of one or more alerts."""

    incident_id: str
    alert_ids: list[str]
    created_at: datetime
    resolved_at: Optional[datetime]
    severity: Severity
    status: IncidentStatus
    analyst: str
    title: str

    @property
    def resolution_time_seconds(self) -> Optional[float]:
        """Time from incident creation to resolution, in seconds."""
        if self.resolved_at is None:
            return None
        return (self.resolved_at - self.created_at).total_seconds()

    @property
    def is_resolved(self) -> bool:
        """Whether the incident has been resolved or closed."""
        return self.status in (IncidentStatus.RESOLVED, IncidentStatus.CLOSED)


@dataclass
class AnalystStats:
    """Performance statistics for a single SOC analyst."""

    name: str
    alerts_handled: int = 0
    incidents_handled: int = 0
    false_positives: int = 0
    avg_response_time_hours: float = 0.0
    sla_compliance_rate: float = 0.0


@dataclass
class SLAConfig:
    """SLA configuration thresholds."""

    critical_hours: float = 1.0
    high_hours: float = 2.0
    medium_hours: float = 4.0
    low_hours: float = 8.0

    def get_threshold_seconds(self, severity: Severity) -> float:
        """Return the SLA threshold in seconds for a given severity."""
        mapping: dict[Severity, float] = {
            Severity.CRITICAL: self.critical_hours,
            Severity.HIGH: self.high_hours,
            Severity.MEDIUM: self.medium_hours,
            Severity.LOW: self.low_hours,
        }
        return mapping[severity] * 3600.0


@dataclass
class SOCMetrics:
    """Computed SOC performance metrics."""

    mttd_seconds: float = 0.0
    mttr_seconds: float = 0.0
    false_positive_rate: float = 0.0
    alert_to_incident_ratio: float = 0.0
    total_alerts: int = 0
    total_incidents: int = 0
    sla_compliance_rate: float = 0.0
    alerts_by_severity: dict[str, int] = field(default_factory=dict)
    incidents_by_severity: dict[str, int] = field(default_factory=dict)
    alerts_by_status: dict[str, int] = field(default_factory=dict)
    incidents_by_status: dict[str, int] = field(default_factory=dict)

    @property
    def mttd_minutes(self) -> float:
        """Mean Time to Detect in minutes."""
        return self.mttd_seconds / 60.0

    @property
    def mttr_hours(self) -> float:
        """Mean Time to Respond in hours."""
        return self.mttr_seconds / 3600.0


@dataclass
class MetricsSummary:
    """Complete metrics summary combining all computed data."""

    metrics: SOCMetrics
    analyst_stats: list[AnalystStats] = field(default_factory=list)
    sla_config: SLAConfig = field(default_factory=SLAConfig)
    report_generated_at: datetime = field(default_factory=datetime.now)
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None

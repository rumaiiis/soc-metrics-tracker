"""Shared fixtures for SOC metrics tests."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from soc_metrics.models import (
    Alert,
    AlertStatus,
    Incident,
    IncidentStatus,
    SLAConfig,
    Severity,
)


@pytest.fixture
def sample_alerts() -> list[Alert]:
    """Create a list of sample Alert objects for testing."""
    base_time = datetime(2026, 10, 15, 10, 0, 0)
    return [
        Alert(
            alert_id="ALT-00001",
            timestamp=base_time,
            source="Sentinel SIEM",
            severity=Severity.CRITICAL,
            title="Ransomware execution detected",
            status=AlertStatus.CLOSED,
            analyst="Alice Chen",
            event_time=base_time - timedelta(minutes=10),
        ),
        Alert(
            alert_id="ALT-00002",
            timestamp=base_time + timedelta(hours=1),
            source="CrowdStrike EDR",
            severity=Severity.HIGH,
            title="Suspicious PowerShell execution",
            status=AlertStatus.TRIAGED,
            analyst="Bob Martinez",
            event_time=base_time + timedelta(hours=1) - timedelta(minutes=30),
        ),
        Alert(
            alert_id="ALT-00003",
            timestamp=base_time + timedelta(hours=2),
            source="Palo Alto Firewall",
            severity=Severity.MEDIUM,
            title="Outbound connection to new domain",
            status=AlertStatus.FALSE_POSITIVE,
            analyst="Alice Chen",
            event_time=base_time + timedelta(hours=2) - timedelta(minutes=45),
        ),
        Alert(
            alert_id="ALT-00004",
            timestamp=base_time + timedelta(hours=3),
            source="Suricata IDS",
            severity=Severity.LOW,
            title="VPN connection from new device",
            status=AlertStatus.FALSE_POSITIVE,
            analyst="Charlie Kim",
            event_time=base_time + timedelta(hours=3) - timedelta(hours=1),
        ),
        Alert(
            alert_id="ALT-00005",
            timestamp=base_time + timedelta(hours=4),
            source="Elastic SIEM",
            severity=Severity.HIGH,
            title="Brute force attack on RDP",
            status=AlertStatus.CLOSED,
            analyst="Bob Martinez",
            event_time=base_time + timedelta(hours=4) - timedelta(minutes=20),
        ),
    ]


@pytest.fixture
def sample_incidents() -> list[Incident]:
    """Create a list of sample Incident objects for testing."""
    base_time = datetime(2026, 10, 15, 10, 0, 0)
    return [
        Incident(
            incident_id="INC-00001",
            alert_ids=["ALT-00001"],
            created_at=base_time,
            resolved_at=base_time + timedelta(hours=2),
            severity=Severity.CRITICAL,
            status=IncidentStatus.RESOLVED,
            analyst="Alice Chen",
            title="Ransomware containment",
        ),
        Incident(
            incident_id="INC-00002",
            alert_ids=["ALT-00002", "ALT-00005"],
            created_at=base_time + timedelta(hours=1),
            resolved_at=base_time + timedelta(hours=5),
            severity=Severity.HIGH,
            status=IncidentStatus.CLOSED,
            analyst="Bob Martinez",
            title="Brute force attack investigation",
        ),
        Incident(
            incident_id="INC-00003",
            alert_ids=["ALT-00003"],
            created_at=base_time + timedelta(hours=2),
            resolved_at=None,
            severity=Severity.MEDIUM,
            status=IncidentStatus.INVESTIGATING,
            analyst="Alice Chen",
            title="Suspicious domain investigation",
        ),
    ]


@pytest.fixture
def sla_config() -> SLAConfig:
    """Create a standard SLA configuration for testing."""
    return SLAConfig(
        critical_hours=1.0,
        high_hours=2.0,
        medium_hours=4.0,
        low_hours=8.0,
    )


@pytest.fixture
def tmp_samples(tmp_path: object) -> dict[str, object]:
    """Generate temporary sample data files for testing."""
    from pathlib import Path

    from soc_metrics.sample_data import generate_sample_files

    tmp = Path(str(tmp_path))
    alerts_path, incidents_path = generate_sample_files(tmp, seed=42)
    return {"dir": tmp, "alerts": alerts_path, "incidents": incidents_path}

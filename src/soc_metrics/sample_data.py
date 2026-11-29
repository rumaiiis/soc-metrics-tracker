"""Generate realistic synthetic SOC data for demo and testing."""

from __future__ import annotations

import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from soc_metrics.models import AlertStatus, IncidentStatus, Severity

# Analyst names for synthetic data
ANALYSTS: list[str] = [
    "Alice Chen",
    "Bob Martinez",
    "Charlie Kim",
    "Dana Okafor",
    "Eli Petrov",
    "Farah Nouri",
]

# Alert sources
SOURCES: list[str] = [
    "Sentinel SIEM",
    "CrowdStrike EDR",
    "Palo Alto Firewall",
    "Suricata IDS",
    "Microsoft Defender",
    "Elastic SIEM",
    "Wazuh HIDS",
]

# Alert title templates by severity
ALERT_TITLES: dict[str, list[str]] = {
    "critical": [
        "Ransomware execution detected on endpoint",
        "Active C2 communication to known threat actor",
        "Credential dumping via LSASS memory access",
        "Domain admin account compromised",
        "Data exfiltration to external IP detected",
    ],
    "high": [
        "Suspicious PowerShell execution with encoded command",
        "Brute force attack on RDP service",
        "Lateral movement detected via PsExec",
        "Phishing email with malicious attachment opened",
        "Unauthorized access to sensitive file share",
        "Privilege escalation attempt via UAC bypass",
    ],
    "medium": [
        "Failed login attempts from unusual geolocation",
        "Outbound connection to newly registered domain",
        "USB device connected to restricted workstation",
        "Anomalous DNS query volume detected",
        "Service account used outside business hours",
        "Suspicious registry modification detected",
    ],
    "low": [
        "Informational scan from internal vulnerability scanner",
        "Scheduled task created by standard user",
        "Browser extension installation detected",
        "Non-standard port usage by known application",
        "VPN connection from new device",
        "Software installation without approval ticket",
    ],
}

# Incident title templates
INCIDENT_TITLES: list[str] = [
    "Phishing campaign targeting finance department",
    "Ransomware containment -- host isolated",
    "Brute force attack on external-facing services",
    "Insider threat investigation -- data exfiltration",
    "Malware infection via drive-by download",
    "Compromised service account -- lateral movement",
    "Supply chain attack -- malicious dependency",
    "Credential stuffing attack on web portal",
    "Advanced persistent threat -- long-term access",
    "DDoS attack on public-facing infrastructure",
    "Unauthorized cloud resource provisioning",
    "Zero-day exploitation attempt detected",
]


def _random_severity() -> Severity:
    """Pick a weighted random severity (more medium/low than critical)."""
    weights = [0.08, 0.20, 0.40, 0.32]
    return random.choices(list(Severity), weights=weights, k=1)[0]


def _random_alert_status(severity: Severity) -> AlertStatus:
    """Pick alert status with realistic distribution."""
    if severity in (Severity.CRITICAL, Severity.HIGH):
        weights = [0.05, 0.25, 0.55, 0.15]
    else:
        weights = [0.10, 0.20, 0.40, 0.30]
    return random.choices(list(AlertStatus), weights=weights, k=1)[0]


def _random_incident_status() -> IncidentStatus:
    """Pick incident status with realistic distribution."""
    weights = [0.10, 0.15, 0.50, 0.25]
    return random.choices(list(IncidentStatus), weights=weights, k=1)[0]


def generate_alerts(
    count: int = 200,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """Generate synthetic alert records.

    Args:
        count: Number of alerts to generate.
        start_date: Start of the date range for alerts.
        end_date: End of the date range for alerts.
        seed: Random seed for reproducibility.

    Returns:
        List of alert dictionaries.
    """
    if seed is not None:
        random.seed(seed)

    if start_date is None:
        start_date = datetime(2026, 10, 1, 0, 0, 0)
    if end_date is None:
        end_date = datetime(2026, 10, 31, 23, 59, 59)

    total_seconds = int((end_date - start_date).total_seconds())
    alerts: list[dict[str, Any]] = []

    for i in range(1, count + 1):
        severity = _random_severity()
        status = _random_alert_status(severity)
        source = random.choice(SOURCES)
        analyst = random.choice(ANALYSTS)
        title_options = ALERT_TITLES.get(severity.value, ALERT_TITLES["medium"])
        title = random.choice(title_options)

        # Event time is some time before the alert timestamp (detection lag)
        alert_offset = random.randint(0, total_seconds)
        alert_time = start_date + timedelta(seconds=alert_offset)

        # Detection delay: 1 minute to 3 hours depending on severity
        if severity == Severity.CRITICAL:
            detect_delay = random.randint(60, 1800)
        elif severity == Severity.HIGH:
            detect_delay = random.randint(120, 3600)
        elif severity == Severity.MEDIUM:
            detect_delay = random.randint(300, 7200)
        else:
            detect_delay = random.randint(600, 10800)

        event_time = alert_time - timedelta(seconds=detect_delay)

        alerts.append({
            "alert_id": f"ALT-{i:05d}",
            "timestamp": alert_time.strftime("%Y-%m-%dT%H:%M:%S"),
            "source": source,
            "severity": severity.value,
            "title": title,
            "status": status.value,
            "analyst": analyst,
            "event_time": event_time.strftime("%Y-%m-%dT%H:%M:%S"),
        })

    return alerts


def generate_incidents(
    alerts: list[dict[str, Any]],
    count: int = 45,
    seed: int | None = None,
) -> list[dict[str, Any]]:
    """Generate synthetic incident records linked to alerts.

    Args:
        alerts: List of alert dictionaries to link incidents to.
        count: Number of incidents to generate.
        seed: Random seed for reproducibility.

    Returns:
        List of incident dictionaries.
    """
    if seed is not None:
        random.seed(seed)

    # Group alerts for linking to incidents
    available_alerts = [a["alert_id"] for a in alerts]
    random.shuffle(available_alerts)

    incidents: list[dict[str, Any]] = []
    alert_index = 0

    for i in range(1, count + 1):
        # Each incident gets 1-6 linked alerts
        num_alerts = min(random.randint(1, 6), len(available_alerts) - alert_index)
        if num_alerts <= 0:
            num_alerts = 1
            alert_index = 0  # Reuse alerts if we run out

        linked_alerts = available_alerts[alert_index : alert_index + num_alerts]
        alert_index += num_alerts

        severity = _random_severity()
        status = _random_incident_status()
        analyst = random.choice(ANALYSTS)
        title = random.choice(INCIDENT_TITLES)

        # Find the earliest alert timestamp for this incident
        linked_alert_records = [a for a in alerts if a["alert_id"] in linked_alerts]
        if linked_alert_records:
            earliest = min(a["timestamp"] for a in linked_alert_records)
            created_at = datetime.strptime(earliest, "%Y-%m-%dT%H:%M:%S")
        else:
            created_at = datetime(2026, 10, 15, 12, 0, 0)

        # Resolution time: 30 min to 24 hours depending on severity and status
        resolved_at_str = ""
        if status in (IncidentStatus.RESOLVED, IncidentStatus.CLOSED):
            if severity == Severity.CRITICAL:
                resolve_delay = random.randint(1800, 14400)
            elif severity == Severity.HIGH:
                resolve_delay = random.randint(3600, 28800)
            elif severity == Severity.MEDIUM:
                resolve_delay = random.randint(7200, 43200)
            else:
                resolve_delay = random.randint(10800, 86400)

            resolved_at = created_at + timedelta(seconds=resolve_delay)
            resolved_at_str = resolved_at.strftime("%Y-%m-%dT%H:%M:%S")

        incidents.append({
            "incident_id": f"INC-{i:05d}",
            "alert_ids": ";".join(linked_alerts),
            "created_at": created_at.strftime("%Y-%m-%dT%H:%M:%S"),
            "resolved_at": resolved_at_str,
            "severity": severity.value,
            "status": status.value,
            "analyst": analyst,
            "title": title,
        })

    return incidents


def write_alerts_csv(alerts: list[dict[str, Any]], path: Path) -> None:
    """Write alert data to a CSV file."""
    fieldnames = [
        "alert_id", "timestamp", "source", "severity",
        "title", "status", "analyst", "event_time",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(alerts)


def write_incidents_csv(incidents: list[dict[str, Any]], path: Path) -> None:
    """Write incident data to a CSV file."""
    fieldnames = [
        "incident_id", "alert_ids", "created_at", "resolved_at",
        "severity", "status", "analyst", "title",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(incidents)


def write_alerts_json(alerts: list[dict[str, Any]], path: Path) -> None:
    """Write alert data to a JSON file."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(alerts, f, indent=2)


def write_incidents_json(incidents: list[dict[str, Any]], path: Path) -> None:
    """Write incident data to a JSON file."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(incidents, f, indent=2)


def generate_sample_files(output_dir: Path, seed: int = 42) -> tuple[Path, Path]:
    """Generate sample CSV files for alerts and incidents.

    Args:
        output_dir: Directory to write sample files to.
        seed: Random seed for reproducibility.

    Returns:
        Tuple of (alerts_csv_path, incidents_csv_path).
    """
    output_dir.mkdir(parents=True, exist_ok=True)

    alerts = generate_alerts(count=200, seed=seed)
    incidents = generate_incidents(alerts, count=45, seed=seed + 1)

    alerts_path = output_dir / "alerts.csv"
    incidents_path = output_dir / "incidents.csv"

    write_alerts_csv(alerts, alerts_path)
    write_incidents_csv(incidents, incidents_path)

    return alerts_path, incidents_path

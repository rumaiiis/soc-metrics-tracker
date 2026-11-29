# SOC Metrics Tracker

[![CI](https://github.com/rumaiiis/soc-metrics-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/rumaiiis/soc-metrics-tracker/actions/workflows/ci.yml)

A Python CLI tool for calculating and visualizing Security Operations Center (SOC) performance metrics. Ingests alert and incident data from CSV/JSON files, computes key operational metrics (MTTD, MTTR, false positive rate, SLA compliance), and generates a dark-themed HTML dashboard for SOC managers.

## Architecture

```mermaid
graph TD
    A[CSV/JSON Files] -->|ingest| B[Data Parser]
    B --> C[Alert Objects]
    B --> D[Incident Objects]
    C --> E[Metrics Engine]
    D --> E
    E --> F[SOCMetrics]
    E --> G[AnalystStats]
    F --> H[HTML Dashboard]
    G --> H
    F --> I[Exporter]
    G --> I
    I --> J[JSON Output]
    I --> K[CSV Output]
    I --> L[Markdown Report]

    subgraph "src/soc_metrics/"
        B[ingest.py]
        E[metrics.py]
        H[dashboard.py]
        I[exporter.py]
    end

    subgraph "Data Models"
        C
        D
        F
        G
    end
```

## Module Structure

```
src/soc_metrics/
    __init__.py          -- Package init with version
    __main__.py          -- python -m soc_metrics entry point
    models.py            -- Dataclasses: Alert, Incident, AnalystStats, SOCMetrics, SLAConfig, MetricsSummary
    ingest.py            -- Parse CSV/JSON alert and incident data, normalize timestamps, validate fields
    metrics.py           -- Compute MTTD, MTTR, false positive rate, alert-to-incident ratio, analyst workload, SLA compliance
    dashboard.py         -- Generate dark-themed HTML dashboard with metric cards, SVG bar charts, analyst leaderboard, SLA gauges
    exporter.py          -- Export metrics to CSV, JSON, and Markdown table formats
    sample_data.py       -- Generate realistic synthetic SOC data for demo/testing
    cli.py               -- argparse CLI with subcommands
samples/
    alerts.csv           -- Pre-generated synthetic alert data (200 alerts)
    incidents.csv        -- Pre-generated synthetic incident data (45 incidents)
tests/
    conftest.py          -- Shared pytest fixtures
    test_models.py       -- Data model tests
    test_ingest.py       -- Ingestion and parsing tests
    test_metrics.py      -- Metric computation tests
    test_dashboard.py    -- Dashboard generation tests
    test_exporter.py     -- Export functionality tests
    test_sample_data.py  -- Sample data generation tests
    test_cli.py          -- CLI interface tests
```

## Installation

```bash
# Clone the repository
git clone https://github.com/rumaiiis/soc-metrics-tracker.git
cd soc-metrics-tracker

# Install in development mode
pip install -e .

# Or install directly
pip install .
```

## Usage

### Generate Sample Data

```bash
soc-metrics generate-samples --output-dir samples/
```

### Ingest and Validate Data

```bash
soc-metrics ingest --alerts samples/alerts.csv --incidents samples/incidents.csv
```

### Compute Metrics

```bash
soc-metrics metrics --alerts samples/alerts.csv --incidents samples/incidents.csv
```

Output:
```
==================================================
  SOC Performance Metrics
==================================================
  MTTD (Mean Time to Detect):  48.2 minutes
  MTTR (Mean Time to Respond):  5.3 hours
  False Positive Rate:          24.5%
  Alert-to-Incident Ratio:     4.4:1
  Total Alerts:                 200
  Total Incidents:              45
  SLA Compliance Rate:          62.1%
==================================================
```

### Generate HTML Dashboard

```bash
soc-metrics dashboard \
    --alerts samples/alerts.csv \
    --incidents samples/incidents.csv \
    --output report.html \
    --sla-hours 4.0
```

### Export Metrics

```bash
# Export as JSON
soc-metrics export --alerts samples/alerts.csv --incidents samples/incidents.csv --format json --output metrics

# Export as CSV
soc-metrics export --alerts samples/alerts.csv --incidents samples/incidents.csv --format csv --output metrics

# Export as Markdown
soc-metrics export --alerts samples/alerts.csv --incidents samples/incidents.csv --format markdown --output metrics
```

## Metric Definitions

| Metric | Definition | Formula |
|--------|-----------|---------|
| **MTTD** (Mean Time to Detect) | Average time from event occurrence to alert creation | `mean(alert.timestamp - alert.event_time)` |
| **MTTR** (Mean Time to Respond) | Average time from alert creation to incident resolution | `mean(incident.resolved_at - incident.created_at)` for resolved incidents |
| **False Positive Rate** | Percentage of alerts classified as false positive | `(false_positive_alerts / total_alerts) * 100` |
| **Alert-to-Incident Ratio** | Total alerts divided by total incidents | `total_alerts / total_incidents` |
| **Analyst Workload** | Incidents handled per analyst with distribution statistics | Per-analyst counts and averages |
| **SLA Compliance** | Percentage of incidents resolved within severity-based SLA thresholds | `(compliant_incidents / resolved_incidents) * 100` |

### SLA Thresholds (Default)

| Severity | Threshold |
|----------|-----------|
| Critical | 1 hour |
| High | 2 hours |
| Medium | 4 hours |
| Low | 8 hours |

The `--sla-hours` flag sets the medium-severity threshold, and other severities are proportionally scaled (critical = 0.25x, high = 0.5x, low = 2x).

## Data Formats

### alerts.csv

| Column | Description |
|--------|------------|
| `alert_id` | Unique alert identifier (e.g., ALT-00001) |
| `timestamp` | When the alert was created (ISO 8601) |
| `source` | Detection source (e.g., Sentinel SIEM, CrowdStrike EDR) |
| `severity` | critical, high, medium, or low |
| `title` | Alert description |
| `status` | new, triaged, closed, or false_positive |
| `analyst` | Assigned analyst name |
| `event_time` | When the underlying event occurred (ISO 8601) |

### incidents.csv

| Column | Description |
|--------|------------|
| `incident_id` | Unique incident identifier (e.g., INC-00001) |
| `alert_ids` | Semicolon-separated list of linked alert IDs |
| `created_at` | When the incident was created (ISO 8601) |
| `resolved_at` | When the incident was resolved (empty if unresolved) |
| `severity` | critical, high, medium, or low |
| `status` | open, investigating, resolved, or closed |
| `analyst` | Assigned analyst name |
| `title` | Incident description |

## Running Tests

```bash
# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test module
pytest tests/test_metrics.py -v
```

## Limitations

- **Synthetic data only** -- The included sample data is randomly generated and does not represent real security incidents. Patterns in the data may not reflect actual SOC operational distributions.
- **No persistent storage** -- All data lives in flat files (CSV/JSON). There is no database backend for historical trend tracking.
- **Single-period analysis** -- Metrics are computed over the entire dataset. There is no built-in time-windowed comparison (e.g., week-over-week trends).
- **No real-time ingestion** -- The tool processes static files. It does not connect to live SIEM/SOAR feeds or APIs.
- **Basic SLA model** -- SLA compliance uses a simple threshold per severity. It does not account for business hours, escalation paths, or pause/resume workflows.
- **Static HTML output** -- The dashboard is a single static HTML file with inline SVG charts. It does not support interactive filtering, drill-down, or live updates.
- **No authentication** -- There is no access control or multi-tenancy. The tool runs locally and trusts all input data.

## See Also

- [sentinel-coverage-dashboard](https://github.com/rumaiiis/sentinel-coverage-dashboard) -- MITRE ATT&CK coverage mapping and gap analysis for Sentinel
- [ir-playbook-runner](https://github.com/rumaiiis/ir-playbook-runner) -- YAML-based IR playbook execution with API integrations

## Author

**Rumais PP** -- Cyber Threat Detection Engineer -- [rumaiiis.github.io](https://rumaiiis.github.io) -- [LinkedIn](https://www.linkedin.com/in/rumais-pp)

## License

This project is licensed under the MIT License -- see the [LICENSE](LICENSE) file for details.

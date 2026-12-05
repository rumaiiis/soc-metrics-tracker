# SOC Metrics Tracker

[![CI](https://github.com/rumaiiis/soc-metrics-tracker/actions/workflows/ci.yml/badge.svg)](https://github.com/rumaiiis/soc-metrics-tracker/actions/workflows/ci.yml)

![Python](https://img.shields.io/badge/python-3.9%2B-blue?style=flat-square) ![License](https://img.shields.io/badge/license-MIT-green?style=flat-square)
[![CodeQL](https://github.com/rumaiiis/soc-metrics-tracker/actions/workflows/codeql.yml/badge.svg)](https://github.com/rumaiiis/soc-metrics-tracker/actions/workflows/codeql.yml)

Calculates MTTD, MTTR, false positive rate, SLA compliance, and analyst workload from alert/incident CSV or JSON exports. Outputs an HTML dashboard, Markdown report, or structured data for further analysis.

Built because every SOC manager asks "what are our numbers?" and the answer shouldn't require a Splunk dashboard build.

## Install

```bash
git clone https://github.com/rumaiiis/soc-metrics-tracker.git
cd soc-metrics-tracker
pip install -e .
```

## Quick start

```bash
# generate synthetic data to try it out
soc-metrics generate-samples --output-dir samples/

# compute metrics
soc-metrics metrics --alerts samples/alerts.csv --incidents samples/incidents.csv
```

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

```bash
# HTML dashboard
soc-metrics dashboard \
    --alerts samples/alerts.csv \
    --incidents samples/incidents.csv \
    --output report.html \
    --sla-hours 4.0

# export to JSON, CSV, or Markdown
soc-metrics export --alerts samples/alerts.csv --incidents samples/incidents.csv --format json --output metrics
```


## Docker

```bash
docker build -t rumaiiis/soc-metrics-tracker .
docker run --rm rumaiiis/soc-metrics-tracker --help
```

## Sample output

```text
$ soc-metrics report --alerts samples/alerts.csv --incidents samples/incidents.csv

SOC Performance Report (2026-11-01 to 2026-11-30)
==================================================
  Alerts processed:     1,247
  Incidents created:      89
  Alert-to-incident:    14.0:1

  MTTD (mean):          4m 32s
  MTTR (mean):         47m 18s
  False positive rate:  23.4%
  SLA compliance:       91.0%

  Analyst workload:
    analyst-1            28 incidents (31.5%)
    analyst-2            24 incidents (27.0%)
    analyst-3            21 incidents (23.6%)
    analyst-4            16 incidents (18.0%)

  [+] HTML report saved to output/soc_metrics_report.html
```

## What it measures

| Metric | What it tells you |
|--------|-------------------|
| **MTTD** | Average lag between event occurrence and alert creation |
| **MTTR** | Average time from alert to incident resolution |
| **False positive rate** | % of alerts closed as false positive |
| **Alert-to-incident ratio** | How many alerts it takes to produce one incident |
| **Analyst workload** | Incident distribution per analyst |
| **SLA compliance** | % of incidents resolved within severity-based thresholds |

### Default SLA thresholds

Critical: 1h, High: 2h, Medium: 4h, Low: 8h. The `--sla-hours` flag adjusts the medium baseline and the others scale proportionally.

## Data format

**alerts.csv**: `alert_id`, `timestamp`, `source`, `severity`, `title`, `status`, `analyst`, `event_time`

**incidents.csv**: `incident_id`, `alert_ids` (semicolon-separated), `created_at`, `resolved_at`, `severity`, `status`, `analyst`, `title`

Timestamps are ISO 8601. Severity is one of `critical`, `high`, `medium`, `low`. The `generate-samples` command creates realistic synthetic data if you want to test without real exports.

## Project layout

```
src/soc_metrics/
    models.py        # Alert, Incident, SOCMetrics, AnalystStats dataclasses
    ingest.py        # CSV/JSON parsing and timestamp normalisation
    metrics.py       # MTTD, MTTR, FP rate, SLA compliance computation
    dashboard.py     # HTML report with SVG charts and analyst leaderboard
    exporter.py      # JSON, CSV, Markdown output
    sample_data.py   # Synthetic data generator
    cli.py           # argparse CLI
```

## Tests

```bash
pytest -v
```

## Limitations

- Processes static files only, no live SIEM/SOAR integration
- Single-period analysis (no week-over-week trends yet)
- SLA model is simple threshold-based, no business hours or escalation paths
- Sample data is synthetic and won't reflect real SOC distributions

## See also

- [sentinel-coverage-dashboard](https://github.com/rumaiiis/sentinel-coverage-dashboard) -- ATT&CK coverage mapping for Sentinel
- [ir-playbook-runner](https://github.com/rumaiiis/ir-playbook-runner) -- YAML-based IR playbook execution
- [log-source-monitor](https://github.com/rumaiiis/log-source-monitor) -- SIEM log source health monitoring

## Author

**Rumais PP** -- Detection Engineer & Incident Responder -- [rumaiiis.github.io](https://rumaiiis.github.io) -- [LinkedIn](https://www.linkedin.com/in/rumais-pp)

## License

MIT

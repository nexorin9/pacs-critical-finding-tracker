# PACS Critical Finding Tracker

A retrospective tracking and missed-reporting detection system for radiology critical values.

## Project Overview

Uses NLP to identify critical expressions in radiology reports (pulmonary embolism, aortic dissection, etc.), aligns with HIS processing record timestamps, automatically traces "reported but unprocessed" critical values, and outputs CLI missed-report lists and web tracking dashboards to help the medical department and radiology department achieve closed-loop management of critical values.

## Core Features

- **Data Adapter Layer**: Simulated radiology report ledger + HIS processing record ledger
- **NLP Critical Expression Extraction Engine**: Regex rule matching for critical keywords in radiology reports
- **Time Window Rule Engine**: Aligns report time with processing time by report ID, calculates processing interval
- **Missed-Reporting Inference Engine**: Identifies timed-out critical values that were reported but not processed, outputs risk levels
- **CLI Color Report**: Missed-report list summary with high/moderate/low risk classification
- **HTML Visualization Dashboard**: Summary cards, missed-report list table, time trend chart, department distribution pie chart

## Tech Stack

- Python (core engine: data adapter, NLP, rule engine)
- TypeScript/Node.js (CLI + Web visualization)

## Quick Start

### Install Dependencies

```bash
# Python dependencies
pip install -r requirements.txt

# Node.js dependencies
npm install
```

### Generate Sample Data

```bash
python -m src.adapters.data_generator
```

### Run Analysis

```bash
python src/main.py --input data/sample_reports.json
```

### Start Web Service

```bash
npx ts-node src-ts/web/server.ts
```

Access http://localhost:3000 to view the visualization dashboard.

### CLI Statistics Command

```bash
# View missed-report statistics (including time trends, high-risk department ranking, type distribution)
npx ts-node src-ts/cli/index.ts stats
```

Sample output:
- 📊 Overall statistics (total reports, critical reports, missed reports)
- 🚨 Risk distribution (high/moderate/low risk counts)
- 📍 Department distribution (ranked by high-risk count, with bar chart)
- 🔬 Critical type distribution (with quantity bar chart)
- 📅 Time distribution trend (with daily average comparison and trend arrows)

## Directory Structure

```
pacs-critical-finding-tracker/
├── src/                  # Python core engine
│   ├── adapters/         # Data adapter layer
│   ├── nlp/              # NLP critical expression extraction
│   ├── rules/            # Time window + missed-report rules
│   └── main.py           # CLI entry point
├── src-ts/               # TypeScript/Node.js
│   ├── cli/              # CLI tools
│   └── web/              # Web service + visualization
├── data/                 # Data files
├── public/               # Frontend resources
└── scripts/              # Integration scripts
```

## Command Examples

### Python CLI (Core Analysis Engine)

```bash
# Generate sample data (200 reports + processing records)
python -m src.adapters.data_generator

# Run analysis (single file)
python src/main.py --input data/sample_reports.json

# Run analysis (with specified processing records)
python src/main.py --input data/sample_reports.json --processing data/sample_processings.json

# Batch processing mode (specify directory)
python src/main.py --batch ./data/batch/

# Stream processing mode (monitor directory)
python src/main.py --watch ./data/incoming/

# View help
python src/main.py --help
```

### TypeScript CLI (Reporting and Export)

```bash
# View missed-report statistics (including time trends, high-risk department ranking, type distribution)
npx ts-node src-ts/cli/index.ts stats

# View missed-report list report
npx ts-node src-ts/cli/index.ts report

# Export as CSV format
npx ts-node src-ts/cli/index.ts report --format csv

# Export as JSON format
npx ts-node src-ts/cli/index.ts report --format json

# View help
npx ts-node src-ts/cli/index.ts --help
```

### Web Service

```bash
# Start web service (default port 3000)
npx ts-node src-ts/web/server.ts

# Start with specified port
PORT=8080 npx ts-node src-ts/web/server.ts
```

Access http://localhost:3000 to view the visualization dashboard.

### Integration Scripts

```bash
# Linux/macOS one-click full workflow
bash scripts/run.sh

# Windows one-click full workflow
scripts\run.bat
```

## Configuration Guide

### Critical Terms Configuration (data/critical_terms.yaml)

Defines the NLP critical expression keyword library. Each term includes:
- `term`: Keyword text
- `weight`: Weight (for confidence calculation)
- `category`: Critical type classification

### Time Window Configuration (data/time_windows.yaml)

Defines processing time window thresholds for each critical type (minutes):
- `default`: Default time window (default 30 minutes)
- `overrides`: Type-specific time windows

### Department Capability Configuration (data/dept_capability.yaml)

Defines processing capabilities for each department:
- `duty_type`: Duty type (24-hour/work hours)
- `avg_processing_time`: Average processing duration
- `capable`: Whether the department can handle this type of critical value

### Python-side Configuration (data/config.yaml)

Controls simulated data generation parameters:
- `report_count`: Number of reports to generate
- `critical_ratio`: Critical report ratio
- `time_range`: Data time range

### Environment Variables Configuration

Copy `.env.example` to `.env` and modify as needed:

| Variable | Description | Default |
|------|------|--------|
| PORT | Web service port | 3000 |
| HOST | Web service address | localhost |
| DATA_DIR | Data directory | data |
| OUTPUT_DIR | Output directory | data |
| LOG_LEVEL | Log level | info |
| API_PAGE_SIZE | API default page size | 20 |
| API_REFRESH_INTERVAL | Frontend auto-refresh interval (seconds) | 30 |

## Preview

### CLI Color Report Output

After running `python src/main.py --input data/sample_reports.json`, the terminal outputs a color-coded missed-report list:

```
╔══════════════════════════════════════════════════════════════════╗
║           PACS Critical Finding Tracker - Missed Report         ║
╠══════════════════════════════════════════════════════════════════╣
║  📊 Total Reports: 200    🚨 Critical Reports: 48    ⚠️ Missed: 12 ║
╠══════════════════════════════════════════════════════════════════╣
║  Risk Distribution                                                ║
║  ─────────────────────────────────────────────────────────────  ║
║  🔴 High (>30min):    3                                         ║
║  🟡 Moderate (15-30min):  5                                     ║
║  🟢 Low (<15min):     4                                         ║
╠══════════════════════════════════════════════════════════════════╣
║  High-Risk Missed Report Details                                 ║
║  ─────────────────────────────────────────────────────────────  ║
║  🚨 [High] REP-0042 | Pulmonary Embolism | Radiology → Cardiology | Timeout 45min ║
║  🚨 [High] REP-0087 | Aortic Dissection | Radiology → Vascular Surgery | Timeout 62min ║
║  🚨 [High] REP-0156 | Cerebral Herniation | Radiology → Neurosurgery | Timeout 38min ║
╚══════════════════════════════════════════════════════════════════╝
```

### TypeScript CLI Statistics Command

Running `npx ts-node src-ts/cli/index.ts stats` outputs detailed statistics:

```
╭─────────────────────────────────────────────────────────────╮
│  📊 PACS Critical Finding Tracker - Statistics            │
╰─────────────────────────────────────────────────────────────╯

╭── Overall Statistics ──────────────────────────────╮
│  Total Reports        │  200                      │
│  Critical Reports     │  48                       │
│  Missed Reports       │  12                       │
│  Missed Rate          │  25.0%                    │
╰──────────────────────────────────────────────────────╯

╭── Risk Distribution ──────────────────────────────╮
│  🔴 High           │   3  ████████████            │
│  🟡 Moderate      │   5  ██████████████          │
│  🟢 Low           │   4  ██████████              │
╰──────────────────────────────────────────────────────╯

╭── High-Risk Department Ranking (Top 5) ──────────╮
│  Cardiology       │   8  ████████████████        │
│  Neurosurgery     │   5  ████████████            │
│  Vascular Surgery │   3  ███████                 │
│  Respiratory      │   2  ████                    │
│  Emergency        │   1  ██                      │
╰──────────────────────────────────────────────────────╯
```

### HTML Visualization Dashboard

After starting the web service, access http://localhost:3000 to view the comprehensive dashboard:

```
┌────────────────────────────────────────────────────────────────┐
│  PACS Critical Finding Dashboard                    🔄 Auto-refresh ON │
├──────────────┬──────────────┬──────────────┬──────────────────┤
│  📊 Total    │  🚨 Critical │  ⚠️ Missed   │  🔴 High         │
│     200      │      48      │      12      │       3          │
├──────────────┴──────────────┴──────────────┴──────────────────┤
│                                                                │
│  📅 Missed Report Time Trend (Last 30 Days)   📍 Department Distribution │
│  ┌─────────────────────────┐           ┌─────────────────┐    │
│  │    ╭─╮                   │           │   Cardiology 33%│    │
│  │   ╭╯ ╰╮  ╭─╮            │           │  Neurosurgery21%│    │
│  │  ╭╯   ╰──╯  ╰─╮         │           │  Vascular  13%  │    │
│  │──╯         ╰──╯         │           │  Respiratory 8% │    │
│  └─────────────────────────┘           │  Others     25% │    │
│                                         └─────────────────┘    │
├────────────────────────────────────────────────────────────────┤
│  🚨 Missed Report List                               [Export PDF] │
│  ┌──────┬────────┬────────┬─────────┬────────┬───────────┐    │
│  │ Risk │ ReportID│Critical│Dept    │Timeout │ Action   │    │
│  ├──────┼────────┼────────┼─────────┼────────┼───────────┤    │
│  │ 🔴   │ REP-42  │ PE     │Cardio   │ 45min  │[Details] │    │
│  │ 🔴   │ REP-87  │ Aortic │Vascular │ 62min  │[Details] │    │
│  │ 🟡   │ REP-23  │ PTX    │Resp     │ 18min  │[Details] │    │
│  └──────┴────────┴────────┴─────────┴────────┴───────────┘    │
│                                                    Page 1/2   │
└────────────────────────────────────────────────────────────────┘
```

Click "View Details" to open the details Modal:

```
┌──────────────────────────────────────────────────────────────┐
│  🚨 Missed Report Details                          [X] Close │
├──────────────────────────────────────────────────────────────┤
│  Report ID      │ REP-0042                                   │
│  Patient ID     │ PAT-1089                                   │
│  Critical Type  │ 🔴 Pulmonary Embolism (Confidence: 0.95)   │
│  Report Time    │ 2026-04-21 08:32:15                        │
│  Dept           │ Radiology → Cardiology                     │
│  Status         │ ⚠️ Timeout (45 minutes)                    │
│  Risk Level     │ High                                       │
├──────────────────────────────────────────────────────────────┤
│  📋 Inference Basis                                           │
│  ──────────────────────────────────────────────────────────── │
│  1. Report time: 08:32:15                                     │
│  2. Report contains "Pulmonary Embolism" critical expression │
│  3. Time window threshold: 30 minutes                         │
│  4. No processing record received by 09:02:15               │
│  5. Conclusion: Missed (reported but unprocessed, 45min over)│
├──────────────────────────────────────────────────────────────┤
│  Report Summary                                                │
│  「CT pulmonary angiography (CTPA) shows: multiple bilateral │
│   pulmonary emboli, right main pulmonary artery nearly       │
│   completely occluded. Immediate anticoagulation and urgent  │
│   cardiology consultation recommended.」                     │
└──────────────────────────────────────────────────────────────┘
```

### CLI Progress Bar

Real-time progress is displayed when batch processing large numbers of reports:

```
Analyzing radiology reports:   0%|████░░░░░░░░░░░░░░░░░|  48/200 [00:02<00:05]
```

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |

# Equipment Maintenance Log LLM Summarizer

## Project Overview

Equipment Maintenance Log LLM Summarizer — input noisy equipment repair work order text, and the LLM extracts structured fields (faulty equipment, fault mode, root cause, repair measures, parts, prevention suggestions), generating a summary report ready to be sent to the department.

## Features

- **LLM Structured Extraction**: Automatically extracts key fields from noisy maintenance logs
- **Multi-format Reports**: Supports HTML color reports and CSV batch export
- **CLI Interactive Tool**: Supports single query, batch processing, and verbose mode
- **Dry-run Mode**: Experience full functionality without an API Key
- **Schema Validation**: Ensures extraction results conform to expected format
- **Concurrent Processing**: Supports async batch processing for improved throughput

## Supported Equipment Types

- Patient monitors (ECG)
- Infusion pumps
- Ventilators
- Dialysis machines
- Operating theater shadowless lamps
- Endoscopic systems
- Sterilizers for disinfection supply room
- Laboratory analyzers
- Imaging equipment (ultrasound/DR)
- Electric hospital beds

## Tech Stack

- **Python**: LLM API calls, data processing, report generation
- **Node.js/TypeScript**: CLI interactive tool
- **Pydantic**: Schema validation
- **Jinja2**: HTML template generation

## Quick Start

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Install Node.js dependencies (optional, for TypeScript CLI)
npm install

# 3. (Optional) Configure API Key
cp .env.example .env
# Edit .env to add your OPENAI_API_KEY; if not configured, dry-run mode is used automatically
```

## Usage

### Python Direct Run

```bash
python -m src.main --input data/sample_maintenance_logs.json --format all
```

### Node.js CLI Run

```bash
npm install
npm run build
node dist/index.js --input data/sample_maintenance_logs.json --format all
```

Or use dev mode:

```bash
npm run dev -- --input data/sample_maintenance_logs.json --format all
```

### Dry-run Mode

No need to set OPENAI_API_KEY; runs with preset mock data:

```bash
python -m src.main --input data/sample_maintenance_logs.json --format all --dry-run
```

### Local HTML Report Preview (Node.js CLI)

```bash
node dist/index.js --serve --port 8080
```

## Parameter Description

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--input` | Input JSON file path | `data/sample_maintenance_logs.json` |
| `--output-dir` | Output directory | `report_output/` |
| `--format` | Output format: html/csv/all | `all` |
| `--single` | Process a single work order, pass log_id | - |
| `--verbose` | Show full details | - |
| `--dry-run` | Run with mock data | - |
| `--serve` | Start local HTTP server to preview HTML report (Node.js CLI) | - |
| `--port` | HTTP server port | `8080` |
| `--concurrency` | Concurrent request count | `3` |
| `--log-level` | Log level | `INFO` |

## Output Description

- **HTML Report**: `report_output/report_YYYYMMDD_HHMMSS.html`
- **CSV Export**: `report_output/report_YYYYMMDD_HHMMSS.csv`

## Example Output

Sample reports generated in dry-run mode are saved in the `data/example_output/` directory:

- `report_20260421_022109.html` — HTML color summary report (can be opened directly in browser)
- `report_20260421_022109.csv` — CSV structured data (can be opened directly in Excel)

You can check `data/example_output/` to understand the output format.

## API Key Configuration

Optionally configure the OPENAI_API_KEY environment variable:

```bash
# .env file
OPENAI_API_KEY=sk-your-key-here
```

If not set, dry-run mock mode is automatically enabled.

## Troubleshooting / FAQ

**Q1: OPENAI_API_KEY is invalid or quota exhausted**
- Solution: Check if the API Key is correct; visit https://platform.openai.com to check quota
- Tip: When quota is exhausted, you can use `--dry-run` mode to continue running with mock data

**Q2: ModuleNotFoundError: No module openai**
- Solution: Run `pip install -r requirements.txt` to install all Python dependencies
- Make sure you are in the project root directory (equipment-maintenance-log-summarizer/) when executing

**Q3: HTML report won't open**
- Solution: Use a modern browser (Chrome, Edge, Firefox) to open it
- Avoid using old IE or some third-party browsers
- The report is pure static HTML with no external dependencies and can be viewed offline

**Q4: What's the difference between dry-run and real calls**
- dry-run: Uses preset mock results, does not consume API quota, suitable for testing workflows and viewing output formats
- Real calls: Call OpenAI API to extract real maintenance information; results are more accurate but consume API quota

**Q5: Node.js CLI says "Python backend not found"**
- Solution: Ensure Python 3.8+ is installed and `pip install -r requirements.txt` has been run in the Python environment
- Verify Python availability: `python --version`

**Q6: "timeout" error during concurrent processing**
- Cause: LLM API call timeout (default 30 seconds)
- Solution: Reduce `--concurrency` (e.g., set to 1) or check network connection
- Timeout records are saved to `failed_logs.json`; you can use `--resume` to continue

## License

MIT License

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

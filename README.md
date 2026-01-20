# PDBePISA Residue Extraction Automation

A highly modular, class-based Python automation tool designed to extract interfacing residue data from the PDBePISA (Protein Interfaces, Surfaces and Assemblies) server. The tool processes a batch of PDB IDs from a YAML configuration file and exports the detailed residue metrics into organized CSV files.

## 🚀 Key Features

- **Batch Processing**: Automatically iterates through a list of PDB IDs defined in `config.yaml`.
- **Modular Architecture**: Built with a multi-class structure (Data, Utility, Logic, Orchestrator) for maximum readability and ease of maintenance.
- **XML Data Extraction**: Fetches raw residue data directly from the PISA XML output for superior accuracy compared to standard HTML scraping.
- **Auto-Organized Results**: Automatically creates a `results/` directory and saves CSV files with semantic naming (`{pdbid}_structure_1.csv`).
- **Comprehensive Logging**: Detailed execution logs are saved to `pisa_automation.log`.

## 🛠 Tech Stack

- **Python**: 3.12.3
- **Automation**: [Playwright](https://playwright.dev/python/) (for browser orchestration and interaction)
- **Configuration**: [PyYAML](https://pyyaml.org/) (for YAML file parsing)
- **Data Parsing**: Python Standard `xml.etree.ElementTree`
- **Output**: CSV (Comma Separated Values)

## 📋 Prerequisites

Ensure you have Python 3.12+ installed. It is recommended to use a virtual environment.

```bash
# Create a virtual environment
python3 -m venv venv

# Activate the virtual environment
source venv/bin/activate
```

## ⚙️ Installation

1. Clone or download this project.
2. Install the required dependencies:

```bash
pip install -r requirements.txt
playwright install chromium
```

## 🚀 How to Use

### 1. Configure the Queue
Open `config.yaml` and list the PDB IDs you wish to process:

```yaml
pdbids:
  - 3gcb
  - 3gca
  - 1sar
```

### 2. Run the Bot
Execute the main script:

```bash
python launch_pisa.py
```

### 3. Review Results
- **CSV Data**: Check the `results/` folder for the extracted metrics.
- **Logs**: Check `pisa_automation.log` for details on the extraction session.

## 📂 Project Structure

- `launch_pisa.py`: The core automation bot with modular classes.
- `config.yaml`: Configuration file for the target PDB IDs.
- `requirements.txt`: List of Python dependencies.
- `results/`: Directory created automatically to store output CSVs.
- `pisa_automation.log`: Log file for tracking bot activity.

## 🏗 Modular Structure (Classes)

- **`PisaResidue`**: Data Class representing a single residue's data.
- **`CSVManager`**: Utility Class for directory management and CSV writing.
- **`XMLParser`**: Logic Class for extracting data from PISA's XML structures.
- **`PisaBot`**: Orchestration Class managing the browser session and batch flow.

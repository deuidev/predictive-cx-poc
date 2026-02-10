# Predictive CX – GPT-5 Frontend POC

A quick internal proof of concept demonstrating how prompting AI can generate a
conceptual “Predictive CX” dashboard in minutes.

This is NOT a production tool. It is meant to show direction, speed, and the art of the possible.

---

## Purpose

This POC demonstrates:
- How structured prompting can rapidly generate executive-ready UI concepts
- How AI can assist with Predictive CX thinking (signals, risk, impact, recommendations)
- How lightweight tooling can produce shareable artifacts with minimal setup

---

## Guardrails (Important)

This project intentionally operates under strict constraints:

- Sample / placeholder data only
- Session-level concepts only (no PII)
- Batch-based analysis (not real-time)
- Advisory insights only (no automated decisioning)
- Conceptual UI only (non-production)
- Do NOT include proprietary logos, client names, or identifiable content

---

## Folder Structure

predictive-cx/
├─ generate_dashboard.py
├─ README.md
├─ .gitignore
├─ prompts/
│  ├─ executive_overview.txt
│  ├─ journey_analysis.txt
│  └─ design_deep_dive.txt
└─ outputs/
   ├─ index.html
   ├─ manifest.json
   └─ predictive_cx_dashboard__*.html

Notes:
- `outputs/` is auto-generated and updated on every run
- `outputs/index.html` is the launcher page for GitHub Pages
- Each dashboard includes an auto sidebar with links to all dashboards

---

## Prerequisites

- Windows (Mac/Linux also work with minor path differences)
- Python 3.10+
- OpenAI API key
- Internet access (for API calls)

> IMPORTANT  
> Some machines use `python`, others use `py`.  
> **Use whichever command works on your system.**

---

## Setup (Windows – Command Prompt or PowerShell)

### 1) Create a virtual environment

If `python` works:
python -m venv .venv

If `py` works:
py -m venv .venv

---

### 2) Activate the virtual environment

Command Prompt:
.\.venv\Scripts\activate

PowerShell:
.\.venv\Scripts\Activate.ps1

If PowerShell blocks activation, run this once:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

---

### 3) Install dependencies

Using `python`:
python -m pip install --upgrade pip
python -m pip install openai python-dotenv

Using `py`:
py -m pip install --upgrade pip
py -m pip install openai python-dotenv

---

## API Key Setup (Choose One)

### Option A (Recommended): .env file (local-only)

Create a file named `.env` in the project root:

OPENAI_API_KEY=sk-YOUR_KEY_HERE

Ensure `.env` is listed in `.gitignore` and NEVER committed.

---

### Option B: Session-only environment variable

Command Prompt:
set OPENAI_API_KEY=sk-YOUR_KEY_HERE

PowerShell:
$env:OPENAI_API_KEY="sk-YOUR_KEY_HERE"

---

## Optional: Style Reference Image

You can optionally guide the UI style using a local screenshot.

Command Prompt:
set STYLE_IMAGE_PATH=reliant_style.png

PowerShell:
$env:STYLE_IMAGE_PATH="reliant_style.png"

Supported formats:
- png
- jpg / jpeg
- webp

---

## Run the Generator

Using `python`:
python generate_dashboard.py

Using `py`:
py generate_dashboard.py

What happens when you run it:
- You are prompted to choose a prompt source
- A dashboard HTML file is generated in `/outputs`
- `outputs/index.html` and `outputs/manifest.json` are updated
- The generated dashboard opens automatically in your browser

---

## Using the Prompt Switcher

When the script runs, you’ll be prompted to select:

1) Base prompt (built-in) — default  
2+) Any file found in `prompts/*.txt`

Prompt files refine emphasis (executive, journey, design) but MUST still output a full HTML dashboard.

---

## Generated Outputs

After each run, the following files are produced or updated:

- outputs/index.html  
  Launcher page listing all dashboards

- outputs/manifest.json  
  Registry of all generated dashboards (used by the sidebar)

- outputs/predictive_cx_dashboard__<prompt>.html  
  The generated dashboard itself

Each dashboard:
- Is a single standalone HTML file
- Includes a fixed left sidebar with links to all dashboards
- Works as a static asset (no build tools)

---

## GitHub Pages Hosting

GitHub Pages does NOT auto-list directories. Use the launcher page.

Recommended setup:
- Commit the `outputs/` folder
- Enable GitHub Pages on the repo
- Open:

https://<github-username>.github.io/<repo-name>/outputs/index.html

All dashboards will be accessible and cross-linked via the sidebar.

---

## Sharing / Zipping

Before sharing this project:

DO NOT include:
- .venv/
- .env
- Any files containing API keys
- Any generated secrets

Each teammate should:
- Clone the repo
- Set their own OPENAI_API_KEY locally
- Run the generator themselves

---

## Troubleshooting

pip is not recognized:
Use pip via Python:
python -m pip install openai python-dotenv
or
py -m pip install openai python-dotenv

Sidebar links do not appear:
- Ensure `manifest.json` exists in `outputs/`
- Hard refresh the browser (Ctrl + F5)

PowerShell cannot activate venv:
Run once:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser

---

## Disclaimer

This project is a conceptual exploration only.
It is NOT intended for production use, customer-facing deployment,
or operational decision-making.

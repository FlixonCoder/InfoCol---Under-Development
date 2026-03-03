# 🤖 YC Lead Qualification Bot

An automated pipeline that monitors a Google Sheet for Y Combinator company URLs, scrapes their profiles, researches founders, and uses **Google Gemini AI** to qualify and score each startup as a sales lead — writing the results directly back to your sheet.

---

## 📋 Table of Contents

- [Overview](#overview)
- [How It Works](#how-it-works)
- [Project Structure](#project-structure)
- [Module Breakdown](#module-breakdown)
  - [Entry Point](#entry-point-run_sheet_botpy)
  - [Core Orchestration](#core-orchestration-coreprocessorpy)
  - [Scrapers](#scrapers)
  - [Analysis](#analysis)
  - [Utilities](#utilities)
- [Scoring System](#scoring-system)
- [Google Sheet Schema](#google-sheet-schema)
- [Setup & Installation](#setup--installation)
- [Configuration](#configuration)
- [Running the Bot](#running-the-bot)
- [Dependencies](#dependencies)

---

## Overview

This bot is designed for **sales teams or founders** who want to automatically triage Y Combinator-listed companies as outbound leads. Instead of manually researching each company, you simply paste a YC company URL into a Google Sheet and the bot does everything else:

1. **Scrapes** the YC company page for name, description, founders, batch, stage, and location.
2. **Researches** each founder via Google/SerpAPI to gather professional background summaries.
3. **Analyzes** the company and founders using the **Gemini 2.5 Flash Lite** model.
4. **Scores** each lead deterministically using a weighted formula.
5. **Writes** the results back to the Google Sheet.

---

## How It Works

```
Google Sheet (YC Link column)
       │
       ▼
 run_sheet_bot.py   ◄─── polling loop (1s idle, instant retry on new links)
       │
       ▼
 core/processor.py  ◄─── main orchestrator
   ├── scrapers/yc_scraper.py       → scrape company profile
   ├── scrapers/founder_research.py → research each founder via SerpAPI
   ├── analysis/analyzer.py         → Gemini AI classification
   ├── analysis/logic.py            → founder tech/non-tech evaluation
   └── analysis/scoring.py          → deterministic score computation
       │
       ▼
 utils/sheet_handler.py  ◄─── writes result back to Google Sheet
```

The main loop runs **indefinitely**. When it finds unprocessed rows (a YC Link in column A with no Status in column B), it processes them one by one immediately and continues checking without delay. If no new rows exist, it sleeps for 1 second before re-checking.

---

## Project Structure

```
bot/
├── run_sheet_bot.py          # Entry point — polling loop
├── requirements.txt          # Python dependencies
├── credentials.json          # Google Service Account credentials (not committed)
├── .env                      # API keys (not committed)
├── .gitignore
│
├── core/
│   ├── __init__.py
│   └── processor.py          # Main orchestration pipeline
│
├── scrapers/
│   ├── __init__.py
│   ├── yc_scraper.py         # Scrapes YC company profile pages
│   ├── founder_research.py   # Fetches founder info via SerpAPI
│   ├── company_research.py   # Fetches company website content
│   └── search.py             # Generic SerpAPI search helper
│
├── analysis/
│   ├── __init__.py
│   ├── analyzer.py           # Gemini AI analysis — classifies company & founders
│   ├── logic.py              # Founder type evaluation logic
│   └── scoring.py            # Lead scoring and tier assignment
│
└── utils/
    ├── __init__.py
    ├── config.py             # Loads API keys from .env
    └── sheet_handler.py      # Google Sheets read/write operations
```

---

## Module Breakdown

### Entry Point: `run_sheet_bot.py`

The top-level script that starts the bot. It:
- Connects to the Google Sheet via `setup_sheet()`.
- Enters an infinite polling loop.
- Fetches all unprocessed rows (rows where column A has a URL but column B is empty).
- Immediately marks each row as `"Processing..."` before starting work.
- Calls `process_yc_company()` for each URL and writes the result.
- **Immediately re-polls** after finding and processing a batch (no sleep between batches).
- Sleeps for **1 second** only when no new links are found.
- Handles errors gracefully per row, marking failed rows as `"Error"`.

---

### Core Orchestration: `core/processor.py`

The heart of the pipeline. `process_yc_company(yc_url)` orchestrates all steps in sequence:

| Step | Action |
|------|--------|
| 1 | Scrape YC company page → name, description, batch, location, status, founders |
| 2 | For each founder (up to 2), fetch their professional summary via SerpAPI |
| 3 | Send structured data to Gemini for AI classification |
| 4 | Run `evaluate_founders()` to determine founder type outcome |
| 5 | Run `compute_lead_score()` to get a score out of 100 |
| 6 | Determine lead tier and return the final result dictionary |

Returns a structured dictionary:
```python
{
    "company": { ... },           # Raw YC data
    "analysis": { ... },          # Gemini AI output
    "score": {
        "final_score": 80,        # 0–100
        "tier": "perfect_target", # Lead tier label
        "founder_outcome": 2,     # 0, 1, or 2
        "stage_score": "planning",
        "funding": False
    }
}
```

---

### Scrapers

#### `scrapers/yc_scraper.py` — YC Profile Scraper

Scrapes a Y Combinator company page (`ycombinator.com/companies/<slug>`) using `requests` and `BeautifulSoup`.

**Extracts:**
- `name` — from the page title
- `description` — from the HTML `<meta name="description">` tag
- `founded`, `team_size`, `location`, `batch` — from labeled fact sections
- `status` — detected by searching for status strings (`Active`, `Acquired`, etc.)
- `founders` — discovered by finding all `linkedin.com/in/` profile links, filtering out footers and company pages

**Founder name resolution strategy (in priority order):**
1. Link text of the `<a>` tag
2. Nearest `font-bold` heading within the parent card
3. First card text content
4. Parsed from the LinkedIn URL slug (e.g. `joseph-philip-thomas` → `Joseph Philip Thomas`)

---

#### `scrapers/founder_research.py` — Founder Background Research

Uses the **SerpAPI Google Search engine** to retrieve a founder's LinkedIn profile snippet without directly scraping LinkedIn (which blocks bots).

- Queries SerpAPI using the founder's LinkedIn URL if available, otherwise `"{name} LinkedIn"`.
- Returns a combined string of the result title and snippet, plus any rich snippets.
- This text is used as input to the Gemini analyzer.

---

#### `scrapers/company_research.py` — Company Website Scraper

Finds and scrapes a company's official website for supplementary data.

- `find_company_url()` — Uses SerpAPI to find the company's official website URL.
- `scrape_company_website()` — Downloads and parses the page, stripping scripts/styles/nav/footer, and returns up to 5,000 characters of clean text.
- `get_company_data()` — Orchestrator that falls back to `search_company_info()` if the website cannot be scraped.

> **Note:** This module is available but not currently called in the main pipeline. It can be used to enrich company data further.

---

#### `scrapers/search.py` — Generic Search Helper

A lightweight SerpAPI wrapper for searching general company info (funding, revenue, valuation). Returns concatenated snippets from the top 5 organic results. Used as a fallback within `company_research.py`.

---

### Analysis

#### `analysis/analyzer.py` — Gemini AI Classifier

Sends a structured prompt to **Google Gemini 2.5 Flash Lite** with founder profiles and company info. Returns a strict JSON object.

**Valid outputs:**
| Field | Allowed Values |
|-------|---------------|
| `founder1_type` | `"tech"` or `"non-tech"` |
| `founder2_type` | `"tech"` or `"non-tech"` |
| `category` | `"tech"`, `"b2b"`, `"saas"`, `"fintech"`, `"education"`, `"non-tech"` |
| `stage` | `"planning"`, `"mvp"`, `"launched"`, `"scaling"` |
| `funding_detected` | `true` or `false` |

**Resilience features:**
- Strips markdown fences (` ```json `) from the model response before parsing.
- Validates `category` and `stage` against allowed values; sets to `"unknown"` if invalid.
- **Retries indefinitely** on Gemini API errors, waiting **60 seconds** between attempts (handles rate limits gracefully).
- Uses `temperature=0` for deterministic, consistent outputs.

---

#### `analysis/logic.py` — Founder Evaluation Logic

Determines a numeric **founder outcome** score based on the technical background of both founders:

| Founder 1 | Founder 2 | Outcome | Meaning |
|-----------|-----------|---------|---------|
| `non-tech` | `non-tech` | `2` | Best target — needs technical help |
| Mixed | Mixed | `1` | One technical, one not |
| `tech` | `tech` | `0` | Both technical — less likely to need services |

---

#### `analysis/scoring.py` — Lead Scoring Engine

Computes a deterministic score out of **100** based on three factors:

| Factor | Condition | Points |
|--------|-----------|--------|
| **Founders** | Both non-tech (`outcome = 2`) | +40 |
| **Founders** | Mixed (`outcome = 1`) | +20 |
| **Founders** | Both tech (`outcome = 0`) | +0 |
| **Stage** | `planning` | +40 |
| **Stage** | `mvp` | +30 |
| **Stage** | `launched` | +10 |
| **Stage** | `scaling` | +0 |
| **Funding** | No funding detected | +20 |
| **Funding** | Funding detected | +0 |

**Lead Tiers:**
| Score | Tier |
|-------|------|
| ≥ 80 | `perfect_target` |
| ≥ 60 | `good_target` |
| ≥ 40 | `medium_target` |
| < 40  | `low_priority` |

---

### Utilities

#### `utils/config.py` — Configuration Loader

Loads environment variables from `.env` using `python-dotenv`:
- `GEMINI_API_KEY` — for the Gemini AI API
- `SERP_API_KEY` — for SerpAPI Google Search

#### `utils/sheet_handler.py` — Google Sheets Interface

Handles all Google Sheets I/O using **gspread** and a Google Service Account.

- `setup_sheet()` — Authenticates with `credentials.json` and opens the `"YC Leads"` worksheet.
- `get_unprocessed_urls()` — Scans all rows for a `YC Link` in column A with an empty `Status` in column B. Returns `[(row_index, url), ...]`.
- `write_result()` — Updates columns B–H for a given row:

| Column | Data |
|--------|------|
| B | Status (`"Done"` or `"Error"`) |
| C | Company Name |
| D | Description |
| E | Score (0–100) |
| F | Tier |
| G | Stage |
| H | Founder Outcome |

---

## Google Sheet Schema

Your Google Sheet (named **`YC Leads`**) must have the following header row:

| A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|
| YC Link | Status | Company Name | Description | Score | Tier | Stage | Founder Outcome |

**Usage:** Paste a YC company URL (e.g. `https://www.ycombinator.com/companies/airbnb`) into column A of any new row. Leave column B blank. The bot will automatically pick it up on its next poll cycle.

---

## Setup & Installation

### Prerequisites

- Python 3.9+
- A Google Cloud project with a **Service Account** that has access to Google Sheets and Google Drive APIs
- A [SerpAPI](https://serpapi.com/) account and API key
- A [Google Gemini](https://aistudio.google.com/) API key

### 1. Clone and create a virtual environment

```bash
git clone <your-repo-url>
cd bot
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Set up Google Service Account credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/).
2. Create a project → Enable **Google Sheets API** and **Google Drive API**.
3. Create a **Service Account** → Generate and download a JSON key.
4. Rename the downloaded file to `credentials.json` and place it in the project root.
5. **Share your Google Sheet** with the service account email (found in `credentials.json` as `"client_email"`), granting it **Editor** access.

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key_here
SERP_API_KEY=your_serpapi_key_here
```

### 5. Create your Google Sheet

Create a Google Sheet named exactly **`YC Leads`** with the following headers in row 1:

```
YC Link | Status | Company Name | Description | Score | Tier | Stage | Founder Outcome
```

---

## Running the Bot

```bash
python run_sheet_bot.py
```

The bot will:
1. Connect to your Google Sheet.
2. Start polling for unprocessed rows.
3. Print progress to the console for each company it processes.
4. Write results back to the sheet in real time.

To stop, press **Ctrl+C**.

---

## Configuration

| Variable | Location | Description |
|----------|----------|-------------|
| `GEMINI_API_KEY` | `.env` | Google Gemini API key |
| `SERP_API_KEY` | `.env` | SerpAPI key for Google Search |
| `sheet_name` | `utils/sheet_handler.py` | Name of the Google Sheet to connect to (default: `"YC Leads"`) |
| `json_keyfile` | `utils/sheet_handler.py` | Path to service account credentials (default: `credentials.json`) |
| AI Model | `analysis/analyzer.py` | Gemini model used (default: `gemini-2.5-flash-lite`) |

---

## Dependencies

Key libraries used:

| Package | Purpose |
|---------|---------|
| `google-genai` | Google Gemini AI API client |
| `gspread` | Google Sheets read/write |
| `google-auth` | Google service account authentication |
| `beautifulsoup4` | HTML parsing for YC scraper |
| `requests` | HTTP requests for scraping and SerpAPI |
| `python-dotenv` | Load environment variables from `.env` |
| `tenacity` | Retry logic utilities |

See [`requirements.txt`](./requirements.txt) for all pinned versions.

---

## Notes & Limitations

- **LinkedIn is not scraped directly.** Founder research relies on Google search snippets (via SerpAPI) of LinkedIn profiles to avoid bot detection.
- **SerpAPI has usage limits.** Free plans allow ~100 searches/month. The bot makes 2 SerpAPI calls per company (one per founder).
- **YC page structure may change.** The scraper uses heuristic HTML parsing. If YC updates their page layout, `yc_scraper.py` may require adjustments.
- The bot currently processes **up to 2 founders** per company.
- The `company_research.py` module is available for enrichment but is **not called** in the default pipeline.

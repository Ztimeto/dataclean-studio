# DataClean Studio

Upload a messy CSV or Excel file, fix it with a few toggles, and download a clean copy — with a clear record of what changed.

## What it does

- Drops exact duplicate rows, empty rows, and empty columns
- Trims stray whitespace and lowercases email addresses
- Rewrites dates in mixed formats as ISO `YYYY-MM-DD`
- Renames headers to `snake_case` or Title Case
- Handles blanks by filling them (0 for numbers, `N/A` for text), dropping the row, or leaving them alone
- Scores data quality from 0–100 before and after cleaning, so you can see the improvement
- Shows the first 15 rows before and after, plus a per-column change breakdown
- Exports to CSV, or to Excel with a styled header row, frozen panes, filters, and auto-sized columns

No account, no uploads to a third party. Files are processed by the local server and kept only in memory for the session (they expire after an hour).

## Run it

```bash
pip install -r requirements.txt
python sample_generator.py   # creates sample_messy_customers.csv
uvicorn main:app --reload
```

Open http://127.0.0.1:8000, then either drop in your own file or click **Try the sample dataset** to see it work on a deliberately messy customer list.

## Project layout

| File | Purpose |
| --- | --- |
| `main.py` | FastAPI app: page, `/api/clean`, `/api/sample`, `/api/export/{job_id}/{fmt}` |
| `cleaner.py` | The pandas cleaning engine and quality scoring |
| `sample_generator.py` | Builds `sample_messy_customers.csv` (~35 messy rows) |
| `templates/index.html` | The single-page, dark-mode interface |

## API at a glance

`POST /api/clean` — multipart upload plus rule flags (`trim_whitespace`, `drop_duplicates`, `drop_empty_rows`, `drop_empty_columns`, `normalize_emails`, `standardize_dates`, `header_style`, `missing_mode`). Returns KPIs, quality scores, per-column changes, before/after previews, and a `job_id`.

`GET /api/export/{job_id}/csv` or `/xlsx` — download the cleaned result.

## Stack

FastAPI · pandas · openpyxl · Jinja2 · Tailwind CSS (CDN)

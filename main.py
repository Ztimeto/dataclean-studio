"""DataClean Studio — FastAPI backend.

Upload a CSV/XLSX, run the cleaning engine, preview the diff, and
export the result as CSV or a formatted Excel workbook. Cleaned
frames are held in memory by job id (TTL + max-size eviction).
"""

import io
import time
import uuid
from collections import OrderedDict
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.templating import Jinja2Templates
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from starlette.requests import Request

from cleaner import clean_dataframe
from sample_generator import generate_sample

BASE = Path(__file__).resolve().parent
SAMPLE = BASE / "sample_messy_customers.csv"
MAX_BYTES = 10 * 1024 * 1024
TTL_SECONDS = 3600
MAX_JOBS = 20

app = FastAPI(title="DataClean Studio")
templates = Jinja2Templates(directory=str(BASE / "templates"))

# job_id -> (expires_at, dataframe, stem)
_jobs: "OrderedDict[str, tuple[float, pd.DataFrame, str]]" = OrderedDict()


def _evict_expired() -> None:
    now = time.monotonic()
    for jid in [k for k, (exp, _, _) in _jobs.items() if exp < now]:
        _jobs.pop(jid, None)
    while len(_jobs) > MAX_JOBS:
        _jobs.popitem(last=False)


@app.get("/")
def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {})


@app.get("/api/sample")
def sample():
    if not SAMPLE.exists():
        generate_sample(SAMPLE)
    return FileResponse(
        SAMPLE, filename="sample_messy_customers.csv", media_type="text/csv"
    )


@app.post("/api/clean")
async def clean(
    file: UploadFile = File(...),
    trim_whitespace: bool = Form(True),
    drop_duplicates: bool = Form(True),
    drop_empty_rows: bool = Form(True),
    drop_empty_columns: bool = Form(True),
    normalize_emails: bool = Form(True),
    standardize_dates: bool = Form(True),
    header_style: str = Form("snake_case"),
    missing_mode: str = Form("fill"),
):
    name = (file.filename or "").lower()
    if not (name.endswith(".csv") or name.endswith(".xlsx")):
        raise HTTPException(400, "Please upload a .csv or .xlsx file.")
    raw = await file.read()
    if not raw:
        raise HTTPException(400, "That file is empty.")
    if len(raw) > MAX_BYTES:
        raise HTTPException(400, "File is larger than 10 MB.")

    try:
        buf = io.BytesIO(raw)
        if name.endswith(".csv"):
            df = pd.read_csv(buf)
        else:
            df = pd.read_excel(buf)
    except Exception:
        raise HTTPException(400, "Couldn't read that file. Check it's a valid CSV or Excel file.")

    if df.empty or df.shape[1] == 0:
        raise HTTPException(400, "That file has no data rows to clean.")

    if header_style not in ("snake_case", "title_case", "keep"):
        header_style = "snake_case"
    if missing_mode not in ("fill", "drop", "keep"):
        missing_mode = "fill"

    started = time.perf_counter()
    cleaned, report = clean_dataframe(
        df,
        {
            "trim_whitespace": trim_whitespace,
            "drop_duplicates": drop_duplicates,
            "drop_empty_rows": drop_empty_rows,
            "drop_empty_columns": drop_empty_columns,
            "normalize_emails": normalize_emails,
            "standardize_dates": standardize_dates,
            "header_style": header_style,
            "missing_mode": missing_mode,
        },
    )
    elapsed = round(time.perf_counter() - started, 3)

    _evict_expired()
    job_id = uuid.uuid4().hex
    stem = Path(file.filename).stem or "cleaned"
    _jobs[job_id] = (time.monotonic() + TTL_SECONDS, cleaned, stem)
    _jobs.move_to_end(job_id)

    return {
        "job_id": job_id,
        "filename": file.filename,
        "elapsed_s": elapsed,
        **report,
    }


def _get_job(job_id: str) -> tuple[pd.DataFrame, str]:
    _evict_expired()
    entry = _jobs.get(job_id)
    if not entry:
        raise HTTPException(404, "This result has expired. Please clean the file again.")
    _jobs.move_to_end(job_id)
    return entry[1], entry[2]


@app.get("/api/export/{job_id}/{fmt}")
def export(job_id: str, fmt: str):
    df, stem = _get_job(job_id)
    fmt = fmt.lower()
    if fmt == "csv":
        buf = io.BytesIO(df.to_csv(index=False).encode("utf-8"))
        return StreamingResponse(
            buf,
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{stem}_cleaned.csv"'},
        )
    if fmt == "xlsx":
        wb = Workbook()
        ws = wb.active
        ws.title = "Cleaned Data"
        header_fill = PatternFill("solid", fgColor="0F766E")
        header_font = Font(bold=True, color="FFFFFF", size=11)
        thin = Side(style="thin", color="D4D4D8")
        border = Border(left=thin, right=thin, bottom=thin, top=thin)
        ws.append([str(c) for c in df.columns])
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = border
        for row in df.itertuples(index=False, name=None):
            ws.append(["" if pd.isna(v) else v for v in row])
        for r in ws.iter_rows(min_row=2):
            for cell in r:
                cell.border = border
                cell.alignment = Alignment(vertical="center")
        for idx, col in enumerate(df.columns, start=1):
            width = max(
                len(str(col)),
                *(len(str(v)) for v in df.iloc[:200, idx - 1].tolist()),
            )
            ws.column_dimensions[get_column_letter(idx)].width = min(width + 2, 42)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        buf = io.BytesIO()
        wb.save(buf)
        buf.seek(0)
        return StreamingResponse(
            buf,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": f'attachment; filename="{stem}_cleaned.xlsx"'
            },
        )
    raise HTTPException(404, "Use /csv or /xlsx to export.")

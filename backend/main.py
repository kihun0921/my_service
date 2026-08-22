import csv
import io
import json
import random
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, Field

app = FastAPI(title="Location API")

LOCATIONS = {
    "강남": {"lat": 37.4979, "lon": 127.0276},
    "여의도": {"lat": 37.5219, "lon": 126.9245},
    "마포": {"lat": 37.5663, "lon": 126.9014},
    "울산": {"lat": 35.5384, "lon": 129.3114},
    "광주": {"lat": 35.1595, "lon": 126.8526},
    "충청": {"lat": 36.6357, "lon": 127.4917},
    "강릉": {"lat": 37.7519, "lon": 128.8761},
    "제주": {"lat": 33.4996, "lon": 126.5312},
}

DATA_FILE = Path(__file__).parent / "data" / "records.jsonl"
DATA_FILE.parent.mkdir(parents=True, exist_ok=True)

KST = timezone(timedelta(hours=9))

CSV_COLUMNS = ["id", "user_name", "region", "score", "memo", "lat", "lon", "created_at"]


def _read_all_records():
    records = []
    if DATA_FILE.exists():
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    records.append(json.loads(line))
    return records


def _filter_records(records, region, min_score, keyword):
    if region is not None:
        records = [r for r in records if r["region"] == region]
    if min_score is not None:
        records = [r for r in records if r["score"] >= min_score]
    if keyword is not None:
        keyword_lower = keyword.lower()
        records = [r for r in records if keyword_lower in r["memo"].lower()]
    return records


class RecordCreate(BaseModel):
    user_name: str = Field(..., min_length=1, max_length=20)
    region: str
    score: int = Field(..., ge=1, le=5)
    memo: str = Field("", max_length=100)


@app.get("/")
def root():
    return {"status": "ok"}


@app.get("/locations")
def get_locations():
    return LOCATIONS


@app.get("/locations/{name}")
def get_location(name: str):
    if name not in LOCATIONS:
        raise HTTPException(status_code=404, detail="location not found")
    return LOCATIONS[name]


@app.post("/records", status_code=201)
def create_record(payload: RecordCreate):
    if payload.region not in LOCATIONS:
        raise HTTPException(status_code=400, detail="invalid region")

    base = LOCATIONS[payload.region]
    record = {
        "id": uuid.uuid4().hex[:8],
        "user_name": payload.user_name,
        "region": payload.region,
        "score": payload.score,
        "memo": payload.memo,
        "lat": base["lat"] + random.uniform(-0.01, 0.01),
        "lon": base["lon"] + random.uniform(-0.01, 0.01),
        "created_at": datetime.now(KST).isoformat(),
    }

    with open(DATA_FILE, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")

    return record


@app.get("/records")
def get_records(
    region: Optional[str] = None,
    min_score: Optional[int] = None,
    keyword: Optional[str] = None,
):
    records = _filter_records(_read_all_records(), region, min_score, keyword)
    records.sort(key=lambda r: r["created_at"], reverse=True)
    return {"count": len(records), "records": records}


@app.get("/records/export.csv")
def export_records_csv(
    region: Optional[str] = None,
    min_score: Optional[int] = None,
    keyword: Optional[str] = None,
):
    records = _filter_records(_read_all_records(), region, min_score, keyword)
    records.sort(key=lambda r: r["created_at"], reverse=True)

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_COLUMNS)
    writer.writeheader()
    for r in records:
        writer.writerow({column: r[column] for column in CSV_COLUMNS})

    return Response(
        content=buffer.getvalue().encode("utf-8-sig"),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=records.csv"},
    )


@app.get("/stats")
def get_stats():
    records = []
    if DATA_FILE.exists():
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    records.append(json.loads(line))

    total = len(records)
    if total == 0:
        return {"total": 0, "user_count": 0, "overall_avg": 0, "by_region": []}

    user_count = len({r["user_name"] for r in records})
    overall_avg = round(sum(r["score"] for r in records) / total, 1)

    region_scores = {}
    for r in records:
        region_scores.setdefault(r["region"], []).append(r["score"])

    by_region = [
        {"region": region, "count": len(scores), "avg_score": round(sum(scores) / len(scores), 1)}
        for region, scores in region_scores.items()
    ]
    by_region.sort(key=lambda r: r["count"], reverse=True)

    return {
        "total": total,
        "user_count": user_count,
        "overall_avg": overall_avg,
        "by_region": by_region,
    }


@app.delete("/records/{record_id}")
def delete_record(record_id: str):
    records = []
    if DATA_FILE.exists():
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    records.append(json.loads(line))

    remaining = [r for r in records if r["id"] != record_id]

    if len(remaining) == len(records):
        raise HTTPException(status_code=404, detail="record not found")

    tmp_file = DATA_FILE.with_suffix(".tmp")
    with open(tmp_file, "w", encoding="utf-8") as f:
        for r in remaining:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    tmp_file.replace(DATA_FILE)

    return {"deleted": record_id}


@app.get("/records/user/{user_name}")
def get_records_by_user(user_name: str):
    records = []
    if DATA_FILE.exists():
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    record = json.loads(line)
                    if record["user_name"] == user_name:
                        records.append(record)

    records.sort(key=lambda r: r["created_at"], reverse=True)
    avg_score = round(sum(r["score"] for r in records) / len(records), 1) if records else 0

    return {
        "user_name": user_name,
        "count": len(records),
        "avg_score": avg_score,
        "records": records,
    }

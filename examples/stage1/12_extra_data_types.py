from datetime import date, datetime, timedelta
from decimal import Decimal
from uuid import UUID, uuid4
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

app = FastAPI()

class CallRecord(BaseModel):
    call_id: UUID
    started_at: datetime
    day: date
    timeout: timedelta = timedelta(seconds=30)
    cost: Decimal = Decimal("0")

@app.post("/calls")
def create(rec: CallRecord):
    return {"call_id": str(rec.call_id), "started_at": rec.started_at.isoformat(),
            "day": rec.day.isoformat(), "timeout_s": rec.timeout.total_seconds(), "cost": str(rec.cost)}

if __name__ == "__main__":
    c = TestClient(app)
    print(c.post("/calls", json={"call_id": str(uuid4()), "started_at": "2026-12-18T10:00:00",
          "day": "2026-12-18", "timeout": "PT1M30S", "cost": "0.10"}).json())
    print("bad uuid:", c.post("/calls", json={"call_id": "nope", "started_at": "2026-12-18T10:00:00", "day": "2026-12-18"}).status_code)

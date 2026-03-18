from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from storage import FindingStore
from pathlib import Path



app = FastAPI(title="Arachne")
store = FindingStore()
BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


class FindingUpdate(BaseModel):
    status: str | None = None
    investigated: bool | None = None
    notes: str | None = None


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    findings = store.list_findings()
    return templates.TemplateResponse("index.html", {
        "request": request,
        "findings": findings,
    })


@app.get("/api/findings")
def get_findings():
    rows = store.list_findings()
    return [
        {
            "id": r[0],
            "url": r[1],
            "finding_type": r[2],
            "content": r[3],
            "source": r[4],
            "confidence": r[5],
            "status": r[6],
            "investigated": bool(r[7]),
            "notes": r[8],
            "created_at": r[9],
            "updated_at": r[10],
        }
        for r in rows
    ]


@app.patch("/api/findings/{finding_id}")
def update_finding(finding_id: int, update: FindingUpdate):
    store.update_finding(
        finding_id,
        status=update.status,
        investigated=update.investigated,
        notes=update.notes,
    )
    return {"ok": True}

@app.delete("/api/findings")
def delete_all_findings():
    store.clear_findings()
    return {"ok": True}

@app.delete("/api/findings")
def delete_all_findings():
    store.clear_findings()
    return {"ok": True}
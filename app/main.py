import asyncio
import datetime as dt
from contextlib import asynccontextmanager
from typing import Literal, Optional

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import config, db, practices
from .auth import validate_init_data


@asynccontextmanager
async def lifespan(app: FastAPI):
    await db.init()
    task = None
    if config.RUN_BOT and config.BOT_TOKEN:
        from .bot import run_bot
        task = asyncio.create_task(run_bot())
    yield
    if task:
        task.cancel()


app = FastAPI(lifespan=lifespan)


async def current_user(x_init_data: str = Header("")) -> dict:
    try:
        tg = validate_init_data(x_init_data, config.BOT_TOKEN)
    except Exception:
        raise HTTPException(401, "bad initData")
    return await db.upsert_user(tg["id"], tg.get("first_name", ""))


class SessionIn(BaseModel):
    practice: str
    kind: Literal["practice", "control", "transfer"]
    duration_sec: int = Field(ge=0, le=3600)
    stress_before: int = Field(ge=1, le=10)
    stress_after: int = Field(ge=1, le=10)
    energy_before: Optional[int] = Field(None, ge=1, le=10)
    energy_after: Optional[int] = Field(None, ge=1, le=10)
    pulse_before: Optional[int] = Field(None, ge=20, le=250)
    pulse_after: Optional[int] = Field(None, ge=20, le=250)
    note: str = Field("", max_length=1000)


class SettingsIn(BaseModel):
    remind_time: Optional[str] = Field(None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    remind_on: Optional[bool] = None


class JoinIn(BaseModel):
    code: str


@app.get("/api/health")
async def health():
    return {"ok": True}


@app.get("/api/me")
async def me(u: dict = Depends(current_user)):
    plan = practices.plan_for(u["tg_id"], dt.date.fromisoformat(u["start_day"]),
                              db.now_local().date())
    return {"user": {"name": u["name"], "remind_time": u["remind_time"],
                     "remind_on": bool(u["remind_on"]), "in_team": bool(u["in_team"])},
            "today": plan, "done_today": await db.has_session_today(u["tg_id"])}


@app.post("/api/sessions")
async def add_session(s: SessionIn, u: dict = Depends(current_user)):
    if s.practice not in practices.ALL_IDS:
        raise HTTPException(422, "unknown practice")
    return {"id": await db.add_session(u["tg_id"], s.model_dump())}


@app.get("/api/sessions")
async def sessions(u: dict = Depends(current_user)):
    return await db.list_sessions(u["tg_id"])


@app.post("/api/settings")
async def settings(s: SettingsIn, u: dict = Depends(current_user)):
    await db.set_settings(u["tg_id"], s.remind_time, s.remind_on)
    return {"ok": True}


@app.post("/api/team/join")
async def team_join(j: JoinIn, u: dict = Depends(current_user)):
    if not config.TEAM_CODE or j.code.strip() != config.TEAM_CODE:
        raise HTTPException(403, "bad code")
    await db.join_team(u["tg_id"])
    return {"ok": True}


@app.get("/api/team")
async def team(u: dict = Depends(current_user)):
    if not u["in_team"]:
        return {"in_team": False}
    return {"in_team": True, "size": await db.team_size(), "stats": await db.team_stats()}


app.mount("/", StaticFiles(directory="web", html=True), name="web")

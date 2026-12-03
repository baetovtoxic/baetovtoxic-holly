import datetime as dt
from zoneinfo import ZoneInfo

import aiosqlite

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
  tg_id INTEGER PRIMARY KEY, name TEXT, start_day TEXT,
  remind_time TEXT, remind_on INTEGER DEFAULT 1,
  last_reminded TEXT, in_team INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS sessions(
  id INTEGER PRIMARY KEY AUTOINCREMENT, tg_id INTEGER, day TEXT,
  practice TEXT, kind TEXT, duration_sec INTEGER,
  stress_before INTEGER, stress_after INTEGER,
  energy_before INTEGER, energy_after INTEGER,
  pulse_before INTEGER, pulse_after INTEGER,
  note TEXT, created_at TEXT);
CREATE INDEX IF NOT EXISTS ix_sessions_user ON sessions(tg_id, day);
"""


def now_local() -> dt.datetime:
    return dt.datetime.now(ZoneInfo(config.TZ_NAME))


def today_str() -> str:
    return now_local().date().isoformat()


async def _q(sql, args=(), one=False, commit=False):
    async with aiosqlite.connect(config.DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(sql, args)
        rows = await cur.fetchall()
        if commit:
            await db.commit()
        if one:
            return dict(rows[0]) if rows else None
        return [dict(r) for r in rows]


async def init():
    async with aiosqlite.connect(config.DB_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()


async def upsert_user(tg_id: int, name: str) -> dict:
    await _q(
        "INSERT OR IGNORE INTO users(tg_id,name,start_day,remind_time) VALUES(?,?,?,?)",
        (tg_id, name, today_str(), config.DEFAULT_REMIND), commit=True)
    return await _q("SELECT * FROM users WHERE tg_id=?", (tg_id,), one=True)


async def get_user(tg_id: int):
    return await _q("SELECT * FROM users WHERE tg_id=?", (tg_id,), one=True)


async def set_settings(tg_id: int, remind_time=None, remind_on=None):
    if remind_time is not None:
        await _q("UPDATE users SET remind_time=? WHERE tg_id=?", (remind_time, tg_id), commit=True)
    if remind_on is not None:
        await _q("UPDATE users SET remind_on=? WHERE tg_id=?", (int(remind_on), tg_id), commit=True)


async def join_team(tg_id: int):
    await _q("UPDATE users SET in_team=1 WHERE tg_id=?", (tg_id,), commit=True)


async def add_session(tg_id: int, s: dict) -> int:
    async with aiosqlite.connect(config.DB_PATH) as db:
        cur = await db.execute(
            """INSERT INTO sessions(tg_id,day,practice,kind,duration_sec,stress_before,stress_after,
               energy_before,energy_after,pulse_before,pulse_after,note,created_at)
               VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (tg_id, today_str(), s["practice"], s["kind"], s["duration_sec"],
             s["stress_before"], s["stress_after"], s.get("energy_before"), s.get("energy_after"),
             s.get("pulse_before"), s.get("pulse_after"), s.get("note", ""),
             now_local().isoformat(timespec="seconds")))
        await db.commit()
        return cur.lastrowid


async def list_sessions(tg_id: int, limit: int = 500):
    return await _q("SELECT * FROM sessions WHERE tg_id=? ORDER BY id DESC LIMIT ?", (tg_id, limit))


async def has_session_today(tg_id: int) -> bool:
    r = await _q("SELECT 1 AS x FROM sessions WHERE tg_id=? AND day=? LIMIT 1",
                 (tg_id, today_str()), one=True)
    return r is not None


async def team_stats():
    return await _q(
        """SELECT s.practice AS practice, COUNT(*) AS n,
                  ROUND(AVG(s.stress_before - s.stress_after), 2) AS delta
           FROM sessions s JOIN users u ON u.tg_id = s.tg_id
           WHERE u.in_team=1 GROUP BY s.practice""")


async def team_size() -> int:
    r = await _q("SELECT COUNT(*) AS c FROM users WHERE in_team=1", one=True)
    return r["c"]


async def due_reminders(hhmm: str, today: str):
    return await _q(
        """SELECT * FROM users WHERE remind_on=1 AND remind_time=?
           AND COALESCE(last_reminded,'')<>?
           AND tg_id NOT IN (SELECT tg_id FROM sessions WHERE day=?)""",
        (hhmm, today, today))


async def mark_reminded(tg_id: int, today: str):
    await _q("UPDATE users SET last_reminded=? WHERE tg_id=?", (today, tg_id), commit=True)

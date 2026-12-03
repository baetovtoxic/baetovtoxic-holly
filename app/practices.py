import datetime as dt
import hashlib

# Полные описания практик живут в web/index.html; здесь только идентификаторы для плана дня.
PRACTICE_IDS = ["cyclic_sigh", "resonance", "bhramari", "who_notices", "awe"]
CONTROL_ID = "control"
ALL_IDS = PRACTICE_IDS + [CONTROL_ID]


def plan_for(tg_id: int, start: dt.date, today: dt.date) -> dict:
    """Что делать сегодня: практика (случайная, но стабильная в течение дня),
    контроль (каждый 4-й день) или тест переноса без пейсера (каждый 7-й)."""
    n = (today - start).days + 1
    if n % 7 == 0:
        return {"day_n": n, "kind": "transfer", "practice": None}
    if n % 4 == 0:
        return {"day_n": n, "kind": "control", "practice": CONTROL_ID}
    h = int(hashlib.sha256(f"{tg_id}:{today}".encode()).hexdigest(), 16)
    return {"day_n": n, "kind": "practice", "practice": PRACTICE_IDS[h % len(PRACTICE_IDS)]}

import hashlib
import hmac
import json
import time
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from app import config
from app.auth import validate_init_data

TOKEN = "123:TESTTOKEN"


def sign(user_id=42, token=TOKEN, age=0):
    data = {"auth_date": str(int(time.time()) - age),
            "user": json.dumps({"id": user_id, "first_name": "Tester"})}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urlencode(data)


def test_auth_ok_and_bad():
    assert validate_init_data(sign(), TOKEN)["id"] == 42
    with pytest.raises(ValueError):
        validate_init_data(sign(token="999:OTHER"), TOKEN)
    with pytest.raises(ValueError):
        validate_init_data(sign(age=999999), TOKEN)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "BOT_TOKEN", TOKEN)
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "t.db"))
    monkeypatch.setattr(config, "RUN_BOT", False)
    monkeypatch.setattr(config, "TEAM_CODE", "abc")
    from app.main import app
    with TestClient(app) as c:
        yield c


def test_flow(client):
    h = {"X-Init-Data": sign()}
    assert client.get("/api/me").status_code == 401
    me = client.get("/api/me", headers=h).json()
    assert me["today"]["day_n"] == 1 and not me["done_today"]
    body = {"practice": me["today"]["practice"], "kind": "practice", "duration_sec": 60,
            "stress_before": 7, "stress_after": 4}
    assert client.post("/api/sessions", json=body, headers=h).status_code == 200
    assert client.get("/api/me", headers=h).json()["done_today"]
    assert len(client.get("/api/sessions", headers=h).json()) == 1
    assert client.post("/api/team/join", json={"code": "no"}, headers=h).status_code == 403
    assert client.post("/api/team/join", json={"code": "abc"}, headers=h).status_code == 200
    t = client.get("/api/team", headers=h).json()
    assert t["in_team"] and t["stats"][0]["delta"] == 3

import uuid

import pytest

from fastapi.testclient import TestClient

from dm.main import create_app, web_origin
from dm.tables import AuthError, CreatedTable, Member, StorageError, TableNotFound


class FakeVerifier:
    def verify(self, token):
        if token != "good":
            raise AuthError()
        return "11111111-1111-1111-1111-111111111111"


class FakeStore:
    def __init__(self):
        self.calls = []
        self.fail = False
        self.known = set()
        self.members = {}

    def create_table(self, name, user_id):
        if self.fail:
            raise StorageError("down")
        self.calls.append((name, user_id))
        return CreatedTable(uuid.uuid4(), uuid.uuid4(), "2026-12-15T00:00:00+00:00")

    def join_table(self, table_id, user_id, display_name):
        if self.fail:
            raise StorageError("down")
        if table_id not in self.known:
            raise TableNotFound()
        self.calls.append(("join", table_id, user_id, display_name))
        mid = self.members.setdefault((table_id, user_id), uuid.uuid4())
        return Member(mid, table_id, user_id, display_name, "2026-12-16T00:00:00+00:00")


def client(store=None):
    store = store or FakeStore()
    app = create_app(store, FakeVerifier(), "https://dm.example/")
    return TestClient(app, raise_server_exceptions=False), store


AUTH = {"Authorization": "Bearer good"}


def test_create_returns_join_link_with_table_id():
    c, store = client()
    r = c.post("/tables", json={"name": "Friday group"}, headers=AUTH)
    assert r.status_code == 201
    body = r.json()
    assert body["join_link"] == f"https://dm.example/join/{body['table_id']}"
    assert store.calls == [("Friday group", "11111111-1111-1111-1111-111111111111")]


def test_storage_failure_gives_503_and_no_join_link():
    store = FakeStore()
    store.fail = True
    c, _ = client(store)
    r = c.post("/tables", json={"name": "x"}, headers=AUTH)
    assert r.status_code == 503
    assert set(r.json()) == {"error"}
    assert set(r.json()["error"]) == {"code", "message"}
    assert "join_link" not in r.text and "Traceback" not in r.text


def test_missing_or_bad_token_is_401():
    c, store = client()
    assert c.post("/tables", json={"name": "x"}).status_code == 401
    r = c.post("/tables", json={"name": "x"}, headers={"Authorization": "Bearer bad"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"
    assert store.calls == []


def test_name_required():
    c, _ = client()
    for body in ({}, {"name": "  "}):
        r = c.post("/tables", json=body, headers=AUTH)
        assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_request"


def test_health():
    c, _ = client()
    assert c.get("/health").json() == {"status": "ok"}


TID = uuid.uuid4()


def joiner():
    store = FakeStore()
    store.known.add(TID)
    c, _ = client(store)
    return c, store


def test_join_returns_member_and_rejoin_renames():
    c, store = joiner()
    r1 = c.post(f"/tables/{TID}/members", json={"display_name": " Ayla "}, headers=AUTH)
    assert r1.status_code == 200
    assert r1.json()["display_name"] == "Ayla" and r1.json()["table_id"] == str(TID)
    r2 = c.post(f"/tables/{TID}/members", json={"display_name": "Ayla B"}, headers=AUTH)
    assert r2.json()["member_id"] == r1.json()["member_id"]
    assert r2.json()["display_name"] == "Ayla B"
    assert len(store.members) == 1


def test_join_unsigned_is_401_and_stores_nothing():
    c, store = joiner()
    body = {"display_name": "A"}
    assert c.post(f"/tables/{TID}/members", json=body).status_code == 401
    r = c.post(f"/tables/{TID}/members", json=body, headers={"Authorization": "Bearer bad"})
    assert r.status_code == 401 and r.json()["error"]["code"] == "unauthorized"
    assert store.calls == []


def test_join_name_bounds():
    c, store = joiner()
    for name in ("", "   ", "x" * 51):
        r = c.post(f"/tables/{TID}/members", json={"display_name": name}, headers=AUTH)
        assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_request"
    r = c.post(f"/tables/{TID}/members", json={"display_name": "x" * 50}, headers=AUTH)
    assert r.status_code == 200
    assert len(store.calls) == 1


def test_unknown_and_malformed_ids_give_same_404():
    c, store = joiner()
    a = c.post(f"/tables/{uuid.uuid4()}/members", json={"display_name": "A"}, headers=AUTH)
    b = c.post("/tables/not-an-id/members", json={"display_name": "A"}, headers=AUTH)
    assert a.status_code == b.status_code == 404
    assert a.json() == b.json() and a.json()["error"]["code"] == "table_not_found"
    assert store.calls == []


def test_join_storage_failure_is_503():
    c, store = joiner()
    store.fail = True
    r = c.post(f"/tables/{TID}/members", json={"display_name": "A"}, headers=AUTH)
    assert r.status_code == 503 and r.json()["error"]["code"] == "storage_unavailable"
    assert "Traceback" not in r.text


def test_cors_preflight_allowed_only_for_web_origin():
    c, _ = client()
    headers = {
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type",
    }
    ok = c.options("/tables", headers={**headers, "Origin": "https://dm.example"})
    assert ok.status_code == 200
    assert ok.headers["access-control-allow-origin"] == "https://dm.example"
    bad = c.options("/tables", headers={**headers, "Origin": "https://evil.example"})
    assert bad.status_code == 400
    assert "access-control-allow-origin" not in bad.headers


@pytest.mark.parametrize(
    "base,origin",
    [
        ("http://localhost:5173", "http://localhost:5173"),
        ("https://dm.example/", "https://dm.example"),
        ("https://Host.Example/app/", "https://host.example"),
        ("https://dm.example:443", "https://dm.example"),
        ("http://dm.example:80/x", "http://dm.example"),
        ("https://dm.example:8443/x", "https://dm.example:8443"),
    ],
)
def test_web_origin_is_scheme_host_port_only(base, origin):
    assert web_origin(base) == origin


def test_web_origin_rejects_a_relative_url():
    with pytest.raises(ValueError):
        web_origin("dm.example/app")


def test_cors_header_is_on_real_responses_for_the_web_origin():
    c, _ = client()
    origin = {"Origin": "https://dm.example"}
    ok = c.post("/tables", json={"name": "T"}, headers={**AUTH, **origin})
    assert ok.status_code == 201
    assert ok.headers["access-control-allow-origin"] == "https://dm.example"
    rejected = c.post("/tables", json={"name": ""}, headers={**AUTH, **origin})
    assert rejected.status_code == 422
    assert rejected.headers["access-control-allow-origin"] == "https://dm.example"
    other = c.post("/tables", json={"name": "T"}, headers={**AUTH, "Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in other.headers


def test_cors_extra_origins_are_allowed_too():
    app = create_app(
        FakeStore(),
        FakeVerifier(),
        "https://dm.example/",
        extra_origins=("https://alt.example/app", "HTTPS://Third.Example:443"),
    )
    c = TestClient(app, raise_server_exceptions=False)
    headers = {
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "authorization,content-type",
    }
    for origin in ("https://dm.example", "https://alt.example", "https://third.example"):
        r = c.options("/tables", headers={**headers, "Origin": origin})
        assert r.status_code == 200 and r.headers["access-control-allow-origin"] == origin
    bad = c.options("/tables", headers={**headers, "Origin": "https://evil.example"})
    assert bad.status_code == 400


def test_settings_read_cors_origins_from_the_environment(monkeypatch):
    from dm.config import Settings

    for k, v in {
        "SUPABASE_URL": "http://s",
        "SUPABASE_SERVICE_ROLE_KEY": "svc",
        "SUPABASE_ANON_KEY": "anon",
        "PUBLIC_BASE_URL": "https://web.example",
    }.items():
        monkeypatch.setenv(k, v)
    monkeypatch.delenv("CORS_ORIGINS", raising=False)
    assert Settings.from_env().cors_origins == ()
    monkeypatch.setenv("CORS_ORIGINS", " https://a.example , ,https://b.example ")
    assert Settings.from_env().cors_origins == ("https://a.example", "https://b.example")

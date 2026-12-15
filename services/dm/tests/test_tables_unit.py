import uuid

from fastapi.testclient import TestClient

from dm.main import create_app
from dm.tables import AuthError, CreatedTable, StorageError


class FakeVerifier:
    def verify(self, token):
        if token != "good":
            raise AuthError()
        return "11111111-1111-1111-1111-111111111111"


class FakeStore:
    def __init__(self):
        self.calls = []
        self.fail = False

    def create_table(self, name, user_id):
        if self.fail:
            raise StorageError("down")
        self.calls.append((name, user_id))
        return CreatedTable(uuid.uuid4(), uuid.uuid4(), "2026-12-15T00:00:00+00:00")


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

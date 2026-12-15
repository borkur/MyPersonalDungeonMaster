"""Runs against local Supabase: `supabase start`, then export the values from
`supabase status -o env` as SUPABASE_URL (API_URL), SUPABASE_ANON_KEY and
SUPABASE_SERVICE_ROLE_KEY. Skipped when they are not set."""

import os
import uuid

import httpx
import pytest
from fastapi.testclient import TestClient

from dm.main import create_app
from dm.tables import SupabaseTableStore, SupabaseTokenVerifier

URL = os.environ.get("SUPABASE_URL")
ANON = os.environ.get("SUPABASE_ANON_KEY")
SERVICE = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not (URL and ANON and SERVICE), reason="local Supabase not configured"),
]


def anonymous_token():
    r = httpx.post(f"{URL}/auth/v1/signup", headers={"apikey": ANON}, json={})
    r.raise_for_status()
    return r.json()["access_token"], r.json()["user"]["id"]


def rest(key, path="game_table", **kw):
    return httpx.request(
        kw.pop("method", "GET"),
        f"{URL}/rest/v1/{path}",
        headers={"apikey": key, "Authorization": f"Bearer {key}"},
        **kw,
    )


def make_client(url=URL):
    app = create_app(
        SupabaseTableStore(url, SERVICE), SupabaseTokenVerifier(URL, ANON), "http://web.test"
    )
    return TestClient(app, raise_server_exceptions=False)


def test_create_stores_table_and_first_member():
    token, user_id = anonymous_token()
    r = make_client().post("/tables", json={"name": "Integration"}, headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 201
    table_id = r.json()["table_id"]
    assert r.json()["join_link"] == f"http://web.test/join/{table_id}"

    # Read back through a separate client, straight from storage. The container
    # restart check (E01-REQ-06) is the plan's manual check.
    fresh = httpx.get(
        f"{URL}/rest/v1/member?game_table_id=eq.{table_id}",
        headers={"apikey": SERVICE, "Authorization": f"Bearer {SERVICE}"},
    ).json()
    assert [m["user_id"] for m in fresh] == [user_id]
    assert fresh[0]["display_name"] == ""
    tables = rest(SERVICE, params={"id": f"eq.{table_id}"}).json()
    assert tables[0]["created_by"] == user_id


def test_anon_key_cannot_write():
    for path, body in (
        ("game_table", {"name": "x", "created_by": str(uuid.uuid4())}),
        ("member", {"game_table_id": str(uuid.uuid4()), "user_id": str(uuid.uuid4())}),
    ):
        r = rest(ANON, path, method="POST", json=body)
        assert r.status_code in (401, 403), r.text
    token, _ = anonymous_token()
    r = httpx.post(
        f"{URL}/rest/v1/game_table",
        headers={"apikey": ANON, "Authorization": f"Bearer {token}"},
        json={"name": "x", "created_by": str(uuid.uuid4())},
    )
    assert r.status_code in (401, 403)


def test_unreachable_database_gives_503():
    token, _ = anonymous_token()
    r = make_client("http://127.0.0.1:1").post(
        "/tables", json={"name": "x"}, headers={"Authorization": f"Bearer {token}"}
    )
    assert r.status_code == 503
    assert "join_link" not in r.text

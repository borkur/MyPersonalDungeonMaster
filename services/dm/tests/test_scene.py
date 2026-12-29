"""Characters, sessions and the opening scene (story 3.1), with a scripted FakeLlm."""

import json
import uuid

from test_tables_unit import AUTH, USER, OTHER, FakeStore, FakeVerifier, OtherVerifier, client
from judging import JudgedClient

from dm.llm import FakeLlm, LlmError
from dm.main import create_app
from dm.scene import PAUSE_NOTICE, SceneNarrator, parse_scene
from dm.tables import StoredMessage

TID = uuid.uuid4()
OAUTH = {"Authorization": "Bearer other"}

GOOD = {
    "narration": "Rain hammers the roof of the Gilded Stag.",
    "npcs": [
        {"name": "Mara", "voice": "gravelly", "speech": "Sit down.", "action": "tries to bar the door"},
        {"name": "Pip", "voice": "squeaky", "speech": "Psst!", "action": None},
    ],
}


def setup(replies=(json.dumps(GOOD),), with_narrator=True):
    store = FakeStore()
    store.add_table(TID, creator=USER)
    store.members[(TID, USER)] = uuid.uuid4()
    store.members[(TID, OTHER)] = uuid.uuid4()
    llm = FakeLlm(*replies)
    narrator = SceneNarrator(llm, store) if with_narrator else None
    app = create_app(
        store, OtherVerifier(), "https://dm.example/", creator_allowlist=("gm@example.test",),
        narrator=narrator,
    )
    return JudgedClient(app, raise_server_exceptions=False), store, llm


def character(c, headers=AUTH, name="Thorin", line="A scarred dwarf."):
    return c.put(f"/tables/{TID}/character", json={"name": name, "line": line}, headers=headers)


def start(c, headers=AUTH):
    return c.post(f"/tables/{TID}/session", headers=headers)


def test_character_stored_then_replaced():
    c, store, _ = setup()
    assert character(c).status_code == 200
    r = character(c, name="Gimli", line="Loud.")
    assert r.status_code == 200 and r.json()["name"] == "Gimli"
    assert len(store.characters) == 1
    assert store.characters[store.members[(TID, USER)]].name == "Gimli"


def test_character_bounds_store_nothing():
    c, store, _ = setup()
    for name, line in (("", "x"), ("  ", "x"), ("n" * 61, "x"), ("n", ""), ("n", "l" * 301)):
        r = character(c, name=name, line=line)
        assert r.status_code == 422 and r.json()["error"]["code"] == "invalid_request"
    assert store.characters == {}
    assert character(c, name="n" * 60, line="l" * 300).status_code == 200


def test_character_non_member_403():
    c, store, _ = setup()
    r = c.put(f"/tables/{uuid.uuid4()}/character", json={"name": "a", "line": "b"}, headers=AUTH)
    assert r.status_code == 403 and r.json()["error"]["code"] == "not_a_member"
    store.members.pop((TID, OTHER))
    assert character(c, OAUTH).status_code == 403 and store.characters == {}


def test_character_unsigned_401():
    c, _, _ = setup()
    assert c.put(f"/tables/{TID}/character", json={"name": "a", "line": "b"}).status_code == 401


def test_start_stores_scene_for_open_session_with_npcs():
    c, store, llm = setup()
    character(c)
    r = start(c)
    assert r.status_code == 201
    assert [m[1:] for m in store.dm_messages] == [
        (None, GOOD["narration"], "table"),
        ("Mara", "Sit down.", "table"),
        ("Mara", "tries to bar the door", "table"),
        ("Pip", "Psst!", "table"),
    ]
    assert [(n[1], n[2]) for n in store.npcs] == [("Mara", "gravelly"), ("Pip", "squeaky")]
    assert len(llm.calls) == 1 and llm.calls[0][0] == "narrator"
    (sess,) = store.sessions.values()
    assert sess["open"]


def test_prompt_has_characters_only_and_names_characterless_member():
    c, store, llm = setup()
    store.names[store.members[(TID, OTHER)]] = "Bo"
    character(c)
    store.messages[uuid.uuid4()] = StoredMessage(
        uuid.uuid4(), TID, store.members[(TID, USER)], "table", "SECRET-TALK", "t"
    )
    start(c)
    user = llm.calls[0][2]
    assert "Thorin" in user and "A scarred dwarf." in user and "Bo" in user
    assert "SECRET-TALK" not in user


def test_no_character_422_no_session():
    c, store, llm = setup()
    r = start(c)
    assert r.status_code == 422 and r.json()["error"]["code"] == "no_character"
    assert store.sessions == {} and llm.calls == []


def test_second_start_409():
    c, store, llm = setup()
    character(c)
    start(c)
    r = start(c)
    assert r.status_code == 409 and r.json()["error"]["code"] == "session_open"
    assert len(store.sessions) == 1 and len(llm.calls) == 1


def test_non_creator_403_changes_nothing():
    c, store, llm = setup()
    character(c)
    character(c, OAUTH, name="Elf")
    r = start(c, OAUTH)
    assert r.status_code == 403 and r.json()["error"]["code"] == "not_creator"
    assert store.sessions == {} and llm.calls == []


def test_no_narrator_model_503_and_no_session():
    c, store, _ = setup(with_narrator=False)
    character(c)
    r = start(c)
    assert r.status_code == 503 and r.json()["error"]["code"] == "narrator_unavailable"
    assert store.sessions == {}


def test_bad_output_counts_as_failed_then_retry_succeeds():
    c, store, llm = setup(("not json", json.dumps(GOOD)))
    character(c)
    start(c)
    assert len(llm.calls) == 2
    assert len(store.dm_messages) == 4


def test_two_bad_outputs_pause_notice_and_session_stays_open():
    for replies in (("not json",), (LlmError("Timeout"),), (json.dumps({"narration": "x"}),)):
        c, store, llm = setup(replies)
        character(c)
        assert start(c).status_code == 201
        assert len(llm.calls) == 2
        assert [m[1:] for m in store.dm_messages] == [(None, PAUSE_NOTICE, "table")]
        assert store.npcs == []
        (sess,) = store.sessions.values()
        assert sess["open"]


def test_scope_named_by_model_is_ignored():
    reply = {**GOOD, "scope": "dm_only"}
    reply["npcs"] = [{**n, "scope": "members"} for n in GOOD["npcs"]]
    c, store, _ = setup((json.dumps(reply),))
    character(c)
    start(c)
    assert len(store.dm_messages) == 4
    assert {m[3] for m in store.dm_messages} == {"table"}


def test_schema_is_strict():
    bad = [
        {"narration": "x", "npcs": []},
        {"narration": "", "npcs": GOOD["npcs"]},
        {"narration": "x" * 2001, "npcs": GOOD["npcs"]},
        {"narration": "x", "npcs": GOOD["npcs"], "extra": 1},
        {"narration": "x", "npcs": [{"name": "A", "voice": "v"}]},
        {"narration": "x", "npcs": [{"name": "A", "voice": "v", "speech": "s", "action": 3}]},
        {"narration": "x", "npcs": [{"name": "A" * 61, "voice": "v", "speech": "s"}]},
        {"narration": "x", "npcs": [{"name": "A", "voice": "v", "speech": "s"}] * 2},
        {"narration": 5, "npcs": GOOD["npcs"]},
        [],
    ]
    for b in bad:
        try:
            parse_scene(json.dumps(b))
        except Exception as exc:
            assert exc.__class__.__name__ == "InvalidScene"
        else:
            raise AssertionError(b)
    assert parse_scene("```json\n" + json.dumps(GOOD) + "\n```").narration == GOOD["narration"]


def test_commit_for_closed_session_stores_nothing():
    c, store, llm = setup()
    character(c)
    store.sessions[sid := uuid.uuid4()] = {"table": TID, "open": False}
    assert SceneNarrator(llm, store).open_scene(sid, TID) is False
    assert store.dm_messages == []


def test_logs_hold_no_message_text(caplog):
    import logging

    logging.getLogger("dm").propagate = True
    c, store, _ = setup()
    character(c)
    with caplog.at_level(logging.INFO, logger="dm"):
        start(c)
    text = " ".join(r.getMessage() + str(getattr(r, "fields", "")) for r in caplog.records)
    assert "Gilded Stag" not in text and "Thorin" not in text and "scene_committed" in text
    logging.getLogger("dm").propagate = False


def _open_session(store):
    store.sessions[sid := uuid.uuid4()] = {"table": TID, "open": True}
    return sid


def test_party_failure_posts_pause_notice():
    c, store, llm = setup()
    sid = _open_session(store)
    store.fail = True  # party() fails; commit_scene only looks at fail_commit
    assert SceneNarrator(llm, store).open_scene(sid, TID) is False
    assert [m[1:] for m in store.dm_messages] == [(None, PAUSE_NOTICE, "table")]
    assert llm.calls == [] and store.sessions[sid]["open"]


def test_scene_commit_failure_posts_pause_notice():
    c, store, llm = setup()
    sid = _open_session(store)
    store.commit_failures = 1
    assert SceneNarrator(llm, store).open_scene(sid, TID) is False
    assert [m[1:] for m in store.dm_messages] == [(None, PAUSE_NOTICE, "table")]
    assert store.npcs == [] and store.sessions[sid]["open"]


def test_pause_commit_failure_is_logged_by_label_only(caplog):
    import logging

    logging.getLogger("dm").propagate = True
    c, store, llm = setup()
    sid = _open_session(store)
    store.fail_commit = True
    with caplog.at_level(logging.ERROR, logger="dm"):
        assert SceneNarrator(llm, store).open_scene(sid, TID) is False
    logging.getLogger("dm").propagate = False
    assert store.dm_messages == [] and store.sessions[sid]["open"]
    text = " ".join(r.getMessage() + str(getattr(r, "fields", "")) for r in caplog.records)
    assert "scene_failed" in text and "StorageError" in text and "Gilded Stag" not in text


def test_log_has_token_counts_summed_over_attempts(caplog):
    import logging

    logging.getLogger("dm").propagate = True
    c, store, llm = setup(("not json", json.dumps(GOOD)))
    sid = _open_session(store)
    with caplog.at_level(logging.INFO, logger="dm"):
        SceneNarrator(llm, store).open_scene(sid, TID)
    logging.getLogger("dm").propagate = False
    fields = next(r.fields for r in caplog.records if r.getMessage() == "scene_committed")
    assert fields["input_tokens"] == 20 and fields["output_tokens"] == 10 and "latency_ms" in fields

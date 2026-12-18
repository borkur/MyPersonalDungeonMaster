"""Test helper: the judge runs in its own pool, so a client waits for it after every request."""

from fastapi.testclient import TestClient


class JudgedClient(TestClient):
    def request(self, *args, **kwargs):
        response = super().request(*args, **kwargs)
        self.app.state.drain_judging()
        return response

"""Regression for sender return failure after local canonical admission."""
import json

from tools.message_agent_tool import message_agent_tool
from tests.tools.test_bot_mode_dm import (
    _FakeAgent, _canonical_target, _fresh_probe_cache, _managed_home,
)


def test_local_admission_survives_refused_reply_waiter(tmp_path, monkeypatch):
    home = _managed_home(tmp_path)
    authority = _canonical_target(monkeypatch, home / "profiles" / "researcher")
    calls = []

    def refused(command, **kwargs):
        calls.append(command)
        return json.dumps({"error": "permission denied (synthetic exit 126)"})

    import tools.terminal_tool as terminal
    monkeypatch.setattr(terminal, "terminal_tool", refused)
    ack = json.loads(message_agent_tool("researcher", "fictional task", agent=_FakeAgent(home)))
    assert ack["status"] == "queued" and ack["delivery_id"]
    assert "notification_error" in ack and "process_id" not in ack
    assert "notification failed" in ack["detail"]
    assert "not failure of the recipient" in ack["detail"]
    assert "Do not resend" in ack["detail"]
    assert len(authority.calls) == 1 and len(calls) == 1 and len(authority.records) == 1
    # The actual recipient completes independently of the denied launcher.
    authority.settle(ack["delivery_id"], status="settled", reply="fictional result")
    assert authority.records[ack["delivery_id"]]["reply"] == "fictional result"
    assert len(authority.calls) == 1

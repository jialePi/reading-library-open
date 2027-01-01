"""Replay a request and a delivery across distinct, file-backed worker processes."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

WORKER = Path(__file__).resolve().parents[1] / "examples" / "order_message_worker.py"


def run(command, database, *arguments, event=None, expected_code=0):
    result = subprocess.run(
        [sys.executable, str(WORKER), command, str(database), *map(str, arguments)],
        input=None if event is None else json.dumps(event), text=True,
        capture_output=True, timeout=5, check=False,
    )
    assert result.returncode == expected_code, (command, result.returncode, result.stderr)
    return json.loads(result.stdout) if result.stdout else result.stderr.strip()


def check():
    with TemporaryDirectory() as directory:
        order = Path(directory) / "order.sqlite"
        receiver = Path(directory) / "receiver.sqlite"

        assert run("order-submit-crash-before-commit", order, "lost", 9, expected_code=71) == ""
        assert run("order-status", order, "lost") == {"status": None}
        assert run("order-submit-crash-after-commit", order, "K", 25, expected_code=73) == ""
        assert run("order-status", order, "K") == {"status": {"amount": 25, "state": "PENDING"}}
        assert run("order-submit", order, "K", 25) == {"result": "PENDING"}
        conflict = run("order-submit", order, "K", 26, expected_code=2)
        assert "same key, different amount" in conflict

        event = run("order-event", order, "K")
        assert event == {"event_id": "event:K", "request_key": "K", "amount": 25, "sent": False}
        assert run("receiver-apply-crash-after-commit", receiver, event=event, expected_code=72) == ""
        applied = run("receiver-state", receiver)
        assert applied == {"charges": [["K", 25]], "inbox": [["event:K", "K", 25]]}
        assert run("order-status", order, "K")["status"]["state"] == "PENDING"
        assert run("receiver-apply", receiver, event=event) == {"result": "duplicate"}
        changed = dict(event, amount=26)
        mismatch = run("receiver-apply", receiver, event=changed, expected_code=2)
        assert "same event id, different payload" in mismatch
        assert run("receiver-state", receiver) == applied

        assert run("order-confirm", order, event["event_id"]) == {"result": "confirmed"}
        assert run("order-confirm", order, event["event_id"]) == {"result": "already_confirmed"}
        final = run("order-status", order, "K")
        assert final == {"status": {"amount": 25, "state": "CONFIRMED"}}
        assert run("order-event", order, "K")["sent"] is True
        return {"event": event, "receiver_after_ack_loss": applied,
                "request_after_ack_loss": {"amount": 25, "state": "PENDING"},
                "request_final": final["status"], "request_conflict": conflict,
                "event_conflict": mismatch}


if __name__ == "__main__":
    print(json.dumps(check(), ensure_ascii=False, sort_keys=True))

"""One role per process for a persistent, controlled outbox/inbox exercise.

The caller acts as a courier. This program has no network or message broker.
"""

import json
import os
import sys

from order_message_handoff import (confirm, event_for, order_database,
                                   receive, receiver_database, status, submit)


def output(value):
    print(json.dumps(value, ensure_ascii=False, sort_keys=True))


def main(argv):
    if len(argv) < 3:
        raise ValueError("usage: worker ROLE-COMMAND DB-PATH [KEY [AMOUNT|EVENT-ID]]")
    command, path = argv[1:3]
    if command.startswith("order-"):
        connection = order_database(path)
    elif command.startswith("receiver-"):
        connection = receiver_database(path)
    else:
        raise ValueError("unknown role")
    try:
        if command in {"order-submit", "order-submit-crash-before-commit",
                       "order-submit-crash-after-commit"}:
            if len(argv) != 5:
                raise ValueError("expected KEY AMOUNT")
            key, amount = argv[3], int(argv[4])
            if command == "order-submit-crash-before-commit":
                if not key or amount <= 0:
                    raise ValueError("invalid request")
                connection.execute("BEGIN")
                connection.execute("INSERT INTO requests VALUES (?, ?, 'PENDING')", (key, amount))
                connection.execute("INSERT INTO outbox(event_id,request_key,amount) VALUES (?,?,?)",
                                   ("event:" + key, key, amount))
                os._exit(71)  # Abrupt process exit with an uncommitted transaction.
            result = submit(connection, key, amount)
            if command == "order-submit-crash-after-commit":
                os._exit(73)  # Durable commit, no client response.
            output({"result": result})
        elif command == "order-status":
            output({"status": status(connection, argv[3])})
        elif command == "order-event":
            output(event_for(connection, argv[3]))
        elif command == "order-confirm":
            output({"result": confirm(connection, argv[3])})
        elif command in {"receiver-apply", "receiver-apply-crash-after-commit"}:
            event = json.load(sys.stdin)
            result = receive(connection, event["event_id"], event["request_key"],
                             event["amount"])
            if command == "receiver-apply-crash-after-commit":
                os._exit(72)  # Durable receiver effect, no acknowledgement.
            output({"result": result})
        elif command == "receiver-state":
            charges = connection.execute(
                "SELECT request_key,amount FROM charges ORDER BY request_key").fetchall()
            inbox = connection.execute(
                "SELECT event_id,request_key,amount FROM inbox ORDER BY event_id").fetchall()
            output({"charges": charges, "inbox": inbox})
        else:
            raise ValueError("unknown command")
    finally:
        connection.close()


if __name__ == "__main__":
    try:
        main(sys.argv)
    except (KeyError, ValueError) as error:
        print(f"{type(error).__name__}: {error}", file=sys.stderr)
        sys.exit(2)

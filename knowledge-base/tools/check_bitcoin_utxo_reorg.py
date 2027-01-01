"""Tiny UTXO state and reorg model; no Bitcoin signature or consensus implementation."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Tx:
    name: str
    input_id: str
    outputs: tuple[tuple[str, int], ...]
    authorized: bool  # Placeholder, not cryptographic verification.


def apply(utxos, tx):
    if not tx.authorized or tx.input_id not in utxos:
        raise ValueError("unauthorized or already spent")
    amount = utxos[tx.input_id]
    total = sum(v for _, v in tx.outputs)
    if any(v < 0 for _, v in tx.outputs) or total > amount:
        raise ValueError("invalid output amounts")
    result = dict(utxos)
    del result[tx.input_id]
    for i, (_, value) in enumerate(tx.outputs):
        result[f"{tx.name}:{i}"] = value
    return result, amount - total


genesis = {"funding:0": 10}
bob = Tx("bob", "funding:0", (("Bob", 6), ("Alice", 3)), True)
carol = Tx("carol", "funding:0", (("Carol", 8), ("Alice", 1)), True)
a_state, fee = apply(genesis, bob)
assert fee == 1 and a_state == {"bob:0": 6, "bob:1": 3}
try:
    apply(a_state, carol)
except ValueError:
    pass
else:
    raise AssertionError("same-branch double spend accepted")

# Rebuild from common ancestor when a different valid branch wins by modeled work.
branches = {"A": {"work": 10, "transactions": [bob]}, "B": {"work": 12, "transactions": [carol]}}
best = max(branches, key=lambda name: branches[name]["work"])
assert best == "B"
best_state = dict(genesis)
for tx in branches[best]["transactions"]:
    best_state, _ = apply(best_state, tx)
assert best_state == {"carol:0": 8, "carol:1": 1}
assert bob not in branches[best]["transactions"]
print("CHAIN-BITCOIN: UTXO conservation, double-spend rejection and reorg ownership passed")

"""Toy ordinary-execution-gas state model, not an EVM."""

from dataclasses import dataclass


@dataclass
class Ledger:
    alice: int = 1_000_000
    nonce: int = 0
    contract_balance: int = 0
    counter: int = 0


def call(ledger, *, nonce, value, gas_limit, gas_used, base_fee, priority_fee, max_fee, revert=False):
    if nonce != ledger.nonce or gas_used > gas_limit or max_fee < base_fee:
        raise ValueError("not executable in this model")
    price = min(max_fee, base_fee + priority_fee)
    fee = gas_used * price
    if ledger.alice < fee + value:
        raise ValueError("insufficient modeled funds")
    ledger.alice -= fee
    ledger.nonce += 1
    if not revert:
        ledger.alice -= value
        ledger.contract_balance += value
        ledger.counter += 1
    return fee


state = Ledger()
params = dict(value=10, gas_limit=5, gas_used=5, base_fee=2, priority_fee=1, max_fee=5)
assert call(state, nonce=0, **params) == 15
assert (state.alice, state.nonce, state.contract_balance, state.counter) == (999_975, 1, 10, 1)
try:
    call(state, nonce=0, **params)
except ValueError:
    pass
else:
    raise AssertionError("replayed nonce accepted")
assert call(state, nonce=1, value=10, gas_limit=5, gas_used=4,
            base_fee=2, priority_fee=1, max_fee=5, revert=True) == 12
assert (state.alice, state.nonce, state.contract_balance, state.counter) == (999_963, 2, 10, 1)
print("CHAIN-ETHEREUM: nonce, used-gas fee, successful state and revert state passed")

"""One synthetic buy order; integer cents, no broker, funding or settlement model."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Fill:
    execution_id: str
    time: int
    quantity: int
    price_cents: int
    fee_cents: int


def replay(fills, *, available=2, decision=3, initial_cash=200000, target=100):
    if available > decision:
        raise ValueError('feature unavailable at decision')
    cash, position = initial_cash, 0
    seen = {}
    history = []
    for f in fills:
        if f.execution_id in seen:
            if seen[f.execution_id] != f:
                raise ValueError('conflicting duplicate execution')
            continue
        if f.time < decision:
            raise ValueError('fill before decision')
        if any(type(v) is not int for v in (f.quantity, f.price_cents, f.fee_cents)):
            raise ValueError('integer units required')
        if f.quantity <= 0 or f.price_cents <= 0 or f.fee_cents < 0:
            raise ValueError('invalid fill')
        if position + f.quantity > target:
            raise ValueError('overfill')
        cost = f.quantity*f.price_cents + f.fee_cents
        if cost > cash:
            raise ValueError('insufficient cash')
        cash -= cost
        position += f.quantity
        seen[f.execution_id] = f
        history.append(dict(id=f.execution_id,cash_cents=cash,position=position))
    return dict(cash_cents=cash,position=position,remaining=target-position,history=history)


def report():
    fills = [Fill('e1',4,60,1002,12),Fill('e2',5,30,1005,8)]
    ledger = replay([fills[0], fills[0], fills[1]])
    mark, decision_price, initial, target = 1008,1000,200000,100
    equity = ledger['cash_cents']+ledger['position']*mark
    paper_equity = initial-target*decision_price+target*mark
    price_cost = sum(f.quantity*(f.price_cents-decision_price) for f in fills)
    opportunity = ledger['remaining']*(mark-decision_price)
    fees = sum(f.fee_cents for f in fills)
    assert paper_equity-equity == price_cost+opportunity+fees
    return dict(ledger=ledger,equity_cents=equity,paper_equity_cents=paper_equity,
                price_cost_cents=price_cost,opportunity_cents=opportunity,
                fees_cents=fees,shortfall_cents=paper_equity-equity)


if __name__ == '__main__':
    import json
    print(json.dumps(report(),indent=2))

"""Trusted complete-chain snapshots; no network, consensus, signature or durable storage."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Block:
    block_id: str
    txids: tuple[str, ...]


class Receipt:
    def __init__(self, txid, threshold=2):
        if type(threshold) is not int or threshold < 1:
            raise ValueError('positive integer threshold required')
        self.txid = txid
        self.threshold = threshold
        self.fulfilled = False

    def observe(self, chain):
        # Complete ordered branch after a common ancestor; caller serializes observations.
        ids = [b.block_id for b in chain]
        txids = [t for b in chain for t in b.txids]
        if len(set(ids)) != len(ids) or len(set(txids)) != len(txids):
            raise ValueError('duplicate block or transaction in snapshot')
        included = next((i for i,b in enumerate(chain) if self.txid in b.txids), None)
        depth = 0 if included is None else len(chain)-included
        eligible = depth >= self.threshold
        return {'tip': ids[-1] if ids else None, 'depth': depth,
                'eligible': eligible, 'fulfilled': self.fulfilled,
                'review_required': self.fulfilled and not eligible}

    def fulfill(self, chain):
        view = self.observe(chain)
        if not view['eligible']:
            raise ValueError('current snapshot below teaching threshold')
        if self.fulfilled:
            return False
        self.fulfilled = True
        return True


def demonstration():
    r = Receipt('pay')
    a1 = [Block('A1', ('pay',))]
    a2 = a1 + [Block('A2', ())]
    b3 = [Block('B1', ('conflict',)), Block('B2', ()), Block('B3', ())]
    c4 = [Block('C1', ()), Block('C2', ()), Block('C3', ('pay',)), Block('C4', ())]
    rows = [dict(step='A1', **r.observe(a1)), dict(step='A2', **r.observe(a2))]
    assert r.fulfill(a2)
    rows.append(dict(step='delivered', **r.observe(a2)))
    assert not r.fulfill(a2)
    rows.append(dict(step='duplicate', **r.observe(a2)))
    rows.append(dict(step='reorg-conflict', **r.observe(b3)))
    rows.append(dict(step='reconfirmed', **r.observe(c4)))
    assert not r.fulfill(c4)
    return rows


if __name__ == '__main__':
    import json
    print(json.dumps(demonstration(), indent=2))

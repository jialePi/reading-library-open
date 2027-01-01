"""Teaching example: unlimited positive denominations, exact minimum count."""
import re
import sys

MAX_TARGET = 200_000
MAX_DENOMINATIONS = 50
MAX_COIN = 1_000_000_000


def validate(coins, target):
    if type(target) is not int or not 0 <= target <= MAX_TARGET:
        raise ValueError('target must be an integer from 0 to 200000')
    if type(coins) not in (list, tuple) or len(coins) > MAX_DENOMINATIONS:
        raise ValueError('at most 50 denominations in a list or tuple required')
    if any(type(c) is not int or not 1 <= c <= MAX_COIN for c in coins):
        raise ValueError('denominations must be positive integers up to 1000000000')
    return tuple(sorted(set(coins)))


def min_coins_with_witness(coins, target):
    coins = validate(coins, target)
    unreachable = target + 1
    dp = [0] + [unreachable] * target
    choice = [None] * (target + 1)
    for amount in range(1, target + 1):
        for coin in coins:
            if coin > amount:
                break
            candidate = dp[amount - coin] + 1
            if candidate < dp[amount]:
                dp[amount], choice[amount] = candidate, coin
    if dp[target] == unreachable:
        return None, []
    witness = []
    remaining = target
    while remaining:
        coin = choice[remaining]
        assert coin is not None and coin > 0
        witness.append(coin)
        remaining -= coin
    return dp[target], sorted(witness)


def brute_min_count(coins, target):
    """Independent count-vector enumeration; small inputs only, no DP table."""
    coins = validate(coins, target)
    if target > 20 or len(coins) > 6:
        raise ValueError('oracle limited to target<=20 and <=6 distinct denominations')
    best = None

    def visit(index, left, used):
        nonlocal best
        if index == len(coins):
            if left == 0 and (best is None or used < best):
                best = used
            return
        coin = coins[index]
        for count in range(left // coin + 1):
            visit(index + 1, left - count * coin, used + count)

    visit(0, target, 0)
    return best


def parse_cli(raw):
    words = raw.split()
    if len(words) < 2:
        raise ValueError('expected: m target then exactly m denominations')
    if any(re.fullmatch(r'[+-]?[0-9]+', w) is None for w in words):
        raise ValueError('all tokens must be decimal integers')
    try:
        numbers = [int(w) for w in words]
    except ValueError as exc:
        raise ValueError('all tokens must be decimal integers') from exc
    m, target = numbers[:2]
    if not 0 <= m <= MAX_DENOMINATIONS or len(numbers) != m + 2:
        raise ValueError('m must be 0..50 and exactly m denominations must follow')
    validate(numbers[2:], target)
    return numbers[2:], target


def main():
    try:
        coins, target = parse_cli(sys.stdin.read())
        count, witness = min_coins_with_witness(coins, target)
    except ValueError as exc:
        print(f'input error: {exc}', file=sys.stderr)
        return 2
    if count is None:
        print('impossible')
    elif witness:
        print(count)
        print(' '.join(map(str, witness)))
    else:
        print(0)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

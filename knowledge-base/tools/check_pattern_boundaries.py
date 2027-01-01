"""Small behavioral examples for ARCH-PATTERN."""

from decimal import Decimal, DecimalException, Inexact, localcontext


def standard(weight, distance):
    return 500 + 20 * weight + 2 * distance


def express(weight, distance):
    return 900 + 30 * weight + 4 * distance


def quote(kind, weight, distance):
    if any(type(n) is not int or n < 0 for n in (weight, distance)):
        raise ValueError("expected nonnegative integers")
    policies = {"standard": standard, "express": express}
    return policies[kind](weight, distance)


def vendor_quote(raw):
    if raw.get("currency") != "AUD":
        raise ValueError("unsupported currency")
    if not isinstance(raw.get("fee"), str):
        raise ValueError("expected decimal text")
    try:
        fee = Decimal(raw["fee"])
        if not fee.is_finite():
            raise ValueError("expected a finite price")
        # Multiplication must not round away a fractional cent.
        with localcontext() as context:
            context.prec = len(fee.as_tuple().digits) + 2
            context.traps[Inexact] = True
            cents = fee * 100
    except DecimalException:
        raise ValueError("invalid fee") from None
    if cents < 0 or cents != cents.to_integral_value():
        raise ValueError("invalid cents")
    return int(cents)


assert quote("standard", 2, 10) == 560
assert quote("express", 2, 10) == 1000
for call in (lambda: quote("unknown", 1, 1), lambda: quote("standard", -1, 1),
             lambda: quote("standard", 2.1, 10), lambda: quote("express", 1, True)):
    try:
        call()
    except (KeyError, ValueError):
        pass
    else:
        raise AssertionError("invalid policy/input accepted")
assert vendor_quote({"fee": "12.30", "currency": "AUD"}) == 1230
for raw in ({"fee": "12.30", "currency": "USD"}, {"fee": "1.234", "currency": "AUD"},
            {"fee": "1.000000000000000000000000000001", "currency": "AUD"},
            {"fee": "Infinity", "currency": "AUD"}, {"fee": "NaN", "currency": "AUD"},
            {"fee": None, "currency": "AUD"}):
    try:
        vendor_quote(raw)
    except ValueError:
        pass
    else:
        raise AssertionError("invalid vendor quote accepted")

events = []


def publish(subscribers, value):
    for subscriber in subscribers:
        subscriber(value)


def failed(_):
    raise RuntimeError("subscriber failure")


try:
    publish([failed, events.append], "confirmed")
except RuntimeError:
    pass
else:
    raise AssertionError("synchronous failure hidden")
assert events == []  # later subscriber did not run
print("ARCH-PATTERN: strategy, adapter and synchronous observer boundary passed")

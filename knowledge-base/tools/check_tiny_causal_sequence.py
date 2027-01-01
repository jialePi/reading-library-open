"""Independent properties for the bounded causal-sequence teaching example."""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
import tiny_causal_sequence as model


def close(a, b, tolerance=1e-10):
    assert math.isclose(a, b, rel_tol=tolerance, abs_tol=tolerance), (a, b)


def main():
    # Independent hand expression for row 1: q=1.25, legal K,V=[0,1.25].
    weight_a = math.exp(1.5625) / (1 + math.exp(1.5625))
    row = model.full_forward(("BOS", "A"))[1]
    close(row["context"], 1.25 * weight_a)
    close(row["weights"][0] + row["weights"][1], 1.0)
    assert row["keys"] == [0, 1]

    # Two distinct future contents and a trailing PAD cannot affect earlier rows.
    base = model.full_forward(("BOS", "A"))
    for future in ("B", "EOS", "PAD"):
        altered = model.full_forward(("BOS", "A", future))
        for position in (0, 1):
            for token in model.OUTPUTS:
                close(base[position]["logits"][token], altered[position]["logits"][token])
    assert model.full_forward(("BOS", "A", "PAD"))[2] is None

    # Target is shifted once and PAD changes neither numerator nor denominator.
    rows = model.full_forward(("BOS", "A"))
    manual = -(math.log(rows[0]["probabilities"]["A"])
               + math.log(rows[1]["probabilities"]["EOS"])) / 2
    close(model.sequence_loss(("BOS", "A"), ("A", "EOS")), manual)
    close(model.sequence_loss(("BOS", "A", "PAD"), ("A", "EOS", "PAD")), manual)
    try:
        model.sequence_loss(("BOS", "PAD"), ("PAD", "PAD"))
        raise AssertionError("empty valid target set was accepted")
    except ValueError:
        pass

    # Finite differences check the stated softmax CE bias derivative.
    gradient = model.head_bias_gradient(("BOS", "A", "PAD"), ("A", "EOS", "PAD"))
    close(sum(gradient.values()), 0.0)
    for token in model.OUTPUTS:
        high = dict(model.INITIAL_BIAS)
        low = dict(model.INITIAL_BIAS)
        high[token] += 1e-5
        low[token] -= 1e-5
        numerical = (model.sequence_loss(("BOS", "A"), ("A", "EOS"), high)
                     - model.sequence_loss(("BOS", "A"), ("A", "EOS"), low)) / 2e-5
        close(gradient[token], numerical, 1e-8)
    updated = {token: model.INITIAL_BIAS[token] - 0.5 * gradient[token]
               for token in model.OUTPUTS}
    assert model.sequence_loss(("BOS", "A"), ("A", "EOS"), updated) < manual

    # Incremental K,V reuse must agree with a fresh full-prefix computation.
    for prefix in (("BOS",), ("BOS", "A"), ("BOS", "B", "A")):
        cache = ()
        for token in prefix:
            cache, cached = model.cached_step(token, cache)
        full = model.full_forward(prefix)[-1]
        close(cached["context"], full["context"])
        for output in model.OUTPUTS:
            close(cached["probabilities"][output], full["probabilities"][output])
    assert model.generate() == (["A", "EOS"], "eos")
    assert model.generate(max_new_tokens=1) == (["A"], "limit")

    # The training row after A is evaluated on real A even if another head predicts B.
    forced_b = {"A": -3.0, "B": 4.0, "EOS": -3.0}
    assert model.generate(bias=forced_b, max_new_tokens=1)[0] == ["B"]
    close(model.full_forward(("BOS", "A"), forced_b)[1]["context"], row["context"])
    print("PASS tiny causal sequence: hand row, future/PAD isolation, shifted loss, "
          "bias gradient, cache/full equivalence, EOS/limit and teacher forcing")


if __name__ == "__main__":
    main()

"""A fixed causal attention head plus one trainable output bias step.

This is a teaching model, not a complete Transformer or a language model.
No external packages, data downloads, or randomness are used.
"""

import json
import math


VOCAB = ("BOS", "A", "B", "EOS", "PAD")
EMBEDDING = {"BOS": 0.0, "A": 1.0, "B": -1.0, "EOS": 0.5, "PAD": 0.0}
OUTPUTS = ("A", "B", "EOS")
SLOPE = {"A": 0.0, "B": -1.0, "EOS": 2.0}
INITIAL_BIAS = {"A": 0.5, "B": 0.0, "EOS": -1.5}


def position_input(token, position):
    if token not in VOCAB:
        raise ValueError("unknown token")
    return EMBEDDING[token] + 0.25 * position


def softmax(scores):
    if not scores:
        raise ValueError("empty score row")
    maximum = max(scores)
    weights = [math.exp(score - maximum) for score in scores]
    denominator = sum(weights)
    return [weight / denominator for weight in weights]


def output_head(context, bias):
    logits = {token: SLOPE[token] * context + bias[token] for token in OUTPUTS}
    probabilities = softmax([logits[token] for token in OUTPUTS])
    return logits, dict(zip(OUTPUTS, probabilities))


def full_forward(tokens, bias=INITIAL_BIAS):
    """Compute all valid query rows, with PAD keys and future keys excluded."""
    if not tokens or tokens[0] != "BOS":
        raise ValueError("sequence must begin with BOS")
    if any(token not in VOCAB for token in tokens):
        raise ValueError("unknown token")
    inputs = [position_input(token, i) for i, token in enumerate(tokens)]
    rows = []
    for i, token in enumerate(tokens):
        if token == "PAD":
            rows.append(None)
            continue
        keys = [j for j in range(i + 1) if tokens[j] != "PAD"]
        weights = softmax([inputs[i] * inputs[j] for j in keys])
        context = sum(weight * inputs[j] for weight, j in zip(weights, keys))
        logits, probabilities = output_head(context, bias)
        rows.append({"keys": keys, "weights": weights, "context": context,
                     "logits": logits, "probabilities": probabilities})
    return rows


def sequence_loss(inputs, targets, bias=INITIAL_BIAS):
    if len(inputs) != len(targets):
        raise ValueError("input/target length mismatch")
    rows = full_forward(inputs, bias)
    valid = [(row, target) for row, target in zip(rows, targets)
             if target != "PAD"]
    if not valid or any(row is None or target not in OUTPUTS for row, target in valid):
        raise ValueError("invalid or empty targets")
    return -sum(math.log(row["probabilities"][target]) for row, target in valid) / len(valid)


def head_bias_gradient(inputs, targets, bias=INITIAL_BIAS):
    """For mean token CE, dL/db_k = mean_i[p_i(k)-1(y_i=k)]."""
    rows = full_forward(inputs, bias)
    valid = [(row, target) for row, target in zip(rows, targets) if target != "PAD"]
    if not valid or any(row is None or target not in OUTPUTS for row, target in valid):
        raise ValueError("invalid or empty targets")
    return {token: sum(row["probabilities"][token] - (target == token)
                       for row, target in valid) / len(valid) for token in OUTPUTS}


def cached_step(token, cache, bias=INITIAL_BIAS):
    """Append this token's K,V and predict after it; cache contains prior K,V."""
    if token == "PAD":
        raise ValueError("PAD is not a generation step")
    x = position_input(token, len(cache))
    new_cache = cache + ((x, x),)  # scalar Q=K=V=x
    weights = softmax([x * key for key, _ in new_cache])
    context = sum(weight * value for weight, (_, value) in zip(weights, new_cache))
    logits, probabilities = output_head(context, bias)
    return new_cache, {"weights": weights, "context": context,
                       "logits": logits, "probabilities": probabilities}


def generate(prompt=("BOS",), bias=INITIAL_BIAS, max_new_tokens=4):
    if not prompt or prompt[0] != "BOS" or "PAD" in prompt or "EOS" in prompt:
        raise ValueError("prompt needs BOS and no PAD/EOS")
    if max_new_tokens < 1:
        raise ValueError("max_new_tokens must be positive")
    cache = ()
    for token in prompt:
        cache, row = cached_step(token, cache, bias)
    generated = []
    for _ in range(max_new_tokens):
        prediction = max(OUTPUTS, key=lambda token: row["probabilities"][token])
        generated.append(prediction)
        if prediction == "EOS":
            return generated, "eos"
        cache, row = cached_step(prediction, cache, bias)
    return generated, "limit"


def main():
    inputs, targets = ("BOS", "A", "PAD"), ("A", "EOS", "PAD")
    before = sequence_loss(inputs, targets)
    gradient = head_bias_gradient(inputs, targets)
    after_bias = {token: INITIAL_BIAS[token] - 0.5 * gradient[token] for token in OUTPUTS}
    after = sequence_loss(inputs, targets, after_bias)
    generated, stop = generate()
    print(json.dumps({"inputs": inputs, "targets": targets,
                      "context_after_A": full_forward(inputs)[1]["context"],
                      "loss_before": before, "bias_gradient": gradient,
                      "loss_after_head_step": after,
                      "generated": generated, "stop": stop},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

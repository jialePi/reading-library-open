"""Source coding and noisy-channel quantities for one Bernoulli source.

The prefix code describes noiseless compression of two source symbols.
Channel metrics below describe *raw* source bits sent over a BSC, not the
variable-length prefix bitstream.
"""

import json
import math
import sys


PAIR_CODE = {"00": "0", "01": "10", "10": "110", "11": "111"}


def binary_entropy(probability):
    if not 0 <= probability <= 1:
        raise ValueError("probability must be in [0,1]")
    return sum(-q * math.log2(q) for q in (probability, 1 - probability) if q)


def measure(source_one=0.25, flip=0.1):
    if (type(source_one) not in (int, float) or not math.isfinite(source_one)
            or not 0 <= source_one <= 1):
        raise ValueError("source_one must be finite and in [0,1]")
    if type(flip) not in (int, float) or not math.isfinite(flip) or not 0 <= flip <= 1:
        raise ValueError("flip must be finite and in [0,1]")
    p, e = float(source_one), float(flip)
    if any(a != b and (a.startswith(b) or b.startswith(a))
           for a in PAIR_CODE.values() for b in PAIR_CODE.values()):
        raise AssertionError("code must be prefix-free")

    pairs = {"00": (1 - p) ** 2, "01": (1 - p) * p,
             "10": p * (1 - p), "11": p ** 2}
    h_source = binary_entropy(p)
    h_pair = -sum(q * math.log2(q) for q in pairs.values() if q)
    expected_length = sum(q * len(PAIR_CODE[pair]) for pair, q in pairs.items())
    kraft = sum(2 ** (-len(word)) for word in PAIR_CODE.values())

    # Joint table for *raw* X through the BSC, before source compression.
    joint = {"00": (1 - p) * (1 - e), "01": (1 - p) * e,
             "10": p * e, "11": p * (1 - e)}
    output_one = joint["01"] + joint["11"]
    output = {"0": 1 - output_one, "1": output_one}
    source = {"0": 1 - p, "1": p}
    mutual_direct = sum(q * math.log2(q / (source[key[0]] * output[key[1]]))
                        for key, q in joint.items() if q)
    mutual_entropies = binary_entropy(output_one) - binary_entropy(e)
    capacity = 1 - binary_entropy(e)
    repeat_error = 3 * e * e * (1 - e) + e ** 3

    return {
        "source_one": p, "flip": e, "source_pair_distribution": pairs,
        "pair_code": PAIR_CODE, "kraft_sum": kraft,
        "source_entropy_bits_per_symbol": h_source,
        "pair_entropy_bits": h_pair,
        "average_prefix_bits_per_pair": expected_length,
        "average_prefix_bits_per_source_symbol": expected_length / 2,
        "raw_bsc_joint_distribution": joint,
        "raw_bsc_output_one": output_one,
        "raw_bsc_output_entropy": binary_entropy(output_one),
        "raw_bsc_conditional_entropy": binary_entropy(e),
        "raw_bsc_mutual_information": mutual_direct,
        "raw_bsc_mutual_via_entropies": mutual_entropies,
        "bsc_capacity_bits_per_use": capacity,
        "raw_uncoded_bit_error": e,
        "three_repetition_bit_error": repeat_error,
        "two_source_bit_block_error_after_separate_repetition": 1 - (1 - repeat_error) ** 2,
        "warning": "Prefix length is noiseless source coding; BSC mutual information uses raw source bits. No reliable compressed-stream transmission scheme is implemented.",
    }


def main(argv):
    if len(argv) == 1:
        p, e = 0.25, 0.1
    elif len(argv) == 3:
        try:
            p, e = float(argv[1]), float(argv[2])
        except ValueError as exc:
            print(f"input error: {exc}", file=sys.stderr)
            return 2
    else:
        print("usage: information_chain.py [source_one flip]", file=sys.stderr)
        return 2
    try:
        result = measure(p, e)
    except ValueError as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))

"""Finite exact-probability and independent identity checks for the chain."""

from fractions import Fraction
from pathlib import Path
import importlib.util
import itertools
import json
import math
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "examples/information_chain.py"
spec = importlib.util.spec_from_file_location("information_chain", PROGRAM)
model = importlib.util.module_from_spec(spec)
spec.loader.exec_module(model)


def close(a, b, tolerance=1e-12):
    assert abs(a - b) <= tolerance, (a, b)


def cli(*args):
    return subprocess.run([sys.executable, str(PROGRAM), *args],
                          capture_output=True, text=True, check=False)


def main():
    report = model.measure()
    pair_probs = {"00": Fraction(9, 16), "01": Fraction(3, 16),
                  "10": Fraction(3, 16), "11": Fraction(1, 16)}
    for pair, expected in pair_probs.items():
        close(report["source_pair_distribution"][pair], float(expected))
    average = sum(q * len(report["pair_code"][pair]) for pair, q in pair_probs.items())
    assert average == Fraction(27, 16)
    close(report["average_prefix_bits_per_pair"], float(average))
    close(report["average_prefix_bits_per_source_symbol"], 27 / 32)
    close(report["pair_entropy_bits"], 2 * report["source_entropy_bits_per_symbol"])
    assert report["kraft_sum"] == 1

    # The concrete code must decode concatenated pair-codewords, not just meet Kraft.
    reverse = {bits: pair for pair, bits in report["pair_code"].items()}
    assert len(reverse) == 4
    round_trips = 0
    for first, second in itertools.product(reverse.values(), repeat=2):
        stream = report["pair_code"][first] + report["pair_code"][second]
        output, pending = [], ""
        for bit in stream:
            pending += bit
            if pending in reverse:
                output.append(reverse[pending])
                pending = ""
        assert output == [first, second] and pending == ""
        round_trips += 1

    joint = {"00": Fraction(27, 40), "01": Fraction(3, 40),
             "10": Fraction(1, 40), "11": Fraction(9, 40)}
    for key, expected in joint.items():
        close(report["raw_bsc_joint_distribution"][key], float(expected))
    assert sum(joint.values()) == 1
    close(report["raw_bsc_output_one"], 0.3)
    h = lambda q: -sum(float(v) * math.log2(float(v)) for v in (q, 1 - q) if v)
    close(report["raw_bsc_mutual_information"], h(Fraction(3, 10)) - h(Fraction(1, 10)))
    close(report["bsc_capacity_bits_per_use"], 1 - h(Fraction(1, 10)))
    close(report["three_repetition_bit_error"], Fraction(7, 250))  # 0.028
    close(report["two_source_bit_block_error_after_separate_repetition"], 1 - (1 - 0.028) ** 2)
    assert report["raw_bsc_mutual_information"] < report["bsc_capacity_bits_per_use"]

    grid = 0
    for pi in range(11):
        for ei in range(11):
            case = model.measure(pi / 10, ei / 10)
            mutual = case["raw_bsc_mutual_information"]
            close(mutual, case["raw_bsc_mutual_via_entropies"])
            assert -1e-12 <= mutual <= min(case["source_entropy_bits_per_symbol"],
                                            case["bsc_capacity_bits_per_use"]) + 1e-12
            assert case["source_entropy_bits_per_symbol"] <= case["average_prefix_bits_per_source_symbol"] + 1e-12
            grid += 1
    uniform = model.measure(0.5, 0.1)
    close(uniform["average_prefix_bits_per_pair"], 2.25)
    close(uniform["pair_entropy_bits"], 2)
    close(uniform["raw_bsc_mutual_information"], uniform["bsc_capacity_bits_per_use"])
    no_information = model.measure(0.25, 0.5)
    close(no_information["raw_bsc_mutual_information"], 0)
    close(no_information["bsc_capacity_bits_per_use"], 0)

    good = cli()
    assert good.returncode == 0 and good.stderr == ""
    assert json.loads(good.stdout)["average_prefix_bits_per_pair"] == 1.6875
    bad = [("oops", "0.1"), ("0.25", "nan"), ("-0.1", "0.1"),
           ("0.25", "1.1"), ("0.25",), ("0.25", "0.1", "extra")]
    for args in bad:
        result = cli(*args)
        assert result.returncode == 2 and result.stdout == "" and result.stderr
    print(json.dumps({"exact_pair_and_joint_probabilities": 8, "prefix_round_trips": round_trips,
                      "identity_grid": grid, "bad_cli_cases": len(bad),
                      "sample_mutual_bits": report["raw_bsc_mutual_information"]}))


if __name__ == "__main__":
    main()

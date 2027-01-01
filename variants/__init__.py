"""Reproducible, self-contained follow-ups to selected worked lessons."""
from dataclasses import dataclass
from functools import cache


@dataclass(frozen=True)
class Variant:
    group: int
    prompt: str
    hint: str
    answer: str
    explanation: str


@cache
def bank():
    from . import algorithms, languages, systems

    result = {}
    for source in (algorithms, languages, systems):
        if result.keys() & source.BANK.keys():
            raise ValueError("变式模块号重复")
        result.update(source.BANK)
    return result


def generate(code, seed):
    if type(seed) is not int or not 1 <= seed <= 9999:
        raise ValueError("请用 1 到 9999 之间的整数作为题号")
    if code not in bank():
        raise ValueError("没有这个模块的变式")
    return bank()[code](seed)

"""轮转对照。只替换训练记录及评测目标，保留原来的模型、解码器和数据划分。"""

from types import SimpleNamespace

if not __package__:
    import sys
    from pathlib import Path
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tiny_transformer import experiment as lab, solution


def pack(labels):
    a, b, c = labels
    answer = b + c + a
    return labels + "?" + answer, "___" + answer + "!"


def task(ops=solution):
    """训练器需要四个函数。保留后三个函数，使生成时仍然只看提示和已生成部分。"""
    return SimpleNamespace(pack=pack, forward=ops.forward, loss=ops.loss, decode=ops.decode)


def main():
    train, held = lab.split()
    rotate = task()
    original, _ = lab.fit()
    changed, _ = lab.fit(ops=rotate)

    for name, w, words, rule in [
        ("倒序模型，倒序留出", original, held, solution),
        ("倒序模型，轮转留出", original, held, rotate),
        ("轮转模型，轮转训练", changed, train, rotate),
        ("轮转模型，轮转留出", changed, held, rotate),
        ("轮转模型，倒序留出", changed, held, solution),
    ]:
        loss, tokens, exact = lab.evaluate(w, words, rule)
        print(f"{name}  损失 {loss:.6f}  真实前缀 {tokens}/{4 * len(words)}"
              f"  自由生成 {exact}/{len(words)}")

    for tags in held:
        before = lab.generate(original, tags)[0]
        after = lab.generate(changed, tags)[0]
        print(f"{tags}?  倒序模型 {before:<4}  轮转模型 {after:<4}"
              f"  轮转目标 {tags[1:] + tags[0]}!")


if __name__ == "__main__":
    main()

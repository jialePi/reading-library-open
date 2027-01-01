"""将此文件另存为根目录 shelf.py。自测入口会把 examples 放进模块搜索路径。
从仓库根目录运行 python3 knowledge-base/tools/check_transformer.py shelf.py --part pack
"""
import math

if __name__ == "__main__":
    raise SystemExit("从仓库根目录运行 python3 knowledge-base/tools/check_transformer.py shelf.py --part pack")

from tiny_transformer import layers


def pack(labels):
    """三字母标签 → (七位输入串, 七位监督串)。"""
    raise NotImplementedError("第 1 关 · 移位一次，确定哪些行计分")


def head(q, k, v):
    """T×d 的三份二维列表 → (汇总结果, 下三角权重)。"""
    raise NotImplementedError("第 2 关 · 先确定每行能看见哪些键")


def loss(logits, targets):
    """T×4 分数与 T 位监督串 → (平均损失, T×4 的分数梯度)。"""
    raise NotImplementedError("第 3 关 · 用有效目标数做分母")


def head_grad(q, k, v, weights, dout):
    """给定 head 的输入、下三角权重和汇总结果的梯度 → (dq, dk, dv)。"""
    raise NotImplementedError("第 4 关 · 同一个值会被多少行读取")


def forward(w, text):
    """参数字典与 1 到 7 位的输入串 → (分数, 两头下三角权重, 反向函数)。"""
    # 可直接调用 layers.add、linear、norm、attention、gelu。
    # 两头由 layers.attention(q, k, v, head, head_grad) 连接你的函数。
    # backward(dlogits) 返回键和矩阵形状与 w 一致的梯度字典。
    raise NotImplementedError("第 5 关 · 接好两个残差和三次归一化")


def decode(labels, next_logits, limit=4):
    """从 labels+'?' 开始，返回 (续写串, 'eos' 或 'limit')。"""
    raise NotImplementedError("第 6 关 · 每次只传当前前缀")

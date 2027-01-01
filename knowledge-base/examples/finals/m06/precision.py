"""M06 选做。用 NumPy 独立核对方程组、SVD、最小二乘和精度相关的秩。"""


def run(np):
    print("NumPy", np.__version__)
    for dtype in (np.float32, np.float64):
        a = np.array([[1, 1, 0.01], [1, 1, -0.01],
                      [1, -1, 0.01], [1, -1, -0.01]], dtype=dtype)
        b = np.array([8.05, 7.95, 4.03, 3.97], dtype=dtype)
        solution = np.linalg.solve(a[:3], b[:3])
        np.testing.assert_allclose(solution, [5.99, 2.01, 5], atol=1e-4)
        u, s, vt = np.linalg.svd(a, full_matrices=False)
        np.testing.assert_allclose(s, [2, 2, 0.02], atol=1e-6)
        np.testing.assert_allclose((u * s) @ vt, a, atol=1e-6)
        a2 = (u[:, :2] * s[:2]) @ vt[:2]
        np.testing.assert_allclose(a2[:, :2], a[:, :2], atol=1e-6)
        np.testing.assert_allclose(a2[:, 2], 0, atol=1e-6)
        print(dtype.__name__, "前三行解", solution, "奇异值", s)
        for name, delta, z, error, error2 in [
            ("原表", [0, 0, 0, 0], 4, 0.0004, 0.0068),
            ("甲", [0.01, -0.01, 0.01, -0.01], 5, 0.0004, 0.0104),
            ("乙", [0.01, -0.01, -0.01, 0.01], 4, 0.0016, 0.0080),
        ]:
            y = b + np.array(delta, dtype=dtype)
            for design, target, expected in [(a, z, error), (a2, 0, error2)]:
                # 固定相对阈值，避免把重构时近似为零的第三列误作信号。
                theta = np.linalg.lstsq(design, y, rcond=1e-6)[0]
                sse = np.linalg.norm(y - design @ theta)**2
                np.testing.assert_allclose(theta, [6, 2, target], atol=1e-4)
                np.testing.assert_allclose(sse, expected, atol=1e-6)
                print(name, theta, f"{sse:.4f}")
        # 以下换一个矩阵并使用 matrix_rank 的默认阈值。
        weak = a.copy()
        weak[:, 2] = np.array([1, -1, 1, -1], dtype=dtype) * dtype(1e-7)
        cutoff = 2 * max(weak.shape) * np.finfo(dtype).eps
        ranks = [int(np.linalg.matrix_rank(x)) for x in (a, weak)]
        assert ranks == [3, 2 if dtype == np.float32 else 3]
        print(f"默认阈值约 {cutoff:.4g}，原矩阵和新矩阵的数值秩为", ranks)


if __name__ == "__main__":
    try:
        import numpy
    except ModuleNotFoundError:
        print("跳过选做复核。可直接运行参考解中的标准库代码。")
    else:
        run(numpy)

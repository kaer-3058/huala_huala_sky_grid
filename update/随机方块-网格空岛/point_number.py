#!/usr/bin/env python3
"""
用法:
    python point_number.py
    python point_number.py -o out.txt --digits 10
"""

from __future__ import annotations

import argparse
import math
import sys
from decimal import Decimal, InvalidOperation, ROUND_HALF_EVEN, localcontext
from pathlib import Path

# ---------------------------------------------------------------- 超几何函数部分
try:  # scipy 的 erfinv 精度约 1e-16，足够 10 位有效数字
    from scipy.special import erfinv as _scipy_erfinv
except ImportError:  # 没装 scipy 时用纯 math 的 Newton 迭代，结果一致
    _scipy_erfinv = None

INV_SQRT_PI = 1.0 / math.sqrt(math.pi)


def _erfinv_newton(y: float) -> float:
    """纯标准库的 InverseErf（Newton 法，初值用 Winitzki 近似）。"""
    # Winitzki 初值近似
    sgn = -1.0 if y < 0 else 1.0
    ln = math.log(1.0 - y * y)
    term = 2.0 / (math.pi * 0.147) + ln / 2.0
    guess = sgn * math.sqrt(math.sqrt(term * term - ln / 0.147) - term)
    x = guess
    for _ in range(6):  # 每步约平方收敛
        err = math.erf(x) - y
        deriv = 2.0 * INV_SQRT_PI * math.exp(-x * x)
        if deriv == 0.0:
            break
        x -= err / deriv
    return x


def inverse_erf(y: float) -> float:
    """InverseErf[y]，y 必须落在 (-1, 1)。"""
    if not -1.0 < y < 1.0:
        raise ValueError(f"InverseErf 的参数越界: {y!r}")
    if _scipy_erfinv is not None:
        return float(_scipy_erfinv(y))
    return _erfinv_newton(y)


# ---------------------------------------------------------------- 参数
a = -921 / 1000
b = 921 / 1000
u = 0.0
o = 3 / 10
n = 1286
digits = 10  # 有效数字位数
outputfile = "point_number.txt"

erfA = math.erf((u - a) / (o * math.sqrt(2)))
erfB = math.erf((u - b) / (o * math.sqrt(2)))
m_coef = (erfA - erfB) / 2


def f(x: float) -> float:
    """f[x_] := u - o Sqrt[2] InverseErf[erfA - 2 x]"""
    return u - o * math.sqrt(2) * inverse_erf(erfA - 2 * x)


def format_significant(value: float, significant: int = 10) -> str:
    """模拟 N[value, 10] 的打印形式：10 位有效数字、去尾随零、不用科学计数法。"""
    if value == 0.0:
        return "0"
    if not math.isfinite(value):
        raise ValueError(f"无法格式化的数值: {value!r}")
    with localcontext() as ctx:
        ctx.prec = 60
        exact = Decimal(value)  # float 的精确十进制展开
        exponent = exact.adjusted()  # 最高有效位的数量级
        quantum = Decimal(1).scaleb(exponent - significant + 1)
        try:
            rounded = exact.quantize(quantum, rounding=ROUND_HALF_EVEN)
        except InvalidOperation as exc:  # 理论上不会发生
            raise ValueError(f"无法格式化 {value!r}: {exc}") from exc
        text = format(rounded, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    if text in ("-0", ""):
        text = "0"
    return text


def compute_points() -> list[float]:
    """返回未格式化的浮点值"""
    return [f((k / n) * m_coef) for k in range(n + 1)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "-o", "--output", type=Path, default=None,
        help="输出文件（默认: 脚本同目录下的 point_number.txt）",
    )
    parser.add_argument(
        "--digits", type=int, default=digits
    )
    args = parser.parse_args(argv)

    # baseDir
    base_dir = Path(__file__).resolve().parent
    output = args.output or (base_dir / outputfile)

    values = compute_points()
    lines = [format_significant(value, args.digits) for value in values]

    if not output.is_absolute():
        output = Path.cwd() / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    print(f"已写入 {output}（{len(lines)} 个分界点）")
    print(f"  n = {n}，区间 [{lines[0]}, {lines[-1]}]，有效数字 {args.digits}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

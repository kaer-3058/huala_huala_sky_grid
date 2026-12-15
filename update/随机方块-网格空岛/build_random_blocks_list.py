#!/usr/bin/env python3
"""按 example.json 的格式生成 random_blocks_list.json。

逻辑（与 example.json 一致）：
    point_number.txt 给出 N+1 个严格递增的分界点 p0 < p1 < ... < pN，
    blocks-26.3.txt 给出 N 个方块 ID。
    第 i 个方块对应区间 [p(i), p(i+1))，生成一个 minecraft:condition +
    minecraft:noise_threshold 的条目，按顺序放进 minecraft:sequence。

用法:
    python build_random_blocks_list.py
    python build_random_blocks_list.py -d update1111 -o random_blocks_list.json
    python build_random_blocks_list.py --noise "huala_huala:scattered_random" --mode 2d
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# 默认路径：当前目录
DEFAULT_INPUT_DIR = Path(__file__).resolve().parent
DEFAULT_BLOCKS = "blocks-26.3.txt"
DEFAULT_POINTS = "point_number.txt"
DEFAULT_OUTPUT = "random_blocks_list.json"

DEFAULT_NOISE = "huala_huala:scattered_random"

# JSON 数字的字面形式，保留原始文本，避免浮点往返把位数改掉
JSON_NUMBER_RE = re.compile(r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?\Z")
BLOCK_ID_RE = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+\Z")


def read_lines(path: Path) -> list[str]:
    """读取非空行，去掉首尾空白、BOM 和 CRLF。"""
    if not path.is_file():
        raise SystemExit(f"找不到输入文件: {path}")
    text = path.read_text(encoding="utf-8-sig")
    return [line.strip() for line in text.splitlines() if line.strip()]


def load_blocks(path: Path) -> list[str]:
    blocks: list[str] = []
    seen: set[str] = set()
    for lineno, raw in enumerate(read_lines(path), 1):
        block_id = raw
        if ":" not in block_id:
            block_id = "minecraft:" + block_id
        if not BLOCK_ID_RE.match(block_id):
            raise SystemExit(f"{path.name} 第 {lineno} 行的方块 ID 无效: {raw!r}")
        if block_id in seen:
            raise SystemExit(f"{path.name} 第 {lineno} 行重复的方块 ID: {block_id}")
        seen.add(block_id)
        blocks.append(block_id)
    if not blocks:
        raise SystemExit(f"{path.name} 里没有方块 ID")
    return blocks


def load_points(path: Path) -> list[str]:
    """返回分界点原始文本（逐个已校验为合法 JSON 数字且严格递增）。"""
    points: list[str] = []
    previous: float | None = None
    for lineno, raw in enumerate(read_lines(path), 1):
        if not JSON_NUMBER_RE.match(raw):
            raise SystemExit(f"{path.name} 第 {lineno} 行不是合法数字: {raw!r}")
        value = float(raw)
        if value != value or value in (float("inf"), float("-inf")):
            raise SystemExit(f"{path.name} 第 {lineno} 行不是有限数值: {raw!r}")
        if previous is not None and not value > previous:
            raise SystemExit(
                f"{path.name} 第 {lineno} 行没有严格递增: {raw} <= {previous}"
            )
        previous = value
        points.append(raw)
    if not points:
        raise SystemExit(f"{path.name} 里没有分界点")
    return points


def build_text(blocks: list[str], points: list[str], noise: str, is_3d: bool) -> str:
    """手工拼装 JSON 文本：缩进/键序与 example.json 完全一致，数字保留原文。"""
    is3d = "true" if is_3d else "false"
    out: list[str] = [
        "{",
        '    "type": "minecraft:sequence",',
        '    "sequence": [',
    ]
    last = len(blocks) - 1
    for index, block in enumerate(blocks):
        out.extend(
            [
                "        {",
                '            "type": "minecraft:condition",',
                '            "if_true": {',
                '                "type": "minecraft:noise_threshold",',
                f'                "noise": "{noise}",',
                f'                "is_3d": {is3d},',
                f'                "min_threshold": {points[index]},',
                f'                "max_threshold": {points[index + 1]}',
                "            },",
                '            "then_run": {',
                '                "type": "minecraft:block",',
                '                "result_state": {',
                f'                    "id": "{block}"',
                "                }",
                "            }",
                "        }" + ("," if index != last else ""),
            ]
        )
    out.extend(["    ]", "}"])
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="按 example.json 的格式生成 random_blocks_list.json"
    )
    parser.add_argument(
        "-d", "--input-dir", type=Path, default=DEFAULT_INPUT_DIR,
        help=f"输入目录（默认: {DEFAULT_INPUT_DIR}）",
    )
    parser.add_argument(
        "-b", "--blocks", default=DEFAULT_BLOCKS,
        help=f"方块 ID 列表文件名（默认: {DEFAULT_BLOCKS}）",
    )
    parser.add_argument(
        "-p", "--points", default=DEFAULT_POINTS,
        help=f"分界点文件名（默认: {DEFAULT_POINTS}）",
    )
    parser.add_argument(
        "-o", "--output", type=Path, default=Path.cwd() / DEFAULT_OUTPUT,
        help=f"输出文件（默认: ./{DEFAULT_OUTPUT}）",
    )
    parser.add_argument(
        "--noise", default=DEFAULT_NOISE,
        help=f"噪声资源位置（默认: {DEFAULT_NOISE}）",
    )
    parser.add_argument(
        "--mode", choices=("3d", "2d"), default="3d",
        help="is_3d 取值（默认: 3d）",
    )
    args = parser.parse_args(argv)

    blocks_path = args.input_dir / args.blocks
    points_path = args.input_dir / args.points

    blocks = load_blocks(blocks_path)
    points = load_points(points_path)

    # 分界点必须比方块多一个，否则配对不完整
    if len(points) != len(blocks) + 1:
        raise SystemExit(
            "数量不匹配: "
            f"{blocks_path.name} 有 {len(blocks)} 个方块，"
            f"{points_path.name} 有 {len(points)} 个分界点；"
            f"需要分界点数 = 方块数 + 1（差 {len(blocks) + 1 - len(points)}）"
        )

    text = build_text(blocks, points, args.noise, args.mode == "3d")

    # 写盘前先校验是合法 JSON，避免生成坏文件
    try:
        json.loads(text)
    except json.JSONDecodeError as exc:  # 理论不会发生，防御性检查
        raise SystemExit(f"生成的 JSON 不合法: {exc}") from exc

    output = args.output
    if not output.is_absolute():
        output = Path.cwd() / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8", newline="\n")

    print(
        f"已写入 {output}\n"
        f"  方块 {len(blocks)} 个，分界点 {len(points)} 个，"
        f"区间 [{points[0]}, {points[-1]}]，噪声 {args.noise}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

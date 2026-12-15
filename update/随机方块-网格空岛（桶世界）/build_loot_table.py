#!/usr/bin/env python3
"""根据物品 ID 列表生成战利品表文件（等概率给一种物品，数量按堆叠上限自动处理）。

数量规则:
    - 堆叠上限 = 1（剑/工具/盔甲/船/唱片/潜影盒/马铠…）→ 固定 1 个，不写 modifier；
    - 堆叠上限 > 1 → uniform [count_min, min(count_max, 上限)]，区间退化成一个值
      时改写成常量 set_count。

用法:
    python build_loot_table.py <物品列表文件> [-o 输出文件] [--exclude REGEX ...]
                              [--count-min N] [--count-max N]
                              [--stack-sizes FILE] [--no-stack-aware]

示例:
    python build_loot_table.py items-26.3.txt
    python build_loot_table.py items-26.3.txt -o random_item_loot_table.json
    python build_loot_table.py items-26.3.txt --exclude portal --exclude "command_block|debug_stick"
    python build_loot_table.py items-26.3.txt --count-min 2 --count-max 5
    python build_loot_table.py items-26.3.txt --no-stack-aware   # 全部按 64 处理

输入格式: 每行一个物品 ID（可省略 minecraft: 前缀），空行与 # 开头的注释行会被忽略。

堆叠上限数据:
    默认读取脚本同目录下最新的 item_stack_size-<版本>.json（键为 minecraft:xxx，
    值为 max_stack_size）。该文件用同目录的 get_item_stack_size.py 生成:
        python get_item_stack_size.py 26.3          # 自动下载 server.jar
        python get_item_stack_size.py --jar server.jar
    映射里没有的物品按 64 处理。

输出格式（依据 26.3 反编译源码核对）:
    LootTable.DIRECT_CODEC -> "type" 是 lenientOptionalFieldOf("type", ALL_PARAMS)，可省略；
    LootPool.CODEC        -> "entries" 与 "rolls" 必填；
    LootItem.MAP_CODEC    -> "name" 即可，weight 默认 1（UniformContainerBase.DEFAULT_WEIGHT）；
    SetItemCountFunction  -> "count" 是 ContextIntProviders.CODEC，可给 uniform 区间。

    所有物品放进同一个 pool、每个 entry 都不写 weight，于是总权重 = 物品数，
    每个物品被抽中的概率 = 1/物品数。

安全兜底:
    minecraft:air 会被 Item.CODEC 拒绝（"Item must not be minecraft:air"）导致整张表
    加载失败，所以即使列表里有 air 也会被跳过并提示。
"""

from __future__ import annotations

import argparse
import json
import re
import sys

from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_STACK_GLOB = "item_stack_size-*.json"
FALLBACK_MAX_STACK = 64  # 映射里没有的物品按 64 处理

RESOURCE_LOCATION_RE = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+\Z")

# 结构性排除：Item.CODEC 拒绝 minecraft:air
FORBIDDEN_ITEMS = frozenset({"minecraft:air"})

SET_COUNT = "minecraft:set_count"
UNIFORM = "minecraft:uniform"


# ----------------------------------------------------------------- 堆叠上限
def find_stack_file(explicit: Path | None) -> Path:
    if explicit is not None:
        path = explicit if explicit.is_absolute() else Path.cwd() / explicit
        if not path.is_file():
            raise SystemExit(f"找不到堆叠上限文件: {path}")
        return path
    candidates = list(SCRIPT_DIR.glob(DEFAULT_STACK_GLOB))
    if not candidates:
        raise SystemExit(
            f"脚本目录下没有 {DEFAULT_STACK_GLOB}；"
            "用 --stack-sizes 指定，或 --no-stack-aware 跳过按堆叠上限处理。"
        )
    return max(candidates, key=lambda p: p.stat().st_mtime)


def load_stack_sizes(path: Path) -> dict[str, int]:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{path} 不是合法 JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise SystemExit(f"{path} 应该是 {{物品ID: 堆叠上限}} 形式")
    sizes: dict[str, int] = {}
    for key, value in data.items():
        item_id = key if ":" in key else f"minecraft:{key}"
        if not isinstance(value, int) or value < 1:
            raise SystemExit(f"{path} 里 {key} 的堆叠上限无效: {value!r}")
        sizes[item_id] = value
    if not sizes:
        raise SystemExit(f"{path} 里没有任何条目")
    return sizes


def max_stack_of(item_id: str, sizes: dict[str, int] | None) -> int:
    if sizes is None:
        return FALLBACK_MAX_STACK
    return sizes.get(item_id, FALLBACK_MAX_STACK)


def count_modifier(item_id: str, sizes: dict[str, int] | None,
                   count_min: int, count_max: int) -> dict | None:
    """按堆叠上限给出该物品的数量 modifier；返回 None 表示固定 1 个（不写）。"""
    max_stack = max_stack_of(item_id, sizes)
    if max_stack == 1:
        return None
    high = min(count_max, max_stack)
    low = min(count_min, high)
    if high == low:
        return {"type": SET_COUNT, "count": high}
    return {"type": SET_COUNT, "count": {"type": UNIFORM, "min": low, "max": high}}


# ----------------------------------------------------------------- 输入
def read_item_list(path: Path) -> list[str]:
    """读取物品列表：去掉空行、# 注释、重复项，补齐 minecraft: 前缀。"""
    if not path.is_file():
        raise SystemExit(f"找不到物品列表文件: {path}")
    text = path.read_text(encoding="utf-8-sig")

    seen: set[str] = set()
    items: list[str] = []
    duplicates: list[str] = []
    skipped_air: list[str] = []

    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if "#" in line:  # 行尾注释
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
        item_id = line if ":" in line else f"minecraft:{line}"
        if not RESOURCE_LOCATION_RE.match(item_id):
            raise SystemExit(f"{path.name} 第 {lineno} 行的物品 ID 无效: {raw!r}")
        if item_id in FORBIDDEN_ITEMS:
            skipped_air.append(item_id)
            continue
        if item_id in seen:
            duplicates.append(item_id)
            continue
        seen.add(item_id)
        items.append(item_id)

    if not items:
        raise SystemExit(f"{path.name} 里没有可用的物品 ID")
    if duplicates:
        print(f"提示: 跳过 {len(duplicates)} 个重复项，例如 {', '.join(duplicates[:3])}",
              file=sys.stderr)
    if skipped_air:
        print("提示: minecraft:air 会被 Item.CODEC 拒绝，已跳过", file=sys.stderr)
    return items


def apply_excludes(items: list[str], patterns: list[re.Pattern[str]]) -> tuple[list[str], list[str]]:
    if not patterns:
        return items, []
    kept: list[str] = []
    dropped: list[str] = []
    for item_id in items:
        path = item_id.split(":", 1)[1]
        if any(pattern.search(path) for pattern in patterns):
            dropped.append(item_id)
        else:
            kept.append(item_id)
    return kept, dropped


# ----------------------------------------------------------------- 生成
def build_text(items: list[str], sizes: dict[str, int] | None,
               count_min: int, count_max: int) -> str:
    lines = [
        '{',
        '    "pools": [',
        '        {',
        '            "condition": {',
        '                "type": "minecraft:entity_properties",',
        '                "entity": "this",',
        '                "predicate": {',
        '                    "minecraft:entity_type": "minecraft:player"',
        '                }',
        '            },',
        '            "rolls": 1,',
        '            "entries": [',
    ]
    last = len(items) - 1
    for index, item_id in enumerate(items):
        entry = {"type": "minecraft:item", "name": item_id}
        modifier = count_modifier(item_id, sizes, count_min, count_max)
        if modifier is not None:
            entry["modifier"] = modifier
        text = json.dumps(entry, ensure_ascii=False, separators=(", ", ": "))
        lines.append(f"                {text}{'' if index == last else ','}")
    lines.extend(["            ]", "        }", "    ]", "}"])
    return "\n".join(lines) + "\n"


def validate(text: str, expected: list[str], sizes: dict[str, int] | None,
             count_min: int, count_max: int) -> None:
    """写盘前自检：结构、数量、条目内容、等概率、数量是否与堆叠上限匹配。"""
    table = json.loads(text)
    pools = table.get("pools")
    if not isinstance(pools, list) or len(pools) != 1:
        raise SystemExit("自检失败: pools 应当只有 1 个")
    if pools[0].get("rolls") != 1:
        raise SystemExit("自检失败: rolls 应当为 1（每次触发只给 1 个）")
    entries = pools[0].get("entries")
    if not isinstance(entries, list) or len(entries) != len(expected):
        got = len(entries) if isinstance(entries, list) else "?"
        raise SystemExit(f"自检失败: 条目数 {got} 与物品数 {len(expected)} 不一致")

    for entry, want in zip(entries, expected):
        if entry.get("type") != "minecraft:item":
            raise SystemExit(f"自检失败: {want} 的 entry 类型不是 minecraft:item")
        if entry.get("name") != want:
            raise SystemExit(f"自检失败: 期望 {want}，实际 {entry.get('name')}")
        if want in FORBIDDEN_ITEMS:
            raise SystemExit(f"自检失败: {want} 不能出现在战利品表里")
        if "weight" in entry or "quality" in entry:
            raise SystemExit(f"自检失败: {want} 带了 weight/quality，会破坏等概率")
        if "condition" in entry:
            raise SystemExit(f"自检失败: {want} 带了 condition，不符合「默认属性」")

        want_modifier = count_modifier(want, sizes, count_min, count_max)
        if entry.get("modifier") != want_modifier:
            raise SystemExit(
                f"自检失败: {want} 的 modifier 期望 {want_modifier}，"
                f"实际 {entry.get('modifier')}"
            )

        # 数量不能超过该物品的堆叠上限
        max_stack = max_stack_of(want, sizes)
        if want_modifier is not None:
            count = want_modifier["count"]
            top = count if isinstance(count, int) else count["max"]
            if top > max_stack:
                raise SystemExit(
                    f"自检失败: {want} 最多堆叠 {max_stack}，却给了 {top}"
                )


# ----------------------------------------------------------------- 入口
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="根据物品 ID 列表生成等概率掉落的战利品表（数量按堆叠上限自动处理）"
    )
    parser.add_argument("item_list", help="物品 ID 列表文件（每行一个）")
    parser.add_argument(
        "-o", "--output", type=Path,
        default=Path.cwd() / "random_item_loot_table.json",
        help="输出文件（默认 ./random_item_loot_table.json）",
    )
    parser.add_argument(
        "--exclude", action="append", default=None, metavar="REGEX",
        help="按正则排除物品 ID 的路径部分（可重复），例如 --exclude portal",
    )
    parser.add_argument(
        "--count-min", type=int, default=1,
        help="可堆叠物品的数量下限（默认 1，含）",
    )
    parser.add_argument(
        "--count-max", type=int, default=10,
        help="可堆叠物品的数量上限（默认 10，含；超过堆叠上限时按堆叠上限）",
    )
    parser.add_argument(
        "--stack-sizes", type=Path, default=None, metavar="FILE",
        help=f"堆叠上限映射（默认取脚本目录下最新的 {DEFAULT_STACK_GLOB}）",
    )
    parser.add_argument(
        "--no-stack-aware", action="store_true",
        help="不按堆叠上限处理，所有物品统一用 --count-min~--count-max",
    )
    args = parser.parse_args(argv)

    if args.count_min < 1 or args.count_max < args.count_min:
        print(f"数量区间无效: {args.count_min}~{args.count_max}"
              "（要求 1 <= min <= max）", file=sys.stderr)
        return 2

    sizes: dict[str, int] | None = None
    stack_file: Path | None = None
    if not args.no_stack_aware:
        stack_file = find_stack_file(args.stack_sizes)
        sizes = load_stack_sizes(stack_file)

    list_path = Path(args.item_list)
    if not list_path.is_absolute():
        list_path = Path.cwd() / list_path

    items = read_item_list(list_path)

    patterns: list[re.Pattern[str]] = []
    for pattern in args.exclude or []:
        try:
            patterns.append(re.compile(pattern, re.IGNORECASE))
        except re.error as exc:
            print(f"无效的正则 {pattern!r}: {exc}", file=sys.stderr)
            return 2

    items, dropped = apply_excludes(items, patterns)
    if not items:
        print("所有物品都被排除了，检查 --exclude。", file=sys.stderr)
        return 1

    text = build_text(items, sizes, args.count_min, args.count_max)
    validate(text, items, sizes, args.count_min, args.count_max)

    output = args.output
    if not output.is_absolute():
        output = Path.cwd() / output
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(text, encoding="utf-8", newline="\n")

    print(f"输入: {list_path}（{len(items) + len(dropped)} 个有效物品）")
    if dropped:
        print(f"按 --exclude 排除 {len(dropped)} 个: "
              f"{', '.join(dropped[:10])}{' …' if len(dropped) > 10 else ''}")
    if stack_file is not None:
        print(f"堆叠上限: {stack_file.name}")

        by_size: dict[int, list[str]] = {}
        for item_id in items:
            by_size.setdefault(max_stack_of(item_id, sizes), []).append(item_id)
        for max_stack in sorted(by_size):
            names = by_size[max_stack]
            if max_stack == 1:
                rule = "固定 1 个（不写 modifier）"
            else:
                high = min(args.count_max, max_stack)
                low = min(args.count_min, high)
                rule = (f"数量 {low}" if low == high
                        else f"数量随机 {low}~{high}")
            print(f"  堆叠上限 {max_stack}: {len(names)} 个 → {rule}")
    else:
        print("堆叠上限: 未启用（--no-stack-aware）")

    print(f"写入: {output}")
    print(f"  {len(items)} 个条目，每个概率 1/{len(items)} ≈ {100.0 / len(items):.4f}%")
    print(f"  安装: 放到数据包 data/<命名空间>/loot_table/random_item.json，"
          f"用 /loot give @s loot <命名空间>:random_item")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

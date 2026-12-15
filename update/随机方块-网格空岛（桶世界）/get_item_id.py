#!/usr/bin/env python3
"""输出指定 Minecraft Java 版版本的全部物品 ID（不含 minecraft:air）。

用法:
    python get_item_id.py <版本> [输出文件]
    python get_item_id.py <版本> -o 输出文件
    python get_item_id.py <版本> --registry 本地注册表.json

示例:
    python get_item_id.py 26.3                    -> ./items-26.3.txt
    python get_item_id.py 26.3 items.txt           -> ./items.txt
    python get_item_id.py 26.3 -o items.txt
    python get_item_id.py v1.21.5                  -> ./items-1.21.5.txt

数据来源: misode/mcmeta 的 item 注册表（每个版本一个 tag）。

关于排除 air:
    26.3 源码里 Item.CODEC 带有校验——
        Item.CODEC = BuiltInRegistries.ITEM.holderByNameCodec()
            .validate(item -> item.is(Items.AIR.builtInRegistryHolder())
                ? DataResult.error(() -> "Item must not be minecraft:air")
                : DataResult.success(item));
    也就是说 air 写进战利品表会让整张表解析失败，所以这里直接剔掉。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MIRRORS = (
    "https://cdn.jsdelivr.net/gh/misode/mcmeta@{tag}/item/data.json",
    "https://raw.githubusercontent.com/misode/mcmeta/{tag}/item/data.json",
)

# 结构性排除：Item.CODEC 拒绝 minecraft:air
EXCLUDED_ITEMS = frozenset({"minecraft:air"})

VERSION_RE = re.compile(r"[0-9A-Za-z._-]+\Z")
RESOURCE_LOCATION_RE = re.compile(r"[a-z0-9_.-]+:[a-z0-9_./-]+\Z")


def download_items(version: str) -> list[str]:
    tag = f"{version}-registries"
    errors: list[str] = []

    for template in MIRRORS:
        url = template.format(tag=urllib.parse.quote(tag, safe="-._~"))
        request = urllib.request.Request(
            url, headers={"User-Agent": "mc-item-list/1.0"}
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                data = json.load(response)
            if not isinstance(data, list) or not data:
                raise ValueError("返回内容不是物品列表")
            return [str(item) for item in data]
        except urllib.error.HTTPError as exc:
            errors.append(f"{url} -> HTTP {exc.code}")
        except Exception as exc:  # 网络错误、JSON 解析错误等，换下一个镜像
            errors.append(f"{url} -> {exc}")

    raise RuntimeError(
        "无法获取该版本的物品数据，请检查版本号。\n  " + "\n  ".join(errors)
    )


def load_registry(path: Path) -> list[str]:
    """读取本地注册表快照（数组，或 {"minecraft:x": ...} 形式）。"""
    if not path.is_file():
        raise SystemExit(f"找不到注册表文件: {path}")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict):
        data = list(data.keys())
    if not isinstance(data, list) or not data:
        raise SystemExit(f"注册表文件不是物品列表: {path}")
    return [str(item) for item in data]


def build_lines(items: list[str]) -> list[str]:
    """规范化成 minecraft:xxx，去重并剔除 air。"""
    seen: set[str] = set()
    lines: list[str] = []
    for raw in items:
        item_id = raw.strip()
        if not item_id:
            continue
        if ":" not in item_id:
            item_id = "minecraft:" + item_id
        if not RESOURCE_LOCATION_RE.match(item_id):
            raise SystemExit(f"无效的物品 ID: {raw!r}")
        if item_id in EXCLUDED_ITEMS:
            continue
        if item_id not in seen:
            seen.add(item_id)
            lines.append(item_id)
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="输出指定 MC 版本的全部物品 ID（已排除 minecraft:air）"
    )
    parser.add_argument("version", help="MC 版本号，例如 26.3 或 1.21.5")
    parser.add_argument(
        "output", nargs="?", default=None,
        help="输出文件（默认 ./items-<版本>.txt）",
    )
    parser.add_argument(
        "-o", "--out", "--output", dest="output_opt", metavar="FILE", default=None,
        help="输出文件（与位置参数二选一）",
    )
    parser.add_argument(
        "--registry", type=Path, default=None,
        help="本地物品注册表 JSON（离线时用，跳过联网）",
    )
    args = parser.parse_args(argv)

    if args.output and args.output_opt:
        print("输出文件只能用位置参数或 -o 给一次。", file=sys.stderr)
        return 2

    version = args.version.strip()
    if version.startswith("v"):
        version = version[1:]
    if not VERSION_RE.match(version):
        print(f"无效的版本号: {args.version!r}", file=sys.stderr)
        return 2

    target = args.output or args.output_opt
    output = Path(target) if target else Path.cwd() / f"items-{version}.txt"

    try:
        if args.registry is not None:
            raw_items = load_registry(args.registry)
            source = str(args.registry)
        else:
            raw_items = download_items(version)
            source = f"mcmeta@{version}-registries/item"
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1

    lines = build_lines(raw_items)
    if not lines:
        print("没有获取到任何物品 ID。", file=sys.stderr)
        return 1

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

    print(f"已写入 {output}（{len(lines)} 个物品）")
    print(f"  数据源 {source}，注册表 {len(raw_items)} 项，"
          f"已排除 {', '.join(sorted(EXCLUDED_ITEMS))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

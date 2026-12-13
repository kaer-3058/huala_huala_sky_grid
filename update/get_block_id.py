#!/usr/bin/env python3
"""输出指定 Minecraft Java 版（1.16.5+）的全部方块 ID。

用法:
    python get_block_id.py <版本> [输出文件]

示例:
    python get_block_id.py 1.20.4
    python get_block_id.py 1.21.5 blocks-1.21.5.txt

数据来源: misode/mcmeta 的 block 注册表（每个版本一个 tag）。
"""

import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MIRRORS = (
    "https://cdn.jsdelivr.net/gh/misode/mcmeta@{tag}/block/data.json",
    "https://raw.githubusercontent.com/misode/mcmeta/{tag}/block/data.json",
)


def download_blocks(version: str) -> list[str]:
    tag = f"{version}-registries"
    errors = []

    for template in MIRRORS:
        url = template.format(tag=urllib.parse.quote(tag, safe="-._~"))
        request = urllib.request.Request(
            url, headers={"User-Agent": "mc-block-list/1.0"}
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                data = json.load(response)
            if not isinstance(data, list) or not data:
                raise ValueError("返回内容不是方块列表")
            return data
        except urllib.error.HTTPError as exc:
            errors.append(f"{url} -> HTTP {exc.code}")
        except Exception as exc:  # 网络错误、JSON 解析错误等，换下一个镜像
            errors.append(f"{url} -> {exc}")

    raise RuntimeError("无法获取该版本的数据，请检查版本号。\n  " + "\n  ".join(errors))


def main() -> int:
    if len(sys.argv) not in (2, 3):
        print(f"用法: python {Path(sys.argv[0]).name} <版本> [输出文件]", file=sys.stderr)
        print(f"示例: python {Path(sys.argv[0]).name} 1.20.4", file=sys.stderr)
        return 2

    version = sys.argv[1].strip()
    if version.startswith("v"):
        version = version[1:]
    if not re.fullmatch(r"[0-9A-Za-z._-]+", version):
        print(f"无效的版本号: {version!r}", file=sys.stderr)
        return 2

    output = Path(sys.argv[2]) if len(sys.argv) == 3 else Path(f"blocks-{version}.txt")

    try:
        blocks = download_blocks(version)
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1

    seen = set()
    lines = []
    for raw in blocks:
        block_id = str(raw).strip()
        if not block_id:
            continue
        if ":" not in block_id:
            block_id = "minecraft:" + block_id
        if block_id not in seen:
            seen.add(block_id)
            lines.append(block_id)

    if not lines:
        print("没有获取到任何方块 ID。", file=sys.stderr)
        return 1

    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"已写入 {output}（{len(lines)} 个方块）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

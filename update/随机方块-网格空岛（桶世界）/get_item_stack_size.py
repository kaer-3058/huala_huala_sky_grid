#!/usr/bin/env python3
"""生成「物品 → 最大堆叠数」映射表（item_stack_size-<版本>.json）。

不需要反编译源码，也不需要联网跑游戏本体：直接调用官方 server.jar 自带的
数据生成器（net.minecraft.data.Main --reports），再从报告里读
minecraft:max_stack_size 组件。

用法:
    python get_item_stack_size.py 26.3                       # 自动下载 server.jar（缓存到当前目录）
    python get_item_stack_size.py 26.3 --jar server.jar      # 用本地 jar
    python get_item_stack_size.py --jar .vanilla/26.3/server.jar
    python get_item_stack_size.py 26.4 --dry-run             # 只解析/打印命令，不执行
    python get_item_stack_size.py 26.3 --java "C:/.../bin/java.exe"
    python get_item_stack_size.py 26.3 --keep-work           # 保留 datagen 临时目录

server.jar 缓存:
    不给 --jar 时，下载到 当前目录/server-<版本>.jar，下次再跑直接复用（不再下载）；
    已存在但 version.json 的版本号对不上会报错，提示换 --jar 或删掉旧文件。
    datagen 的临时解包目录仍在系统临时目录，跑完自动删除（--keep-work 可保留）。

前置条件: 对应版本要求的 Java（脚本会从 jar 的 version.json 读出 java_version，
自动在启动器 runtime 目录 / JAVA_HOME / PATH 里挑合适的；找不到用 --java 指定）。

报告布局（脚本两种都认，覆盖 1.20.5+ 组件化之后的版本）:
    新版: generated/reports/minecraft/components/item/<id>.json
          {"components": {"minecraft:max_stack_size": 64, ...}}
    旧版: generated/reports/items.json
          {"minecraft:<id>": {"components": {"minecraft:max_stack_size": 64, ...}}}

1.20.5 之前没有物品组件，也就没有 max_stack_size 报告，脚本会明确报错。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
DATA_GEN_MAIN = "net.minecraft.data.Main"
MANIFEST_URL = "https://launchermeta.mojang.com/mc/game/version_manifest_v2.json"
MAX_STACK_KEY = "minecraft:max_stack_size"

JAVA_VERSION_RE = re.compile(r'version "(\d+)(?:\.(\d+))?')


# ----------------------------------------------------------------- 工具函数
def read_jar_version(jar: Path) -> dict:
    """从 server.jar 根部的 version.json 读 id / java_version。"""
    try:
        with zipfile.ZipFile(jar) as archive:
            if "version.json" not in archive.namelist():
                raise KeyError("version.json")
            return json.loads(archive.read("version.json").decode("utf-8"))
    except (zipfile.BadZipFile, KeyError) as exc:
        raise SystemExit(f"{jar} 里读不到 version.json，可能不是官方 server.jar") from exc


def java_major(java: Path) -> int | None:
    """执行 java -version，解析主版本号。"""
    try:
        proc = subprocess.run([str(java), "-version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    text = (proc.stderr or "") + (proc.stdout or "")
    match = JAVA_VERSION_RE.search(text)
    return int(match.group(1)) if match else None


def java_candidates() -> list[Path]:
    """按优先级列出可能的 java 可执行文件。"""
    names = ["java.exe", "java"] if os.name == "nt" else ["java"]
    found: list[Path] = []

    def add(base: Path) -> None:
        for name in names:
            candidate = base / name
            if candidate.is_file() and candidate not in found:
                found.append(candidate)

    java_home = os.environ.get("JAVA_HOME")
    if java_home:
        add(Path(java_home) / "bin")

    which = shutil.which("java")
    if which:
        found.append(Path(which))

    # 启动器的版本化 runtime（官方启动器 / 第三方启动器常见位置）
    roots = []
    if os.name == "nt":
        appdata = os.environ.get("APPDATA")
        if appdata:
            roots.append(Path(appdata) / ".minecraft" / "runtime")
    else:
        roots.append(Path.home() / ".minecraft" / "runtime")
    for root in roots:
        if root.is_dir():
            for runtime in sorted(root.iterdir(), reverse=True):
                if runtime.is_dir():
                    add(runtime / "bin")
    return found


def pick_java(required: int | None, explicit: Path | None) -> Path:
    if explicit is not None:
        if not explicit.is_file():
            raise SystemExit(f"找不到 java: {explicit}")
        return explicit

    candidates = java_candidates()
    versions = [(java, java_major(java)) for java in candidates]
    versions = [(java, ver) for java, ver in versions if ver is not None]
    if not versions:
        hint = "用 --java 指定" + (f"（该版本要求 Java {required}）" if required else "")
        raise SystemExit(f"没找到可用的 java，{hint}")

    if required is None:
        return max(versions, key=lambda pair: pair[1])[0]

    fitting = [(java, ver) for java, ver in versions if ver >= required]
    if fitting:
        # 优先用最接近要求的最低版本，避免拿最新 JDK 碰运气
        return min(fitting, key=lambda pair: pair[1])[0]
    best = max(versions, key=lambda pair: pair[1])
    print(f"警告: 只找到 Java {best[1]}，该版本要求 Java {required}，可能启动失败",
          file=sys.stderr)
    return best[0]


def resolve_server_download(version: str) -> tuple[str, int]:
    """按 Mojang 版本清单解析 server.jar 的下载地址与大小。"""
    with urllib.request.urlopen(
        urllib.request.Request(MANIFEST_URL, headers={"User-Agent": "mc-stack-map/1.0"}),
        timeout=60,
    ) as response:
        manifest = json.load(response)
    entry = next((v for v in manifest.get("versions", []) if v.get("id") == version), None)
    if entry is None:
        raise SystemExit(f"版本清单里没有 {version}")

    with urllib.request.urlopen(
        urllib.request.Request(entry["url"], headers={"User-Agent": "mc-stack-map/1.0"}),
        timeout=60,
    ) as response:
        meta = json.load(response)
    server = meta.get("downloads", {}).get("server")
    if not server:
        raise SystemExit(f"{version} 没有 server 下载项")
    return server["url"], int(server["size"])


def download_server_jar(version: str, target: Path) -> Path:
    """下载 server.jar（约 60 MB）。先写 .part 再原子改名，避免半截文件被复用。"""
    url, size = resolve_server_download(version)
    target.parent.mkdir(parents=True, exist_ok=True)
    print(f"下载 server.jar: {url}（{size / 1048576:.1f} MB）")
    print(f"保存到: {target}")
    part = target.with_name(target.name + ".part")
    try:
        with urllib.request.urlopen(
            urllib.request.Request(url, headers={"User-Agent": "mc-stack-map/1.0"}),
            timeout=600,
        ) as response, open(part, "wb") as handle:
            shutil.copyfileobj(response, handle)
        os.replace(part, target)
    finally:
        if part.exists():
            part.unlink(missing_ok=True)
    return target


def reuse_or_download(version: str, explicit_jar: Path | None, *, dry_run: bool) -> tuple[Path, dict | None]:
    """确定用哪个 jar：--jar > 当前目录已缓存的 server-<版本>.jar > 下载。

    返回 (jar 路径, jar 的 version.json)；dry_run 且需要下载时第二项为 None。
    """
    if explicit_jar is not None:
        jar = explicit_jar if explicit_jar.is_absolute() else Path.cwd() / explicit_jar
        if not jar.is_file():
            raise SystemExit(f"找不到 jar: {jar}")
        return jar, read_jar_version(jar)

    if not version:
        raise SystemExit("要么给版本号，要么用 --jar 指向一个能读出 version.json 的 jar")

    target = Path.cwd() / f"server-{version}.jar"
    # 1) 优先复用版本化文件名；2) 其次复用当前目录里通用的 server.jar（版本对得上才用）
    for candidate in (target, Path.cwd() / "server.jar"):
        if not candidate.is_file():
            continue
        meta = read_jar_version(candidate)
        if meta.get("id") == version:
            print(f"复用已下载的 jar: {candidate}")
            return candidate, meta
        if candidate == target:
            raise SystemExit(
                f"{candidate} 里是 {meta.get('id')} 的 jar，与版本 {version} 不符；"
                "删掉它或换 --jar 指定其它 jar"
            )
        print(f"提示: {candidate} 是 {meta.get('id')} 的 jar，与版本 {version} 不符，忽略")

    if dry_run:
        return target, None
    download_server_jar(version, target)
    return target, read_jar_version(target)


# ----------------------------------------------------------------- datagen
def run_datagen(java: Path, jar: Path, work: Path) -> None:
    command = [
        str(java),
        f"-DbundlerMainClass={DATA_GEN_MAIN}",
        "-jar", str(jar),
        "--reports",
    ]
    print("运行 datagen: " + " ".join(command[:2]) + f" -jar {jar.name} --reports")
    proc = subprocess.run(command, cwd=work, capture_output=True, text=True)
    if proc.returncode != 0:
        tail = (proc.stderr or proc.stdout or "").strip().splitlines()[-8:]
        raise SystemExit("datagen 失败:\n  " + "\n  ".join(tail))


def collect_report(work: Path) -> dict[str, int]:
    """从 datagen 产物里抽出 item -> max_stack_size。"""
    reports = work / "generated" / "reports"
    if not reports.is_dir():
        raise SystemExit(f"没找到报告目录: {reports}")

    sizes: dict[str, int] = {}

    new_layout = reports / "minecraft" / "components" / "item"
    if new_layout.is_dir():
        print(f"报告布局: 新版（{new_layout.relative_to(work)}/*.json）")
        for path in sorted(new_layout.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            value = data.get("components", {}).get(MAX_STACK_KEY)
            if value is None:
                continue
            sizes[f"minecraft:{path.stem}"] = int(value)
        if sizes:
            return sizes

    legacy = reports / "items.json"
    if legacy.is_file():
        print(f"报告布局: 旧版（{legacy.relative_to(work)}）")
        data = json.loads(legacy.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for key, value in data.items():
                if not isinstance(value, dict):
                    continue
                stack = value.get("components", {}).get(MAX_STACK_KEY)
                if stack is None:
                    continue
                item_id = key if ":" in key else f"minecraft:{key}"
                sizes[item_id] = int(stack)
            if sizes:
                return sizes

    raise SystemExit(
        "报告里没有 minecraft:max_stack_size；"
        "这个版本可能早于 1.20.5（物品组件化之前），无法用 datagen 导出堆叠上限。"
    )


# ----------------------------------------------------------------- 入口
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="用官方 datagen 生成物品堆叠上限映射表"
    )
    parser.add_argument("version", nargs="?", default=None,
                        help="MC 版本号（不填则用 --jar 里的 version.json）")
    parser.add_argument("--jar", type=Path, default=None,
                        help="本地 server.jar（不填则用当前目录的 server-<版本>.jar，"
                             "没有就下载到那里）")
    parser.add_argument("--java", type=Path, default=None, help="java 可执行文件")
    parser.add_argument("-o", "--output", type=Path, default=None,
                        help="输出文件（默认 脚本目录/item_stack_size-<版本>.json）")
    parser.add_argument("--keep-work", action="store_true", help="保留 datagen 临时目录")
    parser.add_argument("--dry-run", action="store_true",
                        help="只解析版本/找 java/打印命令，不真正执行")
    parser.add_argument("--print-version", action="store_true",
                        help="只打印 jar 的 version.json（id / java_version / pack_version）")
    args = parser.parse_args(argv)

    # ---------------------------------------------------------- 版本与 jar
    version = args.version
    if version is None and args.jar is not None:
        jar_path = args.jar if args.jar.is_absolute() else Path.cwd() / args.jar
        if jar_path.is_file():
            version = read_jar_version(jar_path).get("id")
    if not version:
        raise SystemExit("要么给版本号，要么用 --jar 指向一个能读出 version.json 的 jar")

    if args.print_version:
        jar_for_meta = (args.jar if args.jar is not None
                        else Path.cwd() / f"server-{version}.jar")
        if not jar_for_meta.is_absolute():
            jar_for_meta = Path.cwd() / jar_for_meta
        if not jar_for_meta.is_file():
            raise SystemExit(f"找不到 jar: {jar_for_meta}（用 --jar 指定，或先下载一次）")
        jar_meta = read_jar_version(jar_for_meta)
        print(json.dumps(jar_meta, ensure_ascii=False, indent=4))
        pack = jar_meta.get("pack_version", {})
        if pack:
            print(f"\n数据包 min_format 用: [{pack.get('data_major')}, {pack.get('data_minor')}]")
        return 0

    work = Path(tempfile.mkdtemp(prefix=f"mc-stack-{version}-"))
    try:
        jar, jar_meta = reuse_or_download(version, args.jar, dry_run=args.dry_run)
        required_java = (jar_meta or {}).get("java_version")
        if jar_meta is None:  # dry-run 且本地还没有 jar
            url, size = resolve_server_download(version)
            print(f"[dry-run] 版本 {version} 存在，将下载 server.jar: {url}（{size / 1048576:.1f} MB）")
            print(f"[dry-run] 保存到: {jar}")

        java = pick_java(required_java, args.java)
        print(f"版本: {version} | jar: {jar}")
        print(f"java: {java}（Java {java_major(java)}，版本要求 "
              f"{'Java ' + str(required_java) if required_java else '未知'}）")

        command = [str(java), f"-DbundlerMainClass={DATA_GEN_MAIN}",
                   "-jar", str(jar), "--reports"]
        if args.dry_run:
            print("[dry-run] 将执行: " + " ".join(command))
            return 0

        run_datagen(java, jar, work)
        sizes = collect_report(work)
        if len(sizes) < 100:
            raise SystemExit(f"只解析出 {len(sizes)} 个物品，报告可能不完整")

        output = args.output
        if output is None:
            output = SCRIPT_DIR / f"item_stack_size-{version}.json"
        elif not output.is_absolute():
            output = Path.cwd() / output
        output.write_text(
            json.dumps(dict(sorted(sizes.items())), ensure_ascii=False, indent=4) + "\n",
            encoding="utf-8", newline="\n",
        )

        print(f"\n物品总数: {len(sizes)}")
        print("堆叠上限分布: " + ", ".join(
            f"{size}→{count} 个" for size, count in sorted(Counter(sizes.values()).items())
        ))
        ones = [i for i, s in sizes.items() if s == 1][:8]
        print(f"堆叠=1 示例: {', '.join(ones)}")
        print(f"已写入 {output}（{output.stat().st_size} 字节）")
        return 0
    finally:
        if args.keep_work:
            print(f"保留临时目录: {work}")
        else:
            shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())

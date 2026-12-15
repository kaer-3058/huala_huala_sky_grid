#!/usr/bin/env python3
"""把 16x16 的 box-sky_grid 结构扩成 32x32 的“只写自身区块”版本。

TemplateFeature 会把模板居中放在区块最小角上：
    放置原点 = 区块最小角 - 模板半宽
原模板 16 宽 → 原点 = 区块最小角 - 8，模板有一半落到西/北相邻区块。
把模板改成 32 宽、把原内容放到本区块对应的局部坐标 [16..31]，
原点就变成 区块最小角 - 16，内容刚好覆盖本区块 [0..15]，且世界坐标 mod 4 不变。
"""
from __future__ import annotations

import gzip
import struct
import sys
from pathlib import Path

TAG_END, TAG_BYTE, TAG_SHORT, TAG_INT, TAG_LONG = 0, 1, 2, 3, 4
TAG_FLOAT, TAG_DOUBLE, TAG_BYTE_ARRAY, TAG_STRING = 5, 6, 7, 8
TAG_LIST, TAG_COMPOUND, TAG_INT_ARRAY, TAG_LONG_ARRAY = 9, 10, 11, 12


class Reader:
    def __init__(self, data: bytes) -> None:
        self.data, self.pos = data, 0

    def read(self, n: int) -> bytes:
        chunk = self.data[self.pos:self.pos + n]
        if len(chunk) != n:
            raise ValueError("NBT 数据被截断")
        self.pos += n
        return chunk

    def unsigned(self, n: int) -> int:
        return int.from_bytes(self.read(n), "big")

    def signed(self, n: int) -> int:
        return int.from_bytes(self.read(n), "big", signed=True)

    def string(self) -> str:
        return self.read(self.unsigned(2)).decode("utf-8")


def read_payload(r: Reader, tag_type: int):
    if tag_type == TAG_BYTE:
        return TAG_BYTE, r.signed(1)
    if tag_type == TAG_SHORT:
        return TAG_SHORT, r.signed(2)
    if tag_type == TAG_INT:
        return TAG_INT, r.signed(4)
    if tag_type == TAG_LONG:
        return TAG_LONG, r.signed(8)
    if tag_type == TAG_FLOAT:
        return TAG_FLOAT, struct.unpack(">f", r.read(4))[0]
    if tag_type == TAG_DOUBLE:
        return TAG_DOUBLE, struct.unpack(">d", r.read(8))[0]
    if tag_type == TAG_BYTE_ARRAY:
        return TAG_BYTE_ARRAY, r.read(r.unsigned(4))
    if tag_type == TAG_STRING:
        return TAG_STRING, r.string()
    if tag_type == TAG_LIST:
        elem_type = r.unsigned(1)
        length = r.unsigned(4)
        return TAG_LIST, (elem_type, [read_payload(r, elem_type)[1] for _ in range(length)])
    if tag_type == TAG_COMPOUND:
        entries = []
        while True:
            child_type = r.unsigned(1)
            if child_type == TAG_END:
                break
            name = r.string()
            entries.append((name, read_payload(r, child_type)))
        return TAG_COMPOUND, entries
    if tag_type == TAG_INT_ARRAY:
        return TAG_INT_ARRAY, [r.signed(4) for _ in range(r.unsigned(4))]
    if tag_type == TAG_LONG_ARRAY:
        return TAG_LONG_ARRAY, [r.signed(8) for _ in range(r.unsigned(4))]
    raise ValueError(f"未知 NBT 标签类型: {tag_type}")


def read_nbt(path: Path):
    with gzip.open(path, "rb") as f:
        raw = f.read()
    r = Reader(raw)
    root_type = r.unsigned(1)
    r.string()
    tag = read_payload(r, root_type)
    if r.pos != len(raw):
        raise ValueError(f"解析后剩余 {len(raw) - r.pos} 字节")
    return tag


def write_payload(out: bytearray, tag) -> None:
    tag_type, value = tag
    if tag_type == TAG_BYTE:
        out += struct.pack(">b", value)
    elif tag_type == TAG_SHORT:
        out += struct.pack(">h", value)
    elif tag_type == TAG_INT:
        out += struct.pack(">i", value)
    elif tag_type == TAG_LONG:
        out += struct.pack(">q", value)
    elif tag_type == TAG_FLOAT:
        out += struct.pack(">f", value)
    elif tag_type == TAG_DOUBLE:
        out += struct.pack(">d", value)
    elif tag_type == TAG_BYTE_ARRAY:
        out += struct.pack(">i", len(value)) + value
    elif tag_type == TAG_STRING:
        encoded = value.encode("utf-8")
        out += struct.pack(">H", len(encoded)) + encoded
    elif tag_type == TAG_LIST:
        elem_type, items = value
        out += struct.pack(">Bi", elem_type, len(items))
        for item in items:
            write_payload(out, (elem_type, item))
    elif tag_type == TAG_COMPOUND:
        for name, child in value:
            out += struct.pack(">B", child[0])
            encoded = name.encode("utf-8")
            out += struct.pack(">H", len(encoded)) + encoded
            write_payload(out, child)
        out += struct.pack(">B", TAG_END)
    elif tag_type == TAG_INT_ARRAY:
        out += struct.pack(">i", len(value)) + b"".join(struct.pack(">i", v) for v in value)
    elif tag_type == TAG_LONG_ARRAY:
        out += struct.pack(">i", len(value)) + b"".join(struct.pack(">q", v) for v in value)
    else:
        raise ValueError(f"无法写出 NBT 标签类型: {tag_type}")


def write_nbt(path: Path, root) -> None:
    out = bytearray()
    out += struct.pack(">B", root[0])
    out += struct.pack(">H", 0)
    write_payload(out, root)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz:
            gz.write(bytes(out))


def comp_get(compound, name, default=None):
    for key, tag in compound:
        if key == name:
            return tag[1]
    return default


def list_items(payload):
    return payload[1] if payload else []


def pad(src: Path, dst: Path, pad_to: int = 32) -> None:
    root_type, root = read_nbt(src)
    if root_type != TAG_COMPOUND:
        raise SystemExit("根标签不是 compound")
    old_size = list_items(comp_get(root, "size"))
    if old_size[0] != old_size[2] or old_size[0] != pad_to // 2:
        raise SystemExit(f"旧尺寸 {old_size} 不是预期的 {pad_to // 2}x{pad_to // 2}")
    shift = pad_to // 2
    new_size = [pad_to, old_size[1], pad_to]

    new_blocks = []
    for block in list_items(comp_get(root, "blocks")):
        x, y, z = list_items(comp_get(block, "pos"))
        entries = []
        for key, tag in block:
            if key == "pos":
                entries.append((key, (TAG_LIST, (TAG_INT, [x + shift, y, z + shift]))))
            else:
                entries.append((key, tag))
        new_blocks.append((TAG_COMPOUND, entries))

    new_root = []
    for key, tag in root:
        if key == "size":
            new_root.append((key, (TAG_LIST, (TAG_INT, new_size))))
        elif key == "blocks":
            new_root.append((key, (TAG_LIST, (TAG_COMPOUND, [b[1] for b in new_blocks]))))
        else:
            new_root.append((key, tag))
    write_nbt(dst, (TAG_COMPOUND, new_root))
    print(f"已写出 {dst}")
    print(f"  尺寸 {old_size} -> {new_size}，方块条目 {len(new_blocks)}（稀疏，只含本区块内容）")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("用法: pad_structure.py <输入.nbt> <输出.nbt>")
    pad(Path(sys.argv[1]), Path(sys.argv[2]))


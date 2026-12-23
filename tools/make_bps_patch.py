#!/usr/bin/env python3
"""Create and apply BPS patches (the format Flips, Rom Patcher JS, etc. read).

create: make_bps_patch.py create SOURCE TARGET OUT.bps
apply:  make_bps_patch.py apply SOURCE PATCH OUT

`create` re-applies the patch it wrote and refuses to finish unless the result
is byte-identical to TARGET. The patch carries CRC32s of source and target, so
a patcher rejects the wrong input ROM instead of producing a broken game.
"""
from __future__ import annotations

import sys
import zlib
from pathlib import Path

SOURCE_READ, TARGET_READ, SOURCE_COPY, TARGET_COPY = range(4)
BLOCK = 16     # source index granularity
MIN_COPY = 24  # shorter matches cost about as much as the literal bytes
MIN_RUN = 32   # repeated-byte runs worth a TargetCopy


def _varint(n: int) -> bytes:
    out = bytearray()
    while True:
        x = n & 0x7F
        n >>= 7
        if n == 0:
            out.append(0x80 | x)
            return bytes(out)
        out.append(x)
        n -= 1


def _read_varint(data: bytes, pos: int) -> tuple[int, int]:
    value, shift = 0, 1
    while True:
        x = data[pos]
        pos += 1
        value += (x & 0x7F) * shift
        if x & 0x80:
            return value, pos
        shift <<= 7
        value += shift


def _common(a: bytes, ai: int, b: bytes, bi: int, limit: int) -> int:
    """Length of the common prefix of a[ai:] and b[bi:], at most `limit`."""
    n, step = 0, 4096
    while n < limit:
        k = min(step, limit - n)
        if a[ai + n:ai + n + k] == b[bi + n:bi + n + k]:
            n += k
        elif step == 1:
            break
        else:
            step = max(1, step // 16)
    return n


def _common_back(a: bytes, ai: int, b: bytes, bi: int, limit: int) -> int:
    """How many bytes before a[ai] and b[bi] are equal, at most `limit`."""
    n = 0
    while n < limit and a[ai - n - 1] == b[bi - n - 1]:
        n += 1
    return n


def create(source: bytes, target: bytes) -> bytes:
    # Index the source every BLOCK bytes; any moved run of 2*BLOCK-1 bytes or
    # more contains one indexed block, and the match is then grown both ways.
    index: dict[bytes, int] = {}
    for p in range(0, len(source) - BLOCK + 1, BLOCK):
        key = source[p:p + BLOCK]
        if key.count(key[0]) != BLOCK:  # uniform fill is left to the run encoder
            index.setdefault(key, p)

    out = bytearray(b"BPS1")
    out += _varint(len(source)) + _varint(len(target)) + _varint(0)
    rel = {"source": 0, "target": 0}
    literal_start: int | None = None

    def flush_literal(end: int) -> None:
        nonlocal literal_start
        if literal_start is not None and end > literal_start:
            out.extend(_varint(((end - literal_start - 1) << 2) | TARGET_READ))
            out.extend(target[literal_start:end])
        literal_start = None

    def copy(cmd: int, length: int, offset: int, which: str) -> None:
        out.extend(_varint(((length - 1) << 2) | cmd))
        delta = offset - rel[which]
        out.extend(_varint((abs(delta) << 1) | (1 if delta < 0 else 0)))
        rel[which] = offset + length

    i, n = 0, len(target)
    while i < n:
        # 1. Same bytes at the same offset as the source.
        if i < len(source):
            same = _common(source, i, target, i, min(len(source), n) - i)
            if same >= 8:
                flush_literal(i)
                out.extend(_varint(((same - 1) << 2) | SOURCE_READ))
                i += same
                continue
        # 2. A run of one repeated byte: write it once, then copy it forward.
        if i + MIN_RUN <= n and target[i:i + MIN_RUN].count(target[i]) == MIN_RUN:
            run = 1 + _common(target, i, target, i + 1, n - i - 1)
            if literal_start is None:
                literal_start = i
            flush_literal(i + 1)
            copy(TARGET_COPY, run - 1, i, "target")
            i += run
            continue
        # 3. The same data somewhere else in the source.
        p = index.get(target[i:i + BLOCK]) if i + BLOCK <= n else None
        if p is not None:
            fwd = _common(source, p, target, i, min(len(source) - p, n - i))
            pending = i - literal_start if literal_start is not None else 0
            back = _common_back(source, p, target, i, min(p, pending))
            if fwd + back >= MIN_COPY:
                flush_literal(i - back)
                copy(SOURCE_COPY, fwd + back, p - back, "source")
                i += fwd
                continue
        if literal_start is None:
            literal_start = i
        i += 1
    flush_literal(n)

    out += zlib.crc32(source).to_bytes(4, "little")
    out += zlib.crc32(target).to_bytes(4, "little")
    out += zlib.crc32(bytes(out)).to_bytes(4, "little")
    return bytes(out)


def apply(source: bytes, patch: bytes) -> bytes:
    if patch[:4] != b"BPS1":
        raise ValueError("not a BPS patch")
    if zlib.crc32(patch[:-4]) != int.from_bytes(patch[-4:], "little"):
        raise ValueError("patch is corrupt (patch CRC32 mismatch)")
    if zlib.crc32(source) != int.from_bytes(patch[-12:-8], "little"):
        raise ValueError("wrong source ROM (source CRC32 mismatch)")
    source_size, pos = _read_varint(patch, 4)
    target_size, pos = _read_varint(patch, pos)
    meta, pos = _read_varint(patch, pos)
    pos += meta
    if source_size != len(source):
        raise ValueError("wrong source ROM size")
    out = bytearray()
    source_rel = target_rel = 0
    while pos < len(patch) - 12:
        data, pos = _read_varint(patch, pos)
        cmd, length = data & 3, (data >> 2) + 1
        if cmd == SOURCE_READ:
            out += source[len(out):len(out) + length]
        elif cmd == TARGET_READ:
            out += patch[pos:pos + length]
            pos += length
        else:
            off, pos = _read_varint(patch, pos)
            delta = -(off >> 1) if off & 1 else off >> 1
            if cmd == SOURCE_COPY:
                source_rel += delta
                out += source[source_rel:source_rel + length]
                source_rel += length
            else:
                target_rel += delta
                for _ in range(length):  # may overlap the bytes it is writing
                    out.append(out[target_rel])
                    target_rel += 1
    if len(out) != target_size or zlib.crc32(out) != int.from_bytes(patch[-8:-4], "little"):
        raise ValueError("result does not match the target CRC32")
    return bytes(out)


def main() -> int:
    if len(sys.argv) != 5 or sys.argv[1] not in ("create", "apply"):
        print(__doc__)
        return 2
    mode, a, b, out = sys.argv[1:]
    first, second = Path(a).read_bytes(), Path(b).read_bytes()
    if mode == "create":
        patch = create(first, second)
        if apply(first, patch) != second:
            raise SystemExit("self-check failed: patch does not rebuild the target")
        Path(out).write_bytes(patch)
        print(f"wrote {out}: {len(patch):,} bytes; self-check passed")
    else:
        Path(out).write_bytes(apply(first, second))
        print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

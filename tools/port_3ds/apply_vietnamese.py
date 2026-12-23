#!/usr/bin/env python3
"""Put the Vietnamese text and font into an Emerald 3DS source tree.

The port patches a different pokeemerald revision, so strings are matched by
their English text (and label/file when it is ambiguous), using the sites file
written by the GBA build (apply_source_translations.py --sites-out).

usage: apply_vietnamese.py --tree build/vi --sites sites.json --report out.json
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
from apply_source_translations import (charmap_chars, literal_chunks, plan_asm, plan_c, problem)  # noqa: E402
from build_source_text_catalog import iter_source_files  # noqa: E402
from vietnamese_text_metrics import Metrics  # noqa: E402

PORT_TILDES = re.compile(r"^(@ Portuguese letters.*|'[ÃÕãõ]'\s*=.*)\n", re.M)


def prepare_font(tree: Path) -> None:
    """Our codebook already has ã/õ, on codes the port gives its Portuguese tildes."""
    charmap = tree / "charmap.txt"
    text, n = PORT_TILDES.subn("", charmap.read_text(encoding="utf-8"))
    if n != 5:
        raise SystemExit(f"charmap.txt: expected 5 Portuguese lines, found {n}")
    charmap.write_text(text, encoding="utf-8", newline="\n")
    compat = tree / "3ds_port/src/3ds_compat.c"
    text = compat.read_text(encoding="utf-8")
    call = "    ComposeTildeLetters(sLatinFonts[index].raw, sLatinFonts[index].size, sLatinFontWidths[index]);"
    if text.count(call) != 1:
        raise SystemExit("3ds_compat.c: the tilde call moved")
    compat.write_text(text.replace(call, "    (void)ComposeTildeLetters; // the font has every letter already"),
                      encoding="utf-8", newline="\n")
    subprocess.run([sys.executable, str(TOOLS / "build_vietnamese_source_font.py"),
                    "--workspace", str(tree)], check=True)


def plain(text: str) -> str:
    """The two revisions write control-code numbers differently (15 / 0x0F)."""
    text = re.sub(r"\{[^}]*\}", lambda t: re.sub(r"\b0x([0-9A-Fa-f]+)\b", lambda m: str(int(m[1], 16)), t[0]), text)
    return text.replace("{STRING 5}", "{KUN}")


def as_port(text: str) -> str:
    return re.sub(r"\{[^}]*\}", lambda t: re.sub(r" (\d+)\b", lambda m: f" 0x{int(m[1]):02X}", t[0]), text)


class Lookup:
    def __init__(self, sites: list[dict]):
        self.exact: dict[tuple, str] = {}
        self.by_label, self.by_file, self.by_text = (defaultdict(Counter) for _ in range(3))
        self.labels: dict[str, str] = {}
        for s in sites:
            rel, label = s["site"].split("::", 1)
            en, vi = plain(s["english"]), s["vi"]
            if not label.startswith("@anon"):
                self.exact[rel, label, en] = vi
                self.by_label[label, en][vi] += 1
                self.labels[label] = en
            self.by_file[rel, en][vi] += 1
            self.by_text[en][vi] += 1

    def find(self, rel: str, label: str, en: str) -> str | None:
        if (rel, label, en) in self.exact:
            return self.exact[rel, label, en]
        for table, key in ((self.by_label, (label, en)), (self.by_file, (rel, en)), (self.by_text, en)):
            if key in table:
                return table[key].most_common(1)[0][0]
        return None


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tree", type=Path, required=True)
    ap.add_argument("--sites", type=Path, required=True)
    ap.add_argument("--report", type=Path, required=True)
    args = ap.parse_args()
    tree = args.tree.resolve()
    prepare_font(tree)
    chars = charmap_chars(tree / "charmap.txt")
    metrics = Metrics(tree)
    new = json.loads((Path(__file__).parent / "new_texts.vi.json").read_text(encoding="utf-8"))
    look = Lookup(json.loads(args.sites.read_text(encoding="utf-8")))
    sites, changed, skipped, untranslated = set(), {}, {}, defaultdict(list)

    for path in sorted(iter_source_files(tree)):
        rel = path.relative_to(tree).as_posix()
        if rel.startswith(("3ds_port/", "builder/", "tools/")):
            continue
        try:
            text = path.read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            continue
        edits = []

        def want(label, en):
            en = plain(en)
            vi = look.find(rel, label, en)
            if label in new:
                vi = new[label]
                if metrics.widest(vi) > 208:
                    vi = metrics.reflow(vi, 208)
            if vi is None:
                if label in look.labels:
                    changed[f"{rel}::{label}"] = [look.labels[label], en]
                elif re.search(r"[A-Za-z]{2}", re.sub(r"\{[^}]*\}|\\.", "", en)):
                    untranslated[rel].append([label, en])
                return None
            why = problem(vi, en, chars)
            if why:
                skipped[f"{rel}::{label}"] = why
                return None
            sites.add((rel, label, en))
            return as_port(vi)

        if path.suffix in {".inc", ".s"}:
            lines = text.splitlines(keepends=True)
            offsets, pos = [], 0
            for ln in lines:
                offsets.append(pos)
                pos += len(ln)
            for label, en, idx, _ in plan_asm(text, rel):
                vi = want(label, en)
                if vi is None:
                    continue
                first = lines[idx[0]]
                indent = first[:len(first) - len(first.lstrip())]
                edits.append((offsets[idx[0]], offsets[idx[0]] + len(first),
                              "".join(f'{indent}.string "{c}"\n' for c in literal_chunks(vi))))
                edits += [(offsets[k], offsets[k] + len(lines[k]), "") for k in idx[1:]]
        if path.suffix in {".c", ".h", ".inc"}:
            for label, en, start, end, _ in plan_c(text, rel):
                vi = want(label, en)
                if vi is None:
                    continue
                body = text[start:end]
                edits.append((start + body.find('"'), start + body.rfind('"') + 1,
                              " ".join(f'"{c}"' for c in literal_chunks(vi))))
        if not edits:
            continue
        edits.sort()
        for (_, e1, _), (s2, _, _) in zip(edits, edits[1:]):
            if s2 < e1:
                raise SystemExit(f"{rel}: overlapping edits")
        for start, end, rep in reversed(edits):
            text = text[:start] + rep + text[end:]
        path.write_bytes(text.encode("utf-8"))

    args.report.write_text(json.dumps({"english_changed_by_port": changed, "skipped": skipped,
                                       "no_translation": untranslated}, ensure_ascii=False, indent=1) + "\n",
                           encoding="utf-8")
    print(f"applied {len(sites)}, English changed by the port {len(changed)}, skipped {len(skipped)}, "
          f"without translation {sum(map(len, untranslated.values()))}")
    print("skip reasons", Counter(v.split(':')[0] for v in skipped.values()))
    print("without translation, by file", [(k, len(v)) for k, v in
                                           sorted(untranslated.items(), key=lambda kv: -len(kv[1]))[:14]])


if __name__ == "__main__":
    main()

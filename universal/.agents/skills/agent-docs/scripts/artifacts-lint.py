#!/usr/bin/env python3
"""Lint the ~/agents workspace for artifact hygiene.

Reports:
  * unreferenced   top-level entries in artifacts/ that no active doc links to
  * loose          top-level files in artifacts/ (artifacts belong in a
                   per-topic subdir: artifacts/<KEY-or-topic>/)
  * broken         local links in active docs whose target does not exist

Usage:
  python3 -I artifacts-lint.py            # full report, exit 1 if issues
  python3 -I artifacts-lint.py --hook     # Claude Code Stop hook mode

Hook mode reads the hook JSON on stdin and only looks at artifacts changed
in the last --window hours that nothing links to. It exits 2 (feeding the
message back to the agent) unless the hook already fired this turn.
"""

import argparse
import fnmatch
import json
import os
import re
import sys
import time
import urllib.parse
from pathlib import Path

ROOT = Path(os.environ.get("AGENT_WORK_DIR", Path.home() / "agents")).expanduser()
ART = ROOT / "artifacts"
ACTIVE_DIRS = ["research", "plans", "handoffs", "reviews", "prompts", "reference"]
IGNORED = {".DS_Store", "README.md"}

MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
ART_TOKEN = re.compile(r"(?<![\w-])(archives/)?artifacts/([^\s)`\"'<>\]\[,;]+)")


def active_docs():
    for d in ACTIVE_DIRS:
        base = ROOT / d
        if base.is_dir():
            yield from (p for p in base.rglob("*.md") if p.is_file())


def referenced_names(texts):
    """Top-level artifact names (or globs) mentioned as artifacts/<name>."""
    names = set()
    for text in texts:
        for m in ART_TOKEN.finditer(text):
            if m.group(1):
                continue
            first = urllib.parse.unquote(m.group(2)).split("/")[0].rstrip(".:")
            if first:
                names.add(first)
    return names


def is_referenced(entry, names):
    return any(entry == n or fnmatch.fnmatchcase(entry, n) for n in names)


def broken_links(doc, text):
    """Map each missing target path to the first link text that named it."""
    out = {}
    for m in MD_LINK.finditer(text):
        dest = m.group(1)
        if re.match(r"^[a-z][a-z0-9+.-]*:", dest, re.I) or dest.startswith("#"):
            continue
        path = urllib.parse.unquote(dest.split("#")[0])
        if not path:
            continue
        if path.startswith(("/", "~")):
            target = Path(path).expanduser()
            # Absolute links into repos are out of scope; only lint the workspace.
            if ROOT not in target.parents:
                continue
        else:
            target = doc.parent / path
        if not target.exists():
            out.setdefault(os.path.normpath(target), dest)
    for m in ART_TOKEN.finditer(text):
        rel = urllib.parse.unquote(m.group(2)).rstrip(".:")
        if any(c in rel for c in "*?{"):
            continue
        base = ROOT / "archives" / "artifacts" if m.group(1) else ART
        if not (base / rel).exists():
            out.setdefault(os.path.normpath(base / rel), m.group(0))
    return sorted(out.values())


def artifact_entries():
    if not ART.is_dir():
        return []
    return sorted(p for p in ART.iterdir() if p.name not in IGNORED)


def newest_mtime(path):
    if path.is_file():
        return path.stat().st_mtime
    times = [p.stat().st_mtime for p in path.rglob("*") if p.is_file()]
    return max(times, default=path.stat().st_mtime)


def run_hook(window_hours):
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        payload = {}
    if payload.get("stop_hook_active"):
        return 0
    texts = [p.read_text(errors="replace") for p in active_docs()]
    names = referenced_names(texts)
    cutoff = time.time() - window_hours * 3600
    fresh = [
        e.name for e in artifact_entries()
        if not is_referenced(e.name, names) and newest_mtime(e) >= cutoff
    ]
    if not fresh:
        return 0
    print(
        "Unlinked artifacts changed recently in ~/agents/artifacts/: "
        + ", ".join(fresh)
        + ". Link each from the doc that motivated it (move it under "
        "artifacts/<KEY-or-topic>/ first if it is loose), or, if it is "
        "intermediate output (drafts, readbacks, payloads, logs, probes), "
        "move it to a mktemp -d scratch dir and delete it. If another "
        "session owns it, say so and continue.",
        file=sys.stderr,
    )
    return 2


def run_report():
    docs = list(active_docs())
    texts = {p: p.read_text(errors="replace") for p in docs}
    names = referenced_names(texts.values())
    issues = 0

    unref = [e for e in artifact_entries() if not is_referenced(e.name, names)]
    loose = [e for e in artifact_entries() if e.is_file()]
    broken = {p: b for p, t in texts.items() if (b := broken_links(p, t))}

    def section(title, rows):
        nonlocal issues
        print(f"## {title} ({len(rows)})")
        for r in rows:
            print(f"  {r}")
        issues += len(rows)

    section("unreferenced artifacts", [e.name for e in unref])
    section("loose top-level files", [e.name for e in loose])
    rows = [f"{p.relative_to(ROOT)}: {d}" for p, ds in sorted(broken.items()) for d in ds]
    section("broken local links", rows)
    return 1 if issues else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hook", action="store_true", help="Stop hook mode")
    ap.add_argument("--window", type=float, default=2.0, help="hook lookback hours")
    args = ap.parse_args()
    sys.exit(run_hook(args.window) if args.hook else run_report())


if __name__ == "__main__":
    main()

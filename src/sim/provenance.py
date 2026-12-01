"""Which code a run was made with: written into every run's config.json and summary.json ("code").

Results of different code are not comparable, and sets that mixed them had to be thrown away (the runs before
2026-11-28: some replications of a set were made before an engine change and some after). With the commit, the branch
and the changes not yet committed recorded per run, replicate.py can warn when the replications of a set, or two sets
compared, were not made with the same code.

    code_version()   {"commit", "branch", "dirty", "changed", "diff_sha1"} or None without git. dirty: src/ had
                     changes not committed (changed lists them); diff_sha1 is a hash of those changes, so two runs of
                     the same uncommitted code can be told from two that differ
    code_label(c)    a short label of it for a table: "1a2b3c4d5e6f", "1a2b3c4d5e6f+dirty:0f9e8d7c" or None
"""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WATCHED = "src"                        # the model's code: a change elsewhere (docs, results) does not change a run


def _git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, timeout=30)
    return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""


def code_version():
    try:
        commit = _git("rev-parse", "HEAD").strip()
        if not commit:
            return None
        branch = _git("rev-parse", "--abbrev-ref", "HEAD").strip()
        status = [line for line in _git("status", "--porcelain", "--untracked-files=all", "--", WATCHED).splitlines()
                  if line.strip()]
        diff = _git("diff", "HEAD", "--", WATCHED) if status else ""
    except (OSError, subprocess.SubprocessError):
        return None
    changed = sorted(line[3:].strip().strip('"') for line in status)
    h = hashlib.sha1(diff.encode("utf-8"))
    for line in sorted(status):
        if line.startswith("??"):            # a new file: its content is not in the diff
            p = ROOT / line[3:].strip().strip('"')
            h.update(line.encode("utf-8"))
            if p.is_file():
                h.update(p.read_bytes())
    return {"commit": commit[:12], "branch": branch, "dirty": bool(status), "changed": changed[:50],
            "diff_sha1": h.hexdigest()[:8] if status else None}


def code_label(code):
    if not code or not code.get("commit"):
        return None
    return code["commit"] + (f"+dirty:{code.get('diff_sha1')}" if code.get("dirty") else "")

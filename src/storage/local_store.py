"""JSON storage + checkpoints on the local disk (S3 comes in Stage 2)."""
from __future__ import annotations

import json
from pathlib import Path


def load_json(path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def upsert(existing, new, key):
    """Merge `new` into `existing` by `key`. Returns (merged, n_new, n_updated)."""
    index = {r[key]: r for r in existing}
    n_new = n_upd = 0
    for r in new:
        if r[key] in index:
            n_upd += 1
        else:
            n_new += 1
        index[r[key]] = r
    return list(index.values()), n_new, n_upd


def checkpoint_path(root, repository):
    return Path(root) / f"{repository.replace('/', '_')}_checkpoint.json"

"""Add fake releases to the bundled sample data."""
from pathlib import Path

from src.storage.local_store import save_json

OUT = Path(__file__).resolve().parents[1] / "data" / "sample" / "github"
RELEASES = {"acme_webapp": [("v4.1.0", "2026-09-05"), ("v4.2.0", "2026-09-22")],
            "acme_dataflow": [("v2.0.0", "2026-09-10")], "acme_cli-tool": [("v1.8.0", "2026-09-15")]}
n = 700
for folder, rels in RELEASES.items():
    rows = []
    for tag, day in rels:
        n += 1
        rows.append({"repository": folder.replace("_", "/", 1), "release_id": n, "tag_name": tag, "name": tag,
                     "published_at": f"{day}T10:00:00Z", "prerelease": False, "draft": False})
    save_json(OUT / folder / "releases.json", rows)
print("sample releases written")

"""Generate deterministic fake GitHub data in the same shape as the real collector output."""
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.storage.local_store import save_json

random.seed(42)
NOW = datetime(2026, 10, 6, 12, tzinfo=timezone.utc)
OUT = Path(__file__).resolve().parents[1] / "data" / "sample" / "github"

TOPICS = {
    "Authentication": (["Login fails after updating to 4.2", "OAuth token expires immediately", "Session logout loop"],
                       ["The latest update broke authentication. Users cannot login at all and it is really frustrating.",
                        "Password reset token is rejected, this is a terrible regression."],
                       ["Login works perfectly now, thanks for the great fix!"]),
    "Performance": (["Query is extremely slow on large frames", "Memory leak in long running job", "Timeout when loading data"],
                    ["This API call is incredibly slow and the memory usage is awful.", "Everything hangs for minutes, unacceptable performance."],
                    ["Performance is much better after the update, great work!"]),
    "Installation": (["Cannot install on Windows", "pip install fails building wheel", "Setup script crashes"],
                     ["Installation is broken and the error message is confusing, very annoying.", "Wheel build fails on every machine, terrible."],
                     ["Install works fine now, thank you!"]),
    "Documentation": (["Docs for installation are confusing", "Typo in the tutorial", "Missing example in README"],
                      ["The documentation is confusing and the example does not work.", "Tutorial is outdated and misleading."],
                      ["The new docs are clear and helpful, love it!"]),
    "API": (["Endpoint returns 500 on valid request", "REST response missing field", "Rate limit headers are wrong"],
            ["The endpoint is failing with a 500 error, this is really bad.", "Response schema changed without notice, annoying."],
            ["API response is correct now, awesome!"]),
    "Security": (["XSS vulnerability in renderer", "Secrets exposed in logs", "CVE in bundled dependency"],
                 ["There is a serious security vulnerability, this is dangerous and must be fixed.", "Secrets are leaked in the logs, terrible."],
                 []),
    "UI/UX": (["Dropdown button not clickable", "Dark mode layout is broken", "Modal renders off screen"],
              ["The layout is ugly and the button does not work, really frustrating.", "Rendering is broken on small screens."],
              ["The new theme looks great!"]),
    "Dependencies": (["Version conflict with numpy", "Deprecated package warning", "Upgrade breaks requirements"],
                     ["Dependency conflict makes upgrading impossible, very annoying.", "Incompatible package versions break the build."],
                     ["Upgrade went smoothly, thanks!"]),
}
NEG_C = ["This is really frustrating, still broken for us.", "Same issue here, it completely blocks our release.",
         "Terrible regression, please fix this asap.", "Still failing on the latest version, awful."]
POS_C = ["Thanks, the fix works perfectly now!", "Great work, this is resolved for me.", "Awesome, works great."]
NEU_C = ["Which version are you using?", "Can you share a minimal reproducible example?", "I will take a look tomorrow."]
LABELS = {"neg": [["bug"], ["bug", "regression"], []], "pos": [["enhancement"], ["documentation"], []]}

REPOS = {"acme/webapp": ["Authentication", "UI/UX", "API", "Performance"],
         "acme/dataflow": ["Performance", "Dependencies", "Installation", "Documentation"],
         "acme/cli-tool": ["Installation", "Documentation", "Security", "API"]}
USERS = [f"dev{i}" for i in range(1, 15)]


def ts(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


issue_id = 5_000_000
comment_id = 9_000_000
for repo, topics in REPOS.items():
    issues, comments = [], []
    for n in range(1, 31):
        issue_id += 1
        days_ago = random.randint(0, 60)
        recent_auth = repo == "acme/webapp" and random.random() < 0.35
        if recent_auth:
            topic, days_ago = "Authentication", random.randint(0, 4)
        else:
            topic = random.choice(topics)
        titles, negs, poss = TOPICS[topic]
        positive = random.random() < 0.18 and poss and not recent_auth
        body = random.choice(poss if positive else negs)
        labels = random.choice(LABELS["pos" if positive else "neg"])
        if topic == "Security":
            labels = ["security"]
        created = NOW - timedelta(days=days_ago, hours=random.randint(0, 20))
        closed = random.random() < (0.85 if positive else 0.45) and days_ago > 2
        n_comments = 0 if positive and random.random() < 0.5 else random.randint(0, 14 if not positive else 4)
        updated = created + timedelta(hours=random.randint(1, 72))
        if updated > NOW:
            updated = NOW
        issues.append({
            "repository": repo, "issue_id": issue_id, "issue_number": 1800 + n,
            "title": random.choice(titles), "body": body, "state": "closed" if closed else "open",
            "author": random.choice(USERS), "created_at": ts(created), "updated_at": ts(updated),
            "closed_at": ts(min(created + timedelta(days=random.randint(1, 10)), NOW)) if closed else None,
            "labels": labels, "assignees": [], "comments_count": n_comments,
            "reaction_count": 0 if positive else random.randint(0, 35),
        })
        for _ in range(n_comments):
            comment_id += 1
            pool = POS_C if positive else random.choices([NEG_C, NEU_C, POS_C], [0.55, 0.3, 0.15])[0]
            cdt = min(created + timedelta(hours=random.randint(1, 120)), NOW)
            comments.append({
                "repository": repo, "comment_id": comment_id, "issue_number": 1800 + n,
                "comment_body": random.choice(pool), "comment_author": random.choice(USERS),
                "created_at": ts(cdt), "updated_at": ts(cdt),
            })
    folder = OUT / repo.replace("/", "_")
    save_json(folder / "issues.json", issues)
    save_json(folder / "comments.json", comments)
    print(repo, len(issues), "issues", len(comments), "comments")

"""Keyword based topic detection. A trailing * means 'prefix match' (login* -> logins, login-page)."""
from __future__ import annotations

import re

TOPIC_KEYWORDS = {
    "Authentication": ["login*", "logout", "log in", "sign in", "signin", "auth", "authenticat*", "authoriz*",
                       "oauth", "password*", "token*", "session*", "sso", "credential*", "2fa", "unauthorized"],
    "Performance": ["slow*", "performance", "latency", "memory", "cpu", "timeout*", "timed out", "hang*",
                    "freez*", "lag*", "speed*", "bottleneck*", "throughput", "leak*"],
    "Installation": ["install*", "uninstall*", "setup", "wheel*", "compil*", "build fail*", "pip install"],
    "Database": ["database*", "db", "sql*", "postgres*", "mysql", "sqlite", "query", "queries", "migration*",
                 "schema*", "transaction*", "mongodb"],
    "API": ["api", "endpoint*", "rest", "graphql", "http*", "404", "500", "status code", "webhook*",
            "rate limit*", "response*"],
    "UI/UX": ["ui", "ux", "button*", "layout*", "css", "render*", "theme*", "dark mode", "responsive",
              "dropdown*", "modal*", "font*", "click*"],
    "Security": ["security", "vulnerab*", "cve", "exploit*", "xss", "csrf", "injection", "secret*",
                 "encrypt*", "ssl", "tls", "privilege*"],
    "Documentation": ["doc", "docs", "documentation", "readme", "tutorial*", "typo*", "docstring*", "guide*",
                      "confusing", "example*"],
    "Deployment": ["deploy*", "docker*", "kubernetes", "k8s", "ci", "pipeline*", "release*", "helm",
                   "terraform", "production", "rollout", "container*"],
    "Testing": ["test*", "pytest", "flaky", "coverage", "assert*", "mock*", "fixture*"],
    "Dependencies": ["dependenc*", "version conflict*", "requirements", "package*", "deprecat*",
                     "incompatib*", "upgrade*"],
}


def _compile(kw):
    stem = kw.endswith("*")
    pattern = re.escape(kw.rstrip("*")) + (r"\w*" if stem else "")
    return re.compile(rf"\b{pattern}\b", re.I)


_PATTERNS = {t: [(kw, _compile(kw)) for kw in kws] for t, kws in TOPIC_KEYWORDS.items()}

TITLE_WEIGHT = 3


def detect_topic(title, body=""):
    """Return (topic, matched_keywords). Title matches count 3x."""
    best_topic, best_score, best_kw = "Other", 0, []
    for topic, pats in _PATTERNS.items():
        score, hits = 0, []
        for kw, rx in pats:
            t = len(rx.findall(title or ""))
            b = len(rx.findall(body or ""))
            if t or b:
                score += TITLE_WEIGHT * t + b
                hits.append(kw.rstrip("*"))
        if score > best_score:
            best_topic, best_score, best_kw = topic, score, hits
    return best_topic, best_kw

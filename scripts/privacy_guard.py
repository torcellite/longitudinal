#!/usr/bin/env python3
"""Repository privacy and hygiene guard for torcellite/longitudinal.

Verifies that no real personal data, private spreadsheet URLs, private keys,
personal email addresses, or accidentally committed large binary artifacts
exist in the repository tree.
"""

from __future__ import annotations

import pathlib
import re
import sys

MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    "models",
    "checkpoints",
}

FORBIDDEN_PATHS = (
    "data/private/",
)

FORBIDDEN_EXTENSIONS = {
    ".pem",
    ".key",
    ".gguf",
    ".safetensors",
    ".pt",
    ".pth",
    ".onnx",
    ".duckdb",
}

ALLOWED_EMAIL_DOMAINS = (
    "example.com",
    "example.org",
    "users.noreply.github.com",
    "noreply.github.com",
)

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})")

PRIVATE_PATTERNS = [
    ("Private Google Sheets URL", re.compile(r"docs\.google\.com/spreadsheets/d/[A-Za-z0-9_-]{20,}")),
    ("Private Google Docs URL", re.compile(r"docs\.google\.com/document/d/[A-Za-z0-9_-]{20,}")),
    ("Private Key Material", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("GitHub Token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b")),
]


def scan_repo(root: pathlib.Path) -> list[str]:
    violations: list[str] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS for part in rel_parts):
            continue
        rel = path.relative_to(root).as_posix()

        for forbidden_prefix in FORBIDDEN_PATHS:
            if rel.startswith(forbidden_prefix):
                violations.append(f"{rel}: forbidden private data path")

        if path.suffix.lower() in FORBIDDEN_EXTENSIONS:
            violations.append(f"{rel}: forbidden binary/secret extension ({path.suffix})")

        size = path.stat().st_size
        if size > MAX_FILE_BYTES:
            violations.append(f"{rel}: exceeds max size ({size} bytes > {MAX_FILE_BYTES})")
            continue

        # Skip scanning self regex definitions for false positives on pattern strings
        if rel == "scripts/privacy_guard.py":
            continue

        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        for label, pattern in PRIVATE_PATTERNS:
            if pattern.search(text):
                violations.append(f"{rel}: matched forbidden pattern ({label})")

        for match in EMAIL_RE.finditer(text):
            domain = match.group(1).lower()
            if not any(domain == d or domain.endswith("." + d) for d in ALLOWED_EMAIL_DOMAINS):
                violations.append(f"{rel}: non-synthetic email domain found ({domain})")

    return violations


def main() -> int:
    target = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(".")
    violations = scan_repo(target.resolve())
    if violations:
        print("Privacy guard FAILED:")
        for v in violations:
            print(f"  - {v}")
        return 1
    print(f"Privacy guard PASSED ({target.resolve()})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

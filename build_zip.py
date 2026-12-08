"""Builds the submission zip (Person B).   Usage:  python build_zip.py [output.zip]

* copies only the files we want to hand in (no __pycache__, .git, results caches, notes)
* REFUSES to build the zip if anything that looks like an API key is found in a file
"""
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
TOP = "CP468-Project-G11"
SKIP_DIRS = {"__pycache__", ".git", ".pytest_cache", ".venv", "venv", "env", "node_modules", "docs"}
SKIP_FILES = {".DS_Store", ".env", "README.md",                           # README.txt replaces README.md
              "README_TEAM.md", "JESH_PART_CONTEXT.md", "PROJECT_OUTLINE.md"}   # team notes
SKIP_SUFFIXES = (".pyc", ".zip")
SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z_\-]{30,}"),                          # Google / Gemini keys
    re.compile(r"sk-[A-Za-z0-9_\-]{20,}"),                           # OpenAI / OpenRouter style keys
    re.compile(r"(?i)(api[_-]?key|secret|token)\s*[:=]\s*[\"'][^\"'\s]{12,}[\"']"),
]


def collect():
    files = []
    for folder, dirs, names in os.walk(ROOT):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        for name in sorted(names):
            if name in SKIP_FILES or name.endswith(SKIP_SUFFIXES) or name.startswith(".env"):
                continue
            files.append(os.path.join(folder, name))
    return files


def find_secrets(files):
    hits = []
    for path in files:
        try:
            text = open(path, encoding="utf-8").read()
        except (UnicodeDecodeError, OSError):
            continue                                                   # binary files (e.g. png charts)
        for line_no, line in enumerate(text.splitlines(), 1):
            if any(p.search(line) for p in SECRET_PATTERNS):
                hits.append(f"{os.path.relpath(path, ROOT)}:{line_no}")
    return hits


def main():
    out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, TOP + ".zip"))
    files = collect()
    hits = find_secrets(files)
    if hits:
        raise SystemExit("Possible API key found, zip NOT built. Check:\n  " + "\n  ".join(hits))
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for path in files:
            z.write(path, os.path.join(TOP, os.path.relpath(path, ROOT)))
    print(f"Built {out} with {len(files)} files. No API keys found.")


if __name__ == "__main__":
    main()

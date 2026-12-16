#!/usr/bin/env python3
"""Fail when private names or personal data appear in this public repo.

Usage: check_private_names.py              check all tracked files
       check_private_names.py --add NAME   add a name to the list

private-names.txt holds SHA-256 hashes, so the list does not publish the names.
A name is one word, or words joined by "-", and the match is case-sensitive.

It also fails on personal data that needs no list:
  - a home-folder path that names a person: /Users/<name>/, /home/<name>/, C:\\Users\\<name>\\
  - a Claude project-folder name made from one: -Users-<name>-code-...
  - an email address, apart from placeholders (you@example.com) and no-reply addresses

Use a placeholder instead: /Users/you/, -Users-you-code-shop, you@example.com.
CHANGELOG.md is history, so it is not checked.
"""
import hashlib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIST = Path(__file__).resolve().parent / "private-names.txt"
WORD = re.compile(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*")

PLACEHOLDERS = {"you", "me", "user", "username", "name", "yourname", "your-name", "runner", "shared"}
HOME_PATH = re.compile(r"(?:/(?:Users|home)/|[A-Za-z]:\\Users\\)([A-Za-z][\w.-]*)")
PROJECT_DIR = re.compile(r"-Users-([A-Za-z][A-Za-z0-9.]*)-")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")
ALLOWED_EMAIL = re.compile(
    r"(@example\.(com|org|net)$|@users\.noreply\.github\.com$|^no-?reply@|^git@"
    r"|^(you|user|name|someone|me)@)",
    re.IGNORECASE,
)


def personal_data(line):
    """Personal data in a line that no hash list is needed to spot."""
    for match in HOME_PATH.finditer(line):
        if match.group(1).lower() not in PLACEHOLDERS and not match.group(1).startswith("$"):
            yield f"home folder path: {match.group(0)}"
    for match in PROJECT_DIR.finditer(line):
        if match.group(1).lower() not in PLACEHOLDERS:
            yield f"project folder name: {match.group(0)}"
    for match in EMAIL.finditer(line):
        if not ALLOWED_EMAIL.search(match.group(0)):
            yield f"email address: {match.group(0)}"


def digest(word):
    return hashlib.sha256(word.encode()).hexdigest()


def words(line):
    for match in WORD.findall(line):
        parts = match.split("-")
        for i in range(len(parts)):
            for j in range(i + 1, len(parts) + 1):
                yield "-".join(parts[i:j])


def main(argv):
    names = set(LIST.read_text().split())
    if argv[:1] == ["--add"]:
        if len(argv) != 2 or not WORD.fullmatch(argv[1]):
            sys.exit("give one name: letters, digits and '-' only")
        LIST.write_text("\n".join(sorted(names | {digest(argv[1])})) + "\n")
        return 0
    if not names:
        sys.exit("private-names.txt is empty, so nothing was checked")
    files = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    found = 0
    for name in filter(None, files.split("\0")):
        path = ROOT / name
        if name == "CHANGELOG.md" or path.is_symlink() or not path.is_file():
            continue
        lines = [(0, name)] + list(enumerate(path.read_text(errors="ignore").splitlines(), 1))
        for number, line in lines:
            for word in sorted({w for w in words(line) if digest(w) in names}):
                print(f"{name}:{number}: private name: {word}")
                found += 1
            for problem in personal_data(line):
                print(f"{name}:{number}: {problem}")
                found += 1
    print(f"{found} private names or personal data found")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

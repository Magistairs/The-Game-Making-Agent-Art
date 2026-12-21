"""Finds the image written by an agy run and copies it into the project.

Usage:
  python fetch_image.py --print-now
  python fetch_image.py --since <ISO time or epoch seconds> <destination without extension> [--newest] [--brain <folder>]

Exit codes: 0 image copied; 1 none or several images; 3 capacity error (503, retry later);
4 quota exhausted; 5 other agy error. Codes 3 to 5 print agy's error line.
"""
import argparse
from datetime import datetime, timezone
import math
from pathlib import Path
import re
import shutil
import sys

EXTENSIONS = {".png", ".jpg", ".jpeg"}
REFERENCE_FOLDER = ".tempmediaStorage"  # agy's copies of the reference images, not results
ERROR_PATTERN = re.compile(r'"status"\s*:\s*"ERROR"\s*,\s*"error"\s*:\s*"((?:[^"\\]|\\.)*)"')
EMAIL_PATTERN = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
QUOTA_PATTERN = re.compile(r"resource_?exhausted|quota|\b429\b")
CAPACITY_PATTERN = re.compile(r"\b503\b|unavailable|no capacity")
EXIT_CAPACITY, EXIT_QUOTA, EXIT_OTHER = 3, 4, 5
ADVICE = {
    EXIT_CAPACITY: "Capacity error: no image was made and no quota was used. Retry later.",
    EXIT_QUOTA: "Quota exhausted: stop and report tool-quota.",
    EXIT_OTHER: "Other agy error: stop and report it.",
}


def default_brain():
    return Path.home() / ".gemini" / "antigravity-cli" / "brain"


def parse_since(text):
    try:
        value = float(text)
    except ValueError:
        value = None
    if value is not None:
        if math.isfinite(value):
            return value
        raise argparse.ArgumentTypeError(f"invalid time: {text!r}")
    normalized = f"{text[:-1]}+00:00" if text.endswith(("Z", "z")) else text
    try:
        return datetime.fromisoformat(normalized).timestamp()
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            f"invalid time: {text!r} (expected ISO 8601 or epoch seconds)"
        ) from error


def format_time(timestamp):
    return datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def find_images(brain, since):
    if not brain.exists():
        return []
    matches = []
    for path in brain.rglob("*"):
        if path.suffix.lower() not in EXTENSIONS or not path.is_file():
            continue
        if REFERENCE_FOLDER in path.relative_to(brain).parts:
            continue
        try:
            mtime = path.stat().st_mtime
        except FileNotFoundError:
            continue
        if mtime >= since:
            matches.append((mtime, path))
    matches.sort(key=lambda item: (item[0], str(item[1])))
    return matches


def find_errors(brain, since):
    """Error reasons agy recorded in files written since `since`, one line each, without account detail."""
    if not brain.exists():
        return []
    errors = []
    for path in sorted(brain.rglob("*")):
        try:
            if not path.is_file() or path.stat().st_mtime < since:
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for match in ERROR_PATTERN.finditer(text):
            line = EMAIL_PATTERN.sub("<account>", " ".join(match.group(1).split()))
            if line not in errors:
                errors.append(line)
    return errors


def classify(errors):
    """Exit code for the error lines: quota beats capacity beats other."""
    text = " ".join(errors).lower()
    if QUOTA_PATTERN.search(text):
        return EXIT_QUOTA
    if CAPACITY_PATTERN.search(text):
        return EXIT_CAPACITY
    return EXIT_OTHER


def main(since, destination, brain, newest):
    matches = find_images(brain, since)
    if not matches:
        print(f"agy wrote no image since {format_time(since)}", file=sys.stderr)
        errors = find_errors(brain, since)
        if not errors:
            return 1
        for line in errors:
            print(f"agy error: {line}", file=sys.stderr)
        code = classify(errors)
        print(ADVICE[code], file=sys.stderr)
        return code
    if len(matches) > 1 and not newest:
        print(
            f"Multiple images found since {format_time(since)}; pass --newest only when no other run was active:",
            file=sys.stderr,
        )
        for mtime, path in matches:
            print(f"{format_time(mtime)}  {path}", file=sys.stderr)
        return 1
    source = matches[-1][1]
    target = Path(f"{destination}{source.suffix}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    print(target)
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("destination", nargs="?", help="destination path without extension")
    parser.add_argument("--since", type=parse_since, help="ISO 8601 time or epoch seconds")
    parser.add_argument("--brain", type=Path, help="override the agy brain folder")
    parser.add_argument(
        "--newest",
        action="store_true",
        help="take the most recent image when several match (use only when no other run was active)",
    )
    parser.add_argument("--print-now", action="store_true", help="print the current UTC time for --since and exit")
    arguments = parser.parse_args()
    if arguments.print_now:
        print(format_time(datetime.now(timezone.utc).timestamp()))
        sys.exit(0)
    if arguments.since is None or arguments.destination is None:
        parser.error("--since and destination are required unless --print-now is used")
    sys.exit(main(arguments.since, arguments.destination, arguments.brain or default_brain(), arguments.newest))

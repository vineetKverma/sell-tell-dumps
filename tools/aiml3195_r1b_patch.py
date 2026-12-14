"""AIML-3195: the startup log line gets a sha256 per kind. main.py was merged
with development on dev, so only these lines change, in place, keeping its
line endings.

    uv run python <this file> <sell-n-tell folder>
"""

import sys
from pathlib import Path

REL = "app/main.py"
EDITS = [
    ("    from app.extraction.reference import load_at_startup  # noqa: PLC0415\n",
     "    from app.extraction.reference import (  # noqa: PLC0415\n"
     "        load_at_startup,\n"
     "        loaded_line,\n"
     "    )\n"),
    ("    logger.info(\n"
     '        "Reference data loaded: %s",\n'
     '        ", ".join(f"{k} {v}" for k, v in reference.versions.items()),\n'
     "    )\n",
     '    logger.info("Reference data loaded: %s", loaded_line(reference))\n'),
]


def main(root: Path) -> None:
    path = root / REL
    raw = path.read_bytes()
    crlf = b"\r\n" in raw
    text = raw.decode("utf-8").replace("\r\n", "\n")
    for old, new in EDITS:
        if text.count(old) != 1:
            sys.exit(f"STOP: {REL}: expected 1 of {old[:50]!r}, found {text.count(old)}; nothing written")
        text = text.replace(old, new)
    path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
    print(f"patched {REL} ({'CRLF' if crlf else 'LF'})")


if __name__ == "__main__":
    main(Path(sys.argv[1]))

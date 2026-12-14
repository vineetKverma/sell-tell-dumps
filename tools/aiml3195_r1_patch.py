"""AIML-3195 review round 1: the two files merged with development on dev
get only this round's lines, in place, keeping their line endings.

    uv run python <this file> <sell-n-tell folder>
"""

import sys
from pathlib import Path

VERSIONS_LINE = ('                versions={"campaigns": "v1", "catalog": "v1", "event_types": "v1", '
                 '"dispositions": "v1"},\n')
EVENT_TYPES_LINE = """                event_types=EventTypes(("Meeting",), '- Event type: "Meeting".'),\n"""

EDITS = {
    "app/voice_notes_agent/resilience.py": [
        ("    event_types: Any,\n    model: str = ",
         "    event_types: Any,\n    versions: dict[str, str],\n    model: str = ", 1),
        ("    dispositions: dict[int, str] | None = None,\n    versions: dict[str, str] | None = None,\n",
         "    dispositions: dict[int, str] | None = None,\n", 1),
        ("    from the reference data loaded at startup, ``versions`` its version ids\n"
         "    (app.extraction.reference, AIML-3195).\"\"\"",
         "    from the reference data loaded at startup, ``versions`` its version ids,\n"
         "    required so no record goes out without them (app.extraction.reference,\n"
         "    AIML-3195).\"\"\"", 1),
    ],
    "evals/extract_eval/run.py": [
        ("             versions: dict[str, str] | None = None) -> list[dict]:\n",
         "             versions: dict[str, str]) -> list[dict]:\n", 1),
        ('                   "reference": reference.versions, "reference_store": args.reference,\n',
         '                   "reference": reference.versions, "reference_store": args.reference,\n'
         "                   # a local folder's v1 can hold anything: the bytes read, per kind\n"
         '                   "reference_sha256": reference.digests,\n', 1),
        ('            card += "\\nReference data: " + ", ".join(f"{k} {v}" for k, v in '
         'summary["reference"].items()) + "\\n"\n',
         '            digests = summary.get("reference_sha256") or {}\n'
         '            card += "\\nReference data: " + ", ".join(\n'
         '                f"{k} {v}" + (f" (sha256 {digests[k][:8]})" if k in digests else "")\n'
         '                for k, v in summary["reference"].items()) + "\\n"\n', 1),
    ],
    "tests/test_aiml_3013_resilience.py": [
        (EVENT_TYPES_LINE, EVENT_TYPES_LINE + VERSIONS_LINE, 2),
    ],
}


def main(root: Path) -> None:
    out = {}
    for rel, edits in EDITS.items():     # every edit is checked before any file is written
        raw = (root / rel).read_bytes()
        crlf = b"\r\n" in raw
        text = raw.decode("utf-8").replace("\r\n", "\n")
        for old, new, count in edits:
            if text.count(old) != count:
                sys.exit(f"STOP: {rel}: expected {count} of {old[:50]!r}, found {text.count(old)}; nothing written")
            text = text.replace(old, new)
        out[rel] = (text.replace("\n", "\r\n") if crlf else text, crlf)
    for rel, (text, crlf) in out.items():
        (root / rel).write_bytes(text.encode("utf-8"))
        print(f"patched {rel} ({'CRLF' if crlf else 'LF'})")


if __name__ == "__main__":
    main(Path(sys.argv[1]))

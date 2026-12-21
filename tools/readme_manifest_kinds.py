"""Adds one paragraph to evals/README.md's reference-data section: a manifest
kind this version does not read does not stop it. Refuses to run unless the
sentence it follows appears exactly once and the new one is not there yet.

    cd <repo>
    uv run python C:/tmp/readme_manifest_kinds.py
"""

from pathlib import Path

README = Path("evals/README.md")
AFTER = "app/voice_notes_agent/resources/dispositions.yaml`).\n"
NEW = ("\nA kind in `manifest.json` that this version does not read (one a newer\n"
       "image added) does not stop it: the startup log and `check` name it, and\n"
       "`upload` and `set-version` keep it in the manifest. So a new kind goes\n"
       "out data first, the image that reads it second.\n")

raw = README.read_bytes()
crlf = b"\r\n" in raw
text = raw.decode("utf-8").replace("\r\n", "\n")
if NEW.strip() in text:
    raise SystemExit("already there; nothing changed")
if text.count(AFTER) != 1:
    raise SystemExit(f"expected the sentence once, found it {text.count(AFTER)} times; nothing changed")
text = text.replace(AFTER, AFTER + NEW)
README.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode("utf-8"))
print("README: one paragraph added")

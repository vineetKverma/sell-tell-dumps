"""The disposition codes extract() may give a discussed topic (AIML-3004).

Read from the agent's own registry (resources/dispositions.yaml), so both
choose from the same list with the same cues: codes 1-10 plus 99, "outcome
not covered".

The file is read here, not through ``voice_notes_agent.notes_workflow``, on
purpose: importing anything from that package builds the live agent and logs
in, which extract() and its eval must not need. A test holds the two readers
of this file to the same codes and labels. The copy in the reference bucket
(AIML-3195) is uploaded separately; ``python -m app.extraction.reference
check`` reports when it differs from this file.
"""

from __future__ import annotations

from pathlib import Path

import yaml

DISPOSITIONS = Path(__file__).parents[1] / "voice_notes_agent" / "resources" / "dispositions.yaml"


def parse_dispositions(text: str) -> dict[int, str]:
    """{code: "label (e.g. cue; cue)"} for every code in the registry, 99 last."""
    data = yaml.safe_load(text)
    if not isinstance(data, dict) or not isinstance(data.get("dispositions"), list) \
            or not isinstance(data.get("not_covered"), dict):
        raise ValueError("expected a 'dispositions' list and a 'not_covered' entry")
    out = {}
    for rule in [*data["dispositions"], data["not_covered"]]:
        code = rule.get("code") if isinstance(rule, dict) else None
        label = rule.get("label") if isinstance(rule, dict) else None
        # type() is int: true is a bool and 1.9 a float, and int() would quietly make both 1
        if type(code) is not int or code < 0 or not isinstance(label, str) or not label.strip():
            raise ValueError(f"an entry needs a whole-number code of 0 or more and a label: {rule!r}"[:200])
        if code in out:
            raise ValueError(f"code {code} is listed twice")
        cues = rule.get("mapping_keywords") or []
        if not (isinstance(cues, list) and all(isinstance(c, str) and c.strip() for c in cues)):
            raise ValueError(f"code {code}: mapping_keywords must be a list of text")
        cues = "; ".join(cues)
        label = label.strip()
        out[code] = label + (f" (e.g. {cues})" if cues else "")
    return out


def load_dispositions(path: Path = DISPOSITIONS) -> dict[int, str]:
    return parse_dispositions(path.read_text(encoding="utf-8"))

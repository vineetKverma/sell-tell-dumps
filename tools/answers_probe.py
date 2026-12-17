"""The business's answers in extract()'s prompt (AIML-3338), on made-up notes
-- no golden data. Model calls: run on dev.

    cd <repo>/sell-n-tell
    uv run python C:/tmp/answers_probe.py --model gemini-3.8-flash [--repeats 3]

The catalog, codes and event types come from the reference data, as the app
reads them: --reference gs://<bucket> or a folder, else as the eval finds it.

  answer 7   the owners chose another brand            -> discussed, code 5
  control 7  the product fails a stated guideline      -> discussed, code 7
  answer 8   other models of the same kind, the usual
             one unavailable                           -> discussed
  control 8  a different product range only            -> not discussed
  contract   a quote, then under contract elsewhere     -> discussed, code 4
  refused    a quote refused with no reason             -> discussed, code 3
  pricing    a quote refused as too expensive           -> discussed, code 8
  earlier    an order placed last week                  -> discussed, code 10, no U-04
  contacts   two people met, one named but out          -> U-01 the two met, one item each

The golden key has no contract and no refused quote, so these come from here.

Prints one line per note and repeat (status, code), then the count as
expected. The golden key has one code-7 topic (the one answer 7 changes), so
the control cannot come from it.
"""

import argparse
import os
import sys

sys.path.insert(0, os.getcwd())

from app.extraction.catalog import fields_for  # noqa: E402
from app.extraction.extract import extract  # noqa: E402
from app.extraction.reference import load_reference, open_store  # noqa: E402
from evals.extract_eval.run import REFERENCE, _client  # noqa: E402

FURNITURE, DRYERS = "Lobby Seating Refresh", "Hand Dryer Upgrade"
OFFICE = "Met the purchasing lead at the medical office. Showed the new lobby seating line and gave her a quote. "


def _no_u04(fields: dict) -> bool:
    return fields.get("U-04") is None


def _two_met(fields: dict) -> bool:
    items = [i.split("|")[0].strip() for i in (fields.get("U-01") or "").split(";")]
    return sorted(items) == ["Priya", "Tomas"]


# (name, topic, (status, code or None for any), note, field check or None)
NOTES = [
    ("answer 7", FURNITURE, ("discussed", 5),
     "Met the front office manager at the airport hotel. Showed the new lobby seating line. "
     "She said the owners have picked another furniture maker for all of their properties, "
     "so they will not take ours."),
    ("control 7", FURNITURE, ("discussed", 7),
     "Met the front office manager at the airport hotel. Showed the new lobby seating line. "
     "She said the fabric fails the flame-rating standard in their property guidelines, "
     "so it cannot be approved."),
    ("answer 8", DRYERS, ("discussed", None),
     "Met the facilities lead at the clinic. The hand dryer model they use is out of stock "
     "for months, so we went through two other hand dryer models we carry and he liked the "
     "quieter one."),
    ("control 8", DRYERS, ("not_discussed", None),
     "Met the facilities lead at the clinic. We only talked about restocking floor wax and "
     "mop heads for the east wing."),
    ("contract", FURNITURE, ("discussed", 4),
     OFFICE + "She said they are under contract with another furniture supplier until next year."),
    ("refused", FURNITURE, ("discussed", 3), OFFICE + "She said no thanks."),
    ("pricing", FURNITURE, ("discussed", 8), OFFICE + "She said no, it is too expensive for them."),
    ("earlier", DRYERS, ("discussed", 10),
     "Met the facilities lead at the clinic and talked about the quieter hand dryer model. He placed "
     "an order for twelve of them last week, so they are set for now."),
    ("contacts", DRYERS, ("discussed", None),
     "Met Priya and Tomas at the clinic and went over the new hand dryer models. Wen was out today."),
]
CHECKS = {"earlier": _no_u04, "contacts": _two_met}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--model", required=True)
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--location", default="global")
    ap.add_argument("--reference", default=REFERENCE, help="gs://<bucket> or a folder")
    args = ap.parse_args()
    if not args.reference:
        ap.error("pass --reference gs://<bucket> or set SELLNTELL_REFERENCE_BUCKET")
    ref = load_reference(open_store(args.reference))
    print(f"reference: {ref.versions}")
    client, fields = _client(args.location), fields_for(ref.catalog, "HL")
    ok = n = 0
    for name, topic, (status, code), note in NOTES:
        for r in range(1, args.repeats + 1):
            res = extract(note, [topic], "HL", fields, client=client, model=args.model,
                          event_types=ref.event_types, versions=ref.versions, dispositions=ref.dispositions)
            got = next((t for t in (res.record or {}).get("topics", []) if t.get("topic") == topic), {})
            g_status, g_code = got.get("status"), got.get("disposition_code")
            captured = (res.record or {}).get("must_capture") or {}
            check = CHECKS.get(name)
            right = (g_status == status and (code is None or g_code == code)
                     and (check is None or check(captured)))
            ok, n = ok + right, n + 1
            shown = f"  U-01={captured.get('U-01')!r}  U-04={captured.get('U-04')!r}" if check else ""
            print(f"{name:10} r{r}  {g_status or res.error_kind or 'no record'}  code={g_code}{shown}  "
                  f"{'ok' if right else 'MISS'}")
    print(f"{ok}/{n} as expected")
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())

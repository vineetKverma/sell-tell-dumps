"""The business's answers 7 and 8 in extract()'s prompt (AIML-3338), each with
a control, on four made-up notes -- no golden data. Model calls: run on dev.

    cd <repo>/sell-n-tell
    uv run python C:/tmp/answers_probe.py --model gemini-3.8-flash [--repeats 3]

The catalog, codes and event types come from the reference data, as the app
reads them: --reference gs://<bucket> or a folder, else as the eval finds it.

  answer 7   the owners chose another brand            -> discussed, code 5
  control 7  the product fails a stated guideline      -> discussed, code 7
  answer 8   other models of the same kind, the usual
             one unavailable                           -> discussed
  control 8  a different product range only            -> not discussed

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
]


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
            right = g_status == status and (code is None or g_code == code)
            ok, n = ok + right, n + 1
            print(f"{name:10} r{r}  {g_status or res.error_kind or 'no record'}  code={g_code}  "
                  f"{'ok' if right else 'MISS'}")
    print(f"{ok}/{n} as expected")
    return 0 if ok == n else 1


if __name__ == "__main__":
    sys.exit(main())

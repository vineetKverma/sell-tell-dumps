"""Score extract() (AIML-2929) on the eval sets -- no live conversation.

    uv run python -m evals.extract_eval.run --model <model>                      # golden, 3 runs
    uv run python -m evals.extract_eval.run --model <model> --set golden topup synthetic
    uv run python -m evals.extract_eval.run --model <model> --repeats 1 --limit 10   # a first look

The field list, event types, disposition codes and the campaign registry
(each planned topic's short description, looked up by the account's
vertical) come from the reference data, read through the same loader as the
app (app/extraction/reference.py, AIML-3195): ``--reference gs://<bucket>``
or a local folder laid out like it; by default the bucket the app uses
(SELLNTELL_REFERENCE_BUCKET). Its version ids go in summary.json and on every
saved row.

Each note goes straight to extract(); the record is scored with the harness's
own scorer (evals/agent_eval/score.py) and the summaries with the same judge,
so the numbers compare with the agent's baseline. By default the record has
no disposition codes, so disposition is n/a and left out of the comparison.
With ``--dispositions`` (AIML-3004) each discussed topic gets a code from the
reference data's list, and disposition is scored and compared like the agent's.

A topic extract() marks ``unconfirmed`` (no sentence of the note behind it) counts
as not discussed here: in the live flow the rep would be asked, so the count
of unconfirmed topics is reported as the questions that would add.

Writes evals/runs/extract-<time>/ (git-ignored): per set a scorecard, the
scores and every raw record, plus summary.json (numbers only).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.extraction import DISCUSSED, EventTypes, extract, fields_for  # noqa: E402
from app.extraction.catalog import VERTICALS  # noqa: E402
from app.extraction.dispositions import DISPOSITIONS, parse_dispositions  # noqa: E402
from app.extraction.reference import BUCKET_ENV, ReferenceDataError, load_reference, open_store  # noqa: E402
from evals import golden_wording  # noqa: E402
from evals.agent_eval.baseline import compare as compare_to_baseline  # noqa: E402
from evals.agent_eval.baseline import load as load_baseline  # noqa: E402
from evals.agent_eval.baseline import summarise  # noqa: E402
from evals.agent_eval.cases import EVALSET, GOLDEN_DIR, dataset_sha256, load_cases, load_priorities  # noqa: E402
from evals.agent_eval.judge import DEFAULT_MODEL as JUDGE_MODEL  # noqa: E402
from evals.agent_eval.run import scorecard  # noqa: E402
from evals.agent_eval.score import aggregate, norm, score_case, variance  # noqa: E402

RUNS = ROOT / "evals" / "runs"
# The top-up and synthetic sets sit next to the golden folder (fetched from
# the eval bucket like it -- see evals/README.md).
SETS_DIR = Path(os.environ.get("SELLNTELL_EVAL_SETS") or GOLDEN_DIR.parent)
# The reference data: the bucket the app reads, unless SELLNTELL_REFERENCE
# (gs://<bucket> or a folder) or --reference says otherwise.
REFERENCE = os.environ.get("SELLNTELL_REFERENCE") or (
    f"gs://{os.environ[BUCKET_ENV].strip()}" if (os.environ.get(BUCKET_ENV) or "").strip() else None)
LABELLING_MODELS = ("gemini-3.8-flash", "gemini-3.1-pro-preview")  # built the golden set's answers
WORKERS = 8


def set_files(name: str) -> list[Path]:
    if name == "golden":
        return [EVALSET]
    pattern = {"topup": "golden_topup_v*.evalset.json", "synthetic": "golden_synthetic_v*.evalset.json"}[name]
    files = sorted((SETS_DIR / name).glob(pattern))
    if not files:
        raise SystemExit(f"No {name} set found in {SETS_DIR / name} (see evals/README.md).")
    return files


def set_cases(name: str, limit: int | None = None) -> list:
    """The set's cases from every file in its folder: the top-up comes in
    rounds of different notes (golden_topup_v1..v3), not versions of one key.
    An id in two files, or a vertical with no field list, is a data mistake,
    so the run stops before any call rather than drop, double-count or crash
    on a case part-way through."""
    cases, seen = [], {}
    for f in set_files(name):
        for c in load_cases(f, strict=(name == "golden")):
            if c.id in seen:
                raise SystemExit(f"{name}: case {c.id} is in both {seen[c.id]} and {f.name}; "
                                 "ids must be unique across the set's files")
            if c.vertical not in VERTICALS:
                raise SystemExit(f"{name}: case {c.id} has vertical {c.vertical!r} in {f.name}; "
                                 f"expected one of {', '.join(VERTICALS)}")
            seen[c.id] = f.name
            cases.append(c)
    return cases[:limit]


def key_sha256(name: str) -> str:
    """The checksum of the answer key this set was scored on."""
    sums = [dataset_sha256(f) for f in set_files(name)]
    return sums[0] if len(sums) == 1 else hashlib.sha256("\n".join(sums).encode()).hexdigest()


def reply_error(row: dict) -> bool:
    """The model answered, but not with a record (see ExtractResult.error_kind).
    Rows saved before error_kind existed are told by the error's text."""
    kind = row.get("error_kind")
    return kind == "reply" or (kind is None and str(row.get("error") or "").startswith("reply does not fit"))


def score_row(case, record: dict | None, codes: bool = False) -> dict:
    """``record`` None: the model's reply was not a record -- scored like an
    agent that never staged, every topic and stated field a miss. ``codes``:
    the run asked for disposition codes, so they are scored."""
    s = score_case(case, to_scorer_args(record))
    if not codes:
        for t in s["topics"]:      # no codes in the record: disposition is n/a, not 0
            t.pop("code_ok", None)
    return s


def to_scorer_args(record: dict | None) -> dict | None:
    """extract()'s record in the shape the scorer reads (the submit_visit_notes
    arguments). Only a confirmed ``discussed`` topic counts as discussed."""
    if record is None:
        return None
    return {"event_type": record["event_type"], "executive_summary": record["executive_summary"],
            "topics": [{"topic": t["topic"], "discussed": t["status"] == DISCUSSED,
                        "executive_summary": t["summary"],
                        **({"disposition_code": t["disposition_code"]} if "disposition_code" in t else {})}
                       for t in record["topics"]],
            "must_capture": dict(record["must_capture"])}


def _client(location: str):
    from dotenv import load_dotenv
    from google import genai
    from google.genai import types
    load_dotenv(ROOT / "app" / ".env")
    return genai.Client(vertexai=True, location=location, project=os.environ.get("GOOGLE_CLOUD_PROJECT"),
                        http_options=types.HttpOptions(timeout=120_000))


def run_once(cases, catalog, client, model: str, registry, judge, thinking=None,
             dispositions: dict[int, str] | None = None, *, event_types: EventTypes,
             versions: dict[str, str]) -> list[dict]:
    """One pass over the cases: extract, score, judge. Returns per-case rows."""
    codes = bool(dispositions)

    def one(case):
        descriptions = registry.descriptions(case.planned_topics, case.vertical) if registry else {}
        res = extract(case.note, case.planned_topics, case.vertical, fields_for(catalog, case.vertical),
                      client=client, model=model, event_types=event_types, descriptions=descriptions,
                      thinking=thinking, dispositions=dispositions, versions=versions)
        args = to_scorer_args(res.record)
        s = None       # a failed call says nothing about the model: not scored, only counted
        if args is not None:
            s = score_row(case, res.record, codes)
            verdict = judge.check(case.note, args) if judge else {}
            s["faithful"], s["unsupported"] = verdict.get("faithful"), verdict.get("unsupported")
        elif res.error_kind == "reply":    # the model's own failure: scored as a miss
            s = score_row(case, None, codes)
        return {"id": case.id, "score": s, "record": res.record, "error": res.error,
                "error_kind": res.error_kind, "codes_downgraded": res.codes_downgraded,
                # the sentence numbers and code the model gave for each failed check (not in the record)
                "rejected": res.rejected,
                # numbers the model cited that are not sentences of the note
                "ignored_lines": res.ignored_lines,
                "unconfirmed": res.unconfirmed, "off_plan_labels": res.off_plan,
                "described": sorted(descriptions), "usage": res.usage,
                "reference_versions": res.reference_versions}
    with ThreadPoolExecutor(WORKERS) as pool:
        return list(pool.map(one, cases))


PRICES = Path(__file__).with_name("prices.json")
# Same rule as the agent harness: above this share of failed calls a run is
# INVALID -- failures are not model behaviour, so it is not compared.
MAX_ERROR_RATE = 0.10
# Same limit as the agent harness: above this share of summaries the judge
# could not judge, faithfulness is shown but not compared.
MAX_UNJUDGED_RATE = 0.10


def _mean_pct(values: list) -> float | None:
    """Mean over the repeats, in percent; None when no repeat had any."""
    vals = [v * 100 for v in values if v is not None]
    return round(sum(vals) / len(vals), 2) if vals else None


def usage_summary(rows: list[dict], model: str, prices: dict) -> dict:
    """Tokens, time and (when the model's price is set in prices.json) cost of
    the extraction calls in one run. Thinking tokens are billed as output.
    Per-note figures and latency are over the calls the model answered: a
    failed call has no tokens, and its time is the timeout, not the model's."""
    use = [u for u in (r.get("usage") or {} for r in rows) if "input_tokens" in u]
    tok_in = sum(u.get("input_tokens", 0) for u in use)
    tok_out = sum(u.get("output_tokens", 0) + u.get("thinking_tokens", 0) for u in use)
    secs = sorted(u["seconds"] for u in use if "seconds" in u)
    n = len(use) or 1
    # cost_usd covers the calls the model answered (a failed call has no tokens)
    out = {"calls": len(rows), "answered_calls": len(use), "input_tokens": tok_in, "output_tokens": tok_out,
           "input_tokens_per_note": round(tok_in / n), "output_tokens_per_note": round(tok_out / n),
           "seconds_p50": secs[len(secs) // 2] if secs else None,
           "seconds_p95": secs[min(len(secs) - 1, int(len(secs) * 0.95))] if secs else None}
    price = prices.get(model) or {}
    if price.get("input_per_million") is not None and price.get("output_per_million") is not None:
        cost = tok_in / 1e6 * price["input_per_million"] + tok_out / 1e6 * price["output_per_million"]
        out.update(cost_usd=round(cost, 4), cost_per_1000_notes_usd=round(cost / n * 1000, 2),
                   price_from=price.get("from"))
        later = price.get("from_2027") or {}
        if later.get("input_per_million") is not None:
            cost_later = tok_in / 1e6 * later["input_per_million"] + tok_out / 1e6 * later["output_per_million"]
            out["cost_per_1000_notes_usd_from_2027"] = round(cost_later / n * 1000, 2)
    else:
        out["cost_usd"] = None
    return out


def disposition_detail(rows: list[dict]) -> dict:
    """What the one disposition figure hides, over every repeat's rows:

    - codes right where the key says 99 and where it says a real code, and
      what answering 99 every time would score -- 99 is the fallback, so part
      of the score can come from it;
    - of the real codes kept on the topics the key scores, how many rest on
      the same sentences as the topic's own evidence -- the code check
      passes those. One sentence can state both the topic and its outcome,
      so this is a count to read, not an error count. A real
      code on a topic the key does not score (a contested label) is counted
      apart: it cannot be judged.
    """
    def same(a: str, b: str) -> bool:
        return bool(a) and " ".join(a.casefold().split()) == " ".join(b.casefold().split())
    key_99, key_real, kept, repeated, unscored = [0, 0], [0, 0], 0, 0, 0
    for row in rows:
        scored = set()
        for t in (row.get("score") or {}).get("topics", []):
            if "code_ok" in t:
                scored.add(norm(t["topic"]))
                side = key_99 if t["expected_code"] == 99 else key_real
                side[0] += bool(t["code_ok"])
                side[1] += 1
        for t in (row.get("record") or {}).get("topics", []):
            if t.get("disposition_code") not in (None, 99):
                if norm(t["topic"]) in scored:
                    kept += 1
                    repeated += same(t.get("outcome_evidence", ""), t.get("evidence", ""))
                else:
                    unscored += 1
    total = key_99[1] + key_real[1]
    pct = lambda right, of: round(100 * right / of, 1) if of else None  # noqa: E731
    return {"key_99": {"right": key_99[0], "of": key_99[1], "pct": pct(*key_99)},
            "key_real_code": {"right": key_real[0], "of": key_real[1], "pct": pct(*key_real)},
            "always_99_pct": pct(key_99[1], total),
            "real_codes_kept": kept, "kept_on_the_topic_evidence_again": repeated,
            "real_codes_on_topics_not_scored": unscored}


def detail_line(d: dict) -> str:
    """The scorecard's sentence for ``disposition_detail``."""
    k99, real = d["key_99"], d["key_real_code"]
    return (f"\n\nDisposition by the key's code, over all repeats: {k99['right']}/{k99['of']} right where the key "
            f"says 99 ({k99['pct']}%), {real['right']}/{real['of']} where it says a real code ({real['pct']}%); "
            f"answering 99 every time would score {d['always_99_pct']}%. Of {d['real_codes_kept']} real codes "
            f"kept, {d['kept_on_the_topic_evidence_again']} rest on the same sentences as the topic's evidence"
            + (f"; {d['real_codes_on_topics_not_scored']} more are on topics the key does not score"
               if d.get("real_codes_on_topics_not_scored") else "") + ".")


def rescore_rows(cases, rows: list[dict], codes: bool = False) -> list[dict]:
    """Score saved records again against the current answer key (e.g. after a
    key correction). The judge's verdicts are kept: the summaries did not
    change. No model call. ``codes``: the run asked for disposition codes."""
    by_id = {c.id: c for c in cases}
    out = []
    for row in rows:
        case = by_id.get(row["id"])
        if case is None:
            continue
        if row.get("error") or row.get("record") is None:
            # a failed call has nothing to score; a reply that was not a record is a miss
            out.append(dict(row, score=score_row(case, None, codes) if reply_error(row) else None))
            continue
        s = score_row(case, row["record"], codes)
        old = row.get("score") or {}
        s["faithful"], s["unsupported"] = old.get("faithful"), old.get("unsupported")
        out.append(dict(row, score=s))
    return out


def _stop_on_golden_wording(sets: list[str]) -> None:
    """A golden note's wording in the prompt, scorer or tests: the run is
    INVALID (exit 2) before any call -- it would be graded on its own example."""
    if "golden" not in sets:
        return
    problem = golden_wording.preflight(set_cases("golden"))
    if problem:
        print(f"INVALID: {problem}", flush=True)
        raise SystemExit(2)


def _stop_on_other_codes(reference) -> None:
    """The outcome-code rule in extract()'s prompt gives code numbers a meaning,
    and a test holds it to the repo's dispositions.yaml. Codes in the reference
    data that differ from that file would have the rule contradict the list
    printed under it: the run is INVALID (exit 2) before any call."""
    bundled = parse_dispositions(DISPOSITIONS.read_text(encoding="utf-8"))
    ours = reference.dispositions
    differ = sorted(c for c in bundled.keys() | ours.keys() if bundled.get(c) != ours.get(c))
    if differ:
        print(f"INVALID: reference dispositions {reference.versions['dispositions']} differ from "
              f"{DISPOSITIONS.name} for codes {differ}: the outcome-code rule names codes by meaning",
              flush=True)
        raise SystemExit(2)


def _reference_and_priorities(spec: str):
    """The reference data, and the golden set's priorities that score it. A
    missing or malformed file stops the run here, naming it, before any call;
    so does a catalog whose fields or priorities differ from the golden set's,
    which would otherwise score a field as P?, a miss, or at the wrong weight."""
    if not spec:
        raise SystemExit(f"No reference data: pass --reference gs://<bucket> or a folder, or set {BUCKET_ENV}.")
    try:
        reference = load_reference(open_store(spec))
    except ReferenceDataError as exc:
        raise SystemExit(f"Reference data: {exc}") from None
    priorities = load_priorities()
    ours = {f.id: f.priority for f in reference.catalog}
    differ = sorted(i for i in ours.keys() | priorities.keys() if ours.get(i) != priorities.get(i))
    if differ:
        shown = ", ".join(f"{i} (catalog P{ours.get(i, '-')}, golden P{priorities.get(i, '-')})"
                          for i in differ[:10])
        raise SystemExit(f"Reference catalog {reference.versions['catalog']} and the golden set's "
                         f"priorities differ for {len(differ)} fields: {shown}")
    return reference, priorities


def main() -> None:
    ap = argparse.ArgumentParser(description="Score extract() on the eval sets (no live conversation).")
    ap.add_argument("--model", help="the Gemini model extract() uses (required unless --rescore)")
    ap.add_argument("--rescore", type=Path, metavar="RUN_DIR",
                    help="re-score a saved extract run against the current answer key; no model calls")
    ap.add_argument("--location", default="global")
    ap.add_argument("--set", nargs="+", default=["golden"], choices=("golden", "topup", "synthetic"))
    ap.add_argument("--repeats", type=int, default=3)
    ap.add_argument("--reference", default=REFERENCE,
                    help=f"the reference data: gs://<bucket> or a local folder (default: the {BUCKET_ENV} bucket)")
    ap.add_argument("--no-descriptions", action="store_true", help="titles only (to measure what descriptions add)")
    ap.add_argument("--limit", type=int, help="only the first N cases of each set (a first look; not comparable)")
    ap.add_argument("--allow-labelling-model", action="store_true",
                    help="run a model that labelled the golden set; its scores are marked as possibly flattering")
    ap.add_argument("--thinking", help="minimal / low / medium / high (3.x models), or a token budget "
                                       "such as 0 for off (2.5 models); default: the model's own")
    ap.add_argument("--dispositions", action="store_true",
                    help="each discussed topic also gets a disposition code from the reference data's list; "
                         "disposition is then scored and compared (AIML-3004)")
    ap.add_argument("--judge-model", default=JUDGE_MODEL,
                    help="the faithfulness judge; should differ from --model (a model judging itself flatters)")
    args = ap.parse_args()
    if args.rescore:
        out = args.rescore
        prior = json.loads((out / "summary.json").read_text(encoding="utf-8"))
        # The run's own settings come back from its summary, so the scorecard
        # header and the judge named on it stay what the run actually used.
        args.model, args.limit = prior["model"], prior.get("limit")
        args.thinking, args.location = prior.get("thinking"), prior.get("location") or args.location
        args.dispositions = bool(prior.get("dispositions"))
        args.set = [s for s in prior["sets"] if (out / f"raw_{s}_r1.jsonl").exists()]
        # Sets that cannot be re-scored (no raw files) keep their previous entry.
        summary = dict(prior, sets=dict(prior["sets"]),
                       rescored_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                       dataset_sha256=dataset_sha256(EVALSET))
        priorities, registry = load_priorities(), None
    else:
        if not args.model:
            raise SystemExit("--model is required (or --rescore RUN_DIR)")
        if args.model in LABELLING_MODELS and not args.allow_labelling_model:
            raise SystemExit(f"{args.model} labelled the golden set, so its scores may flatter it. "
                             "Pass --allow-labelling-model to run it anyway (the scorecard says so).")
        if args.judge_model == args.model:
            print(f"note: {args.model} judges its own summaries; the scorecard says so.", flush=True)
        for name in args.set:       # a missing set or a repeated id stops the run here, before any call
            set_cases(name)
        _stop_on_golden_wording(args.set)
        reference, priorities = _reference_and_priorities(args.reference)
        from evals.agent_eval.judge import Judge
        catalog = reference.catalog
        registry = None if args.no_descriptions else reference.registry
        if args.dispositions:
            _stop_on_other_codes(reference)
        dispositions = reference.dispositions if args.dispositions else None
        client, judge = _client(args.location), Judge(model=args.judge_model)
        out = RUNS / f"extract-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        out.mkdir(parents=True)
        summary = {"model": args.model, "judge_model": args.judge_model, "repeats": args.repeats,
                   "location": args.location, "thinking": args.thinking, "dispositions": args.dispositions,
                   "labelled_the_golden_set": args.model in LABELLING_MODELS,
                   "registry": None if registry is None else "campaign_topics.csv",
                   "reference": reference.versions, "reference_store": args.reference,
                   # a local folder's v1 can hold anything: the bytes read, per kind
                   "reference_sha256": reference.digests,
                   "limit": args.limit, "dataset_sha256": dataset_sha256(EVALSET),
                   "scored_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "sets": {}}

    for name in args.set:
        cases = set_cases(name, args.limit)
        if registry is not None:
            topics = [(t, c.vertical) for c in cases for t in c.planned_topics]
            summary.setdefault("described_topic_mentions", {})[name] = (
                f"{sum(registry.lookup(t, v) is not None for t, v in topics)}/{len(topics)}")
        runs, per_case, errors, unconfirmed, dropped, all_rows = [], [], 0, 0, 0, []
        downgraded = 0
        reply_errors = unjudged = judgeable = 0
        repeats = len(list(out.glob(f"raw_{name}_r*.jsonl"))) if args.rescore else args.repeats
        args.repeats = repeats
        for k in range(1, repeats + 1):
            raw_file = out / f"raw_{name}_r{k}.jsonl"
            if args.rescore:
                print(f"{name}: re-scoring run {k}/{repeats}", flush=True)
                rows = rescore_rows(cases, [json.loads(line) for line in
                                            raw_file.read_text(encoding="utf-8").splitlines() if line.strip()],
                                   args.dispositions)
            else:
                print(f"{name}: run {k}/{repeats}, {len(cases)} cases", flush=True)
                rows = run_once(cases, catalog, client, args.model, registry, judge, args.thinking,
                                dispositions, event_types=reference.event_types,
                                versions=reference.versions)
            if not args.rescore:
                # Only a fresh run writes the records. A re-score reads them and
                # leaves the file as it is: the records did not change, and
                # rewriting it would drop any row not in the set loaded now.
                raw_file.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                    encoding="utf-8")
            scores = [r["score"] for r in rows if r["score"] is not None]   # failed calls left out
            runs.append(aggregate(scores, priorities))
            per_case.append(scores)
            errors += sum(1 for r in rows if r["error"])
            reply_errors += sum(1 for r in rows if r["error"] and reply_error(r))
            judgeable += sum(1 for r in rows if r.get("record") is not None)
            unjudged += sum(1 for r in rows if r.get("record") is not None
                            and (r["score"] or {}).get("faithful") is None)
            unconfirmed += sum(len(r["unconfirmed"]) for r in rows)
            dropped += sum(len(r["off_plan_labels"]) for r in rows)
            downgraded += sum(len(r.get("codes_downgraded") or []) for r in rows)
            all_rows += rows
        meta = {"evalset": ", ".join(f.name for f in set_files(name)), "cases": len(cases),
                "judge": summary.get("judge_model", JUDGE_MODEL)}
        usage = usage_summary(all_rows, args.model,
                              json.loads(PRICES.read_text(encoding="utf-8")) if PRICES.exists() else {})
        runs = [r for r in runs if r]              # a repeat where every call failed has nothing to roll up
        per_case = [p for p in per_case if p]
        title = f"extract() on {name} -- {args.model}"
        card = (scorecard(title, runs, per_case, meta) if runs else
                f"# Eval scorecard: {title}\n\n## Overall\n\nNo call succeeded.\n\n## Must-capture fields\n")
        if summary.get("reference"):     # the reference data's versions this run used (AIML-3195)
            digests = summary.get("reference_sha256") or {}
            card += "\nReference data: " + ", ".join(
                f"{k} {v}" + (f" (sha256 {digests[k][:8]})" if k in digests else "")
                for k, v in summary["reference"].items()) + "\n"
        skip = [] if args.dispositions else ["disposition"]
        if unjudged > MAX_UNJUDGED_RATE * judgeable:
            skip.append("faithfulness")
        entry = {"cases": len(cases), "key_sha256": key_sha256(name), "schema_or_call_errors": errors,
                 # of those, replies that were not a record: scored as misses, the
                 # rest (failed calls) are left out of the scores
                 "reply_errors": reply_errors,
                 # summaries the judge could not judge: left out of faithfulness
                 "unjudged_summaries": unjudged,
                 # labels the model returned that match no planned topic -- should
                 # be 0 now the schema allows only the planned labels
                 "dropped_topic_labels": dropped,
                 "unconfirmed_topics_per_run": round(unconfirmed / args.repeats, 1),
                 # codes set to 99 because no sentence of the note with enough words was cited for them
                 **({"codes_downgraded_per_run": round(downgraded / args.repeats, 1),
                     "disposition_detail": disposition_detail(all_rows)} if args.dispositions else {}),
                 "usage": usage, "scores": summarise(runs) if runs else {},
                 # recall counts any filled field; this is how many of those match the key
                 "value_accuracy": {p: _mean_pct([(r["all"]["fields"].get(p) or {}).get("value_accuracy")
                                                  for r in runs]) for p in ("P1", "all")},
                 "spread": variance(runs) if runs else {}}
        calls, failed = len(cases) * args.repeats, errors - reply_errors
        if failed > MAX_ERROR_RATE * calls:
            # Failed calls are left out of the scores, so the means would rest on
            # too few cases to say anything about the model: not compared.
            first = next((r["error"] for r in all_rows if r["error"] and not reply_error(r)), "")
            entry["invalid"] = f"{failed} of {calls} calls failed (limit {MAX_ERROR_RATE:.0%}); first: {first[:200]}"
            entry["comparison"] = [f"**INVALID -- not compared.** {entry['invalid']}"]
            print(f"INVALID: {entry['invalid']}", flush=True)
        elif name == "golden" and args.limit:
            entry["comparison"] = [f"not compared: --limit {args.limit} scores a subset"]
        elif name == "golden":
            ref = load_baseline()
            if ref is None:
                entry["comparison"] = ["no committed baseline"]
            elif ref.get("dataset_sha256") != dataset_sha256(EVALSET):
                entry["comparison"] = ["the golden set differs from the baseline's; re-score the baseline first"]
            else:
                entry["comparison"], _ = compare_to_baseline(runs, ref, "full", skip=skip)
        if "comparison" in entry:
            card = card.replace("## Must-capture fields", "\n".join(entry["comparison"]) + "\n\n## Must-capture fields", 1)
        card = card.replace("## Overall", f"Model: `{args.model}`"
                            f"{f' (thinking: {args.thinking})' if getattr(args, 'thinking', None) else ''}. "
                            f"Schema or call errors: {errors} "
                            f"(across {args.repeats} runs; {reply_errors} were replies that were not a "
                            f"record, scored as misses). Summaries not judged: {unjudged} of {judgeable}"
                            f"{' -- faithfulness not compared' if 'faithfulness' in skip else ''}. "
                            f"Dropped topic labels: {dropped}"
                            f"{' -- CHECK: these planned topics scored as not discussed' if dropped else ''}. "
                            f"Unconfirmed topics (questions the live flow "
                            f"would ask): {entry['unconfirmed_topics_per_run']} per run."
                            + (f" Disposition codes set to 99 for want of the rep's words: "
                               f"{entry['codes_downgraded_per_run']} per run." if args.dispositions else "")
                            + (detail_line(entry["disposition_detail"]) if args.dispositions else "")
                            + "\n\n"
                            f"Cost: {usage['input_tokens_per_note']} input + {usage['output_tokens_per_note']} "
                            f"output tokens per note, {usage['seconds_p50']} s median / {usage['seconds_p95']} s p95 "
                            f"per call; " + (f"${usage['cost_usd']} for {usage['answered_calls']} answered calls, "
                                             f"${usage['cost_per_1000_notes_usd']} per 1,000 notes"
                                             + (f" (${usage['cost_per_1000_notes_usd_from_2027']} from 2027)"
                                                if "cost_per_1000_notes_usd_from_2027" in usage else "")
                                             if usage["cost_usd"] is not None
                                             else f"price for {args.model} not set in evals/extract_eval/prices.json")
                            + ".\n\n"
                            + (f"**Caution: `{args.model}` helped label the golden set; its scores may be "
                               "flattering.**\n\n" if args.model in LABELLING_MODELS else "")
                            + (f"Note: faithfulness was judged by `{args.model}` itself.\n\n"
                               if summary.get("judge_model") == args.model else "")
                            + "## Overall", 1)
        (out / f"scorecard_{name}.md").write_text(card, encoding="utf-8")
        (out / f"scores_{name}.json").write_text(json.dumps({"meta": meta, "runs": runs, "cases": per_case},
                                                            indent=1, default=str) + "\n", encoding="utf-8")
        summary["sets"][name] = entry
        # After every set, so a finished set can be read (compare, --rescore)
        # even if a later one stops the run.
        (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str) + "\n", encoding="utf-8")
        print(card.split("## Failures")[0])

    print(f"written: {out}")


if __name__ == "__main__":
    main()

"""Quick subset, committed baseline and regression verdicts. No model, no network."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

_ROOT = str(Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from evals.agent_eval import baseline as bl  # noqa: E402
from evals.agent_eval.cases import EVALSET, Case, dataset_sha256, quick_subset  # noqa: E402

needs_data = pytest.mark.skipif(not EVALSET.exists(), reason="golden eval data not present")


def _case(cid, vertical):
    return Case(id=cid, vertical=vertical, note="n", planned_topics=["t"], event_type="Meeting",
                topics=[], fields={})


def test_quick_subset_is_fixed_and_balanced():
    cases = [_case(f"{v}-{i:03d}", v) for v in ("MH", "HL") for i in (5, 1, 3, 2, 4)]
    picked = quick_subset(cases)
    assert [c.id for c in picked] == ["HL-001", "HL-002", "HL-003", "MH-001", "MH-002", "MH-003"]
    assert quick_subset(list(reversed(cases))) == picked  # order of input does not matter


@needs_data
def test_quick_subset_of_the_golden_set_is_18_cases():
    from evals.agent_eval.cases import load_cases
    picked = quick_subset(load_cases())
    assert len(picked) == 18 and {c.vertical for c in picked} == {"MH", "HS", "HL", "IS", "TR", "IN"}


def _rollup(event, topic, faith, recall, fab):
    acc = lambda r: {"rate": r, "ok": 0, "n": 1000}  # noqa: E731  (many items: no one-item floor)
    return {"all": {"event_type": acc(event), "topic_status": acc(topic), "disposition": acc(None),
                    "faithfulness": acc(faith),
                    "fields": {"all": {"recall": recall, "fabrication": fab}, "P1": {"recall": recall}}}}


BASE = {"source_run": "baseline", "full": bl.summarise([_rollup(0.60, 0.49, 0.22, 0.0, 0.0)] * 3)}


def test_baseline_summary_holds_numbers_only():
    s = BASE["full"]
    assert s["event_type"] == {"mean": 60.0, "min": 60.0, "max": 60.0, "stdev": 0.0, "runs": 3,
                               "higher_is_better": True, "items": 1000}
    assert "disposition" not in s  # no rate -> not reported, never 0
    text = json.dumps(BASE)
    assert "HL-" not in text and "note" not in text


def test_small_moves_are_noise_and_big_drops_are_regressions():
    same = [_rollup(0.62, 0.47, 0.24, 0.0, 0.0)]
    lines, regressed = bl.compare(same, BASE, "full")
    assert regressed == [] and any("within noise" in l for l in lines)

    worse = [_rollup(0.50, 0.49, 0.22, 0.0, 0.0)]
    _, regressed = bl.compare(worse, BASE, "full")
    assert regressed == ["event_type"]


def test_more_invented_values_is_a_regression_fewer_is_not():
    _, regressed = bl.compare([_rollup(0.60, 0.49, 0.22, 0.30, 0.10)], BASE, "full")
    assert regressed == ["field_invented_rate"]          # invented rate rose 10 points
    _, regressed = bl.compare([_rollup(0.60, 0.70, 0.22, 0.30, 0.0)], BASE, "full")
    assert regressed == []                               # improvements never fail


def test_threshold_follows_the_measured_noise():
    noisy = {"source_run": "b", "full": bl.summarise(
        [_rollup(e, 0.49, 0.22, 0.0, 0.0) for e in (0.50, 0.60, 0.70)])}   # stdev 10 points
    assert bl.threshold_for(noisy["full"]["event_type"]) == pytest.approx(30.0)
    _, regressed = bl.compare([_rollup(0.45, 0.49, 0.22, 0.0, 0.0)], noisy, "full")
    assert regressed == []                    # 15 points down, but within 3 x stdev
    assert bl.threshold_for(BASE["full"]["event_type"]) == 5.0  # never below 5 points


def test_skipped_metrics_are_shown_but_never_fail():
    lines, regressed = bl.compare([_rollup(0.60, 0.49, 0.0, 0.0, 0.0)], BASE, "full", skip=["faithfulness"])
    assert regressed == [] and any("not judged" in l for l in lines)


FAKE_HASH = "golden-set-checksum"


@pytest.fixture(autouse=True)
def _no_golden_file_needed(monkeypatch):
    # final_scores checksums the golden set; these tests are about verdicts, so
    # they use a fixed checksum and run with or without the data (e.g. in CI).
    from evals.agent_eval import run
    monkeypatch.setattr(run, "dataset_sha256", lambda _path=None: FAKE_HASH)


def _final(raw, ref, n=10):
    from evals.agent_eval.run import final_scores
    cases = [_case(f"MH-{i:03d}", "MH") for i in range(n)]
    return final_scores("full", "t", cases, raw, _rollup(0.60, 0.49, 0.22, 0.0, 0.0), ref)


def test_verdicts_pass_regression_and_invalid():
    ok = [{"id": f"MH-{i:03d}", "final": {"x": 1}, "judge": {"faithful": True}} for i in range(10)]
    ref = dict(BASE, dataset_sha256=FAKE_HASH)
    assert _final(ok, ref)["verdict"] == "PASS"

    worse = dict(ref, full=bl.summarise([_rollup(0.90, 0.49, 0.22, 0.0, 0.0)]))
    f = _final(ok, worse)
    assert f["verdict"] == "REGRESSION" and f["regressed"] == ["event_type"]

    broken = [dict(r, final=None, error="ConnectionClosedError") for r in ok[:2]] + ok[2:]
    assert _final(broken, ref)["verdict"] == "INVALID"          # 2 of 10 > 10% errors

    assert _final(ok, dict(ref, dataset_sha256="other"))["verdict"] == "INVALID"
    assert _final(ok, None)["verdict"] == "INVALID"
    f = _final(ok, ref)
    assert {"app_commit", "agent_model", "judge_model", "dataset_sha256"} <= set(f)
    assert "MH-0" not in json.dumps({k: v for k, v in f.items() if k != "connection_errors"})

    partial = _final(ok[:7], ref)                               # stopped part-way
    assert partial["verdict"] == "INVALID" and partial["scored"] == 7


def test_too_many_judge_failures_take_faithfulness_out_of_the_verdict():
    rows = [{"id": f"MH-{i:03d}", "final": {"x": 1}, "judge": {"faithful": True}} for i in range(10)]
    failed = [dict(r, judge={"faithful": None, "error": "timeout"}) for r in rows[:2]] + rows[2:]
    ref = dict(BASE, dataset_sha256=FAKE_HASH)
    f = _final(failed, ref)                                     # 2 of 10 unjudged > 10%
    assert f["unjudged_summaries"] == 2 and "faithfulness" in f["excluded_from_verdict"]
    assert any("faithfulness" in l and "not judged" in l for l in f["comparison"])
    one = [dict(rows[0], judge={"faithful": None})] + rows[1:]
    assert "faithfulness" not in _final(one, ref)["excluded_from_verdict"]   # 1 of 10: still judged


def _scored_run(tmp_path, name, rates, n=90, key=FAKE_HASH):
    """A fake scored full run: scores.json with n cases whose event type is
    right for the first rates[i] share -- enough for export to aggregate."""
    import json as _json
    from evals.agent_eval.score import score_case
    d = tmp_path / name
    d.mkdir()
    case = _case("MH-001", "MH")
    repeats = []
    for rate in rates:
        good = round(rate * n)
        repeats.append([dict(score_case(case, {"event_type": "Meeting" if i < good else "Phone Call"}),
                             id=f"MH-{i:03d}") for i in range(n)])
    (d / "scores.json").write_text(_json.dumps({"meta": {"evalset": "golden_v1.evalset.json", "judge": "j"},
                                                "cases": repeats}), encoding="utf-8")
    (d / "final_scores.json").write_text(_json.dumps({"dataset_sha256": key}), encoding="utf-8")
    return d


def test_export_writes_numbers_only_and_refuses_bad_input(tmp_path, monkeypatch):
    monkeypatch.setattr(bl, "load_priorities", lambda: {})
    monkeypatch.setattr(bl, "load_cases", lambda: [_case(f"MH-{i:03d}", "MH") for i in range(90)])
    monkeypatch.setattr(bl, "dataset_sha256", lambda _p=None: FAKE_HASH)
    out = tmp_path / "golden_v1.json"
    runs = [_scored_run(tmp_path, f"full-{k}", [r]) for k, r in enumerate((0.60, 0.62, 0.61))]

    b = bl.export(runs, out)
    assert out.exists() and b["repeats"] == 3 and b["dataset_sha256"] == FAKE_HASH
    assert b["full"]["event_type"]["mean"] == pytest.approx(61.11, abs=0.01)
    assert b["not_gated"] == {}
    assert bl.export(runs, out, ["quick:event_type"])["not_gated"] == {"quick": ["event_type"]}
    assert "MH-0" not in out.read_text(encoding="utf-8")        # numbers only, no case ids

    partial = _scored_run(tmp_path, "partial", [0.6], n=50)
    with pytest.raises(SystemExit, match="partial"):
        bl.export([partial], tmp_path / "x.json")

    noisy = [_scored_run(tmp_path, f"noisy-{k}", [r]) for k, r in enumerate((0.20, 0.60, 0.95))]
    with pytest.raises(SystemExit, match="--allow-noisy"):
        bl.export(noisy, tmp_path / "noisy.json")
    assert not (tmp_path / "noisy.json").exists()               # refused before writing


def test_dataset_hash_ignores_line_endings(tmp_path):
    lf, crlf = tmp_path / "lf.json", tmp_path / "crlf.json"
    lf.write_bytes(b'{\n "a": 1\n}\n')
    crlf.write_bytes(b'{\r\n "a": 1\r\n}\r\n')
    assert dataset_sha256(lf) == dataset_sha256(crlf)
    crlf.write_bytes(b'{\r\n "a": 2\r\n}\r\n')
    assert dataset_sha256(lf) != dataset_sha256(crlf)           # content still counts


NOISY = {"source_run": "b", "quick": bl.summarise(
    [_rollup(e, 0.49, 0.22, 0.0, 0.0) for e in (0.40, 0.60, 0.80)])}       # event_type stdev 20 -> limit 60


def test_a_too_noisy_metric_leaves_the_gate_only_when_recorded():
    # Not recorded: still judged (with its wide limit), never silently dropped.
    lines, _ = bl.compare([_rollup(0.10, 0.49, 0.22, 0.0, 0.0)], NOISY, "quick")
    assert not any("too noisy" in l for l in lines)
    # Recorded in the baseline: shown, not judged; a steady metric still fails.
    recorded = dict(NOISY, not_gated={"quick": ["event_type"]})
    lines, regressed = bl.compare([_rollup(0.10, 0.20, 0.22, 0.0, 0.0)], recorded, "quick")
    assert regressed == ["topic_status"]
    assert any("event_type" in l and "too noisy" in l for l in lines)


def test_export_refuses_a_too_noisy_metric_unless_allowed():
    assert bl.too_noisy(NOISY) == ["quick:event_type"]
    with pytest.raises(SystemExit, match="--allow-noisy quick:event_type"):
        bl.not_gated(NOISY)
    assert bl.not_gated(NOISY, ["quick:event_type"]) == {"quick": ["event_type"]}
    assert bl.not_gated(BASE) == {}                             # nothing noisy, nothing dropped


def test_a_named_metric_leaves_the_gate_even_when_the_runs_agreed():
    # Three equal runs (stdev 0) are not too noisy, but naming one leaves it out:
    # a coarse score like quick-mode disposition is not proven steady by them.
    assert bl.too_noisy(BASE) == []
    assert bl.not_gated(BASE, ["full:event_type"]) == {"full": ["event_type"]}
    lines, regressed = bl.compare([_rollup(0.10, 0.49, 0.22, 0.0, 0.0)],
                                  dict(BASE, not_gated=bl.not_gated(BASE, ["full:event_type"])), "full")
    assert regressed == [] and any("event_type" in l and "not judged" in l for l in lines)
    # A typo or a metric this baseline does not have drops nothing; it is refused.
    for bad in ("quick:event_type", "full:event", "event_type", "full:disposition"):
        with pytest.raises(SystemExit, match="names no metric"):
            bl.not_gated(BASE, [bad])


def test_runs_list_what_is_not_in_the_verdict():
    ok = [{"id": f"MH-{i:03d}", "final": {"x": 1}, "judge": {"faithful": True}} for i in range(10)]
    ref = dict(BASE, dataset_sha256=FAKE_HASH, not_gated={"full": ["disposition"]})
    f = _final(ok, ref)
    assert f["verdict"] == "PASS"
    assert "disposition" in f["excluded_from_verdict"]
    assert "too noisy" in f["excluded_from_verdict"]["disposition"]


def test_rescore_skips_a_line_cut_off_mid_write(tmp_path):
    from evals.agent_eval.run import read_run
    p = tmp_path / "run1.jsonl"
    p.write_text('{"id": "MH-000"}\n{"id": "MH-001"}\n{"id": "MH-0', encoding="utf-8")
    assert [r["id"] for r in read_run(p)] == ["MH-000", "MH-001"]
    partial = _final([dict(r, final={"x": 1}) for r in read_run(p)], dict(BASE, dataset_sha256=FAKE_HASH))
    assert partial["verdict"] == "INVALID"                      # the cut-off case never ran
    assert any("never ran" in p for p in partial["problems"])


def test_a_missing_session_endpoint_stops_the_run_but_a_flaky_one_retries():
    httpx = pytest.importorskip("httpx")
    pytest.importorskip("websockets")
    from evals.agent_eval.drive import SessionEndpointError, _session_id

    def resp(status, body):
        return httpx.Response(status, json=body) if isinstance(body, dict) else httpx.Response(status, text=body)

    assert _session_id(resp(200, {"status": "ok", "session_id": "123"})) == "123"
    assert _session_id(resp(200, {"status": "error", "error": "token timeout"})) is None   # retried
    assert _session_id(resp(503, "busy")) is None                                         # retried
    assert _session_id(resp(408, "timeout")) is None                                      # proxy: retried
    assert _session_id(resp(429, "slow down")) is None                                    # proxy: retried
    for auth in (401, 403):                                                               # not transient
        with pytest.raises(SessionEndpointError):
            _session_id(resp(auth, "forbidden"))
    for bad, says in ((resp(404, "Not Found"), "returned 404"), (resp(200, {"session": "1"}), "unexpected shape"),
                      (resp(200, {"status": "ok"}), "without a session_id")):
        with pytest.raises(SessionEndpointError, match=says):     # the message says what is wrong
            _session_id(bad)


def test_rescoring_a_full_run_in_quick_mode_leaves_the_run_untouched(tmp_path, monkeypatch):
    from evals.agent_eval import run

    cases = [_case(f"{v}-{i:03d}", v) for v in ("MH", "HS", "HL", "IS", "TR", "IN") for i in range(1, 16)]
    record = {"event_type": "Meeting", "executive_summary": "s", "topics": []}
    rows = [{"id": c.id, "final": record, "committed": True, "transcript": [["rep (sent)", "n"]],
             "judge": {"faithful": True, "unsupported": [], "v": run.JUDGE_INPUT_VERSION}} for c in cases]
    full = tmp_path / "full-run"
    full.mkdir()
    run._write_jsonl(full / "run1.jsonl", rows)
    for name in ("scores.json", "final_scores.json", "scorecard.md"):
        (full / name).write_text(f"the full run's {name}", encoding="utf-8")
    before = {p.name: p.read_bytes() for p in full.iterdir()}

    monkeypatch.setattr(run, "load_cases", lambda _path=None: cases)
    monkeypatch.setattr(run, "load_priorities", lambda: {})
    monkeypatch.setattr(run, "load_baseline", lambda: None)
    monkeypatch.setattr(run, "Judge", lambda model=None: None)          # every verdict is cached
    monkeypatch.setattr(sys, "argv", ["run", "quick", "--rescore", str(full)])
    with pytest.raises(SystemExit):
        run.main()

    assert len((full / "run1.jsonl").read_text(encoding="utf-8").splitlines()) == 90      # not cut to 18
    assert {p.name: p.read_bytes() for p in full.iterdir() if p.is_file()} == before      # nothing overwritten
    rescored = json.loads((full / "rescore-quick" / "final_scores.json").read_text(encoding="utf-8"))
    assert rescored["cases"] == 18 and rescored["scored"] == 18 and rescored["mode"] == "quick"
    assert (full / "rescore-quick" / "scorecard.md").exists() and (full / "rescore-quick" / "scores.json").exists()
    assert not (full / "rescore-quick" / "run1.jsonl").exists()


def test_a_baseline_from_rescored_runs_names_the_runs(tmp_path, monkeypatch):
    monkeypatch.setattr(bl, "load_priorities", lambda: {})
    monkeypatch.setattr(bl, "load_cases", lambda: [_case(f"MH-{i:03d}", "MH") for i in range(90)])
    monkeypatch.setattr(bl, "dataset_sha256", lambda _p=None: FAKE_HASH)
    src = _scored_run(tmp_path, "full-A", [0.6])
    (src / "rescore-full").mkdir()
    for name in ("scores.json", "final_scores.json"):
        (src / "rescore-full" / name).write_bytes((src / name).read_bytes())
    b = bl.export([src / "rescore-full", _scored_run(tmp_path, "full-B", [0.6])], tmp_path / "b.json")
    assert b["source_run"] == "full-A/rescore-full, full-B"


def test_the_websocket_takes_only_the_ids_in_the_path(monkeypatch):
    import asyncio

    pytest.importorskip("websockets")
    from evals.agent_eval import drive
    seen = {}

    async def fake_session(base_url, case):
        return "4242"

    def fake_connect(url, **kw):
        seen["url"] = url
        raise ConnectionRefusedError("stop here")       # recorded on the result, not raised

    monkeypatch.setattr(drive, "_create_session", fake_session)
    monkeypatch.setattr(drive.websockets, "connect", fake_connect)
    res = asyncio.run(drive.run_case(_case("MH-001", "MH"), "http://localhost:8000"))
    assert seen["url"] == "ws://localhost:8000/ws/golden-eval/4242"     # no query string
    assert "ConnectionRefusedError" in res["error"]


def test_each_case_is_written_as_it_finishes(tmp_path, monkeypatch):
    import asyncio

    pytest.importorskip("websockets")
    from evals.agent_eval import drive, run

    sink, seen = tmp_path / "run1.jsonl", []

    async def fake_run_case(case, base_url):
        seen.append(len(sink.read_text(encoding="utf-8").splitlines()) if sink.exists() else 0)
        if case.id == "MH-002":
            raise KeyboardInterrupt  # Ctrl-C on the third case
        return {"id": case.id, "final": {"x": 1}, "committed": True}

    monkeypatch.setattr(drive, "run_case", fake_run_case)
    cases = [_case(f"MH-{i:03d}", "MH") for i in range(3)]
    with pytest.raises(KeyboardInterrupt):
        asyncio.run(run._drive(cases, "http://x", lambda _m: None, sink=sink))
    assert seen == [0, 1, 2]                                    # on disk before the next case
    assert [json.loads(l)["id"] for l in sink.read_text(encoding="utf-8").splitlines()] == ["MH-000", "MH-001"]


def test_compare_skips_a_mode_the_baseline_does_not_have():
    lines, regressed = bl.compare([_rollup(0.1, 0.1, 0.1, 0.0, 0.0)], BASE, "quick")
    assert regressed == [] and len(lines) == 4  # header only


def test_export_refuses_a_run_scored_on_another_key(tmp_path, monkeypatch):
    monkeypatch.setattr(bl, "load_priorities", lambda: {})
    monkeypatch.setattr(bl, "load_cases", lambda: [_case(f"MH-{i:03d}", "MH") for i in range(90)])
    monkeypatch.setattr(bl, "dataset_sha256", lambda _p=None: FAKE_HASH)
    current = _scored_run(tmp_path, "full-A", [0.6])
    older = _scored_run(tmp_path, "full-B", [0.6], key="an-older-key")
    unknown = _scored_run(tmp_path, "full-C", [0.6])
    (unknown / "final_scores.json").unlink()                    # nothing says what it was scored on
    for bad in (older, unknown):
        with pytest.raises(SystemExit, match="re-score it first"):
            bl.export([current, bad], tmp_path / "b.json")
    assert not (tmp_path / "b.json").exists()


def test_a_run_where_no_case_is_scored_ends_invalid_not_in_a_traceback(tmp_path, monkeypatch):
    from evals.agent_eval import run

    cases = [_case(f"MH-{i:03d}", "MH") for i in range(1, 4)]
    down = tmp_path / "full-down"
    down.mkdir()
    run._write_jsonl(down / "run1.jsonl", [{"id": c.id, "final": None, "error": "connect: refused"} for c in cases])
    monkeypatch.setattr(run, "load_cases", lambda _path=None: cases)
    monkeypatch.setattr(run, "load_priorities", lambda: {})
    monkeypatch.setattr(run, "load_baseline", lambda: dict(BASE, dataset_sha256=FAKE_HASH))
    monkeypatch.setattr(run, "Judge", lambda model=None: None)
    monkeypatch.setattr(run, "infra_error", lambda r: bool(r.get("error")))
    monkeypatch.setattr(sys, "argv", ["run", "full", "--rescore", str(down)])
    with pytest.raises(SystemExit) as stop:
        run.main()
    assert stop.value.code == 2                                 # INVALID, not 1 (REGRESSION)
    final = json.loads((down / "rescore-full" / "final_scores.json").read_text(encoding="utf-8"))
    assert final["verdict"] == "INVALID" and "no case was scored" in final["problems"] and final["scores"] == {}


def test_a_limit_is_never_finer_than_one_item():
    # Quick-mode disposition: ~9 topics, so one flipped topic moves it ~11
    # points; three identical runs (stdev 0) must not make that a REGRESSION.
    ref = {"mean": 77.78, "stdev": 0.0, "items": 9}
    assert bl.threshold_for(ref) > 100 / 9
    assert bl.threshold_for({"mean": 77.78, "stdev": 0.0}) == bl.DEFAULT_THRESHOLD   # older baselines
    assert bl.threshold_for({"mean": 75.0, "stdev": 0.5, "items": 130}) == bl.DEFAULT_THRESHOLD
    assert bl.summarise([_rollup(0.60, 0.49, 2 / 3, 0.0, 0.0)])["faithfulness"]["items"] == 1000


def test_an_agent_that_never_replied_is_counted_on_its_own():
    from evals.agent_eval.run import no_reply
    silent = {"id": "HL-006", "final": None, "transcript": [["rep (sent)", "n"]]}
    answered = {"id": "HL-007", "final": None, "transcript": [["rep (sent)", "n"], ["agent", "Could you repeat?"]]}
    broken = {"id": "HL-008", "final": None, "error": "connect: refused", "transcript": [["rep (sent)", "n"]]}
    staged = {"id": "HL-009", "final": {"x": 1}, "transcript": [["rep (sent)", "n"]]}
    assert [no_reply(r) for r in (silent, answered, broken, staged)] == [True, False, False, False]
    ok = [{"id": f"MH-{i:03d}", "final": {"x": 1}, "judge": {"faithful": True}} for i in range(9)]
    final = _final(ok + [{"id": "MH-009", "final": None, "transcript": [["rep (sent)", "n"]]}],
                   dict(BASE, dataset_sha256=FAKE_HASH))
    assert final["no_reply"] == ["MH-009"]                        # counted ...
    assert final["scored"] == 10                                  # ... and still scored as a miss


def test_the_app_log_goes_to_the_runs_own_folder(tmp_path, monkeypatch):
    import subprocess
    from evals.agent_eval import run

    class Proc:
        pid = 1

        def poll(self):
            return None

        def terminate(self):
            pass

        def wait(self, timeout=None):
            return 0

    started = {}
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **kw: started.update(kw) or Proc())
    monkeypatch.setattr(run, "_healthy", lambda _url: True)
    monkeypatch.setenv("BQ_ANALYTICS_ENABLED", "true")
    with run.app_running("http://localhost:8000", start=True, log=tmp_path / "full-x" / "app.log"):
        pass
    assert (tmp_path / "full-x" / "app.log").exists()
    # golden notes are customer data: never into the BigQuery audit table, whatever the shell or .env says
    assert started["env"]["BQ_ANALYTICS_ENABLED"] == "false"


def test_an_app_with_bigquery_logging_on_is_refused(monkeypatch):
    import httpx
    from evals.agent_eval import run

    class Reply:
        def __init__(self, body):
            self.body = body

        def json(self):
            if self.body is None:
                raise ValueError("not json")
            return self.body

    for body, on in (({"status": "ok"}, False), ({"status": "ok", "analytics": {}}, True), (None, True)):
        monkeypatch.setattr(httpx, "get", lambda *_a, b=body, **_kw: Reply(b))
        assert run._analytics_on("http://localhost:8000") is on, body
    def down(*_a, **_kw):
        raise httpx.ConnectError("down")
    monkeypatch.setattr(httpx, "get", down)
    assert run._analytics_on("http://localhost:8000") is True             # can't ask: treated as on


def test_a_run_records_the_apps_own_default_model(monkeypatch):
    import dotenv
    from pathlib import Path
    from evals.agent_eval import run

    monkeypatch.delenv("VOICE_NOTES_AGENT_MODEL", raising=False)
    monkeypatch.setattr(dotenv, "dotenv_values", lambda _path: {})
    app = Path(run.__file__).resolve().parents[2] / "app" / "voice_notes_agent"
    default = run._default_agent_model()
    assert run._agent_model() == default
    # the agent uses the same constant, not its own copy of the name
    assert '"VOICE_NOTES_AGENT_MODEL", DEFAULT_AGENT_MODEL' in (app / "agent.py").read_text(encoding="utf-8")
    assert f'"{default}"' not in (app / "agent.py").read_text(encoding="utf-8")

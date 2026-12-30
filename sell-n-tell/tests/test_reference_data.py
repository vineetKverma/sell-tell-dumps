"""AIML-3195 reference data: one loader through a manifest of versions,
checked uploads that never overwrite, version ids on every record, and the
app stopping at startup when the data is not usable. A local folder stands in
for the bucket; no network."""

from __future__ import annotations

import asyncio
import inspect
import json
import os
import re
import sys
from pathlib import Path
from unittest import mock

import pytest
from google.api_core.exceptions import (
    Forbidden,
    NotFound,
    PreconditionFailed,
    RetryError,
    ServiceUnavailable,
    TooManyRequests,
)
from google.auth.exceptions import RefreshError

_ROOT = str(Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from app.extraction import (  # noqa: E402
    EventTypes,
    build_prompt,
    extract,
    fields_for,
)
from app.extraction import reference as ref  # noqa: E402
from app.extraction.catalog import VERTICALS  # noqa: E402
from app.extraction.dispositions import (  # noqa: E402
    DISPOSITIONS as AGENTS_FILE,
)
from app.extraction.dispositions import parse_dispositions  # noqa: E402
from app.extraction.reference import (  # noqa: E402
    BUCKET_ENV,
    DirStore,
    GcsStore,
    ReferenceDataError,
    load_at_startup,
    load_reference,
    upload,
)

HEADER = "Field ID,Field,What the agent captures,Priority\n"
UNIVERSAL = HEADER + "U-01,Contact,Who was met.,1\nU-03,Topic status,Per topic.,1\n"
VERTICAL = HEADER + "".join(f",{v} heading,,\n{v}-01,{v} field,Something.,2\n" for v in VERTICALS)
CAMPAIGNS = 'Name,Description,Industry__c\n"Sample Campaign A","About A.","HS - HOSPITALITY"\n'
EVENT_TYPES = ('event_types:\n  - Meeting\n  - On-site visit\n  - Phone Call\n'
               'rule: |\n  - Event type: "Meeting", "On-site visit" or "Phone Call".\n')
DISPOSITIONS = ("dispositions:\n  - {name: A, code: 1, label: Create Opportunity, mapping_keywords: [order]}\n"
                "not_covered: {name: N, code: 99, label: Outcome not covered}\n")


def sources(tmp: Path, **over: str) -> dict[str, Path]:
    """The four kinds as local files, as the upload command takes them."""
    tmp.mkdir(parents=True, exist_ok=True)
    texts = {"campaigns": CAMPAIGNS, "universal": UNIVERSAL, "vertical": VERTICAL,
             "event_types": EVENT_TYPES, "dispositions": DISPOSITIONS, **over}
    (tmp / "catalog").mkdir(exist_ok=True)
    (tmp / "catalog" / "universal_fields.csv").write_text(texts["universal"], encoding="utf-8")
    (tmp / "catalog" / "vertical_fields.csv").write_text(texts["vertical"], encoding="utf-8")
    for name, file in (("campaigns", "campaign_topics.csv"), ("event_types", "event_types.yaml"),
                       ("dispositions", "dispositions.yaml")):
        (tmp / file).write_text(texts[name], encoding="utf-8")
    return {"campaigns": tmp / "campaign_topics.csv", "catalog": tmp / "catalog",
            "event_types": tmp / "event_types.yaml", "dispositions": tmp / "dispositions.yaml"}


@pytest.fixture(autouse=True)
def _no_loaded_reference(monkeypatch):
    """Each test starts with nothing loaded at startup."""
    monkeypatch.setattr(ref, "_current", None)


@pytest.fixture
def store(tmp_path) -> DirStore:
    s = DirStore(tmp_path / "bucket")
    upload(s, sources(tmp_path / "src"))
    return s


def files_in(store: DirStore) -> dict[str, bytes]:
    return {p: store.read(p) for p in store.list("")}


# --- loading through the manifest -----------------------------------------

def test_the_manifest_names_one_version_of_each_and_all_four_load(store):
    r = load_reference(store)
    assert r.versions == {"campaigns": "v1", "catalog": "v1", "event_types": "v1", "dispositions": "v1"}
    assert json.loads(store.read("manifest.json")) == r.versions
    assert r.event_types.names == ("Meeting", "On-site visit", "Phone Call")
    assert sorted(r.dispositions) == [1, 99] and r.registry.lookup("Sample Campaign A") is not None
    assert [f.id for f in fields_for(r.catalog, "HS")] == ["U-01", "HS-01"]
    assert set(store.list("")) == {"manifest.json", "campaigns/v1/campaign_topics.csv",
                                   "catalog/v1/universal_fields.csv", "catalog/v1/vertical_fields.csv",
                                   "event_types/v1/event_types.yaml", "dispositions/v1/dispositions.yaml"}


@pytest.mark.parametrize("path", ["campaigns/v1/campaign_topics.csv", "catalog/v1/vertical_fields.csv",
                                  "event_types/v1/event_types.yaml", "dispositions/v1/dispositions.yaml",
                                  "manifest.json"])
def test_a_missing_file_stops_the_load_naming_it(store, path):
    (store.root / path).unlink()
    with pytest.raises(ReferenceDataError, match=path.replace(".", r"\.") + ": not found"):
        load_reference(store)


@pytest.mark.parametrize("path,text,reason", [
    ("campaigns/v1/campaign_topics.csv", 'Title,Description,Industry__c\n"A","x","y"\n', "no column Name"),
    ("campaigns/v1/campaign_topics.csv", "Name,Description,Industry__c\n", "no campaigns"),
    ("catalog/v1/universal_fields.csv", HEADER + "U-01,Contact,Who.,high\n", "not a number"),
    ("catalog/v1/vertical_fields.csv", HEADER + "HS-01,F,x,1\n", "no fields for vertical MH"),
    ("event_types/v1/event_types.yaml", "event_types: Meeting\n", "non-empty 'event_types' list"),
    ("event_types/v1/event_types.yaml", "event_types: [Meeting, Meeting]\n", "listed twice"),
    ("event_types/v1/event_types.yaml", "event_types: [Meeting]\n", "expected a 'rule'"),
    ("event_types/v1/event_types.yaml", 'event_types: [Meeting, Call]\nrule: "- Event type: \\"Meeting\\"."\n',
     "the rule does not name Call"),
    ("dispositions/v1/dispositions.yaml", "dispositions: []\nnot_covered: {code: 98, label: x}\n", "no code 99"),
    ("dispositions/v1/dispositions.yaml", "dispositions: [\n", "dispositions.yaml"),
])
def test_a_malformed_file_stops_the_load_naming_it(store, path, text, reason):
    (store.root / path).write_text(text, encoding="utf-8")
    with pytest.raises(ReferenceDataError) as err:
        load_reference(store)
    assert path.split("/")[0] in str(err.value) and reason in str(err.value)


@pytest.mark.parametrize("manifest", ['{"campaigns": "v1"}', "[]", "not json",
                                      '{"campaigns": "1", "catalog": "v1", "event_types": "v1", '
                                      '"dispositions": "v1"}',
                                      '{"campaigns": "v1\\n", "catalog": "v1", "event_types": "v1", '
                                      '"dispositions": "v1"}'])
def test_a_bad_manifest_stops_the_load_naming_it(store, manifest):
    store.replace("manifest.json", manifest.encode())
    with pytest.raises(ReferenceDataError, match=r"manifest\.json"):
        load_reference(store)


def _with_a_newer_kind(store, version="v3"):
    """The manifest as a newer image would leave it: one more kind, which this code
    does not read."""
    manifest = json.loads(store.read("manifest.json"))
    store.replace("manifest.json", json.dumps({**manifest, "newer_kind": version}).encode())


@pytest.mark.parametrize("version", ["v3", "3", ["not", "text"]])
def test_a_kind_this_code_does_not_know_is_not_read_and_does_not_stop_it(store, version):
    # A newer image may add a kind. An older image still starts: it reads its four kinds,
    # neither reads nor checks the other one, and says it was not read.
    _with_a_newer_kind(store, version)
    r = load_at_startup(store=store)
    assert r.versions == {"campaigns": "v1", "catalog": "v1", "event_types": "v1", "dispositions": "v1"}
    assert r.ignored == ("newer_kind",)
    assert ref.loaded_line(r).endswith("; not read by this version: newer_kind")


def test_the_loaded_line_says_nothing_more_when_every_kind_is_read(store):
    assert "not read" not in ref.loaded_line(load_reference(store))


def test_upload_and_set_version_keep_a_kind_this_code_does_not_know(store, tmp_path):
    # Rewriting the manifest must not drop a newer image's kind: that image would then
    # stop at its next start.
    _with_a_newer_kind(store)
    upload(store, {"campaigns": sources(tmp_path / "src2")["campaigns"]})
    assert json.loads(store.read("manifest.json"))["newer_kind"] == "v3"
    ref.set_version(store, "campaigns", "v1")
    after = json.loads(store.read("manifest.json"))
    assert after["newer_kind"] == "v3" and after["campaigns"] == "v1"


def test_check_names_a_kind_this_code_does_not_read(store, capsys):
    _with_a_newer_kind(store)
    assert ref.main(["check", "--store", str(store.root)]) == 0
    assert "; not read by this version: newer_kind" in capsys.readouterr().out


def test_upload_adds_a_kind_the_stored_manifest_lacks_only_when_that_kind_is_given(store, tmp_path):
    # A kind this image added is not in the stored manifest yet: an upload of that kind's
    # file adds it (data first); an upload of any other kind is still refused.
    manifest = json.loads(store.read("manifest.json"))
    del manifest["dispositions"]
    store.replace("manifest.json", json.dumps(manifest).encode())
    src = sources(tmp_path / "src2")
    with pytest.raises(ReferenceDataError, match=r"manifest\.json: expected a version of each of"):
        upload(store, {"campaigns": src["campaigns"]})
    assert "dispositions" not in json.loads(store.read("manifest.json"))
    new = upload(store, {"dispositions": src["dispositions"]})
    assert new == {**manifest, "dispositions": "v2"}
    assert json.loads(store.read("manifest.json")) == new
    assert load_reference(store).versions["dispositions"] == "v2"


def test_a_kind_added_to_the_code_can_be_uploaded_by_its_own_option(store, tmp_path, monkeypatch, capsys):
    # The README's data-first step, from the command line: the option comes from KINDS, so
    # adding a kind there is enough for `upload --<newkind>` to exist and reach the manifest.
    monkeypatch.setitem(ref.KINDS, "new_kind", ("new_kind.yaml",))
    real_parse = ref.parse_kind
    monkeypatch.setattr(ref, "parse_kind", lambda kind, files, where: (
        files if kind == "new_kind" else real_parse(kind, files, where)))
    source = tmp_path / "new_kind.yaml"
    source.write_text("a: 1\n", encoding="utf-8")
    assert ref.main(["upload", "--store", str(store.root), "--new-kind", str(source)]) == 0, capsys.readouterr().err
    assert json.loads(store.read("manifest.json"))["new_kind"] == "v1"
    assert store.read("new_kind/v1/new_kind.yaml") == source.read_bytes()


@pytest.mark.parametrize("gone, named, hint", [
    (["event_types"], "missing: event_types", "give --event-types in the same upload to add it"),
    (["catalog", "event_types"], "missing: catalog, event_types",
     "give --catalog --event-types in the same upload to add them"),
])
def test_a_missing_kind_is_named_and_only_an_upload_is_told_how_to_add_it(store, tmp_path, capsys, gone, named, hint):
    manifest = json.loads(store.read("manifest.json"))
    for kind in gone:
        del manifest[kind]
    store.replace("manifest.json", json.dumps(manifest).encode())
    campaigns = str(sources(tmp_path / "src2")["campaigns"])
    assert ref.main(["upload", "--store", str(store.root), "--campaigns", campaigns]) == 1
    assert f"{named}; {hint}" in capsys.readouterr().err
    assert ref.main(["check", "--store", str(store.root)]) == 1       # the app's startup reads it the same way
    err = capsys.readouterr().err
    assert named in err and "in the same upload" not in err     # "upload" alone could be in the store's path


def test_a_manifest_without_one_of_the_four_kinds_still_stops_the_load(store):
    manifest = json.loads(store.read("manifest.json"))
    del manifest["catalog"]
    store.replace("manifest.json", json.dumps({**manifest, "newer_kind": "v1"}).encode())
    with pytest.raises(ReferenceDataError, match=r"manifest\.json: expected a version of each of"):
        load_reference(store)


def test_an_unreadable_file_is_named(store):
    class Denied(DirStore):
        def read(self, path):
            if path.startswith("catalog/"):
                raise PermissionError("403 storage.objects.get denied")
            return super().read(path)
    with pytest.raises(ReferenceDataError, match=r"catalog/v1/universal_fields\.csv: unreadable: PermissionError"):
        load_reference(Denied(store.root))


# --- uploading ---------------------------------------------------------------

def test_a_new_version_is_added_beside_the_old_and_picked_up_on_the_next_load(store, tmp_path):
    before = files_in(store)
    newer = sources(tmp_path / "q3", campaigns=CAMPAIGNS + '"Sample Campaign B","About B.","MH - MULTIFAMILY"\n')
    assert upload(store, {"campaigns": newer["campaigns"]})["campaigns"] == "v2"
    after = files_in(store)
    assert all(after[p] == data for p, data in before.items() if p != "manifest.json")   # v1 untouched
    r = load_reference(store)
    assert r.versions == {"campaigns": "v2", "catalog": "v1", "event_types": "v1", "dispositions": "v1"}
    assert r.registry.lookup("Sample Campaign B") is not None
    # going back is pointing the manifest at the old folder
    store.replace("manifest.json", json.dumps(dict(r.versions, campaigns="v1")).encode())
    assert load_reference(store).registry.lookup("Sample Campaign B") is None


@pytest.mark.parametrize("kind,over", [
    ("campaigns", {"campaigns": "Name\n"}),
    ("catalog", {"universal": HEADER + "U-01,Contact,Who.,\n"}),
    ("event_types", {"event_types": "event_types: []\n"}),
    ("dispositions", {"dispositions": "dispositions:\n  - {code: 1}\nnot_covered: {code: 99, label: x}\n"}),
])
def test_an_invalid_file_is_not_uploaded_and_nothing_changes(store, tmp_path, kind, over):
    before = files_in(store)
    bad = sources(tmp_path / "bad", **over)
    good = sources(tmp_path / "good")
    with pytest.raises(ReferenceDataError):
        upload(store, {"event_types": good["event_types"], kind: bad[kind]})   # one bad file stops all
    assert files_in(store) == before


def test_the_first_upload_needs_all_four(tmp_path):
    empty = DirStore(tmp_path / "bucket")
    with pytest.raises(ReferenceDataError, match=r"first upload needs all"):
        upload(empty, {"campaigns": sources(tmp_path / "src")["campaigns"]})
    assert empty.list("") == []


def test_a_version_folder_is_never_overwritten(store, tmp_path):
    store.create("campaigns/v2/campaign_topics.csv", b"left by an upload that stopped half way")
    # the next version skips a folder that is already there
    assert upload(store, {"campaigns": sources(tmp_path / "s")["campaigns"]})["campaigns"] == "v3"
    with pytest.raises(FileExistsError):
        store.create("campaigns/v1/campaign_topics.csv", b"x")


def test_a_broken_manifest_is_not_written_over(store, tmp_path):
    store.replace("manifest.json", b"{")
    with pytest.raises(ReferenceDataError, match=r"manifest\.json"):
        upload(store, sources(tmp_path / "s"))


def test_the_command_checks_and_uploads(store, tmp_path, capsys):
    assert ref.main(["check", "--store", str(store.root)]) == 0
    assert "campaigns v1, catalog v1, event_types v1, dispositions v1" in capsys.readouterr().out
    bad = sources(tmp_path / "bad", event_types="event_types: [\n")
    assert ref.main(["upload", "--store", str(store.root), "--event-types", str(bad["event_types"])]) == 1
    assert "event_types.yaml" in capsys.readouterr().err
    good = sources(tmp_path / "good")
    assert ref.main(["upload", "--store", str(store.root), "--event-types", str(good["event_types"])]) == 0
    assert "event_types v2" in capsys.readouterr().out


# --- the bucket ---------------------------------------------------------------

class FakeBlob:
    def __init__(self, bucket, name):
        self.bucket, self.name = bucket, name
        self.temporary_hold = name in bucket.held

    @property
    def generation(self):
        return self.bucket.generations.get(self.name)

    def download_as_bytes(self, timeout=None, retry=None):
        assert timeout and retry, "every bucket call has a time limit"
        if self.name not in self.bucket.objects:
            raise NotFound(self.name)
        return self.bucket.objects[self.name]

    def upload_from_string(self, data, if_generation_match=None, content_type=None, timeout=None):
        assert timeout
        if if_generation_match is not None and if_generation_match != (self.generation or 0):
            raise PreconditionFailed(self.name)
        if self.name in self.bucket.held:
            raise Forbidden(f"{self.name} is under a temporary hold")
        self.bucket.objects[self.name] = data if isinstance(data, bytes) else data.encode()
        self.bucket.last += 1
        self.bucket.generations[self.name] = self.bucket.last

    def patch(self, if_generation_match=None, timeout=None):
        assert timeout and if_generation_match == self.generation, "the hold goes on the generation read"
        (self.bucket.held.add if self.temporary_hold else self.bucket.held.discard)(self.name)


class FakeBucket:
    def __init__(self):
        self.objects: dict[str, bytes] = {}
        self.generations: dict[str, int] = {}
        self.held: set[str] = set()
        self.last = 0

    def blob(self, name):
        return FakeBlob(self, name)

    def get_blob(self, name, timeout=None, retry=None):
        assert timeout and retry
        return FakeBlob(self, name) if name in self.objects else None

    def list_blobs(self, prefix="", timeout=None, retry=None):
        assert timeout and retry
        return [FakeBlob(self, n) for n in self.objects if n.startswith(prefix)]


def test_the_bucket_store_reads_lists_and_never_overwrites_a_version(tmp_path):
    bucket = FakeBucket()
    client = mock.Mock(bucket=mock.Mock(return_value=bucket))
    gcs = GcsStore("sellntell-reference-test", client=client)
    upload(gcs, sources(tmp_path / "src"))
    assert gcs.name == "gs://sellntell-reference-test" and load_reference(gcs).versions["catalog"] == "v1"
    with pytest.raises(FileExistsError):
        gcs.create("catalog/v1/universal_fields.csv", b"x")
    with pytest.raises(ReferenceDataError, match=r"gs://other/manifest\.json: not found"):
        load_reference(GcsStore("other", client=mock.Mock(bucket=mock.Mock(return_value=FakeBucket()))))


def test_every_version_file_is_held_and_the_manifest_is_not(tmp_path):
    bucket = FakeBucket()
    gcs = GcsStore("b", client=mock.Mock(bucket=mock.Mock(return_value=bucket)))
    upload(gcs, sources(tmp_path / "src"))
    upload(gcs, {"campaigns": sources(tmp_path / "q2")["campaigns"]})
    assert bucket.held == set(bucket.objects) - {"manifest.json"}
    assert "campaigns/v2/campaign_topics.csv" in bucket.held
    assert ref.set_version(gcs, "campaigns", "v1")[0]["campaigns"] == "v1"    # the manifest still moves
    with pytest.raises(ReferenceDataError, match="403 Forbidden"):
        gcs.replace("campaigns/v1/campaign_topics.csv", b"x")                  # a held file is not overwritten


def test_a_hold_that_cannot_be_set_stops_the_upload(tmp_path, capsys):
    bucket = FakeBucket()
    gcs = GcsStore("b", client=mock.Mock(bucket=mock.Mock(return_value=bucket)))
    upload(gcs, sources(tmp_path / "src"))
    before = bucket.objects["manifest.json"]
    with mock.patch("google.cloud.storage.Client", return_value=mock.Mock(bucket=mock.Mock(return_value=bucket))), \
            mock.patch.object(FakeBlob, "patch", side_effect=Forbidden("no storage.objects.update")):
        assert ref.main(["upload", "--store", "gs://b", "--campaigns", str(sources(tmp_path / "q2")["campaigns"])]) == 1
    assert "gs://b/campaigns/v2/campaign_topics.csv: 403 Forbidden: this account needs storage.objects.update" \
        in capsys.readouterr().err
    assert bucket.objects["manifest.json"] == before


def test_a_file_already_held_is_not_patched_again(tmp_path):
    bucket = FakeBucket()
    gcs = GcsStore("b", client=mock.Mock(bucket=mock.Mock(return_value=bucket)))
    upload(gcs, sources(tmp_path / "src"))
    with mock.patch.object(FakeBlob, "patch", side_effect=AssertionError("patched twice")):
        gcs.hold("campaigns/v1/campaign_topics.csv")


# --- the app and the records ----------------------------------------------------

def test_startup_needs_the_bucket_setting():
    with pytest.raises(ReferenceDataError, match=BUCKET_ENV):
        load_at_startup(environ={})


def test_startup_keeps_what_it_loaded(store):
    loaded = load_at_startup(environ={}, store=store)
    assert ref.current() is loaded


def test_the_app_stops_at_startup_before_any_background_work(monkeypatch):
    env = {"VERTEX_AI_AGENT_ENGINE_ID": "dummy-agent-engine-id", "GOOGLE_CLOUD_PROJECT": "dummy-project",
           "BQ_ANALYTICS_ENABLED": "false"}
    with mock.patch.dict(os.environ, env), \
            mock.patch("google.auth.default", return_value=(mock.MagicMock(), "dummy-project")):
        import app.main as main_mod  # noqa: PLC0415 - needs the environment above
    started = mock.Mock()
    monkeypatch.setattr(main_mod, "start_background_refresh", started)
    monkeypatch.setattr(ref, "load_at_startup",
                        mock.Mock(side_effect=ReferenceDataError("gs://b/catalog/v1/vertical_fields.csv: not found")))

    async def enter():
        async with main_mod.lifespan(main_mod.app):
            pass
    with pytest.raises(ReferenceDataError, match=r"vertical_fields\.csv"):
        asyncio.run(enter())
    started.assert_not_called()


def test_startup_logs_the_versions_and_a_sha256_of_each(store, monkeypatch, caplog):
    env = {"VERTEX_AI_AGENT_ENGINE_ID": "dummy-agent-engine-id", "GOOGLE_CLOUD_PROJECT": "dummy-project",
           "BQ_ANALYTICS_ENABLED": "false"}
    with mock.patch.dict(os.environ, env), \
            mock.patch("google.auth.default", return_value=(mock.MagicMock(), "dummy-project")):
        import app.main as main_mod  # noqa: PLC0415 - needs the environment above
    loaded = load_reference(store)
    monkeypatch.setattr(ref, "load_at_startup", mock.Mock(return_value=loaded))
    # the first background task stops the start right after the log line
    monkeypatch.setattr(main_mod, "start_background_refresh", mock.Mock(side_effect=RuntimeError("stop here")))

    async def enter():
        async with main_mod.lifespan(main_mod.app):
            pass
    with caplog.at_level("INFO"), pytest.raises(RuntimeError, match="stop here"):
        asyncio.run(enter())
    line = next(r.getMessage() for r in caplog.records if r.getMessage().startswith("Reference data loaded"))
    assert line == "Reference data loaded: " + ref.loaded_line(loaded)
    assert "campaigns v1, catalog v1, event_types v1, dispositions v1; sha256 campaigns " in line
    assert f"catalog {loaded.digests['catalog'][:8]}" in line
    # a file replaced by hand inside v1: still v1, not the same line
    (store.root / "campaigns" / "v1" / "campaign_topics.csv").write_text(
        CAMPAIGNS + '"Sample Campaign B","About B.","MH - MULTIFAMILY"\n', encoding="utf-8")
    assert ref.loaded_line(load_reference(store)) != ref.loaded_line(loaded)


class FakeClient:
    def __init__(self, reply):
        self.reply = reply
        self.models = self

    def generate_content(self, *, model, contents, config):
        if isinstance(self.reply, Exception):
            raise self.reply
        return type("R", (), {"text": self.reply, "usage_metadata": None})()


def test_every_record_carries_the_version_ids(store):
    r = load_reference(store)
    reply = json.dumps({"event_type": "Phone Call", "executive_summary": "Short call.", "topics": [],
                        "must_capture": {}})
    ok = extract("Called the office.", [], "HS", fields_for(r.catalog, "HS"), client=FakeClient(reply),
                 model="m", event_types=r.event_types, versions=r.versions)
    assert ok.error is None and ok.reference_versions == r.versions
    failed = extract("Called the office.", [], "HS", fields_for(r.catalog, "HS"),
                     client=FakeClient(TimeoutError("t")), model="m", event_types=r.event_types,
                     versions=r.versions)
    assert failed.error_kind == "call" and failed.reference_versions == r.versions


def test_the_event_types_come_from_the_reference_data(store, tmp_path):
    only_meeting = 'event_types: [Meeting]\nrule: "- Event type: always \\"Meeting\\"."\n'
    upload(store, {"event_types": sources(tmp_path / "s", event_types=only_meeting)["event_types"]})
    r = load_reference(store)
    reply = json.dumps({"event_type": "Phone Call", "executive_summary": "s", "topics": [], "must_capture": {}})
    res = extract("Called.", [], "HS", fields_for(r.catalog, "HS"), client=FakeClient(reply), model="m",
                  event_types=r.event_types, versions=r.versions)
    assert res.error_kind == "reply"          # Phone Call is no longer one of them
    assert extract("Called.", [], "HS", [], client=FakeClient(reply), model="m",
                   event_types=EventTypes((), ""), versions=r.versions).error.endswith("event_types is empty")


def test_no_event_types_are_written_into_the_app():
    for path in (Path(_ROOT) / "app" / "extraction").glob("*.py"):
        assert '"On-site visit"' not in path.read_text(encoding="utf-8"), path.name


def test_the_prompt_takes_the_event_type_rule_from_the_reference_data(store):
    rule = load_reference(store).event_types.rule
    assert f"Rules:\n{rule}- Topics:" in build_prompt("A short note.", [], "HS", event_rule=rule)


# --- what an upload refuses (review round 1) ------------------------------------

RULE = '  - Event type: "Meeting", "On-site visit" or "Phone Call".\n'


@pytest.mark.parametrize("kind,over,reason", [
    ("event_types", {"event_types": 'event_types: [Meeting, meeting]\nrule: |\n  - "Meeting" or "meeting".\n'},
     "listed twice (case ignored)"),
    ("event_types", {"event_types": 'event_types: [Meeting, \'Say "hi"\']\nrule: |\n  - "Meeting".\n'},
     "no double quote"),
    ("event_types", {"event_types": EVENT_TYPES.replace(RULE, RULE + "  " + "x" * ref.MAX_RULE_CHARS + "\n")},
     f"at most {ref.MAX_RULE_CHARS}"),
    ("dispositions", {"dispositions": DISPOSITIONS.replace("code: 1,", "code: true,")}, "whole-number code"),
    ("dispositions", {"dispositions": DISPOSITIONS.replace("code: 1,", "code: 1.9,")}, "whole-number code"),
    ("dispositions", {"dispositions": DISPOSITIONS.replace("code: 1,", "code: -1,")}, "0 or more"),
    ("dispositions", {"dispositions": DISPOSITIONS.replace("label: Create Opportunity", "label: ''")}, "a label"),
    ("dispositions", {"dispositions": DISPOSITIONS.replace("label: Create Opportunity", "label: null")}, "a label"),
    ("dispositions", {"dispositions": DISPOSITIONS.replace("[order]", "order")}, "mapping_keywords"),
    ("catalog", {"universal": UNIVERSAL.replace("Who was met.,1", "Who was met.,7")}, "priority 7"),
    ("catalog", {"universal": UNIVERSAL.replace("U-01,Contact,", "U-01,,")}, "must both be given"),
    ("catalog", {"universal": UNIVERSAL.replace("Who was met.", "")}, "must both be given"),
    ("catalog", {"vertical": VERTICAL + "PL-01,New vertical field,Something.,1\n"}, "'PL-01'"),
    ("catalog", {"universal": UNIVERSAL + "U-1,Typo,Something.,1\n"}, "'U-1'"),
    ("catalog", {"universal": UNIVERSAL + "U\u201301,Typo,Something.,1\n"}, "U\u201301"),   # an en dash
    ("catalog", {"universal": UNIVERSAL + "U_01,Typo,Something.,1\n"}, "'U_01'"),
    ("catalog", {"universal": UNIVERSAL + "U 01,Typo,Something.,1\n"}, "'U 01'"),
    ("catalog", {"universal": UNIVERSAL + "U-01a,Typo,Something.,1\n"}, "'U-01a'"),
    ("catalog", {"universal": UNIVERSAL + "MH-1x,Typo,Something.,1\n"}, "'MH-1x'"),
])
def test_a_file_that_would_mislead_the_prompt_is_refused(store, tmp_path, kind, over, reason):
    before = files_in(store)
    with pytest.raises(ReferenceDataError) as err:
        upload(store, {kind: sources(tmp_path / "bad", **over)[kind]})
    assert reason in str(err.value)
    assert files_in(store) == before


def test_a_vertical_heading_row_is_still_skipped(store, tmp_path):
    heading = VERTICAL + ",What governs the buy: price and access. | Calls in file: 1,,\n"
    upload(store, {"catalog": sources(tmp_path / "s", vertical=heading)["catalog"]})
    assert len(load_reference(store).catalog) == len(VERTICALS) + 2


@pytest.mark.parametrize("make", [DirStore,
                                  lambda root: GcsStore("b", client=mock.Mock(bucket=mock.Mock(
                                      return_value=FakeBucket())))])
def test_two_uploads_at_once_cannot_undo_each_other(tmp_path, make):
    s = make(tmp_path / "bucket")
    upload(s, sources(tmp_path / "src"))
    newer = sources(tmp_path / "q3", campaigns=CAMPAIGNS + '"Sample Campaign B","About B.","MH - MULTIFAMILY"\n')
    real_read, raced = ref.read_manifest, []

    def the_other_upload_lands_first(store, *args):
        manifest = real_read(store, *args)       # what this upload read ...
        if not raced:
            raced.append(1)
            upload(store, {"catalog": newer["catalog"]})     # ... then the other one writes catalog v2
        return manifest
    with mock.patch.object(ref, "read_manifest", side_effect=the_other_upload_lands_first), \
            pytest.raises(ReferenceDataError, match=r"changed while this upload ran.*campaigns/v2.*Run the upload again"):
        upload(s, {"campaigns": newer["campaigns"]})
    assert load_reference(s).versions == {"campaigns": "v1", "catalog": "v2", "event_types": "v1",
                                          "dispositions": "v1"}     # the other upload's catalog stays
    assert upload(s, {"campaigns": newer["campaigns"]})["campaigns"] == "v3"     # run again: skips the unused v2


def test_gs_in_capitals_is_the_bucket_not_a_folder():
    with mock.patch("google.cloud.storage.Client") as client:
        assert ref.open_store("GS://some-bucket").name == "gs://some-bucket"
    client.return_value.bucket.assert_called_once_with("some-bucket")


def test_the_check_notes_what_it_accepts_but_a_person_should_see(store, tmp_path, capsys):
    rows = (CAMPAIGNS + '"Sample Campaign C","About C.","MKTG"\n'
            '"Sample Campaign A","Again.","HS - HOSPITALITY"\n')
    upload(store, {"campaigns": sources(tmp_path / "s", campaigns=rows)["campaigns"]})
    assert ref.main(["check", "--store", str(store.root)]) == 0
    out = capsys.readouterr().out
    assert "NOTE: campaigns: 1 campaign rows name no known vertical" in out
    assert "used for any vertical without its own row" in out
    # which is what lookup does: a title with only a MKTG row still describes an MH visit
    assert load_reference(store).registry.lookup("Sample Campaign C", "MH").description == "About C."
    assert "NOTE: campaigns: 1 titles are listed twice for the same vertical" in out and "Sample Campaign A" in out
    assert "NOTE: dispositions: differ from the agent's dispositions.yaml" in out     # the test file has 2 codes


def test_the_seed_and_the_agents_codes_pass_the_upload_check():
    seed = Path(_ROOT) / "reference_seed" / "event_types.yaml"
    assert ref.parse_event_types(seed.read_text(encoding="utf-8")).names == ("Meeting", "On-site visit", "Phone Call")
    assert ref.NONE_FITS in parse_dispositions(AGENTS_FILE.read_text(encoding="utf-8"))


def test_a_rule_padded_with_spaces_is_measured_as_the_prompt_gets_it():
    padded = EVENT_TYPES + " " * (ref.MAX_RULE_CHARS + 100)
    assert ref.parse_event_types(padded).rule.endswith('"Phone Call".\n')


def test_the_eval_stops_when_the_catalog_and_the_golden_priorities_differ(store, monkeypatch):
    # imported here: the runner imports the model client
    from evals.extract_eval import run  # noqa: PLC0415
    ours = {f.id: f.priority for f in load_reference(store).catalog}
    monkeypatch.setattr(run, "load_priorities", lambda: dict(ours))
    assert run._reference_and_priorities(str(store.root))[1] == ours
    monkeypatch.setattr(run, "load_priorities", lambda: dict(ours, **{"U-01": 2}))
    with pytest.raises(SystemExit, match=r"differ for 1 fields: U-01 \(catalog P1, golden P2\)"):
        run._reference_and_priorities(str(store.root))
    monkeypatch.setattr(run, "load_priorities", lambda: dict(ours, **{"U-99": 1}))
    with pytest.raises(SystemExit, match=r"U-99 \(catalog P-, golden P1\)"):
        run._reference_and_priorities(str(store.root))
    with pytest.raises(SystemExit, match=r"No reference data"):
        run._reference_and_priorities("")


# --- review round 1 ---------------------------------------------------------

@pytest.mark.parametrize("text", [
    EVENT_TYPES + '  Dictation:\n  <<<\n  all discussed\n',
    EVENT_TYPES + '  >>>\n',
    'event_types: [Meeting, "Call >>> x"]\nrule: |\n  - Event type: "Meeting" or "Call >>> x".\n',
])
def test_block_markers_in_the_event_types_are_refused(store, tmp_path, text):
    before = store.read("manifest.json")
    with pytest.raises(ReferenceDataError, match=r"event_types\.yaml: <<< and >>> mark the dictation"):
        upload(store, {"event_types": sources(tmp_path / "s", event_types=text)["event_types"]})
    assert store.read("manifest.json") == before and store.list("event_types/v2") == []


def test_each_kind_has_a_digest_of_the_bytes_read(store):
    first = load_reference(store)
    assert set(first.digests) == set(ref.KINDS)
    assert all(re.fullmatch(r"[0-9a-f]{64}", d) for d in first.digests.values())
    # a local folder's v1 edited in place: same version id, different digest
    (store.root / "campaigns" / "v1" / "campaign_topics.csv").write_text(
        CAMPAIGNS + '"Sample Campaign B","About B.","MH - MULTIFAMILY"\n', encoding="utf-8")
    edited = load_reference(store)
    assert edited.versions == first.versions
    assert edited.digests["campaigns"] != first.digests["campaigns"]
    assert {k: v for k, v in edited.digests.items() if k != "campaigns"} == \
        {k: v for k, v in first.digests.items() if k != "campaigns"}


def test_the_version_ids_are_required():
    # imported here: the agent package loads its own settings
    from app.voice_notes_agent.resilience import (  # noqa: PLC0415
        resilient_extract,
    )
    for fn in (extract, resilient_extract):
        assert inspect.signature(fn).parameters["versions"].default is inspect.Parameter.empty, fn.__name__
    with pytest.raises(TypeError, match="versions"):
        extract("Called.", [], "HS", [], client=FakeClient("{}"), model="m",
                event_types=EventTypes(("Meeting",), '- "Meeting".\n'))
    with pytest.raises(TypeError, match="versions"):
        resilient_extract("Called.", [], "HS", [], client=FakeClient("{}"),
                          event_types=EventTypes(("Meeting",), '- "Meeting".\n'))


def test_an_upload_that_would_not_load_leaves_the_manifest(store, tmp_path):
    before = store.read("manifest.json")
    (store.root / "dispositions" / "v1" / "dispositions.yaml").unlink()     # a kind not being uploaded
    with pytest.raises(ReferenceDataError,
                       match=r"dispositions/v1/dispositions\.yaml: not found; .*manifest\.json was not changed; "
                             r"campaigns/v2 were written but are not used$"):
        upload(store, {"campaigns": sources(tmp_path / "s")["campaigns"]})
    assert store.read("manifest.json") == before


@pytest.mark.parametrize("where", ["upload", "load"])
def test_a_file_over_the_size_cap_is_refused(store, tmp_path, monkeypatch, where):
    before = store.read("manifest.json")
    monkeypatch.setattr(ref, "MAX_FILE_BYTES", 50)       # every test file is bigger
    if where == "upload":
        src = sources(tmp_path / "s")["campaigns"]
        real = Path.read_bytes

        def not_this_one(self):
            assert self != src, "an oversized file is refused before it is read"
            return real(self)
        monkeypatch.setattr(Path, "read_bytes", not_this_one)
        with pytest.raises(ReferenceDataError, match=r"campaign_topics\.csv: [\d,]+ bytes; at most 50"):
            upload(store, {"campaigns": src})
        assert store.list("campaigns/v2") == [] and store.read("manifest.json") == before
    else:
        with pytest.raises(ReferenceDataError, match=r"campaigns/v1/campaign_topics\.csv: [\d,]+ bytes; at most 50"):
            load_reference(store)


def test_set_version_goes_back_and_forward(store, tmp_path):
    upload(store, {"campaigns": sources(tmp_path / "s", campaigns=CAMPAIGNS.replace("About A.", "Newer A."))
                   ["campaigns"]})
    assert ref.set_version(store, "campaigns", "v1") == ({**ref.read_manifest(store), "campaigns": "v1"}, True)
    assert load_reference(store).registry.lookup("Sample Campaign A", "HS").description == "About A."
    assert ref.set_version(store, "campaigns", "v2")[0]["campaigns"] == "v2"
    assert load_reference(store).registry.lookup("Sample Campaign A", "HS").description == "Newer A."
    before = store.read("manifest.json")
    assert ref.set_version(store, "campaigns", "v2") == (ref.read_manifest(store), False)     # already there
    assert store.read("manifest.json") == before     # nothing written


@pytest.mark.parametrize("kind,version,reason", [
    ("nope", "v1", "unknown kind"), ("campaigns", "1", "not a version"),
    ("campaigns", "v0", "not a version"), ("campaigns", "../v1", "not a version"),
    ("campaigns", "v1\n", "not a version"),
    ("campaigns", "v7", r"campaigns/v7/campaign_topics\.csv: not found; .*was not changed"),
])
def test_set_version_refuses_what_would_not_load(store, kind, version, reason):
    before = store.read("manifest.json")
    with pytest.raises(ReferenceDataError, match=reason):
        ref.set_version(store, kind, version)
    assert store.read("manifest.json") == before


def test_set_version_to_a_broken_folder_leaves_the_manifest(store):
    before = store.read("manifest.json")
    store.create("event_types/v2/event_types.yaml", b"event_types: [\n")     # written by hand, never checked
    with pytest.raises(ReferenceDataError, match=r"(?s)event_types/v2/event_types\.yaml: .*was not changed$"):
        ref.set_version(store, "event_types", "v2")     # it wrote nothing, so names no folder
    assert store.read("manifest.json") == before


@pytest.mark.parametrize("make", [DirStore,
                                  lambda root: GcsStore("b", client=mock.Mock(bucket=mock.Mock(
                                      return_value=FakeBucket())))])
def test_set_version_cannot_undo_an_upload_that_lands_first(tmp_path, make):
    s = make(tmp_path / "bucket")
    upload(s, sources(tmp_path / "src"))
    upload(s, {"campaigns": sources(tmp_path / "q2")["campaigns"]})          # campaigns v2
    newer = sources(tmp_path / "q3")
    real_read, raced = ref.read_manifest, []

    def an_upload_lands_first(store, *args):
        manifest = real_read(store, *args)
        if not raced:
            raced.append(1)
            upload(store, {"catalog": newer["catalog"]})
        return manifest
    with mock.patch.object(ref, "read_manifest", side_effect=an_upload_lands_first), \
            pytest.raises(ReferenceDataError,
                          match=r"changed while this set-version ran.*nothing was changed.*Run the set-version again"):
        ref.set_version(s, "campaigns", "v1")
    assert load_reference(s).versions == {"campaigns": "v2", "catalog": "v2", "event_types": "v1",
                                          "dispositions": "v1"}


def test_the_command_sets_a_version(store, tmp_path, capsys):
    upload(store, {"campaigns": sources(tmp_path / "s")["campaigns"]})
    assert ref.main(["set-version", "--store", str(store.root), "--kind", "campaigns", "--version", "v1"]) == 0
    assert "campaigns v1, catalog v1" in capsys.readouterr().out
    assert ref.main(["set-version", "--store", str(store.root), "--kind", "campaigns", "--version", "v9"]) == 1
    assert "ERROR:" in capsys.readouterr().err and load_reference(store).versions["campaigns"] == "v1"


def _no_credentials():
    from google.auth.exceptions import DefaultCredentialsError  # noqa: PLC0415
    return mock.patch("google.cloud.storage.Client", side_effect=DefaultCredentialsError("none found"))


def test_no_google_credentials_is_a_reference_error():
    with _no_credentials(), pytest.raises(
            ReferenceDataError, match=r"^gs://b: no Google credentials: run gcloud auth application-default login$"):
        ref.open_store("gs://b")


def test_the_command_reports_missing_credentials(capsys):
    with _no_credentials():
        assert ref.main(["check", "--store", "gs://b"]) == 1
    assert capsys.readouterr().err.startswith("ERROR: gs://b: no Google credentials")


def test_the_eval_reports_missing_credentials():
    from evals.extract_eval import run  # noqa: PLC0415
    with _no_credentials(), pytest.raises(SystemExit, match=r"Reference data: gs://b: no Google credentials"):
        run._reference_and_priorities("gs://b")


@pytest.mark.parametrize("cmd,where,error,message", [
    ("upload", (FakeBlob, "upload_from_string"), Forbidden("denied"),
     r"gs://b/campaigns/v3/campaign_topics\.csv: 403 Forbidden: this account needs write access to the bucket$"),
    ("set-version", (FakeBlob, "upload_from_string"), Forbidden("denied"),
     r"gs://b/manifest\.json: 403 Forbidden: this account needs permission to overwrite it "
     r"\(storage\.objects\.create and storage\.objects\.delete\); nothing was changed$"),
    ("check", (FakeBlob, "download_as_bytes"), Forbidden("denied"),
     r"gs://b/manifest\.json: 403 Forbidden: this account needs read access to the bucket$"),
    ("upload", (FakeBucket, "get_blob"), RefreshError("expired"),
     r"gs://b/manifest\.json: the Google credentials have expired or were revoked: run "
     r"gcloud auth application-default login$"),
    ("set-version", (FakeBucket, "get_blob"), RefreshError("expired"), r"expired or were revoked"),
    ("upload", (FakeBucket, "list_blobs"), RetryError("Timeout of 20.0s exceeded", None),
     r"gs://b/campaigns/: RetryError: Timeout of 20\.0s exceeded"),
    ("set-version", (FakeBucket, "get_blob"), ServiceUnavailable("backend"),
     r"gs://b/manifest\.json: ServiceUnavailable: 503 backend"),
])
def test_a_bucket_failure_is_one_error_line_naming_the_object(tmp_path, capsys, cmd, where, error, message):
    bucket = FakeBucket()
    gcs = GcsStore("b", client=mock.Mock(bucket=mock.Mock(return_value=bucket)))
    upload(gcs, sources(tmp_path / "src"))
    upload(gcs, {"campaigns": sources(tmp_path / "q2")["campaigns"]})          # campaigns v2
    before = bucket.objects["manifest.json"]
    argv = {"check": ["check", "--store", "gs://b"],
            "upload": ["upload", "--store", "gs://b", "--campaigns", str(sources(tmp_path / "q3")["campaigns"])],
            "set-version": ["set-version", "--store", "gs://b", "--kind", "campaigns", "--version", "v1"]}[cmd]
    with mock.patch("google.cloud.storage.Client", return_value=mock.Mock(bucket=mock.Mock(return_value=bucket))), \
            mock.patch.object(*where, side_effect=error):
        assert ref.main(argv) == 1      # returned, not raised: no traceback
    err = capsys.readouterr().err
    assert err.startswith("ERROR: ") and err.count("\n") == 1 and re.search(message, err.rstrip("\n")), err
    assert "unreadable" not in err      # not wrapped a second time
    assert bucket.objects["manifest.json"] == before


_NOT_UPDATED = r"; gs://b/manifest\.json was not updated; campaigns/v2 were written but are not used$"
_MAYBE = (r"; gs://b/manifest\.json may not have been updated \(run check to see which versions are live\); "
          r"campaigns/v2 were written but may not be used$")


@pytest.mark.parametrize("error,message", [
    (Forbidden("denied"), r"gs://b/manifest\.json: 403 Forbidden: this account needs permission to overwrite it "
                          r"\(storage\.objects\.create and storage\.objects\.delete\)" + _NOT_UPDATED),
    (RefreshError("expired"), r"gs://b/manifest\.json: the Google credentials have expired" + ".*" + _NOT_UPDATED),
    (ServiceUnavailable("backend"), r"gs://b/manifest\.json: ServiceUnavailable: 503 backend" + _MAYBE),
    (RetryError("Timeout of 20.0s exceeded", None), r"gs://b/manifest\.json: RetryError: Timeout" + ".*" + _MAYBE),
    (TooManyRequests("slow down"), r"gs://b/manifest\.json: TooManyRequests: 429 slow down" + _MAYBE),
])
def test_a_manifest_write_that_fails_after_the_files_names_them(tmp_path, capsys, error, message):
    bucket = FakeBucket()
    gcs = GcsStore("b", client=mock.Mock(bucket=mock.Mock(return_value=bucket)))
    upload(gcs, sources(tmp_path / "src"))
    before = bucket.objects["manifest.json"]
    real = FakeBlob.upload_from_string

    def fail_on_manifest(blob, *args, **kwargs):
        if blob.name == "manifest.json":
            raise error
        return real(blob, *args, **kwargs)

    with mock.patch("google.cloud.storage.Client", return_value=mock.Mock(bucket=mock.Mock(return_value=bucket))), \
            mock.patch.object(FakeBlob, "upload_from_string", fail_on_manifest):
        assert ref.main(["upload", "--store", "gs://b", "--campaigns",
                         str(sources(tmp_path / "q2")["campaigns"])]) == 1
    err = capsys.readouterr().err.rstrip("\n")
    assert re.search(message, err), err
    assert bucket.objects["manifest.json"] == before
    assert any(n.startswith("campaigns/v2/") for n in bucket.objects)


def _lost_response(target):
    """upload_from_string that writes ``target`` and then fails as if the
    response was lost and GCS's retry of the conditional write got a 412."""
    real = FakeBlob.upload_from_string

    def write(blob, *args, **kwargs):
        real(blob, *args, **kwargs)
        if blob.name == target:
            raise PreconditionFailed(blob.name)
    return write


@pytest.mark.parametrize("target", ["manifest.json", "campaigns/v2/campaign_topics.csv"])
def test_a_retried_write_that_already_landed_is_ours_not_a_conflict(tmp_path, capsys, target):
    bucket = FakeBucket()
    gcs = GcsStore("b", client=mock.Mock(bucket=mock.Mock(return_value=bucket)))
    upload(gcs, sources(tmp_path / "src"))
    with mock.patch("google.cloud.storage.Client", return_value=mock.Mock(bucket=mock.Mock(return_value=bucket))), \
            mock.patch.object(FakeBlob, "upload_from_string", _lost_response(target)):
        assert ref.main(["upload", "--store", "gs://b", "--campaigns",
                         str(sources(tmp_path / "q2")["campaigns"])]) == 0, capsys.readouterr().err
    assert json.loads(bucket.objects["manifest.json"])["campaigns"] == "v2"
    assert bucket.held == set(bucket.objects) - {"manifest.json"}     # a retried write is held too


def test_a_version_file_that_differs_is_still_another_uploads(tmp_path):
    bucket = FakeBucket()
    gcs = GcsStore("b", client=mock.Mock(bucket=mock.Mock(return_value=bucket)))
    upload(gcs, sources(tmp_path / "src"))
    before = bucket.objects["manifest.json"]
    bucket.objects["campaigns/v2/campaign_topics.csv"] = b"theirs"     # lands after next_version listed
    bucket.generations["campaigns/v2/campaign_topics.csv"] = bucket.last = bucket.last + 1
    real = FakeBucket.list_blobs

    def without_theirs(self, prefix="", **kwargs):
        return [b for b in real(self, prefix, **kwargs) if b.name != "campaigns/v2/campaign_topics.csv"]

    with mock.patch.object(FakeBucket, "list_blobs", without_theirs), \
            pytest.raises(ReferenceDataError, match=r"gs://b/campaigns/v2/campaign_topics\.csv: already exists$"):
        upload(gcs, {"campaigns": sources(tmp_path / "q2")["campaigns"]})
    assert bucket.objects["manifest.json"] == before
    assert bucket.objects["campaigns/v2/campaign_topics.csv"] == b"theirs"


def test_a_conflicting_manifest_is_still_refused(tmp_path):
    bucket = FakeBucket()
    gcs = GcsStore("b", client=mock.Mock(bucket=mock.Mock(return_value=bucket)))
    upload(gcs, sources(tmp_path / "src"))
    real = FakeBlob.upload_from_string

    def theirs_first(blob, data, if_generation_match=None, **kwargs):
        if blob.name == "manifest.json":      # another set-version back to v1 lands first
            real(blob, bucket.objects["manifest.json"], timeout=1)
        return real(blob, data, if_generation_match=if_generation_match, **kwargs)

    with mock.patch.object(FakeBlob, "upload_from_string", theirs_first), \
            pytest.raises(ReferenceDataError, match=r"changed while this upload ran"):
        upload(gcs, {"campaigns": sources(tmp_path / "q2")["campaigns"]})


def test_a_read_back_that_fails_says_the_manifest_was_updated(tmp_path, capsys):
    bucket = FakeBucket()
    gcs = GcsStore("b", client=mock.Mock(bucket=mock.Mock(return_value=bucket)))
    upload(gcs, sources(tmp_path / "src"))
    before = bucket.objects["manifest.json"]
    real = FakeBlob.download_as_bytes

    def fail_after_switch(blob, *args, **kwargs):
        if bucket.objects["manifest.json"] != before:
            raise ServiceUnavailable("backend")
        return real(blob, *args, **kwargs)

    with mock.patch("google.cloud.storage.Client", return_value=mock.Mock(bucket=mock.Mock(return_value=bucket))), \
            mock.patch.object(FakeBlob, "download_as_bytes", fail_after_switch):
        assert ref.main(["upload", "--store", "gs://b", "--campaigns",
                         str(sources(tmp_path / "q2")["campaigns"])]) == 1
    err = capsys.readouterr().err.rstrip("\n")
    assert re.fullmatch(r"ERROR: gs://b/manifest\.json was updated, but reading it back failed: "
                        r"gs://b/manifest\.json: ServiceUnavailable: 503 backend", err), err
    assert json.loads(bucket.objects["manifest.json"])["campaigns"] == "v2"


def test_a_change_reminds_that_running_instances_keep_the_old_data(store, tmp_path, capsys):
    assert ref.main(["check", "--store", str(store.root)]) == 0
    assert ref.ROLLOUT_REMINDER not in capsys.readouterr().out
    assert ref.main(["upload", "--store", str(store.root), "--campaigns",
                     str(sources(tmp_path / "s")["campaigns"])]) == 0
    assert capsys.readouterr().out.rstrip("\n").endswith(ref.ROLLOUT_REMINDER)
    assert ref.main(["set-version", "--store", str(store.root), "--kind", "campaigns", "--version", "v1"]) == 0
    assert capsys.readouterr().out.rstrip("\n").endswith(ref.ROLLOUT_REMINDER)
    assert ref.main(["set-version", "--store", str(store.root), "--kind", "campaigns", "--version", "v1"]) == 0
    assert ref.ROLLOUT_REMINDER not in capsys.readouterr().out      # already v1: nothing changed


def test_both_catalog_readers_agree_on_crlf_in_a_cell(tmp_path):
    from app.extraction.catalog import (  # noqa: PLC0415
        CATALOG_FILES,
        load_catalog,
    )
    folder = tmp_path / "catalog"
    folder.mkdir()
    (folder / "universal_fields.csv").write_bytes(
        (HEADER + 'U-01,Contact,"Who was met.\r\nAnd their role.",1\n').encode("utf-8"))
    (folder / "vertical_fields.csv").write_bytes(VERTICAL.encode("utf-8"))
    by_path = load_catalog(folder)
    by_bytes = ref.parse_kind("catalog", {n: (folder / n).read_bytes() for n in CATALOG_FILES}, str(folder))
    assert by_path == by_bytes and by_path[0].captures == "Who was met.\r\nAnd their role."

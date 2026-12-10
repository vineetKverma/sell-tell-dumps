"""extract()'s reference data, versioned in Cloud Storage (AIML-3195).

Four kinds of reference data, each kept as numbered versions that are never
overwritten, plus a manifest naming the version in use:

    manifest.json                    {"campaigns": "v2", "catalog": "v1", ...}
    campaigns/v1/campaign_topics.csv
    catalog/v1/universal_fields.csv
    catalog/v1/vertical_fields.csv
    event_types/v1/event_types.yaml
    dispositions/v1/dispositions.yaml

The app loads it once at startup (``load_at_startup``); a missing,
unreadable or malformed file stops startup with a message naming the file.
A new version goes in with ``upload`` (validated first; an invalid file is not
uploaded) and is picked up at the next start, with no new image. The app and
the eval read it through the same ``load_reference``, and every record and
eval report carries the four version ids (``Reference.versions``).

    uv run python -m app.extraction.reference check  --store gs://<bucket>
    uv run python -m app.extraction.reference upload --store gs://<bucket> --campaigns <csv>

``--store`` is ``gs://<bucket>`` or a local folder laid out the same way.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import yaml

from app.extraction.campaigns import Registry, parse_registry
from app.extraction.catalog import (
    CATALOG_FILES,
    VERTICALS,
    Field,
    parse_catalog_file,
)
from app.extraction.dispositions import DISPOSITIONS, parse_dispositions
from app.extraction.extract import (  # NONE_FITS: the fallback code extract() needs
    NONE_FITS,
    EventTypes,
)

# The setting the deployed app reads: the bucket's name, without gs://.
BUCKET_ENV = "SELLNTELL_REFERENCE_BUCKET"
MANIFEST = "manifest.json"
KINDS: dict[str, tuple[str, ...]] = {
    "campaigns": ("campaign_topics.csv",),
    "catalog": CATALOG_FILES,
    "event_types": ("event_types.yaml",),
    "dispositions": ("dispositions.yaml",),
}
_VERSION = re.compile(r"^v([1-9]\d*)$")
# The rule goes into every prompt as it is; a cap keeps a pasted document out.
MAX_RULE_CHARS = 2000
MAX_EVENT_TYPE_CHARS = 40
# A bucket read that hangs stops startup after this many seconds, not the
# client's default of about two minutes.
GCS_TIMEOUT_S = 10
GCS_RETRY_S = 20
_ANY = object()       # replace(): no condition on what is there


class ReferenceDataError(RuntimeError):
    """Reference data that cannot be used; the message names the file."""


class StaleWrite(Exception):
    """replace() refused: the file changed since its generation was read."""


@dataclass(frozen=True)
class Reference:
    registry: Registry
    catalog: list[Field]
    event_types: EventTypes
    dispositions: dict[int, str]
    versions: dict[str, str] = field(default_factory=dict)   # kind -> "v1"; goes on every record


# --- where the files live -------------------------------------------------

class Store(Protocol):
    name: str

    def read(self, path: str) -> bytes: ...          # FileNotFoundError when absent
    def list(self, prefix: str) -> list[str]: ...
    def create(self, path: str, data: bytes) -> None: ...   # refuses to overwrite
    def generation(self, path: str) -> object: ...   # None when absent; changes on every write
    # With expected given: StaleWrite unless the file is still at that generation.
    def replace(self, path: str, data: bytes, expected: object = _ANY) -> None: ...


class DirStore:
    """A local folder laid out like the bucket (tests, a local eval run)."""

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root)
        self.name = str(self.root)

    def read(self, path: str) -> bytes:
        return (self.root / path).read_bytes()

    def list(self, prefix: str) -> list[str]:
        if not self.root.is_dir():
            return []
        names = (p.relative_to(self.root).as_posix() for p in self.root.rglob("*") if p.is_file())
        return sorted(n for n in names if n.startswith(prefix))

    def create(self, path: str, data: bytes) -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as fh:       # FileExistsError rather than overwrite
            fh.write(data)

    def generation(self, path: str) -> object:
        target = self.root / path
        return hashlib.sha256(target.read_bytes()).hexdigest() if target.is_file() else None

    def replace(self, path: str, data: bytes, expected: object = _ANY) -> None:
        if expected is not _ANY and self.generation(path) != expected:
            raise StaleWrite(path)
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


class GcsStore:
    """The bucket. Reads need storage.objects.get only."""

    def __init__(self, bucket: str, client=None) -> None:
        # Imported here, so tests and a local-folder run never load the client.
        from google.cloud.storage.retry import DEFAULT_RETRY  # noqa: PLC0415
        if client is None:
            from google.cloud import storage  # noqa: PLC0415
            client = storage.Client()
        self._bucket = client.bucket(bucket)
        self._limits = {"timeout": GCS_TIMEOUT_S, "retry": DEFAULT_RETRY.with_timeout(GCS_RETRY_S)}
        self.name = f"gs://{bucket}"

    def read(self, path: str) -> bytes:
        from google.api_core.exceptions import NotFound  # noqa: PLC0415
        try:
            return self._bucket.blob(path).download_as_bytes(**self._limits)
        except NotFound:
            raise FileNotFoundError(path) from None

    def list(self, prefix: str) -> list[str]:
        return sorted(b.name for b in self._bucket.list_blobs(prefix=prefix, **self._limits))

    def generation(self, path: str) -> object:
        blob = self._bucket.get_blob(path, **self._limits)
        return None if blob is None else blob.generation

    def create(self, path: str, data: bytes) -> None:
        from google.api_core.exceptions import (  # noqa: PLC0415
            PreconditionFailed,
        )
        try:     # generation 0: only if no object has that name, so a version is never overwritten
            self._bucket.blob(path).upload_from_string(data, if_generation_match=0, timeout=GCS_TIMEOUT_S)
        except PreconditionFailed:
            raise FileExistsError(path) from None

    def replace(self, path: str, data: bytes, expected: object = _ANY) -> None:
        from google.api_core.exceptions import (  # noqa: PLC0415
            PreconditionFailed,
        )
        # generation 0 when it was absent: only if there is still no such object
        condition = {} if expected is _ANY else {"if_generation_match": expected or 0}
        try:
            self._bucket.blob(path).upload_from_string(data, content_type="application/json",
                                                       timeout=GCS_TIMEOUT_S, **condition)
        except PreconditionFailed:
            raise StaleWrite(path) from None


def open_store(spec: str) -> Store:
    if spec[:len("gs://")].lower() == "gs://":     # GS://b is the bucket too, not a folder named GS:
        bucket = spec[len("gs://"):].strip("/")
        if not bucket or "/" in bucket:
            raise ReferenceDataError(f"{spec}: expected gs://<bucket>")
        return GcsStore(bucket)
    return DirStore(spec)


# --- reading and checking one kind ---------------------------------------

def _text(data: bytes) -> str:
    return data.decode("utf-8-sig")


def parse_event_types(text: str) -> EventTypes:
    """The event types and the prompt's rule for choosing one. The rule must
    name every type in double quotes, so no type is left without a rule.

    The other way round (a quoted name in the rule that is not a type) is not
    checked: the rule also quotes what reps say, such as "she told me", and the
    response schema refuses any value outside the list."""
    data = yaml.safe_load(text)
    types = data.get("event_types") if isinstance(data, dict) else None
    if not isinstance(types, list) or not types:
        raise ValueError("expected a non-empty 'event_types' list")
    if not all(isinstance(t, str) and t.strip() for t in types):
        raise ValueError("every event type must be non-empty text")
    names = tuple(t.strip() for t in types)
    bad = [n for n in names if '"' in n or "\n" in n or len(n) > MAX_EVENT_TYPE_CHARS]
    if bad:
        raise ValueError(f"an event type must be one line of at most {MAX_EVENT_TYPE_CHARS} "
                         f"characters, with no double quote: {bad[0][:60]!r}")
    if len({n.casefold() for n in names}) != len(names):
        raise ValueError("an event type is listed twice (case ignored)")
    rule = data.get("rule")
    if not isinstance(rule, str) or not rule.strip().startswith("- "):
        raise ValueError("expected a 'rule' for choosing the event type, starting with '- '")
    if len(rule.rstrip()) > MAX_RULE_CHARS:     # as it goes into the prompt
        raise ValueError(f"the rule has {len(rule.rstrip())} characters; at most {MAX_RULE_CHARS}")
    unnamed = [n for n in names if f'"{n}"' not in rule]
    if unnamed:
        raise ValueError(f"the rule does not name {', '.join(unnamed)}")
    return EventTypes(names, rule.rstrip() + chr(10))


def _check_catalog(fields: list[Field]) -> None:
    ids = [f.id for f in fields]
    if len(set(ids)) != len(ids):
        raise ValueError("a field id is listed twice")
    if not any(i.startswith("U-") for i in ids):
        raise ValueError("no universal (U-) fields")
    absent = [v for v in VERTICALS if not any(i.startswith(f"{v}-") for i in ids)]
    if absent:
        raise ValueError(f"no fields for vertical {', '.join(absent)}")


def parse_kind(kind: str, files: dict[str, bytes], where: str):
    """One kind's data from its files' bytes. Any problem is a
    ReferenceDataError naming the file (``where`` is its folder)."""
    def fail(name: str, exc: Exception) -> ReferenceDataError:
        return ReferenceDataError(f"{where}/{name}: {exc}")

    if kind == "catalog":
        fields: list[Field] = []
        for name in CATALOG_FILES:
            try:
                part = parse_catalog_file(_text(files[name]))
            except Exception as exc:
                raise fail(name, exc) from None
            if not part:
                raise fail(name, ValueError("no fields"))
            fields += part
        try:
            _check_catalog(fields)
        except ValueError as exc:
            raise ReferenceDataError(f"{where}: {exc}") from None
        return fields
    (name,) = KINDS[kind]
    try:
        if kind == "campaigns":
            registry = parse_registry(files[name])
            if not len(registry):
                raise ValueError("no campaigns")
            return registry
        if kind == "event_types":
            return parse_event_types(_text(files[name]))
        if kind == "dispositions":
            codes = parse_dispositions(_text(files[name]))
            if NONE_FITS not in codes:
                raise ValueError(f"no code {NONE_FITS}, the fallback")
            return codes
    except Exception as exc:
        raise fail(name, exc) from None
    raise ReferenceDataError(f"unknown kind {kind!r}")


# --- the manifest and the whole set ---------------------------------------

def read_manifest(store: Store) -> dict[str, str]:
    where = f"{store.name}/{MANIFEST}"
    try:
        manifest = json.loads(store.read(MANIFEST).decode("utf-8"))
    except FileNotFoundError:
        raise ReferenceDataError(f"{where}: not found") from None
    except Exception as exc:
        raise ReferenceDataError(f"{where}: {type(exc).__name__}: {exc}"[:300]) from None
    if not isinstance(manifest, dict) or set(manifest) != set(KINDS):
        got = sorted(manifest) if isinstance(manifest, dict) else type(manifest).__name__
        raise ReferenceDataError(f"{where}: expected exactly {sorted(KINDS)}, got {got}")
    bad = {k: v for k, v in manifest.items() if not (isinstance(v, str) and _VERSION.match(v))}
    if bad:
        raise ReferenceDataError(f"{where}: not a version like v1: {bad}")
    return manifest


def load_reference(store: Store) -> Reference:
    """The four files the manifest names, read and checked."""
    manifest = read_manifest(store)
    versions = {kind: manifest[kind] for kind in KINDS}
    data = {}
    for kind, version in versions.items():
        folder = f"{kind}/{version}"
        files = {}
        for name in KINDS[kind]:
            try:
                files[name] = store.read(f"{folder}/{name}")
            except FileNotFoundError:
                raise ReferenceDataError(f"{store.name}/{folder}/{name}: not found") from None
            except Exception as exc:     # permission, network
                raise ReferenceDataError(
                    f"{store.name}/{folder}/{name}: unreadable: {type(exc).__name__}: {exc}"[:300]) from None
        data[kind] = parse_kind(kind, files, f"{store.name}/{folder}")
    return Reference(data["campaigns"], data["catalog"], data["event_types"], data["dispositions"],
                     dict(versions))


def notes(ref: Reference) -> list[str]:
    """What a check reports without refusing the data: campaign rows no visit
    can reach, and codes that differ from the agent's own disposition file,
    which the live agent still reads until it retires."""
    out = [f"campaigns: {n}" for n in ref.registry.notes()]
    try:
        bundled = parse_dispositions(DISPOSITIONS.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        bundled = None
    if bundled is not None and bundled != ref.dispositions:
        out.append(f"dispositions: differ from the agent's {DISPOSITIONS.name}, which the live agent still uses")
    return out


# --- the deployed app -------------------------------------------------------

_current: Reference | None = None


def load_at_startup(environ=os.environ, store: Store | None = None) -> Reference:
    """Called once when the app starts; raises (stopping startup) when the
    bucket setting is missing or any file is."""
    global _current  # noqa: PLW0603 - one load per process, read through current()
    if store is None:
        bucket = (environ.get(BUCKET_ENV) or "").strip()
        if not bucket:
            raise ReferenceDataError(f"{BUCKET_ENV} is not set: the reference-data bucket is required")
        store = open_store(f"gs://{bucket}")
    _current = load_reference(store)
    return _current


def current() -> Reference:
    if _current is None:
        raise ReferenceDataError("reference data was not loaded at startup")
    return _current


# --- uploading a new version ------------------------------------------------

def next_version(store: Store, kind: str) -> str:
    """One past the highest vN folder of the kind; other names are skipped."""
    numbers = []
    for path in store.list(f"{kind}/"):
        folder, _, rest = path[len(kind) + 1:].partition("/")
        if rest and (m := _VERSION.match(folder)):
            numbers.append(int(m.group(1)))
    return f"v{max(numbers, default=0) + 1}"


def _read_source(kind: str, source: Path) -> dict[str, bytes]:
    """A kind's files from a local file (one-file kinds) or folder (the catalog)."""
    names = KINDS[kind]
    if source.is_dir():
        return {n: (source / n).read_bytes() for n in names if (source / n).is_file()}
    if len(names) == 1 and source.is_file():
        return {names[0]: source.read_bytes()}
    return {}


def upload(store: Store, sources: dict[str, Path]) -> dict[str, str]:
    """Check every given kind, then write each as its next version and point
    the manifest at it. Nothing is written unless all of them pass. Kinds not
    given keep their version; the first upload needs all four."""
    unknown = set(sources) - set(KINDS)
    if unknown:
        raise ReferenceDataError(f"unknown kind {', '.join(sorted(unknown))}")
    # Taken before the manifest is read: if another upload writes it after this, ours is refused.
    generation = store.generation(MANIFEST)
    try:
        manifest = read_manifest(store)
    except ReferenceDataError:
        if store.list(MANIFEST):        # there, but broken: fix it by hand, not over it
            raise
        manifest = {}
    if not manifest and set(sources) != set(KINDS):
        raise ReferenceDataError(f"{store.name} has no manifest yet: the first upload needs all of "
                                 f"{', '.join(KINDS)}")
    staged: dict[str, dict[str, bytes]] = {}
    for kind, source in sources.items():
        files = _read_source(kind, Path(source))
        missing = [n for n in KINDS[kind] if n not in files]
        if missing:
            raise ReferenceDataError(f"{source}: no {', '.join(missing)}")
        parse_kind(kind, files, str(source))      # an invalid file stops here, before any write
        staged[kind] = files
    new = dict(manifest)
    for kind, files in staged.items():
        version = next_version(store, kind)
        for name, data in files.items():
            try:
                store.create(f"{kind}/{version}/{name}", data)
            except FileExistsError:     # another upload got there first; the manifest is untouched
                raise ReferenceDataError(f"{store.name}/{kind}/{version}/{name}: already exists") from None
        new[kind] = version
    try:
        store.replace(MANIFEST, (json.dumps(new, indent=1, sort_keys=True) + "\n").encode("utf-8"),
                      expected=generation)
    except StaleWrite:      # another upload changed it: writing ours would undo theirs
        folders = ", ".join(f"{k}/{v}" for k, v in new.items() if manifest.get(k) != v)
        raise ReferenceDataError(
            f"{store.name}/{MANIFEST} changed while this upload ran (another upload?), so it was not "
            f"updated; {folders} were written but are not used. Run the upload again.") from None
    load_reference(store)     # what the app will read at its next start
    return new


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="extract()'s reference data: check it, or upload a new version.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    check = sub.add_parser("check", help="load what the manifest names, as the app does at startup")
    check.add_argument("--store", required=True, help="gs://<bucket> or a local folder")
    up = sub.add_parser("upload", help="check the given files, then upload each as its next version")
    up.add_argument("--store", required=True, help="gs://<bucket> or a local folder")
    up.add_argument("--campaigns", type=Path, help="the Campaign Topics export (CSV)")
    up.add_argument("--catalog", type=Path, help="folder with universal_fields.csv and vertical_fields.csv")
    up.add_argument("--event-types", type=Path, help="event_types.yaml")
    up.add_argument("--dispositions", type=Path, help="dispositions.yaml")
    args = ap.parse_args(argv)
    try:
        store = open_store(args.store)
        if args.cmd == "check":
            ref = load_reference(store)
        else:
            sources = {k: v for k, v in (("campaigns", args.campaigns), ("catalog", args.catalog),
                                         ("event_types", args.event_types),
                                         ("dispositions", args.dispositions)) if v}
            if not sources:
                ap.error("give at least one of --campaigns, --catalog, --event-types, --dispositions")
            upload(store, sources)
            ref = load_reference(store)
    except ReferenceDataError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"{store.name}: " + ", ".join(f"{k} {v}" for k, v in ref.versions.items()))
    print(f"campaigns {len(ref.registry)}, fields {len(ref.catalog)}, event types {len(ref.event_types.names)}, "
          f"codes {len(ref.dispositions)}")
    for note in notes(ref):
        print(f"NOTE: {note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

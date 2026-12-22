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
uploaded) and is picked up at the next start, with no new image; going back is
``set-version``, with the same checks. The app and
the eval read it through the same ``load_reference``, and every record and
eval report carries the four version ids (``Reference.versions``).

    uv run python -m app.extraction.reference check  --store gs://<bucket>
    uv run python -m app.extraction.reference upload --store gs://<bucket> --campaigns <csv>
    uv run python -m app.extraction.reference set-version --store gs://<bucket> --kind campaigns --version v1

``--store`` is ``gs://<bucket>`` or a local folder laid out the same way.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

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
_VERSION = re.compile(r"v([1-9]\d*)")     # always fullmatch: "v1\n" is not a version
# The rule goes into every prompt as it is; a cap keeps a pasted document out.
MAX_RULE_CHARS = 2000
MAX_EVENT_TYPE_CHARS = 40
# Every instance downloads every file at startup: a wrong file (a whole export)
# is refused at upload, not found at the next deploy. The campaign export is
# about 0.5 MB.
MAX_FILE_BYTES = 5_000_000
# The dictation block's markers in the prompt; the rule and types cannot hold them.
BLOCK_MARKERS = ("<<<", ">>>")
# A bucket read that hangs stops startup after this many seconds, not the
# client's default of about two minutes.
GCS_TIMEOUT_S = 10
GCS_RETRY_S = 20
_ANY = object()       # replace(): no condition on what is there
ROLLOUT_REMINDER = ("Running instances keep the old data until a new revision is deployed: "
                    "see Rolling out in evals/README.md.")


class ReferenceDataError(RuntimeError):
    """Reference data that cannot be used; the message names the file.
    ``definitive`` is False when a bucket write may have landed anyway (a 5xx,
    a timeout, retries used up: the response was lost, not the request)."""

    def __init__(self, message: str, definitive: bool = True):
        super().__init__(message)
        self.definitive = definitive


class StaleWrite(Exception):
    """replace() refused: the file changed since its generation was read."""


@dataclass(frozen=True)
class Reference:
    registry: Registry
    catalog: list[Field]
    event_types: EventTypes
    dispositions: dict[int, str]
    versions: dict[str, str] = field(default_factory=dict)   # kind -> "v1"; goes on every record
    # kind -> sha256 of the bytes read: a local folder's "v1" can hold anything
    digests: dict[str, str] = field(default_factory=dict)
    # kinds the manifest names that this code does not read (added by a newer image)
    ignored: tuple[str, ...] = ()


# --- where the files live -------------------------------------------------

class Store(Protocol):
    name: str

    def read(self, path: str) -> bytes: ...          # FileNotFoundError when absent
    def list(self, prefix: str) -> list[str]: ...
    def create(self, path: str, data: bytes) -> None: ...   # refuses to overwrite
    def hold(self, path: str) -> None: ...           # no overwrite or delete until released on purpose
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

    def hold(self, path: str) -> None:
        """A local folder has no hold; create already refuses to overwrite."""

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
    """The bucket. Reads need storage.objects.get only; an upload also needs
    storage.objects.update, to put the hold on each version file."""

    def __init__(self, bucket: str, client=None) -> None:
        # Imported here, so tests and a local-folder run never load the client.
        from google.cloud.storage.retry import DEFAULT_RETRY  # noqa: PLC0415
        if client is None:
            from google.auth.exceptions import (  # noqa: PLC0415
                DefaultCredentialsError,
            )
            from google.cloud import storage  # noqa: PLC0415
            try:
                client = storage.Client()
            except DefaultCredentialsError:
                raise ReferenceDataError(f"gs://{bucket}: no Google credentials: run "
                                         "gcloud auth application-default login") from None
        self._bucket = client.bucket(bucket)
        self._limits = {"timeout": GCS_TIMEOUT_S, "retry": DEFAULT_RETRY.with_timeout(GCS_RETRY_S)}
        self.name = f"gs://{bucket}"

    @contextlib.contextmanager
    def _errors(self, path: str, need: str):
        """Any other bucket failure (no access, expired credentials, retries
        used up) as a ReferenceDataError naming the object, not a traceback."""
        from google.api_core.exceptions import (  # noqa: PLC0415
            ClientError,
            Forbidden,
            GoogleAPIError,
        )
        from google.auth.exceptions import (  # noqa: PLC0415
            GoogleAuthError,
            RefreshError,
        )
        where = f"{self.name}/{path}"
        try:
            yield
        except Forbidden:
            raise ReferenceDataError(f"{where}: 403 Forbidden: this account needs {need}") from None
        except RefreshError:
            raise ReferenceDataError(f"{where}: the Google credentials have expired or were revoked: run "
                                     "gcloud auth application-default login") from None
        except GoogleAuthError as exc:      # refused before anything was sent
            raise ReferenceDataError(f"{where}: {type(exc).__name__}: {exc}"[:300]) from None
        except GoogleAPIError as exc:       # covers RetryError
            # a 4xx was refused; a 5xx, 408, 429, timeout or RetryError may have been applied
            definitive = isinstance(exc, ClientError) and exc.code not in {408, 429}
            raise ReferenceDataError(f"{where}: {type(exc).__name__}: {exc}"[:300], definitive) from None

    def read(self, path: str) -> bytes:
        from google.api_core.exceptions import NotFound  # noqa: PLC0415
        with self._errors(path, "read access to the bucket"):
            try:
                return self._bucket.blob(path).download_as_bytes(**self._limits)
            except NotFound:
                raise FileNotFoundError(path) from None

    def list(self, prefix: str) -> list[str]:
        with self._errors(prefix, "read access to the bucket"):
            return sorted(b.name for b in self._bucket.list_blobs(prefix=prefix, **self._limits))

    def generation(self, path: str) -> object:
        with self._errors(path, "read access to the bucket"):
            blob = self._bucket.get_blob(path, **self._limits)
        return None if blob is None else blob.generation

    def create(self, path: str, data: bytes) -> None:
        from google.api_core.exceptions import (  # noqa: PLC0415
            PreconditionFailed,
        )
        with self._errors(path, "write access to the bucket"):
            try:     # generation 0: only if no object has that name, so a version is never overwritten
                self._bucket.blob(path).upload_from_string(data, if_generation_match=0, timeout=GCS_TIMEOUT_S)
            except PreconditionFailed:
                raise FileExistsError(path) from None

    def hold(self, path: str) -> None:
        """A temporary hold: Cloud Storage refuses to overwrite or delete the
        file, for any account, until the hold is removed on purpose. The upload
        call cannot set it, so it is a second call, on the generation read here."""
        from google.api_core.exceptions import NotFound  # noqa: PLC0415
        with self._errors(path, "storage.objects.update, to hold the file"):
            blob = self._bucket.get_blob(path, **self._limits)
            if blob is None:
                raise NotFound(path)
            if not blob.temporary_hold:
                blob.temporary_hold = True
                blob.patch(if_generation_match=blob.generation, timeout=GCS_TIMEOUT_S)

    def replace(self, path: str, data: bytes, expected: object = _ANY) -> None:
        from google.api_core.exceptions import (  # noqa: PLC0415
            PreconditionFailed,
        )
        # generation 0 when it was absent: only if there is still no such object
        condition = {} if expected is _ANY else {"if_generation_match": expected or 0}
        # replacing an object is a delete as well as a create, so a 403 here is that permission
        with self._errors(path, "permission to overwrite it (storage.objects.create and storage.objects.delete)"):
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


def _event_type_names(types: list) -> tuple[str, ...]:
    if not all(isinstance(t, str) and t.strip() for t in types):
        raise ValueError("every event type must be non-empty text")
    names = tuple(t.strip() for t in types)
    bad = [n for n in names if '"' in n or "\n" in n or len(n) > MAX_EVENT_TYPE_CHARS]
    if bad:
        raise ValueError(f"an event type must be one line of at most {MAX_EVENT_TYPE_CHARS} "
                         f"characters, with no double quote: {bad[0][:60]!r}")
    if len({n.casefold() for n in names}) != len(names):
        raise ValueError("an event type is listed twice (case ignored)")
    return names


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
    names = _event_type_names(types)
    rule = data.get("rule")
    if not isinstance(rule, str) or not rule.strip().startswith("- "):
        raise ValueError("expected a 'rule' for choosing the event type, starting with '- '")
    if len(rule.rstrip()) > MAX_RULE_CHARS:     # as it goes into the prompt
        raise ValueError(f"the rule has {len(rule.rstrip())} characters; at most {MAX_RULE_CHARS}")
    if any(m in s for s in (*names, rule) for m in BLOCK_MARKERS):
        raise ValueError(f"{' and '.join(BLOCK_MARKERS)} mark the dictation in the prompt; "
                         "the event types and the rule cannot hold them")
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


def _parse_catalog(files: dict[str, bytes], where: str, fail) -> list[Field]:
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


def parse_kind(kind: str, files: dict[str, bytes], where: str):
    """One kind's data from its files' bytes. Any problem is a
    ReferenceDataError naming the file (``where`` is its folder)."""
    def fail(name: str, exc: Exception) -> ReferenceDataError:
        return ReferenceDataError(f"{where}/{name}: {exc}")

    for name, data in files.items():
        if len(data) > MAX_FILE_BYTES:
            raise fail(name, ValueError(f"{len(data):,} bytes; at most {MAX_FILE_BYTES:,}"))
    if kind == "catalog":
        return _parse_catalog(files, where, fail)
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

def read_manifest(store: Store, supplied: frozenset[str] | None = None) -> dict[str, Any]:
    where = f"{store.name}/{MANIFEST}"
    try:
        manifest = json.loads(store.read(MANIFEST).decode("utf-8"))
    except FileNotFoundError:
        raise ReferenceDataError(f"{where}: not found") from None
    except ReferenceDataError:      # the bucket's own message already names the file
        raise
    except Exception as exc:
        raise ReferenceDataError(f"{where}: {type(exc).__name__}: {exc}"[:300]) from None
    return _check_manifest(manifest, where, supplied)


def _flag(kind: str) -> str:
    """The upload command's option for a kind: event_types is --event-types."""
    return "--" + kind.replace("_", "-")


def _check_manifest(manifest: object, where: str, supplied: frozenset[str] | None = None) -> dict[str, Any]:
    """The manifest as stored. It must name a version of each kind this code
    reads, except the kinds in `supplied`: those an upload was given (None: not
    an upload), so it can add one the stored manifest lacks. A kind it does not
    know (one a newer image added) is neither read nor checked, so it cannot
    stop this image from starting, and it is kept when upload or set-version
    rewrite the manifest, so this image does not drop it. Only the values of
    KINDS are checked to be versions (str); any other value can be anything."""
    if not isinstance(manifest, dict):
        raise ReferenceDataError(f"{where}: expected a version of each of {sorted(KINDS)}, "
                                 f"got {type(manifest).__name__}")
    missing = sorted(set(KINDS) - set(manifest) - (supplied or frozenset()))
    if missing:
        hint = "" if supplied is None else (
            f"; give {' '.join(map(_flag, missing))} in the same upload to add {'it' if len(missing) == 1 else 'them'}")
        raise ReferenceDataError(f"{where}: expected a version of each of {sorted(KINDS)}, got {sorted(manifest)}; "
                                 f"missing: {', '.join(missing)}{hint}")
    bad = {k: manifest[k] for k in KINDS
           if k in manifest and not (isinstance(manifest[k], str) and _VERSION.fullmatch(manifest[k]))}
    if bad:
        raise ReferenceDataError(f"{where}: not a version like v1: {bad}")
    return manifest


def _digest(files: dict[str, bytes]) -> str:
    h = hashlib.sha256()
    for name in sorted(files):
        h.update(name.encode("utf-8") + b"\0" + hashlib.sha256(files[name]).digest())
    return h.hexdigest()


def load_reference(store: Store, manifest: dict[str, str] | None = None) -> Reference:
    """The four files the manifest names, read and checked. With ``manifest``
    given, the set it would name, before it is written."""
    if manifest is None:
        manifest = read_manifest(store)
    else:
        manifest = _check_manifest(manifest, f"{store.name}/{MANIFEST} (new)")
    versions = {kind: manifest[kind] for kind in KINDS}
    data, digests = {}, {}
    for kind, version in versions.items():
        folder = f"{kind}/{version}"
        files = {}
        for name in KINDS[kind]:
            try:
                files[name] = store.read(f"{folder}/{name}")
            except FileNotFoundError:
                raise ReferenceDataError(f"{store.name}/{folder}/{name}: not found") from None
            except ReferenceDataError:
                raise
            except Exception as exc:     # permission, network
                raise ReferenceDataError(
                    f"{store.name}/{folder}/{name}: unreadable: {type(exc).__name__}: {exc}"[:300]) from None
        data[kind] = parse_kind(kind, files, f"{store.name}/{folder}")
        digests[kind] = _digest(files)
    return Reference(data["campaigns"], data["catalog"], data["event_types"], data["dispositions"],
                     dict(versions), digests, tuple(sorted(set(manifest) - set(KINDS))))


def notes(ref: Reference) -> list[str]:
    """What a check reports without refusing the data: campaign rows tagged
    with no known vertical, rows hidden behind an earlier row of the same
    title for the same vertical, and codes that differ from the agent's own
    disposition file, which the live agent still reads until it retires."""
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


def loaded_line(ref: Reference) -> str:
    """The versions in use and the first 8 of each kind's sha256, as the app
    logs them at startup and the command prints them: a file replaced by hand
    inside a version folder still says v1, but not the same sha256."""
    versions = ", ".join(f"{k} {v}" for k, v in ref.versions.items())
    shas = ", ".join(f"{k} {d[:8]}" for k, d in ref.digests.items())
    line = f"{versions}; sha256 {shas}" if shas else versions
    return f"{line}; not read by this version: {', '.join(ref.ignored)}" if ref.ignored else line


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
        if rest and (m := _VERSION.fullmatch(folder)):
            numbers.append(int(m.group(1)))
    return f"v{max(numbers, default=0) + 1}"


def _read_source(kind: str, source: Path) -> dict[str, bytes]:
    """A kind's files from a local file (one-file kinds) or folder (the catalog)."""
    names = KINDS[kind]
    if source.is_dir():
        paths = {n: source / n for n in names if (source / n).is_file()}
    elif len(names) == 1 and source.is_file():
        paths = {names[0]: source}
    else:
        return {}
    for path in paths.values():     # before reading it: a whole export is not loaded to be refused
        if path.stat().st_size > MAX_FILE_BYTES:
            raise ReferenceDataError(f"{path}: {path.stat().st_size:,} bytes; at most {MAX_FILE_BYTES:,}")
    return {n: p.read_bytes() for n, p in paths.items()}


def upload(store: Store, sources: dict[str, Path]) -> dict[str, Any]:
    """Check every given kind, then write each as its next version and point
    the manifest at it. Nothing is written unless all of them pass, and the
    manifest moves only if the whole set it would name loads. Kinds not given
    keep their version; the first upload needs all four. A stored manifest
    without one of them (a kind added in this image) is taken only when that
    kind is given here, so a new kind goes out data first."""
    unknown = set(sources) - set(KINDS)
    if unknown:
        raise ReferenceDataError(f"unknown kind {', '.join(sorted(unknown))}")
    # Taken before the manifest is read: if another upload writes it after this, ours is refused.
    generation = store.generation(MANIFEST)
    try:
        manifest = read_manifest(store, frozenset(sources))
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
            path = f"{kind}/{version}/{name}"
            try:
                store.create(path, data)
            except FileExistsError:
                # same bytes: ours, a retried write whose first response was lost
                if store.read(path) != data:
                    # another upload got there first; the manifest is untouched
                    raise ReferenceDataError(f"{store.name}/{path}: already exists") from None
            store.hold(path)       # also on a retried write: it landed without its hold
        new[kind] = version
    folders = ", ".join(f"{k}/{v}" for k, v in new.items() if manifest.get(k) != v)
    _switch(store, new, generation, "upload", written=folders)
    return new


def set_version(store: Store, kind: str, version: str) -> tuple[dict[str, Any], bool]:
    """Point one kind at a version already in the store (going back, or
    forward again), with the same checks as an upload: the set it would name
    must load, and the manifest must not have changed since it was read.
    Returns the manifest and whether it changed (False: already there)."""
    if kind not in KINDS:
        raise ReferenceDataError(f"unknown kind {kind!r}; one of {', '.join(KINDS)}")
    if not _VERSION.fullmatch(version):
        raise ReferenceDataError(f"{version!r}: not a version like v1")
    generation = store.generation(MANIFEST)
    manifest = read_manifest(store)
    if manifest[kind] == version:
        return manifest, False
    new = {**manifest, kind: version}
    _switch(store, new, generation, "set-version")
    return new, True


def _switch(store: Store, new: dict[str, Any], generation: object, action: str, written: str = "") -> None:
    """Write the manifest, only if the set it names loads and nobody wrote the
    manifest since ``generation`` was read; then read it back as the app will.
    ``written``: the folders an upload has already written, named on failure so
    nobody takes them for live."""
    unused = f"{written} were written but are not used" if written else "nothing was changed"
    try:
        load_reference(store, new)
    except ReferenceDataError as exc:
        tail = f"; {unused}" if written else ""
        raise ReferenceDataError(f"{exc}; {store.name}/{MANIFEST} was not changed{tail}") from None
    try:
        store.replace(MANIFEST, (json.dumps(new, indent=1, sort_keys=True) + "\n").encode("utf-8"),
                      expected=generation)
    except StaleWrite:
        if not _names(store, new):     # another upload changed it: writing ours would undo theirs
            raise ReferenceDataError(
                f"{store.name}/{MANIFEST} changed while this {action} ran (another upload?), so it was "
                f"not updated; {unused}. Run the {action} again.") from None
        # else ours landed and a retry of it was refused: carry on to the read-back
    except ReferenceDataError as exc:
        if exc.definitive:      # refused: no access, credentials
            tail = f"{store.name}/{MANIFEST} was not updated; {unused}" if written else unused
        else:                   # the write may have landed and only the answer was lost
            tail = (f"{store.name}/{MANIFEST} may not have been updated (run check to see which "
                    "versions are live)") + (f"; {written} were written but may not be used" if written else "")
        raise ReferenceDataError(f"{exc}; {tail}") from None
    try:
        load_reference(store)     # what the app will read at its next start
    except ReferenceDataError as exc:
        raise ReferenceDataError(f"{store.name}/{MANIFEST} was updated, but reading it back failed: {exc}") from None


def _names(store: Store, manifest: dict[str, str]) -> bool:
    """Whether the stored manifest already names exactly this set."""
    try:
        return read_manifest(store) == manifest
    except ReferenceDataError:
        return False


_UPLOAD_HELP = {"campaigns": "the Campaign Topics export (CSV)",
                "catalog": f"folder with {' and '.join(CATALOG_FILES)}"}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="extract()'s reference data: check it, or upload a new version.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    check = sub.add_parser("check", help="load what the manifest names, as the app does at startup")
    check.add_argument("--store", required=True, help="gs://<bucket> or a local folder")
    up = sub.add_parser("upload", help="check the given files, then upload each as its next version")
    up.add_argument("--store", required=True, help="gs://<bucket> or a local folder")
    for kind, files in KINDS.items():       # every kind has its option, so a new one can be uploaded
        up.add_argument(_flag(kind), type=Path, help=_UPLOAD_HELP.get(kind, " and ".join(files)))
    sv = sub.add_parser("set-version", help="point one kind at a version already uploaded (e.g. go back)")
    sv.add_argument("--store", required=True, help="gs://<bucket> or a local folder")
    sv.add_argument("--kind", required=True, choices=tuple(KINDS))
    sv.add_argument("--version", required=True, help="an uploaded version, e.g. v1")
    args = ap.parse_args(argv)
    sources = {}
    if args.cmd == "upload":
        sources = {k: v for k in KINDS if (v := getattr(args, k))}
        if not sources:
            ap.error(f"give at least one of {', '.join(map(_flag, KINDS))}")
    try:
        store = open_store(args.store)
        changed = args.cmd == "upload"
        if args.cmd == "set-version":
            _, changed = set_version(store, args.kind, args.version)
        elif args.cmd == "upload":
            upload(store, sources)
        ref = load_reference(store)
    except ReferenceDataError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"{store.name}: {loaded_line(ref)}")
    print(f"campaigns {len(ref.registry)}, fields {len(ref.catalog)}, event types {len(ref.event_types.names)}, "
          f"codes {len(ref.dispositions)}")
    for note in notes(ref):
        print(f"NOTE: {note}")
    if changed:
        print(ROLLOUT_REMINDER)
    return 0


if __name__ == "__main__":
    sys.exit(main())

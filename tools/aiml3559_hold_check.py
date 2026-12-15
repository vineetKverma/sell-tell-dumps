"""AIML-3559 check on dev: the upload command's hold really stops an overwrite.

Writes one scratch object (holdcheck/<random>.txt, outside every version
folder) through GcsStore.create, the call upload uses for version files, then:
the object carries a temporary hold; a plain overwrite is refused; after the
hold is removed it is deleted again. Run from the sell-n-tell folder:

    uv run python <this file> hds-sellntell-reference-dev
"""
from __future__ import annotations

import sys
import uuid

from google.api_core.exceptions import Forbidden
from google.cloud import storage

from app.extraction.reference import GcsStore


def main(bucket_name: str) -> int:
    path = f"holdcheck/{uuid.uuid4().hex[:12]}.txt"
    GcsStore(bucket_name).create(path, b"hold check\n")
    blob = storage.Client().bucket(bucket_name).get_blob(path)
    ok = True
    try:
        print(f"written: gs://{bucket_name}/{path}")
        print(f"temporary hold: {blob.temporary_hold}")
        ok &= blob.temporary_hold is True
        try:
            blob.upload_from_string(b"overwrite\n")
            print("overwrite: ACCEPTED (the hold did not stop it)")
            ok = False
        except Forbidden as exc:
            print(f"overwrite: refused ({exc.code})")
    finally:
        blob.temporary_hold = False
        blob.patch()
        blob.delete()
        print("cleaned up: hold removed, object deleted")
    print("HOLD CHECK OK" if ok else "HOLD CHECK FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))

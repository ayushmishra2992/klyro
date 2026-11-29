"""Make resumes uploaded by the original NextRoundAI code private.

Original uploads are public Cloudinary raw files (anyone with the link can
open them). This script switches each one to authenticated delivery, keeping
the same public id, and records the private storage descriptor on the resume
document. Afterwards the old public URL stops working and the owner opens
the file through GET /api/resume/file (short-lived signed link).

Usage (from the backend directory):

    python -m scripts.migrate_resumes_private [--limit N]
        Dry run (default). Reads MongoDB only; no Cloudinary or database
        writes. Prints counts.

    python -m scripts.migrate_resumes_private --apply --confirm-db <MONGO_DB_NAME> [--limit 1]
        Changes Cloudinary delivery type and updates ``resumes`` documents.
        Refuses to run unless --confirm-db matches the configured database.
        Use --limit 1 for a one-file pilot first.

Safety:
* Only documents that still have a public ``file_url`` and no ``storage``
  are considered; re-running is safe (already-migrated documents are skipped).
* Files that belong to a DIFFERENT Cloudinary account than the configured
  CLOUDINARY_CLOUD_NAME are reported and never touched (the configured
  credentials cannot change them).
* A document is updated only after Cloudinary confirms the change, and the
  update is conditional on the document still being unmigrated.
* Prints counts only -- no file names, URLs, user ids or emails.
"""
import argparse
import asyncio
import os
import sys
from datetime import datetime, timezone
from urllib.parse import urlsplit

UNMIGRATED = {
    "$or": [{"storage": {"$exists": False}}, {"storage": None}],
    "file_url": {"$nin": [None, ""]},
}


def classify(docs: list[dict], parse_id, parse_cloud, configured_cloud: str | None) -> dict:
    """Split legacy resumes into migratable / other-account / unrecognised."""
    groups = {"migratable": [], "foreign": [], "unparseable": []}
    for doc in docs:
        url = doc.get("file_url")
        public_id = parse_id(url)
        cloud = parse_cloud(url)
        if not public_id or not cloud:
            groups["unparseable"].append((doc, None))
        elif configured_cloud and cloud != configured_cloud:
            groups["foreign"].append((doc, public_id))
        else:
            groups["migratable"].append((doc, public_id))
    return groups


def select_batch(migratable: list, limit: int | None) -> list:
    return migratable if limit is None else migratable[:limit]


async def migrate_one(doc: dict, public_id: str, make_private, mark_migrated) -> bool:
    """Switch one file to private, then record it. Returns True on success."""
    try:
        storage = await asyncio.to_thread(make_private, public_id)
    except Exception as exc:  # pragma: no cover - depends on the account
        print(f"  failed: {type(exc).__name__} (document left unchanged)", file=sys.stderr)
        return False
    return await mark_migrated(doc["_id"], storage)


async def run(apply: bool, limit: int | None) -> dict:
    from app.database.database import db
    from app.services.cloudinary_service import cloud_name_from_url, make_private, public_id_from_url

    configured_cloud = os.getenv("CLOUDINARY_CLOUD_NAME") or None
    docs = await db.resumes.find(UNMIGRATED, {"file_url": 1}).to_list(length=None)
    groups = classify(docs, public_id_from_url, cloud_name_from_url, configured_cloud)
    batch = select_batch(groups["migratable"], limit)
    stats = {
        "configured_cloud_set": bool(configured_cloud),
        "public_resumes": len(docs),
        "migratable": len(groups["migratable"]),
        "other_account": len(groups["foreign"]),
        "unparseable": len(groups["unparseable"]),
        "this_run": len(batch),
        "migrated": 0,
    }
    if not apply:
        return stats

    async def mark_migrated(doc_id, storage) -> bool:
        result = await db.resumes.update_one(
            {"_id": doc_id, **UNMIGRATED},
            {
                "$set": {
                    "storage": storage,
                    "file_url": None,
                    "migrated_to_private_at": datetime.now(timezone.utc),
                }
            },
        )
        return result.modified_count == 1

    for doc, public_id in batch:
        if await migrate_one(doc, public_id, make_private, mark_migrated):
            stats["migrated"] += 1
    return stats


def positive_int(value: str) -> int:
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("--limit must be at least 1")
    return number


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="make files private (default is a dry run)")
    parser.add_argument("--confirm-db", help="required with --apply: the exact MONGO_DB_NAME being changed")
    parser.add_argument("--limit", type=positive_int, help="process at most N files (use 1 for a pilot)")
    args = parser.parse_args(argv)

    from app.core.config import MONGO_DB_NAME, MONGO_URI

    parts = urlsplit(MONGO_URI or "")
    port = f":{parts.port}" if parts.port else ""
    print(f"Target: {parts.scheme}://{parts.hostname or '?'}{port}  database={MONGO_DB_NAME}")

    if args.apply and args.confirm_db != MONGO_DB_NAME:
        print(
            f"Refusing to write: --confirm-db must be exactly '{MONGO_DB_NAME}' "
            f"(got {args.confirm_db!r}). Nothing was changed.",
            file=sys.stderr,
        )
        return 2
    if args.apply and not os.getenv("CLOUDINARY_CLOUD_NAME"):
        print("Refusing to write: CLOUDINARY_CLOUD_NAME is not set. Nothing was changed.", file=sys.stderr)
        return 2

    stats = asyncio.run(run(apply=args.apply, limit=args.limit))
    mode = "apply" if args.apply else "dry-run"
    print(
        f"[{mode}] public_resumes={stats['public_resumes']} migratable={stats['migratable']} "
        f"other_account={stats['other_account']} unrecognised_urls={stats['unparseable']} "
        f"this_run={stats['this_run']} migrated={stats['migrated']}"
    )
    if not stats["configured_cloud_set"]:
        print("Note: CLOUDINARY_CLOUD_NAME is not set, so files from other accounts cannot be detected.")
    if stats["other_account"]:
        print(
            f"Note: {stats['other_account']} file(s) belong to a different Cloudinary account and are skipped; "
            "they need that account's credentials or a re-upload."
        )
    if not args.apply:
        print(
            f"Dry run only: nothing was changed. An --apply run would make {stats['this_run']} "
            "file(s) private; their old public links would stop working."
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())

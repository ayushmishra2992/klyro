"""Build skill profiles from interviews completed before skill tracking existed.

Usage (from the backend directory):

    python -m scripts.backfill_skill_profiles
        Dry run (default). Reads only; writes nothing. Prints the target
        database and the changes an --apply run would make.

    python -m scripts.backfill_skill_profiles --apply --confirm-db <MONGO_DB_NAME>
        Writes profiles. Refuses to run unless --confirm-db exactly matches
        the configured database name.

Safety:
* Target comes from MONGO_URI / MONGO_DB_NAME (.env). The host is printed
  with credentials stripped; check it before applying.
* Dry run uses read operations only (find / find_one) and computes the new
  profiles in memory.
* --apply is additive: it creates or updates documents in ``skill_profiles``
  only. It never modifies or deletes interviews, users or any other collection.
* Idempotent: interviews already folded into a profile are skipped.
* Output contains no names, emails, user ids or answers -- users are shown
  as anonymous indexes and only skill names and counts are printed.
"""
import argparse
import asyncio
import sys
from collections import defaultdict
from urllib.parse import urlsplit


def describe_target() -> tuple[str, str]:
    from app.core.config import MONGO_DB_NAME, MONGO_URI

    parts = urlsplit(MONGO_URI or "")
    host = f"{parts.scheme}://{parts.hostname or '?'}" + (f":{parts.port}" if parts.port else "")
    return host, MONGO_DB_NAME


async def plan(details: bool) -> dict:
    """Read-only: compute what --apply would change."""
    from app.repositories.skill_profile_repository import get_completed_interviews, get_skill_profile
    from app.services.skill_profile_service import empty_profile, fold_interview

    interviews = await get_completed_interviews()
    by_user: dict[str, list[dict]] = defaultdict(list)
    for interview in interviews:
        by_user[interview["user_id"]].append(interview)

    summary = {
        "users": len(by_user),
        "interviews": len(interviews),
        "profiles_to_create": 0,
        "profiles_to_update": 0,
        "interviews_to_add": 0,
        "assessments_to_add": 0,
        "users_detail": [],
    }

    for index, (user_id, user_interviews) in enumerate(by_user.items(), start=1):
        stored = await get_skill_profile(user_id)
        profile = empty_profile(user_id)
        profile["processed_interviews"] = list((stored or {}).get("processed_interviews", []))
        before = {k: len(v.get("assessments", [])) for k, v in ((stored or {}).get("skills") or {}).items()}

        added = sum(1 for interview in user_interviews if fold_interview(profile, interview))
        if not added:
            continue
        summary["interviews_to_add"] += added
        summary["profiles_to_create" if stored is None else "profiles_to_update"] += 1
        new_assessments = {
            entry["display_name"]: len(entry["assessments"]) for entry in profile["skills"].values()
        }
        summary["assessments_to_add"] += sum(new_assessments.values())
        if details:
            summary["users_detail"].append(
                {
                    "user": f"user #{index}",
                    "action": "create" if stored is None else "update",
                    "interviews": added,
                    "skills": new_assessments,
                    "existing_skills": len(before),
                }
            )
    return summary


async def apply_all() -> int:
    from app.repositories.skill_profile_repository import get_completed_interviews
    from app.services.skill_profile_service import update_skill_profile

    added = 0
    for interview in await get_completed_interviews():
        if await update_skill_profile(interview):
            added += 1
    return added


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--apply", action="store_true", help="write profiles (default is a dry run)")
    parser.add_argument("--confirm-db", help="required with --apply: the exact MONGO_DB_NAME being written")
    parser.add_argument("--summary-only", action="store_true", help="dry run: hide the per-user preview")
    args = parser.parse_args(argv)

    host, db_name = describe_target()
    print(f"Target: {host}  database={db_name}")

    if args.apply:
        if args.confirm_db != db_name:
            print(
                f"Refusing to write: --confirm-db must be exactly '{db_name}' "
                f"(got {args.confirm_db!r}). Nothing was changed.",
                file=sys.stderr,
            )
            return 2
        added = asyncio.run(apply_all())
        print(f"[apply] database={db_name} interviews_added={added}")
        return 0

    s = asyncio.run(plan(details=not args.summary_only))
    print(
        f"[dry-run] database={db_name} users={s['users']} completed_interviews={s['interviews']} "
        f"interviews_to_add={s['interviews_to_add']}"
    )
    print(
        f"Expected changes in skill_profiles: create {s['profiles_to_create']} profile(s), "
        f"update {s['profiles_to_update']} profile(s), add {s['assessments_to_add']} skill assessment(s). "
        "No other collection is touched."
    )
    for u in s["users_detail"]:
        skills = ", ".join(f"{name} ({n})" for name, n in sorted(u["skills"].items()))
        print(f"  {u['user']}: {u['action']} profile, +{u['interviews']} interview(s); skills: {skills}")
    print("Dry run only: nothing was written. To apply: --apply --confirm-db " + db_name)
    return 0


if __name__ == "__main__":
    sys.exit(main())

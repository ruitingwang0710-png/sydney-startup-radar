#!/usr/bin/env python3
"""Validate data/companies.json against the project's data rules.

Rules enforced:
  - meta.last_verified is an ISO date (YYYY-MM-DD)
  - field ids are unique; every field has en, zh and at least 3 aliases
  - company ids are unique; required keys present
  - links are https URLs
  - every company field weight references a known field id and is 1..3
  - transparency rule: every field weight >= 2 has a written note
Run:  python3 scripts/validate_data.py
"""
import json
import re
import sys
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "companies.json"

REQUIRED_COMPANY_KEYS = [
    "id", "name", "tier", "sector", "tagline", "sydney", "traction",
    "funding", "hiring", "links", "fields", "notes",
]

VALID_TIERS = {"verified", "watchlist"}

errors = []


def err(msg: str) -> None:
    errors.append(msg)


def main() -> int:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    # --- meta ---
    meta = data.get("meta", {})
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(meta.get("last_verified", ""))):
        err("meta.last_verified must be an ISO date (YYYY-MM-DD)")

    # --- fields ---
    field_ids = []
    for f in data.get("fields", []):
        fid = f.get("id", "<missing>")
        field_ids.append(fid)
        if not f.get("en") or not f.get("zh"):
            err(f"field '{fid}': needs both 'en' and 'zh' labels")
        if len(f.get("aliases", [])) < 3:
            err(f"field '{fid}': needs at least 3 aliases")
    if len(field_ids) != len(set(field_ids)):
        err("duplicate field ids")
    known = set(field_ids)

    # --- companies ---
    seen = set()
    for c in data.get("companies", []):
        cid = c.get("id", "<missing>")
        if cid in seen:
            err(f"duplicate company id '{cid}'")
        seen.add(cid)

        for key in REQUIRED_COMPANY_KEYS:
            if key not in c:
                err(f"company '{cid}': missing key '{key}'")

        if c.get("tier") not in VALID_TIERS:
            err(f"company '{cid}': tier must be one of {sorted(VALID_TIERS)} (got {c.get('tier')!r})")

        sector = c.get("sector") or {}
        if not sector.get("en") or not sector.get("zh"):
            err(f"company '{cid}': sector needs 'en' and 'zh'")

        links = c.get("links") or {}
        for lk in ("website", "careers"):
            url = links.get(lk, "")
            if not str(url).startswith("https://"):
                err(f"company '{cid}': links.{lk} must be an https URL (got {url!r})")

        fields = c.get("fields") or {}
        notes = c.get("notes") or {}
        if not fields:
            err(f"company '{cid}': needs at least one field weight")
        for fid, w in fields.items():
            if fid not in known:
                err(f"company '{cid}': unknown field id '{fid}'")
            if not isinstance(w, int) or not 1 <= w <= 3:
                err(f"company '{cid}': weight for '{fid}' must be an int 1..3 (got {w!r})")
            if isinstance(w, int) and w >= 2 and not notes.get(fid):
                err(
                    f"company '{cid}': field '{fid}' has weight {w} but no note — "
                    "every weight >= 2 must explain why (transparency rule)"
                )
        for fid in notes:
            if fid not in fields:
                err(f"company '{cid}': note for '{fid}' has no matching field weight")

    if errors:
        print(f"FAIL — {len(errors)} problem(s):")
        for e in errors:
            print(f"  - {e}")
        return 1

    n_c = len(data.get("companies", []))
    n_f = len(field_ids)
    print(f"OK — {n_c} companies, {n_f} fields, last verified {meta.get('last_verified')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

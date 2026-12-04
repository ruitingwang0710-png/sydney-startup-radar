#!/usr/bin/env python3
"""Merge newly observed job titles from a research file into the ontology.

Usage:  python3 scripts/ingest_observed_titles.py research1.json [research2.json ...]

Research file format (what a scan produces):
  {"collected": "YYYY-MM-DD",
   "observed_titles": [{"title": ..., "employer": ..., "employer_type": ...,
                        "seniority": ..., "location": ..., "source_url": ...,
                        "source_platform": ..., "posting_period": ...,
                        "confidence": "verified|provisional",
                        "suggested_canonical": "<role id>", ...}],
   "relationship_observations": [...]}   # printed for manual review, never auto-added

Behaviour:
  - each observed title is attached to the role named by suggested_canonical;
    unknown role ids are reported, not invented
  - dedupe key: (title, employer), case-insensitive; an existing entry is kept,
    but its last_seen is refreshed and confidence upgraded if the new sighting
    is 'verified'
  - relationship observations are PRINTED for manual curation — edges enter
    data/job_ontology.json by hand, with evidence, and CI enforces the
    promotion rule (canonical needs verified + 2 URLs)
  - meta.last_updated is bumped; run scripts/validate_ontology.py afterwards
"""
import json
import sys
from datetime import date
from pathlib import Path

ONT_PATH = Path(__file__).resolve().parent.parent / "data" / "job_ontology.json"

KEEP_KEYS = [
    "title", "employer", "employer_type", "industry", "seniority", "location",
    "source_url", "source_platform", "posting_period", "eligibility", "timing",
    "confidence",
]


def main(paths):
    ont = json.loads(ONT_PATH.read_text(encoding="utf-8"))
    roles = {r["id"]: r for r in ont.get("roles", [])}
    today = date.today().isoformat()

    added, refreshed, unmapped, bad = 0, 0, [], 0
    pending_edges = []

    for p in paths:
        research = json.loads(Path(p).read_text(encoding="utf-8"))
        seen_date = research.get("collected") or today
        for o in research.get("observed_titles", []):
            rid = o.get("suggested_canonical")
            if rid not in roles:
                unmapped.append((o.get("title"), rid, p))
                continue
            if not str(o.get("source_url", "")).startswith("https://") or not o.get("title"):
                bad += 1
                continue
            role = roles[rid]
            existing = role.setdefault("observed_titles", [])
            key = (str(o["title"]).lower().strip(), str(o.get("employer", "")).lower().strip())
            hit = None
            for ex in existing:
                if (str(ex["title"]).lower().strip(), str(ex.get("employer", "")).lower().strip()) == key:
                    hit = ex
                    break
            if hit:
                hit["last_seen"] = max(str(hit.get("last_seen", "")), seen_date)
                if o.get("confidence") == "verified":
                    hit["confidence"] = "verified"
                refreshed += 1
            else:
                entry = {k: o[k] for k in KEEP_KEYS if o.get(k) is not None}
                entry["last_seen"] = seen_date
                entry.setdefault("confidence", "provisional")
                existing.append(entry)
                added += 1
        pending_edges.extend(research.get("relationship_observations", []))

    ont["meta"]["last_updated"] = today
    ONT_PATH.write_text(
        json.dumps(ont, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print(f"Ingested: {added} new observed titles, {refreshed} refreshed, {bad} rejected (missing title/https URL).")
    if unmapped:
        print(f"\nUNMAPPED ({len(unmapped)}) — no such canonical role; add the role first or fix the id:")
        for title, rid, src in unmapped:
            print(f"  - {title!r} -> {rid!r}  (from {src})")
    if pending_edges:
        print(f"\nRELATIONSHIP OBSERVATIONS ({len(pending_edges)}) — for manual review, NOT auto-added:")
        for e in pending_edges:
            print(f"  - [{e.get('type')}] {e.get('a')} <-> {e.get('b')}: {e.get('evidence', '')[:140]}")
    print("\nNow run: python3 scripts/validate_ontology.py")
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1:]))

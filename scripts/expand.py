#!/usr/bin/env python3
"""Turn target job titles into a leveled, explainable search plan.

This is the interface between the ontology and any discovery agent or job
board search: the agent runs Level 1 first and only moves down the ladder
while the adaptive-expansion rule says results are insufficient.

Usage:
  python3 scripts/expand.py "IT audit" "data analyst"
  python3 scripts/expand.py "AI governance" --background it-audit --json
  python3 scripts/expand.py "graduate program" --max-level 3

Hard constraints (work rights, location, paid-only, exclusions) are NOT part
of the plan on purpose: they filter results at evaluation (Stage B) and are
never relaxed by expansion.
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ontology_engine import Ontology  # noqa: E402

ONT = Path(__file__).resolve().parent.parent / "data" / "job_ontology.json"

STOP_RULE = (
    "Adaptive expansion: run Level 1; after each level, Stage-B-evaluate the new postings. "
    "Continue to the next level only while relevant results < your target N. "
    "Stop when N is met, when all levels are exhausted, or when a level adds no new relevant posting. "
    "Record per level: new relevant postings, duplicates, and any job titles the ontology did not know "
    "(feed them back with scripts/ingest_observed_titles.py)."
)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("targets", nargs="+", help="target role titles in free text")
    ap.add_argument("--background", nargs="*", default=[], help="role ids or titles describing the candidate's background (enables Level 5)")
    ap.add_argument("--max-level", type=int, default=5)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--ontology", default=str(ONT))
    a = ap.parse_args()

    ont = Ontology(a.ontology)
    targets, unknown = [], []
    for t in a.targets:
        m = ont.match_roles(t)
        if m:
            if m[0] not in targets:
                targets.append(m[0])
        else:
            unknown.append(t)
    background = []
    for b in a.background:
        rid = b if b in ont.roles else (ont.match_roles(b) or [None])[0]
        if rid and rid not in background:
            background.append(rid)

    levels = ont.expand(targets, background=background, max_level=a.max_level)
    false_friends = [f for f in ont.false_friends if f["looks_like"] in targets]

    if a.json:
        print(json.dumps({"targets": targets, "unknown_titles": unknown, "background": background,
                          "levels": levels, "false_friends": false_friends, "stop_rule": STOP_RULE,
                          "ontology_version": ont.meta.get("version")}, ensure_ascii=False, indent=2))
        return 0

    print(f"Ontology v{ont.meta.get('version')} · targets: " +
          ", ".join(f"{ont.roles[r]['canonical_title']} [{r}]" for r in targets))
    if unknown:
        print("Not in ontology yet (search literally, then ingest what you find): " + ", ".join(unknown))
    for lv in levels:
        print(f"\nLevel {lv['level']} — {lv['name']}")
        for r in lv["roles"]:
            via = r["via"]
            tag = "" if not via else f"  ← {via['type']} of {via['from']}" + ("" if via.get("status") == "canonical" else " (provisional)")
            print(f"  role: {ont.roles[r['id']]['canonical_title']}{tag}")
            if via and via.get("gap"):
                print(f"        gap to close: {via['gap']}")
        if lv["terms"]:
            print("  query: " + " OR ".join(f'"{t["term"]}"' if " " in t["term"] else t["term"] for t in lv["terms"]))
        if lv.get("signal_roles"):
            print(f"  + responsibility channel over {len(lv['signal_roles'])} roles' duty signals")
        if lv.get("needs_background"):
            print("  (skipped — pass --background to search transferable-skill roles)")
        for rt in lv.get("entry_routes", []):
            tag = "" if rt["status"] == "canonical" else " (provisional)"
            print(f"  why you fit {ont.roles[rt['to']]['canonical_title']}: {rt['from']} → {rt['to']}{tag}")
            print(f"        shared: {', '.join(rt['shared_skills'] or [])} · gap: {rt['gap']}")
    if false_friends:
        print("\nFalse friends — titles that look like your targets but are different work:")
        for f in false_friends:
            print(f"  ✗ {f['title']} ({f['employer']}): {f['why_different']}")
    print("\n" + STOP_RULE)
    return 0


if __name__ == "__main__":
    sys.exit(main())

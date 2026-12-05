#!/usr/bin/env python3
"""Validate data/job_ontology.json against the ontology evidence rules.

Rules enforced:
  - meta carries schema_version, version, last_updated (ISO), relationship_types,
    confidence_levels and families
  - role ids unique; every role has canonical_title, zh, family (known),
    definition, >=2 core_responsibilities, >=2 core_skills, >=1 alias
  - every observed title has title, employer, seniority, an https source_url,
    source_platform, last_seen (ISO) and a confidence label
  - relationships use only the six declared types, reference known role ids and
    carry written evidence plus confidence and status labels
  - the four relationship families stay distinct: title equivalence
    (equivalent), functional similarity (similar, cross_industry), skill overlap
    (skill_overlap) and career-transition feasibility (transition, pipeline)
  - skill_overlap and transition edges list shared_skills; transition edges
    state the gap; cross_industry edges name the industries
  - PROMOTION RULE: status "canonical" requires confidence "verified" and at
    least 2 URLs that are *verified observed postings of the edge's endpoint
    roles* — for symmetric types at least one on each side. Speculative edges
    therefore cannot be promoted by editing a label.
  - false friends name the role they look like, explain why they differ and
    carry an https source URL
  - eligibility read from a page other than the posting carries
    eligibility_source (https), eligibility_source_kind and eligibility_checked
    (ISO); the OK line reports the work-rights split
Run:  python3 scripts/validate_ontology.py
"""
import json
import re
import sys
from pathlib import Path

PATH = Path(__file__).resolve().parent.parent / "data" / "job_ontology.json"

REL_TYPES = {"equivalent", "similar", "cross_industry", "skill_overlap", "transition", "pipeline"}
DIRECTED = {"transition", "pipeline"}
CONFIDENCE = {"verified", "provisional"}
STATUS = {"canonical", "provisional"}
SENIORITY = {"intern", "graduate", "junior", "penultimate", "mid", "senior", "manager", "unspecified"}
ELIG_KEYS = ("eligibility_source", "eligibility_source_kind", "eligibility_checked")
ELIG_KINDS = {"posting", "job_board_copy", "official_program_page", "official_faq", "search_snippet"}

sys.path.insert(0, str(Path(__file__).resolve().parent))
from eval_expansion import work_rights  # noqa: E402  (one rule for site, eval and validator)

errors = []


def err(msg: str) -> None:
    errors.append(msg)


def iso(s) -> bool:
    return bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(s or "")))


def main() -> int:
    data = json.loads(PATH.read_text(encoding="utf-8"))

    meta = data.get("meta", {})
    for key in ("schema_version", "version", "relationship_types", "confidence_levels", "families"):
        if not meta.get(key):
            err(f"meta.{key} is required")
    if not iso(meta.get("last_updated")):
        err("meta.last_updated must be an ISO date (YYYY-MM-DD)")
    if set(meta.get("relationship_types", {})) != REL_TYPES:
        err(f"meta.relationship_types must define exactly {sorted(REL_TYPES)}")
    families = set(meta.get("families", {}))

    role_ids = []
    verified_urls = {}          # source_url -> role id, verified postings only
    n_obs = n_ver = 0
    wr_counts = {"citizen_pr_only": 0, "open": 0, "unknown": 0}
    for r in data.get("roles", []):
        rid = r.get("id", "<missing>")
        role_ids.append(rid)
        if not r.get("canonical_title") or not r.get("zh"):
            err(f"role '{rid}': needs canonical_title and zh")
        if r.get("family") not in families:
            err(f"role '{rid}': unknown family '{r.get('family')}'")
        if not r.get("definition"):
            err(f"role '{rid}': needs a responsibility-based definition")
        if len(r.get("core_responsibilities", [])) < 2:
            err(f"role '{rid}': needs >= 2 core_responsibilities")
        if len(r.get("core_skills", [])) < 2:
            err(f"role '{rid}': needs >= 2 core_skills")
        if len(r.get("aliases", [])) < 1:
            err(f"role '{rid}': needs >= 1 alias")
        if "signals" in r and not isinstance(r["signals"], list):
            err(f"role '{rid}': signals must be a list")
        for sen, titles in (r.get("seniority_variants") or {}).items():
            if sen not in SENIORITY:
                err(f"role '{rid}': unknown seniority '{sen}'")
            if not isinstance(titles, list):
                err(f"role '{rid}': seniority_variants.{sen} must be a list")
        seen_obs = set()
        for i, o in enumerate(r.get("observed_titles", [])):
            n_obs += 1
            where = f"role '{rid}' observed_titles[{i}]"
            for key in ("title", "employer", "employer_type", "source_platform"):
                if not o.get(key):
                    err(f"{where}: missing '{key}'")
            k = (str(o.get("title", "")).lower(), str(o.get("employer", "")).lower())
            if k in seen_obs:
                err(f"{where}: duplicate observed title {k}")
            seen_obs.add(k)
            if o.get("seniority") not in SENIORITY:
                err(f"{where}: seniority must be one of {sorted(SENIORITY)}")
            if not str(o.get("source_url", "")).startswith("https://"):
                err(f"{where}: source_url must be https (evidence rule)")
            if not iso(o.get("last_seen")):
                err(f"{where}: last_seen must be an ISO date")
            if o.get("confidence") not in CONFIDENCE:
                err(f"{where}: confidence must be one of {sorted(CONFIDENCE)}")
            if o.get("confidence") == "verified":
                n_ver += 1
                verified_urls[o.get("source_url")] = rid
            # Work-rights provenance: eligibility read from a page other than the
            # posting itself must name that page, its kind and the check date.
            if any(k in o for k in ELIG_KEYS):
                if not str(o.get("eligibility_source", "")).startswith("https://"):
                    err(f"{where}: eligibility_source must be https")
                if o.get("eligibility_source_kind") not in ELIG_KINDS:
                    err(f"{where}: eligibility_source_kind must be one of {sorted(ELIG_KINDS)}")
                if not iso(o.get("eligibility_checked")):
                    err(f"{where}: eligibility_checked must be an ISO date")
            wr_counts[work_rights(o.get("eligibility"))] += 1
    if len(role_ids) != len(set(role_ids)):
        err("duplicate role ids")
    known = set(role_ids)

    seen_edges = set()
    n_canonical = 0
    for i, e in enumerate(data.get("relationships", [])):
        where = f"relationships[{i}] ({e.get('type')}: {e.get('from')} -> {e.get('to')})"
        t = e.get("type")
        if t not in REL_TYPES:
            err(f"{where}: type must be one of {sorted(REL_TYPES)}")
        a, b = e.get("from"), e.get("to")
        if a not in known or b not in known:
            err(f"{where}: from/to must be known role ids")
        if a == b:
            err(f"{where}: from == to")
        key = (t, a, b) if t in DIRECTED else (t,) + tuple(sorted((str(a), str(b))))
        if key in seen_edges:
            err(f"{where}: duplicate edge")
        seen_edges.add(key)
        if not e.get("evidence"):
            err(f"{where}: written evidence is required for every edge")
        for u in e.get("urls", []):
            if not str(u).startswith("https://"):
                err(f"{where}: urls must be https")
        if e.get("confidence") not in CONFIDENCE:
            err(f"{where}: confidence must be one of {sorted(CONFIDENCE)}")
        if e.get("status") not in STATUS:
            err(f"{where}: status must be one of {sorted(STATUS)}")
        if e.get("status") == "canonical":
            n_canonical += 1
            backing = [verified_urls[u] for u in e.get("urls", []) if verified_urls.get(u) in (a, b)]
            two_sided = t in DIRECTED or {a, b} <= set(backing)
            if e.get("confidence") != "verified" or len(backing) < 2 or not two_sided:
                err(
                    f"{where}: status 'canonical' requires >= 2 URLs that are verified observed "
                    "postings of its endpoint roles (one per side for symmetric types) — promotion rule"
                )
        if t in ("skill_overlap", "transition") and not e.get("shared_skills"):
            err(f"{where}: {t} edges must list shared_skills")
        if t == "transition" and not e.get("gap"):
            err(f"{where}: transition edges must state the skills gap")
        if t == "cross_industry" and not e.get("industries"):
            err(f"{where}: cross_industry edges must list industries")

    for i, f in enumerate(data.get("false_friends", [])):
        where = f"false_friends[{i}] ({f.get('title')!r})"
        for key in ("title", "employer", "looks_like", "why_different"):
            if not f.get(key):
                err(f"{where}: missing '{key}'")
        if f.get("looks_like") not in known:
            err(f"{where}: looks_like must be a known role id")
        if f.get("actually_role") not in (None, *known):
            err(f"{where}: actually_role must be null or a known role id")
        if not str(f.get("source_url", "")).startswith("https://"):
            err(f"{where}: source_url must be https")

    if errors:
        print(f"FAIL — {len(errors)} problem(s):")
        for m in errors:
            print(f"  - {m}")
        return 1

    n_e = len(data.get("relationships", []))
    print(
        f"OK — {len(role_ids)} roles, {n_obs} observed titles ({n_ver} verified), "
        f"{n_e} relationships ({n_canonical} canonical), "
        f"{len(data.get('false_friends', []))} false friends, "
        f"ontology v{meta.get('version')} updated {meta.get('last_updated')}"
    )
    print(
        f"   work rights: {wr_counts['citizen_pr_only']} need PR/citizenship · "
        f"{wr_counts['open']} open to visa holders · {wr_counts['unknown']} uncertain"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

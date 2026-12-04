#!/usr/bin/env python3
"""Comparative test: literal-keyword baseline vs ontology expansion.

Corpus: data/benchmark/expansion_benchmark.json — real 2025-26 Australian
postings, labelled by responsibilities (incl. false friends: titles that
sound right but are different work).

Systems:
  baseline  the old scan approach: the target titles as literal keywords
  seed      ontology written BEFORE the posting research was read
            (data/benchmark/ontology_seed_v0.1.0.json)  -> out-of-sample
  current   data/job_ontology.json, built WITH that research  -> in-sample

Matching is identical for all three (whole-word title match with light
inflection). Recall is measured against labelled relevance, never against the
number of results. Hard constraints are applied after discovery and are the
same for every system and level.

Usage:  python3 scripts/eval_expansion.py [--write-report] [--check]

--check exits non-zero (CI regression gate) if, for any query, the current
ontology's recall falls below the literal-keyword baseline or its discovery
precision falls below MIN_PRECISION.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ontology_engine import LEVEL_NAMES, Ontology, normalize, retrieve, term_regex  # noqa: E402

ROOT = HERE.parent
BENCH = ROOT / "data" / "benchmark" / "expansion_benchmark.json"
SEED = ROOT / "data" / "benchmark" / "ontology_seed_v0.1.0.json"
CURRENT = ROOT / "data" / "job_ontology.json"
REPORT = ROOT / "docs" / "expansion-report.md"

MIN_PRECISION = 0.85
Q1_FAMILIES = {"technology-risk-assurance", "ai-governance", "cyber-grc-privacy", "data-analytics"}
STUDENT_LEVELS = {"intern", "graduate", "penultimate"}
PATHWAY_FAMILIES = {"student-pathways", "software-early-career"}

QUERIES = [
    {
        "id": "Q1",
        "label": "IT-audit background seeking risk, AI-governance, GRC and data roles",
        "baseline_terms": ["IT Audit", "Technology Risk", "AI Governance", "GRC", "Data Analyst"],
        "targets": ["it-audit", "technology-risk", "ai-governance", "cyber-grc", "data-analyst"],
        "background": ["it-audit", "controls-assurance"],
        "expected_n": 40,
        "early_career": True,
        "relevant": lambda it, ont: it.get("label_family") in Q1_FAMILIES,
    },
    {
        "id": "Q2",
        "label": "Student pathways (internships, vacation and graduate programs) in tech, data and risk",
        "baseline_terms": ["Internship", "Graduate Program"],
        "targets": ["internship", "graduate-program"],
        "background": [],
        "expected_n": 30,
        "early_career": False,
        "relevant": lambda it, ont: (
            (it.get("seniority") in STUDENT_LEVELS or it.get("label_family") == "student-pathways")
            and not (it["kind"] == "false_friend" and ont.roles.get(it.get("looks_like"), {}).get("family") in PATHWAY_FAMILIES)
        ),
    },
]

LOC_OK = ("sydney", "nsw", "parramatta", "national", "australia", "remote", "anywhere", "ultimo", "barangaroo", "surry hills", "mascot", "north sydney")
WR_POSITIVE = ("visa holder", "student visa", "working rights", "work rights", "eligible to work", "visa allowing")


def work_rights(eligibility):
    """'citizen_pr_only' | 'open' | 'unknown' for a student-visa holder.
    'No visa sponsorship' is not a positive route; unconfirmed wording stays unknown."""
    s = (eligibility or "").lower()
    if not s or any(k in s for k in ("unconfirmed", "not opened", "not stated")):
        return "unknown"
    positive = any(p in s for p in WR_POSITIVE)
    if re.search(r"citizen|permanent resident|\bpr\b", s) and not positive:
        return "citizen_pr_only"
    return "open" if positive else "unknown"


def constraints(item, early_career):
    """Stage-B hard constraints for a student-visa holder in Sydney. Returns
    (passes, notes). Unknown never fails — it is flagged for checking."""
    notes = []
    loc = (item.get("location") or "").lower()
    if not loc:
        notes.append("location unknown")
    elif not any(k in loc for k in LOC_OK):
        return False, ["outside Sydney"]
    wr = work_rights(item.get("eligibility"))
    if wr == "citizen_pr_only":
        return False, ["citizen/PR only"]
    if wr == "unknown":
        notes.append("work rights unknown")
    if early_career and item.get("seniority") in ("senior", "manager"):
        return False, ["too senior"]
    return True, notes


def run_system(name, terms_or_ont, q, corpus, ont_for_labels):
    if name == "baseline":
        levels = [{"level": 1, "name": "literal keywords", "roles": [],
                   "terms": [{"term": t, "role": None} for t in q["baseline_terms"]], "signal_roles": []}]
        ont = ont_for_labels
    else:
        ont = terms_or_ont
        levels = ont.expand(q["targets"], background=q["background"])
    per_level, total_hits = retrieve(ont, levels, corpus)
    rel = [q["relevant"](it, ont_for_labels) for it in corpus]
    n_rel = sum(rel)
    rows, cum = [], {}
    stop, quiet = None, 0
    for lv, new in zip(levels, per_level):
        cum.update(new)
        new_rel = [i for i in new if rel[i]]
        new_irr = [i for i in new if not rel[i]]
        cum_rel = [i for i in cum if rel[i]]
        ok_rel = [i for i in cum_rel if constraints(corpus[i], q["early_career"])[0]]
        rows.append({
            "level": lv["level"], "name": lv["name"], "terms": len(lv["terms"]),
            "new_relevant": len(new_rel), "new_irrelevant": len(new_irr),
            "cum_relevant": len(cum_rel), "retrieved": len(cum),
            "recall": len(cum_rel) / n_rel if n_rel else 0,
            "precision": len(cum_rel) / len(cum) if cum else 1.0,
            "pass_constraints": len(ok_rel),
            "new_items": [(i, new[i]) for i in new],
        })
        if stop is None:
            quiet = quiet + 1 if not new_rel and lv["level"] > 1 else 0
            if len(cum_rel) >= q["expected_n"]:
                stop = (lv["level"], "threshold met")
            elif quiet >= 2:
                stop = (lv["level"], "two levels without new relevant postings")
    if stop is None:
        stop = (levels[-1]["level"], "levels exhausted")
    unique = len(cum)
    return {"rows": rows, "n_rel": n_rel, "stop": stop, "levels": levels,
            "dup_rate": 1 - unique / total_hits if total_hits else 0.0,
            "found": cum, "rel": rel}


def pct(x):
    return f"{100 * x:.0f}%"


def main():
    write = "--write-report" in sys.argv
    bench = json.loads(BENCH.read_text(encoding="utf-8"))
    corpus = bench["items"]
    seed, cur = Ontology(SEED), Ontology(CURRENT)

    out = []
    p = out.append
    p("# Expansion benchmark report\n")
    p(f"Generated by `scripts/eval_expansion.py` · corpus: {len(corpus)} real 2025–26 Australian postings "
      f"({sum(1 for i in corpus if i['kind'] == 'observed')} labelled by responsibilities + "
      f"{sum(1 for i in corpus if i['kind'] == 'false_friend')} false friends) · "
      f"ontology v{cur.meta.get('version')} vs frozen seed.\n")
    p("**How to read this.** *Recall* = share of the labelled-relevant postings in the corpus that the search "
      "would have surfaced. *Precision* = share of surfaced postings that are relevant (false friends count "
      "against it). The **seed** column is the honest out-of-sample test: that ontology was written before "
      "the postings were collected. The **current** column is in-sample (the ontology learned from these "
      "postings) — it shows coverage of real market naming, not generalisation. In-sample edits made after "
      "a first evaluation run (e.g. alias pruning) are listed in the ontology's `meta.changelog`.\n")

    summary = []
    for q in QUERIES:
        res = {name: run_system(name, o, q, corpus, cur)
               for name, o in (("baseline", None), ("seed", seed), ("current", cur))}
        n_rel = res["current"]["n_rel"]
        p(f"\n## {q['id']} · {q['label']}\n")
        p(f"Targets: {', '.join(cur.roles[t]['canonical_title'] for t in q['targets'])} · "
          f"background: {', '.join(q['background']) or '—'} · relevant postings in corpus: **{n_rel}** · "
          f"adaptive threshold N = {q['expected_n']}.\n")
        p("| System | Level | New relevant | New irrelevant | Cumulative recall | Precision | Relevant & passes hard constraints |")
        p("|---|---|---|---|---|---|---|")
        for name in ("baseline", "seed", "current"):
            for r in res[name]["rows"]:
                p(f"| {name} | L{r['level']} {r['name']} | +{r['new_relevant']} | +{r['new_irrelevant']} | "
                  f"{r['cum_relevant']}/{n_rel} ({pct(r['recall'])}) | {pct(r['precision'])} | {r['pass_constraints']} |")
        for name in ("seed", "current"):
            s = res[name]["stop"]
            p(f"\nAdaptive expansion ({name}): stops at **L{s[0]}** — {s[1]}; duplicate-hit rate {pct(res[name]['dup_rate'])}.")
        b, s, c = (res[k]["rows"][-1] for k in ("baseline", "seed", "current"))
        summary.append((q["id"], n_rel, b, s, c))

        # explanations: what expansion found that the baseline missed
        base_found = set(res["baseline"]["found"])
        p(f"\n### What the expansion found that literal keywords missed ({q['id']}, current ontology)\n")
        shown = 0
        for r in res["current"]["rows"]:
            for i, why in r["new_items"]:
                if i in base_found or not res["current"]["rel"][i]:
                    continue
                it = corpus[i]
                if why["channel"] == "title":
                    how = f"title term “{why['term']}” ({cur.roles[why['role']]['canonical_title']})"
                else:
                    how = f"duties mention {', '.join(why['signals'][:3])} ({cur.roles[why['role']]['canonical_title']})"
                p(f"- L{r['level']} · **{it['title']}** — {it['employer']} · found via {how}")
                shown += 1
                if shown >= 18:
                    break
            if shown >= 18:
                break

        ff_hit = [corpus[i] for i in res["current"]["found"] if corpus[i]["kind"] == "false_friend" and not res["current"]["rel"][i]]
        ff_all = [it for it in corpus if it["kind"] == "false_friend" and not q["relevant"](it, cur)
                  and cur.roles.get(it.get("looks_like"), {}).get("family") in
                  {cur.roles[t]["family"] for t in q["targets"]}]
        p(f"\n### Precision check — false friends ({q['id']})\n")
        p(f"{len(ff_all) - len([f for f in ff_hit if f in ff_all])} of {len(ff_all)} false friends for these targets stayed excluded.")
        for f in ff_hit:
            p(f"- ✗ retrieved: **{f['title']}** ({f['employer']}) — {f['why_different']}")

        missed = [corpus[i] for i, r in enumerate(res["current"]["rel"]) if r and i not in res["current"]["found"]]
        p(f"\n### Still missed ({q['id']}) — knowledge gaps to close\n")
        for it in missed[:15]:
            p(f"- {it['title']} — {it['employer']} (labelled {it.get('label_role')})")
        if len(missed) > 15:
            p(f"- … and {len(missed) - 15} more")

    p("\n## Summary\n")
    p("| Query | Relevant | Baseline recall | Seed recall (out-of-sample) | Current recall (in-sample) | Baseline precision | Seed precision | Current precision |")
    p("|---|---|---|---|---|---|---|---|")
    for qid, n_rel, b, s, c in summary:
        p(f"| {qid} | {n_rel} | {pct(b['recall'])} | {pct(s['recall'])} | {pct(c['recall'])} | "
          f"{pct(b['precision'])} | {pct(s['precision'])} | {pct(c['precision'])} |")

    roles = cur.roles.values()
    empty = [r["id"] for r in roles if not r.get("observed_titles")]
    prov = sum(1 for e in cur.edges if e.get("status") != "canonical")
    p("\n## Ontology coverage & known gaps\n")
    p(f"- {len(cur.roles)} canonical roles · {sum(len(r.get('observed_titles', [])) for r in roles)} observed titles · "
      f"{len(cur.edges)} relationships ({len(cur.edges) - prov} canonical, {prov} provisional) · {len(cur.false_friends)} false friends.")
    p(f"- Roles with no observed posting yet: {', '.join(empty) or 'none'}.")
    p("- Limits: false-friend records carry no duty text, so the responsibility channel's precision is not "
      "measured here; it is measured only on titles. Location/eligibility are often unknown for provisional "
      "entries — unknown passes the hard-constraint filter but is flagged, never silently failed.")

    text = "\n".join(out) + "\n"
    if write:
        REPORT.write_text(text, encoding="utf-8")
        print(f"wrote {REPORT.relative_to(ROOT)}")
    # console summary
    print("query  rel  baseline  seed(oos)  current(in)   | precision b/s/c")
    failed = []
    for qid, n_rel, b, s, c in summary:
        print(f"{qid:5} {n_rel:4}  {pct(b['recall']):>8}  {pct(s['recall']):>9}  {pct(c['recall']):>10}   | "
              f"{pct(b['precision'])} / {pct(s['precision'])} / {pct(c['precision'])}")
        if c["recall"] < b["recall"]:
            failed.append(f"{qid}: current recall {pct(c['recall'])} < baseline {pct(b['recall'])}")
        if c["precision"] < MIN_PRECISION:
            failed.append(f"{qid}: current precision {pct(c['precision'])} < {pct(MIN_PRECISION)}")
    if "--check" in sys.argv:
        if failed:
            print("REGRESSION:\n  - " + "\n  - ".join(failed))
            return 1
        print("regression gate OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())

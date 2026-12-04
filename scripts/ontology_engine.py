"""Job Ontology & Semantic Expansion Engine.

Provider-independent: plain JSON in, plain data out. Used by
scripts/expand.py (query plans for discovery agents) and
scripts/eval_expansion.py (benchmark). The static site mirrors the same
level semantics in assets/app.js.

Levels
  1  exact titles: canonical title + verified aliases of the target roles
  2  equivalent roles (title equivalence)
  3  functionally similar roles + program pipelines, and the responsibility
     channel (posting duties contain >= 2 of a role's signals)
  4  the same function under other industries' vocabulary
  5  career-path logic: stepping-stone roles that transition INTO a target,
     plus transitions out of / skill overlap with the candidate's background
Each hop goes one edge out from the roles reached so far, so expansion
never drifts more than one relationship per level.
"""
import json
import re
from pathlib import Path

LEVEL_TYPES = {
    2: ("equivalent",),
    3: ("similar", "pipeline"),
    4: ("cross_industry",),
}
LEVEL_NAMES = {
    1: "exact title & aliases",
    2: "equivalent roles",
    3: "functionally similar (+ responsibilities)",
    4: "cross-industry naming",
    5: "transferable skills (candidate background)",
}
_SUFFIX = r"(?:s|es|or|ors|er|ers)?"


def normalize(s):
    s = str(s or "").lower().replace("&", " and ")
    s = re.sub(r"[|,/()\-–—:;]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def has_cjk(s):
    return bool(re.search(r"[一-鿿]", str(s)))


def term_regex(term):
    """Whole-word match with light inflection (audit -> auditor, analyst -> analysts)."""
    return re.compile(r"(?<![a-z0-9])" + re.escape(normalize(term)) + _SUFFIX + r"(?![a-z0-9])")


GENERIC_TERMS = {"technology", "it", "digital", "data", "risk", "analyst", "engineer", "consultant",
                 "manager", "program", "programme", "specialist", "officer", "lead", "ai", "cyber"}


def search_name(title):
    """Canonical title usable as a query, or None. Titles with '/' name
    alternatives ('Technology / Operational Resilience Analyst'); splitting them
    yields single generic words, so they are left to the role's aliases."""
    t = str(title).split("(")[0].strip()
    return None if "/" in t else t


def usable_term(term):
    t = normalize(term)
    return bool(t) and t not in GENERIC_TERMS and not has_cjk(term)


class Ontology:
    def __init__(self, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        self.meta = data.get("meta", {})
        self.roles = {r["id"]: r for r in data.get("roles", [])}
        self.edges = []
        for e in data.get("relationships", []):
            e = dict(e)
            if e["type"] == "transferable":          # seed snapshot vocabulary
                e["type"] = "transition"
            self.edges.append(e)
        self.false_friends = data.get("false_friends", [])

    # ---- lookup -----------------------------------------------------------
    def role_terms(self, rid):
        r = self.roles[rid]
        out, seen = [], set()
        for t in [search_name(r["canonical_title"])] + list(r.get("aliases", [])):
            if not t or not usable_term(t):
                continue
            k = normalize(t)
            if k and k not in seen:
                seen.add(k)
                out.append(t)
        return out

    def match_roles(self, text):
        """Free text -> role ids, best first (exact alias > alias inside text)."""
        q = normalize(text)
        scored = []
        for rid, r in self.roles.items():
            names = [r["canonical_title"], r.get("zh", "")] + list(r.get("aliases", []))
            best = 0
            for n in names:
                if not n:
                    continue
                if has_cjk(n):
                    best = max(best, 3 if n == text.strip() else 2 if n in text else 0)
                    continue
                nn = normalize(n)
                if nn == q:
                    best = 3
                elif term_regex(nn).search(q):
                    best = max(best, 2)
            if best:
                scored.append((best, rid))
        scored.sort(key=lambda x: -x[0])
        return [rid for _, rid in scored]

    def neighbours(self, rid, types, outgoing_only=False):
        for e in self.edges:
            if e["type"] not in types:
                continue
            directed = e["type"] in ("transition", "pipeline")
            if e["from"] == rid:
                yield e["to"], e
            elif e["to"] == rid and not (directed and outgoing_only):
                yield e["from"], e

    # ---- expansion ----------------------------------------------------------
    def expand(self, targets, background=None, max_level=5):
        """Return [{level, name, roles:[{id, via}], terms:[{term, role}], signal_roles}]."""
        reached = {}
        levels = []

        def add_level(n, new_roles):
            terms, seen_terms = [], {normalize(t["term"]) for lv in levels for t in lv["terms"]}
            for rr in new_roles:
                for t in self.role_terms(rr["id"]):
                    k = normalize(t)
                    if k not in seen_terms:
                        seen_terms.add(k)
                        terms.append({"term": t, "role": rr["id"]})
            levels.append({"level": n, "name": LEVEL_NAMES[n], "roles": new_roles, "terms": terms,
                           "signal_roles": []})

        l1 = []
        for rid in targets:
            if rid in self.roles and rid not in reached:
                reached[rid] = 1
                l1.append({"id": rid, "via": None})
        add_level(1, l1)

        for n in (2, 3, 4):
            if n > max_level:
                break
            new = []
            frontier = list(reached)
            for rid in frontier:
                for other, e in self.neighbours(rid, LEVEL_TYPES[n]):
                    if other not in reached:
                        reached[other] = n
                        new.append({"id": other, "via": {"type": e["type"], "from": rid,
                                                         "status": e.get("status"), "evidence": e.get("evidence")}})
            add_level(n, new)
            if n == 3:
                levels[-1]["signal_roles"] = [rid for rid in reached if self.roles[rid].get("signals")]

        if max_level >= 5:
            new = []
            # stepping stones: roles with a transition edge INTO a target
            # (e.g. model risk -> AI governance when the target has no
            # graduate-level entry) — career-path logic, candidate-independent
            for t in targets:
                for e in self.edges:
                    if e["type"] == "transition" and e["to"] == t and e["from"] not in reached:
                        reached[e["from"]] = 5
                        new.append({"id": e["from"], "via": {"type": "stepping_stone", "from": t,
                                                             "status": e.get("status"),
                                                             "evidence": e.get("evidence"),
                                                             "shared_skills": e.get("shared_skills"),
                                                             "gap": e.get("gap")}})
            for b in background or []:
                if b not in self.roles:
                    continue
                for other, e in list(self.neighbours(b, ("transition",), outgoing_only=True)) + \
                        list(self.neighbours(b, ("skill_overlap",))):
                    if other not in reached:
                        reached[other] = 5
                        new.append({"id": other, "via": {"type": e["type"], "from": b, "status": e.get("status"),
                                                         "evidence": e.get("evidence"),
                                                         "shared_skills": e.get("shared_skills"),
                                                         "gap": e.get("gap")}})
            add_level(5, new)
            levels[-1]["needs_background"] = not background and not new
            routes = []
            for b in background or []:
                for other, e in self.neighbours(b, ("transition",), outgoing_only=True):
                    if other in targets:
                        routes.append({"from": b, "to": other, "evidence": e.get("evidence"),
                                       "shared_skills": e.get("shared_skills"), "gap": e.get("gap"),
                                       "status": e.get("status")})
            levels[-1]["entry_routes"] = routes
        return levels


def posting_text(item):
    return normalize(" ".join(list(item.get("responsibilities") or []) + list(item.get("skills") or [])))


def signal_hits(ont, rid, text):
    sig = ont.roles[rid].get("signals") or []
    return sorted({s for s in sig if term_regex(s).search(text)})


def retrieve(ont, levels, corpus):
    """Run the leveled query plan over a corpus of postings (dicts with title,
    responsibilities, skills). Returns per-level dicts of {item_index: why}."""
    found = {}
    per_level = []
    total_hits = 0
    for lv in levels:
        new = {}
        for t in lv["terms"]:
            rx = term_regex(t["term"])
            for i, it in enumerate(corpus):
                if rx.search(normalize(it["title"])):
                    total_hits += 1
                    if i not in found and i not in new:
                        new[i] = {"channel": "title", "term": t["term"], "role": t["role"]}
        for rid in lv.get("signal_roles", []):
            for i, it in enumerate(corpus):
                hits = signal_hits(ont, rid, posting_text(it))
                if len(hits) >= 2:
                    total_hits += 1
                    if i not in found and i not in new:
                        new[i] = {"channel": "responsibilities", "signals": hits, "role": rid}
        found.update(new)
        per_level.append(new)
    return per_level, total_hits

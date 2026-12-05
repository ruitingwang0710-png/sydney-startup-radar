# Job Ontology & Semantic Expansion Engine — design

Version 0.1.2 · 2026-12-05 · status: implemented (phase 0) · 中文简介在文末

| Deliverable | Where |
|---|---|
| 1 · Diagnosis of recall limits | §1 below |
| 2 · Revised architecture | §2 |
| 3 · Ontology database schema | §3 · [`data/job_ontology.json`](../data/job_ontology.json) |
| 4 · Normalization & similarity method | §4 |
| 5 · Adaptive expansion algorithm | §5 · [`scripts/ontology_engine.py`](../scripts/ontology_engine.py) |
| 6 · Integration with agents | §6 · [`scripts/expand.py`](../scripts/expand.py), [`scripts/ingest_observed_titles.py`](../scripts/ingest_observed_titles.py) |
| 7 · Phased plan | §7 |
| 8 · Evaluation framework & results | §8 · [`scripts/eval_expansion.py`](../scripts/eval_expansion.py) · [`docs/expansion-report.md`](expansion-report.md) |

---

## 1 · Diagnosis: why recall was low

Before this component, "job search" in this project meant two things:

1. **The site matcher** — field of study → company (18 fields, 201 companies).
   It has **no concept of a job title**: it answers "which companies use my
   background", not "which roles fit me".
2. **The scan workflow** — agent searches driven by a fixed list of target
   titles (*IT Audit, Technology Risk, AI Governance, GRC, Data Analyst*),
   each hit then checked against the posting.

Precision came from that checking step. Recall was lost before it, for five
identifiable reasons — each confirmed by the 2025–26 posting research:

| # | Cause | Real examples the old queries could not reach |
|---|---|---|
| D1 | **Fixed keyword list** — the query *is* the target title | Deloitte renamed "IT Audit" to **"Digital Assurance"** (2026); EY and Pitcher Partners say **"Technology Assurance"**; KPMG says **"Tech Risk Assurance"** |
| D2 | **Title-literal matching** — the work is invisible if the title is generic | Culture Amp's plain **"Security Analyst"** does ISO 27001 / SOC 2 GRC work |
| D3 | **No cross-industry mapping** | Banks hide cyber/technology GRC under 2nd-line **"Operational Risk"** titles (Macquarie); government brands tech graduate streams **"Digital"**, banks **"Technology"** |
| D4 | **No career-path discovery** | No Sydney graduate posting is titled "AI governance" at all — the observed entry routes are **model risk** and **technology-risk** graduate roles |
| D5 | **No accumulation** — each scan starts from zero | A title found in one scan was never searched for in the next |

Student-specific loss on top: entry roles carry **pathway names**, not
function names — "Vacationer" (Big 4) vs "Summer Intern Program" (banks),
"Cadet", "Co-op", "Insight Day", "Software Engineer, 2026 Graduate ANZ".

Measured on the benchmark (§8), the literal five-keyword baseline surfaced
**27 %** of the relevant postings for an IT-audit profile and **51 %** of
student-pathway postings.

## 2 · Revised architecture

```
                 ┌──────────────────────────────────────────────┐
                 │   Job Ontology & Semantic Expansion Engine    │
  real postings  │  data/job_ontology.json  (evidence-backed)   │
  (each scan) ──►│  scripts/ingest_observed_titles.py  (grow)   │
                 │  scripts/validate_ontology.py  (CI gate)     │
                 │  scripts/ontology_engine.py  (L1–L5 logic)   │
                 │  scripts/eval_expansion.py  (benchmark gate) │
                 └───────────────┬──────────────────────────────┘
                                 │ same data, same level semantics
            ┌────────────────────┼──────────────────────┐
            ▼                    ▼                      ▼
   Stage A · DISCOVERY   site Role Expander       future: ATS snapshot
   scripts/expand.py     (assets/app.js — student  classifier (roadmap)
   query plans for       types a title, sees L1–L5,
   discovery agents      evidence, false friends)
            │
            ▼
   Stage B · EVALUATION — unchanged precision layer: read the actual
   posting → research card (role value per vacancy) → hard constraints
   (work rights, location, paid-only, seniority, user exclusions)
```

- **Stage A — discovery** may be fuzzy; its job is that nothing relevant is
  missed. A role is **never rejected because its title is not on the target
  list.**
- **Stage B — evaluation** is where precision lives, and it already existed
  (the research card). **Hard constraints are never relaxed by expansion**:
  `expand.py` does not even accept them as input — they filter results, not
  queries.
- The engine is versioned JSON plus plain scripts: independent of any search
  session or LLM provider, reusable by discovery, matching and career-path
  agents.

## 3 · Ontology database schema

```jsonc
{
  "meta": {
    "schema_version", "version", "last_updated",
    "relationship_types": { /* the six types, defined */ },
    "directed_types": ["transition", "pipeline"],
    "promotion_rule": "...", "confidence_levels": {...},
    "families": { "<id>": {"en", "zh"} },
    "changelog": [ {"version", "date", "change"} ]      // incremental history
  },
  "roles": [{
    "id", "canonical_title", "zh", "family",
    "definition",                 // responsibility-based, incl. title traps seen in the market
    "core_responsibilities": [], "core_skills": [],
    "aliases": [],                // verified alternative wordings (query terms)
    "signals": [],                // duty keywords for the responsibility channel
    "seniority_variants": {"intern": [], "graduate": [], "junior": [], "penultimate": []},
    "observed_titles": [{         // REAL postings with provenance
      "title", "employer", "employer_type", "industry", "seniority", "location",
      "source_url", "source_platform", "posting_period", "eligibility", "timing",
      "last_seen", "confidence": "verified|provisional",
      // optional — when eligibility was read somewhere other than source_url:
      "eligibility_source",       // https URL actually read
      "eligibility_source_kind",  // posting|job_board_copy|official_program_page|official_faq|search_snippet
      "eligibility_checked"       // ISO date
    }]
  }],
  "relationships": [{
    "type", "from", "to", "evidence", "urls": [],
    "shared_skills": [], "gap": "", "industries": [],
    "confidence": "verified|provisional", "status": "canonical|provisional"
  }],
  "false_friends": [{             // titles that sound right but are different work
    "title", "employer", "looks_like", "actually_role", "why_different", "source_url", "last_seen"
  }]
}
```

**Six relationship types, never interchangeable** (spec §9 asks for title
equivalence, functional similarity, skill overlap and career-transition
feasibility to stay distinct):

| Type | Means | Search level |
|---|---|---|
| `equivalent` | title equivalence — same responsibilities, different name | L2 |
| `similar` | functional similarity — major overlap, **not** interchangeable | L3 |
| `pipeline` | directed program progression (insight day → vacation program → graduate program) | L3 |
| `cross_industry` | the same function in another industry's vocabulary | L4 |
| `skill_overlap` | symmetric shared skills — no claim that one leads to the other | L5 |
| `transition` | directed, realistic early-career move, with `shared_skills` **and** the `gap` to close | L5 |

**Evidence & promotion rules** (CI-enforced by `validate_ontology.py`):

- every observed title needs an https `source_url`, a `last_seen` date and a
  confidence label; `verified` = the posting or official page was opened and
  its duties read; snippet sightings are at most `provisional`;
- every edge needs written evidence; **`canonical` requires ≥ 2 URLs that are
  verified observed postings of the edge's own endpoint roles — one on each
  side for symmetric types.** A label edit alone cannot promote a speculative
  edge (tested: flipping a provisional edge to canonical fails CI).
  Provisional edges are still used for discovery but are labelled wherever
  they appear;
- false friends need an https source and a written reason;
- generic single words (`technology`, `it`, `data`, `risk`…) are never used as
  query terms, and canonical titles naming alternatives with "/" are left to
  their aliases — a bug of exactly this kind ("Technology / Operational
  Resilience Analyst" → the query term "Technology") was caught by the
  benchmark and fixed in both the engine and the site.

## 4 · Normalization & similarity methodology

1. **Canonicalisation by duties.** Each real title is assigned to one
   canonical role by comparing the posting's responsibilities to the role's
   `core_responsibilities` — e.g. EY's *"Senior Consultant – Technology Risk"*
   is filed under **IT audit** because its duties are ITGC testing for
   financial audits; Coles' *"Commercial Data Analyst"* under **data
   governance**; the AI Safety Institute's *"AI Risk Specialist"* under **AI
   policy**.
2. **Equivalence** only where duties could be swapped between postings
   without changing them (e.g. Betashares' *Cyber GRC Analyst* ≡ Culture
   Amp's *Security Analyst*). Deliberately rare: 4 edges.
3. **Similarity** names the shared responsibilities *and* the difference
   (IT audit vs internal audit: same control testing, different line of
   defence and reporting line).
4. **Cross-industry** edges name the industries on both sides.
5. **Skill overlap vs transition** are separate: overlap is symmetric and
   claims nothing about career moves; a transition is directed and must state
   the gap.
6. **Seniority is preserved.** `seniority_variants` is derived from observed
   postings; senior-only functions stay marked that way, which is itself
   signal — Level 5 then surfaces the *stepping-stone* roles a student can
   actually enter.
7. **False friends** are recorded with the reason — the precision side of the
   ontology (26 recorded: e.g. KPMG's *Manager – Audit Technology* is a
   product role; Thales' *Graduate SOC Engineer* is operations, not GRC).

## 5 · Adaptive search expansion algorithm

Implemented in `scripts/ontology_engine.py`; `scripts/expand.py` prints it as
a query plan.

```
INPUT  target roles T (free text → canonical ids), optional background B,
       expected relevant count N. Hard constraints H are NOT an input.

L1  canonical titles + verified aliases of T
L2  + roles one `equivalent` edge from anything reached
L3  + one `similar` / `pipeline` edge from anything reached
    + responsibility channel: a posting whose duties contain ≥ 2 of a
      reached role's signals is surfaced even if its title matches nothing
L4  + one `cross_industry` edge from anything reached
L5  + stepping stones: roles with a `transition` INTO a target
    + roles one `transition` OUT OF or `skill_overlap` WITH the background

After each level: dedupe by posting; Stage-B-evaluate new postings; record
which level, term or signal, and which edge (with its evidence) found each.

STOP   relevant ≥ N  ·  two consecutive levels add no new relevant posting
       ·  levels exhausted
NEVER  modify H; H filters every level's results identically.
REPORT per-level new relevant / new irrelevant, duplicate-hit rate, false
       friends retrieved, titles the ontology did not know (→ ingest).
```

One hop per level keeps expansion from drifting; provisional edges are used
but labelled, so a student can see which suggestions are corroborated.

## 6 · Integration with the multi-agent scan workflow

- **Discovery agent** — call `python3 scripts/expand.py "<target>" … --background <role> --json`
  and run the levels in order under the stop rule printed with the plan.
  Every posting it reads comes back in the ingest format (title, employer,
  seniority, location, source_url, eligibility, responsibilities,
  `suggested_canonical`, confidence).
- **Candidate matching agent** — unchanged: the research card's role-value
  and personal-fit sections, with work rights as a hard constraint.
- **Career-path agent** — uses only `transition` / `pipeline` edges and their
  `shared_skills` + `gap`.
- **After every scan** — `python3 scripts/ingest_observed_titles.py scan.json`
  merges new titles (dedupe on title + employer, provenance kept, confidence
  only ever upgraded) and prints relationship observations for manual
  curation — edges are never auto-added. CI (`validate_ontology.py`,
  `eval_expansion.py --check`) gates the commit.

## 7 · Phased plan

- **Phase 0 — done (this change):** schema; seed ontology frozen; 5 parallel
  research agents collected 101 real 2025–26 AU postings (49 verified) plus 26
  false friends; ingest, validator, engine, CLI, site Role Expander,
  benchmark with out-of-sample baseline; CI gates.
- **Phase 1:** every scan ingests its new titles; promote provisional edges as
  verified postings accumulate on both sides; close the gaps the report lists
  (no observed postings yet for IT compliance, data & AI ethics, RegTech,
  product analyst, decision scientist, industry placement).
- **Phase 2:** classify live vacancies from the roadmap's ATS open-roles
  snapshot to canonical roles automatically.
- **Phase 3 (optional):** embedding retrieval over responsibility text for
  L3/L5 candidate generation — last on purpose: it must beat the structured
  ontology on this benchmark before it earns its infrastructure cost and
  opacity.

## 8 · Evaluation framework & results

**Benchmark** — [`data/benchmark/expansion_benchmark.json`](../data/benchmark/expansion_benchmark.json):
127 real postings — 101 labelled by responsibilities + 26 false friends — with
the labelling method and every hand adjudication recorded in the file.

**Systems** — identical matching (whole-word title match, light inflection):
*baseline* = the target titles as literal keywords; *seed* = the ontology
written **before** the research was read (frozen at
[`data/benchmark/ontology_seed_v0.1.0.json`](../data/benchmark/ontology_seed_v0.1.0.json)) —
the honest **out-of-sample** test; *current* = the ontology built with the
research — **in-sample**, measuring coverage of real market naming.

**Queries** — Q1: IT-audit background seeking risk, AI-governance, GRC and
data roles (79 relevant postings). Q2: student pathways in tech, data and
risk (43 relevant).

| Query | Baseline recall | Seed recall (out-of-sample) | Current recall (in-sample) | Precision baseline / seed / current |
|---|---|---|---|---|
| Q1 | 27 % | **67 %** | 91 % | 100 % / 90 % / 94 % |
| Q2 | 51 % | **70 %** | 98 % | 100 % / 100 % / 100 % |

Hard constraints for a Sydney student-visa holder are applied after
discovery, identically for every system (location; work rights — citizen/PR-only
postings fail, unstated wording is flagged "unknown", never failed; Q1 also
excludes senior/manager roles). The work-rights state is one rule shared by the
site filter, the evaluator and the validator: *needs PR/citizenship*, *open to
visa holders* (the ad explicitly accepts work rights) or *uncertain*. On
2026-12-05 the eligibility of all 101 postings was re-read at source — for
student-level postings the ad, a copy of it, or the employer's own page or FAQ
for that program; for experienced-hire ads only the ad itself or a copy of it
(never a graduate-program FAQ, another requisition or another employer): 27
now need PR/citizenship, 18 are open, 56 stay uncertain. Uncertain is mostly
the ad's own silence — most experienced-hire ads in Australia never state work
rights — so check before applying. Recall and precision did not change; the
"passes hard constraints" column did. Full per-level tables, the postings each
level newly found and why, false friends retrieved, and the remaining misses
are in [`docs/expansion-report.md`](expansion-report.md) (regenerate with
`python3 scripts/eval_expansion.py --write-report`).

**Reading the numbers honestly.**
- The out-of-sample gain (27 → 67 %, 51 → 70 %) is the claim; the in-sample
  column shows what the ingest loop buys once a market's naming is learned.
- Precision falls modestly at discovery by design; the three false friends
  still retrieved in Q1 (e.g. KPMG's *Responsible AI Data Science Engineer*)
  are title-level traps that only reading the duties can catch — that is
  Stage B's job.
- One in-sample edit was made after the first run (two aliases pruned because
  every sample posting carrying them was an engineering/product role); it is
  logged in `meta.changelog`.
- False-friend records have no duty text, so the responsibility channel's
  precision is untested; it is measured on titles only.
- CI fails if current recall drops below the baseline or discovery precision
  below 85 % on either query.

---

## 中文简介

把求职搜索从「职位名关键词」升级为「职能理解 + 语义扩展」：

- **诊断**：原来的扫描只搜五个固定职位名，召回只有 27%（IT 审计背景）和
  51%（学生通道）。漏掉的原因有五类：固定关键词、标题字面匹配、没有跨行业
  映射、没有职业路径、每次扫描不积累。真实例子：德勤 2026 年把「IT Audit」
  改名「Digital Assurance」；Culture Amp 的「Security Analyst」其实是 GRC；
  银行把网安 GRC 藏在「Operational Risk」职位里；悉尼没有任何毕业生岗位叫
  「AI governance」。
- **职位本体数据库**：37 个规范职位、101 条 2025–26 澳洲真实招聘帖（49 条
  已核实，均有来源链接）、26 个「假朋友」职位（名字像、工作不同），按职责
  而不是职位名归类。
- **六种关系严格区分**：同义、职能相近、项目通道、跨行业、技能重叠、职业
  转换（有方向、写明差距）。关系要升为「已证实」，必须两端各有已核实的招聘
  帖作证——改标签无法绕过，CI 会拒绝。
- **五级自适应扩展**：精确职位名 → 同义 → 职能相近（含按职责关键词匹配）→
  跨行业 → 职业路径（跳板职位 + 背景迁移）。结果够了就停；硬性条件（工签、
  地点、资历）永远不放松，只在评估阶段过滤。
- **实测**：用调研前冻结的种子本体做样本外测试，召回从 27% 提到 67%、从 51%
  提到 70%，精度 90%/100%；吸收调研后（样本内）达到 91%/98%。诚实注明了
  样本内外之分和已知局限。
- **工作权限逐条核实**：101 条招聘帖都回到原帖（或同一则广告的转载）读过
  工作权限要求：27 条需要 PR/公民，18 条接受有工作权利的签证持有人，56 条
  原文没写（多为社招广告，投递前要自己问）。社招广告从不套用毕业生项目的
  FAQ，也不借用同公司其他职位的规定。
- **持续扩充**：每次扫描的新职位名经 ingest 脚本入库，CI 校验证据规则和评测
  回归门槛后才能合入。

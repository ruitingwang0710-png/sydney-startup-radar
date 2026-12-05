# Sydney Startup Radar

[![validate-data](https://github.com/ruitingwang0710-png/sydney-startup-radar/actions/workflows/validate.yml/badge.svg)](https://github.com/ruitingwang0710-png/sydney-startup-radar/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Type your degree — find verified Sydney startups where it matters.**

🔗 **Live site:** https://ruitingwang0710-png.github.io/sydney-startup-radar/

An open dataset of **201 Sydney startups and scale-ups** (185 verified + 16 watchlist), matched to **18 university fields of study** with **transparent, explainable rules** — no black box. Companies were discovered through 17 VC and accelerator portfolios (Blackbird, AirTree, Square Peg, OIF, Main Sequence, Folklore, Startmate, Antler, Investible, Galileo, AfterWork, Tidal, Carthona, EVP, Side Stage, Black Nova, King River), Y Combinator and Techstars Sydney, incubator residencies (Cicada Innovations, Stone & Chalk, UNSW Founders, University of Sydney spinouts) and 2025–26 Australian funding press — then every entry was re-verified against official sources. Enter a major in English or Chinese (`accounting`, `law`, `计算机`, `数据科学`…) and get a ranked list of companies with a written reason for every match.

![Screenshot](docs/screenshot.png)

## Why this exists

Job boards tell you *which roles* are open today. They don't tell you *which companies* are worth tracking for your background — especially for students and career changers whose field doesn't map 1-to-1 onto job titles. This project flips the question: start from your degree, see which verified Sydney startups actually use it, then go watch their official careers boards.

## How matching works (no black box)

Every company in [`data/companies.json`](data/companies.json) carries per-field weights:

| Weight | Meaning |
|---|---|
| ●●● (3) | Core match — this background is central to what the company builds or sells |
| ●●○ (2) | Strong match — recurring roles or product areas use this background |
| ●○○ (1) | Related — occasional or adjacent relevance |

**Transparency rule (CI-enforced):** every weight ≥ 2 must come with a written reason, shown directly on the result card. The matcher itself is ~40 lines of plain JavaScript — alias lookup (English word-boundary, Chinese substring) plus a weight sum. Read it in [`assets/app.js`](assets/app.js).

**Tiers (CI-enforced):** every company is labelled `verified` (Sydney presence confirmed plus public funding, named third-party evidence or an established operating history) or `watchlist` (a real Sydney company worth tracking, but facts are thin or very early). Breadth never lowers the evidence bar — it gets labelled instead.

## For students: discovery, then a research card

Matching tells you *which companies to look at* — it is not a judgement of quality. For the judgement part, every company card on the site has a **Research card ↓** download: a structured worksheet ported from the author's **Unicorn Scout CN v0.2** company-research framework (built for job seekers in the China market) and re-targeted at Sydney students. It pre-fills what this dataset knows and leaves the judgement to you:

- **Company quality** in four dimensions — competitive advantage, commercialization, going-concern resilience, growth quality — rated weak / moderate / strong / **unknown**. Missing information stays unknown; it never silently becomes a score.
- **Material risk** is judged independently and can never be averaged away by good news.
- **Role value** is assessed per actual vacancy, never inferred from company quality.
- **Personal fit** covers student-specific constraints: work rights and visa hour caps, semester availability, graduation-to-intake timing. A hard constraint can never be overridden by company quality.
- A staged **action ladder** (candidate → research_next → contact_priority → offer comparison, with defer and not_fit) that never outputs "you should join".

The blank template lives at [`templates/research_card_au_student.json`](templates/research_card_au_student.json). A blank card means *not researched yet* — never *no risk*, and unknown never means bad.

## Role expander: search by function, not by title

The same job hides under different names: Deloitte renamed "IT Audit" to *Digital Assurance* in 2026, Culture Amp's plain *Security Analyst* is GRC work, banks put cyber GRC under 2nd-line *Operational Risk* titles, and no Sydney graduate posting is titled "AI governance" at all. Searching only the titles you already know misses most of the market.

The site's **Role expander** (and [`scripts/expand.py`](scripts/expand.py) for scan agents) takes a target role and returns five levels of search, each backed by real 2025–26 Australian postings:

1. **Exact title & verified aliases** · 2. **Equivalent roles** · 3. **Functionally similar roles & program pipelines** (plus matching on posting duties) · 4. **The same function in other industries' vocabulary** · 5. **Career paths** — stepping-stone roles into the target, and roles your background transfers to (with the skills gap stated).

It also lists **false friends** — titles that sound right but are different work — and lets you filter the real postings by **work rights**: *needs PR / citizenship*, *uncertain* (the ad doesn't say, or no readable copy of it survives) or *confirmed: no PR needed* (the ad explicitly accepts visa holders with work rights). Expansion widens discovery only: work rights, location and seniority are applied afterwards, never relaxed.

Underneath is a **job ontology** — [`data/job_ontology.json`](data/job_ontology.json): 37 canonical roles, 101 observed postings (49 verified, each with its source), 46 typed relationships and 26 false friends. Six relationship types are kept strictly apart (equivalent ≠ similar ≠ cross-industry ≠ skill overlap ≠ career transition ≠ program pipeline), and an edge counts as *corroborated* only when verified postings exist on both sides — CI enforces this.

**Does it work?** On a benchmark of 127 real postings labelled by their duties, compared with searching the five target titles literally:

| Query | Literal titles | Ontology written *before* the research (out-of-sample) | Current ontology (in-sample) |
|---|---|---|---|
| IT-audit background → risk / AI governance / GRC / data roles | 27 % recall | **67 %** recall, 90 % precision | 91 % recall, 94 % precision |
| Student pathways (internships, vacation & graduate programs) | 51 % recall | **70 %** recall, 100 % precision | 98 % recall, 100 % precision |

Design, method and honest caveats: [`docs/job-ontology.md`](docs/job-ontology.md) · full per-level results: [`docs/expansion-report.md`](docs/expansion-report.md).

## Data honesty rules

- Every fact was checked on **2026-12-03/04** against official company sites, official ATS boards (Ashby / Lever / JobAdder / Rippling), investor announcements or named press coverage.
- Claims the company makes about itself are labelled **company-reported**; independently verified claims name the third party (e.g. *IDC MarketScape*, *Fortune*).
- Undisclosed facts stay undisclosed — no guesses.
- Startup facts change fast. **Always re-verify on the company's official careers page before applying.** This is an open dataset, not career advice.

## Run locally

Static site, no build step:

```bash
python3 -m http.server 8000
```

Then open http://localhost:8000. (Opening `index.html` directly from disk won't work — `fetch` needs a server.)

Validate the dataset and the job ontology, and run the expansion benchmark:

```bash
python3 scripts/validate_data.py
python3 scripts/validate_ontology.py
python3 scripts/eval_expansion.py --check
```

Get a leveled search plan for any target role:

```bash
python3 scripts/expand.py "AI governance" --background "IT audit"
```

## Contributing

Companies get stale; new ones deserve a spot. PRs welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for the evidence standards (official-source verification, company-reported labelling, the weight-note rule) and the schema. CI runs the validator on every PR.

## Roadmap

- [x] Expand beyond the seed 14 — now 201 companies across 17 portfolios, global accelerators, incubators and funding press, with tiers
- [x] Student research card — company-quality / risk / role-value / personal-fit worksheet per company, ported from Unicorn Scout CN v0.2
- [x] Job ontology & role expander — five-level search by function, evidence-backed by real postings, with an out-of-sample benchmark and CI regression gate
- [ ] Grow the ontology from every scan; close the listed gaps (IT compliance, RegTech, product analytics, decision science)
- [ ] GitHub Action that pings each careers URL weekly and flags dead links
- [ ] Open-roles snapshot per company (auto-pulled from public ATS APIs)
- [ ] Chinese translations of company blurbs
- [ ] Melbourne next?

## 中文简介

**输入你的专业（中英文都行），找到真正用得上它的悉尼初创公司。**

这是一份开放数据集：201 家悉尼初创与成长期公司（185 家已核实 + 16 家观察名单，来自 17 家 VC/加速器的公开 portfolio、YC 与 Techstars 悉尼营、Cicada/Stone & Chalk/UNSW Founders 等孵化器名录及 2025–26 澳洲融资报道，逐家在官方渠道核实）× 18 个专业领域，匹配规则完全透明——每一个 2 分以上的匹配都附有书面理由（CI 强制校验），公司自述与第三方证据分开标注，分层标签保证广度不稀释证据标准。

**学生求职两步法**：第一步在本站按专业发现公司；第二步对感兴趣的公司下载**研究卡**——移植自作者面向中国市场的 Unicorn Scout CN v0.2 求职研究框架，按四维公司质量（竞争优势/商业化/持续经营/成长质量，只用弱/中/强/未知评级）、独立的重大风险判断、按真实职位评估的岗位价值、学生特有的个人匹配（工签工时、学期时间、毕业入职窗口）逐项补证，并按「纳入候选 → 继续调查 → 优先联系 → Offer 比较」的阶梯推进。空白卡 ≠ 无风险；未知 ≠ 差；本工具永远不输出「应该加入」。

**职位扩展器（按职能搜，不被职位名困住）**：同一份工作在不同雇主那里名字完全不同——德勤 2026 年把「IT Audit」改名「Digital Assurance」，银行把网安 GRC 放在「Operational Risk」职位里，悉尼没有任何毕业生岗位叫「AI governance」。输入目标职位，得到五级扩展：精确职位名与别名 → 同义职位 → 职能相近与项目通道 → 跨行业叫法 → 职业路径（进入目标的跳板职位、你的背景可迁移到的职位，并写明要补的差距），同时列出「假朋友」职位，真实招聘帖可按工作权限筛选：需要 PR / 不确定（原文没写，或原帖已下架无从核实）/ 确认不需要 PR（原文明确接受有工作权利的签证持有人）。底层是一份有证据的职位本体（37 个规范职位、101 条 2025–26 澳洲真实招聘帖、46 条分类型关系），用调研前冻结的种子本体做样本外测试：召回从 27% 提到 67%、从 51% 提到 70%。扩展只放宽「发现」，工签、地点、资历等硬性条件一条不松。

数据核实日期为 2026-12-03/04，申请前请务必在公司官方招聘页重新核实。欢迎提 PR 补充公司或更正信息。

## License

[MIT](LICENSE) © 2026 Ruiting Wang. Company facts are compiled from public sources, with source types noted in the dataset.

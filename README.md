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

Validate the dataset:

```bash
python3 scripts/validate_data.py
```

## Contributing

Companies get stale; new ones deserve a spot. PRs welcome — see [CONTRIBUTING.md](CONTRIBUTING.md) for the evidence standards (official-source verification, company-reported labelling, the weight-note rule) and the schema. CI runs the validator on every PR.

## Roadmap

- [x] Expand beyond the seed 14 — now 201 companies across 17 portfolios, global accelerators, incubators and funding press, with tiers
- [x] Student research card — company-quality / risk / role-value / personal-fit worksheet per company, ported from Unicorn Scout CN v0.2
- [ ] GitHub Action that pings each careers URL weekly and flags dead links
- [ ] Open-roles snapshot per company (auto-pulled from public ATS APIs)
- [ ] Chinese translations of company blurbs
- [ ] Melbourne next?

## 中文简介

**输入你的专业（中英文都行），找到真正用得上它的悉尼初创公司。**

这是一份开放数据集：201 家悉尼初创与成长期公司（185 家已核实 + 16 家观察名单，来自 17 家 VC/加速器的公开 portfolio、YC 与 Techstars 悉尼营、Cicada/Stone & Chalk/UNSW Founders 等孵化器名录及 2025–26 澳洲融资报道，逐家在官方渠道核实）× 18 个专业领域，匹配规则完全透明——每一个 2 分以上的匹配都附有书面理由（CI 强制校验），公司自述与第三方证据分开标注，分层标签保证广度不稀释证据标准。

**学生求职两步法**：第一步在本站按专业发现公司；第二步对感兴趣的公司下载**研究卡**——移植自作者面向中国市场的 Unicorn Scout CN v0.2 求职研究框架，按四维公司质量（竞争优势/商业化/持续经营/成长质量，只用弱/中/强/未知评级）、独立的重大风险判断、按真实职位评估的岗位价值、学生特有的个人匹配（工签工时、学期时间、毕业入职窗口）逐项补证，并按「纳入候选 → 继续调查 → 优先联系 → Offer 比较」的阶梯推进。空白卡 ≠ 无风险；未知 ≠ 差；本工具永远不输出「应该加入」。

数据核实日期为 2026-12-03/04，申请前请务必在公司官方招聘页重新核实。欢迎提 PR 补充公司或更正信息。

## License

[MIT](LICENSE) © 2026 Ruiting Wang. Company facts are compiled from public sources, with source types noted in the dataset.

# Sydney Startup Radar

[![validate-data](https://github.com/ruitingwang0710-png/sydney-startup-radar/actions/workflows/validate.yml/badge.svg)](https://github.com/ruitingwang0710-png/sydney-startup-radar/actions/workflows/validate.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

**Type your degree — find verified Sydney startups where it matters.**

🔗 **Live site:** https://ruitingwang0710-png.github.io/sydney-startup-radar/

An open dataset of **93 Sydney startups and scale-ups** (87 verified + 6 watchlist, sourced from the portfolios of Blackbird, AirTree, Square Peg, OIF, Main Sequence, Folklore and Startmate), matched to **18 university fields of study** with **transparent, explainable rules** — no black box. Enter a major in English or Chinese (`accounting`, `law`, `计算机`, `数据科学`…) and get a ranked list of companies with a written reason for every match.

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

## Data honesty rules

- Every fact was checked on **2026-12-03** against official company sites, official ATS boards (Ashby / Lever / JobAdder / Rippling), investor announcements or named press coverage.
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

- [x] Expand beyond the seed 14 — now 93 companies across 7 VC portfolios, with tiers
- [ ] GitHub Action that pings each careers URL weekly and flags dead links
- [ ] Open-roles snapshot per company (auto-pulled from public ATS APIs)
- [ ] Chinese translations of company blurbs
- [ ] Melbourne next?

## 中文简介

**输入你的专业（中英文都行），找到真正用得上它的悉尼初创公司。**

这是一份开放数据集：93 家悉尼初创与成长期公司（87 家已核实 + 6 家观察名单，来自 Blackbird、AirTree、Square Peg、OIF、Main Sequence、Folklore、Startmate 的公开 portfolio）× 18 个专业领域，匹配规则完全透明——每一个 2 分以上的匹配都附有书面理由（CI 强制校验），公司自述与第三方证据分开标注，分层标签保证广度不稀释证据标准。数据核实日期为 2026-12-03，申请前请务必在公司官方招聘页重新核实。欢迎提 PR 补充公司或更正信息。

## License

[MIT](LICENSE) © 2026 Ruiting Wang. Company facts are compiled from public sources, with source types noted in the dataset.

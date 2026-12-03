# Contributing

Thanks for helping keep this dataset useful. The whole value of the project is **verifiability** — so the rules below are strict about evidence, and CI enforces the structural ones.

## Adding or updating a company

1. Edit [`data/companies.json`](data/companies.json). One company per PR, please.
2. Follow the evidence standards below.
3. Run the validator — it must pass:
   ```bash
   python3 scripts/validate_data.py
   ```
4. Open a PR describing what you verified and where (link the sources).

## Evidence standards

- **Verify on official sources**: company site, official ATS board (Ashby/Lever/Greenhouse/JobAdder/Rippling), investor announcement, or named press coverage. A listing on an aggregator is not verification.
- **Label company-reported claims**: anything the company says about itself (customer counts, revenue multiples, logo walls) gets a `(company-reported)` marker. Independently verified claims name the third party.
- **No guesses**: undisclosed facts stay out. Don't infer funding, team size or visa policy.
- **Sydney presence must be concrete**: an address, office listing, or roles with Sydney as the stated location — not just an `.com.au` domain.
- **Update `meta.last_verified`** only when you have re-checked *every* company; otherwise leave it and note your per-company verification date in the PR.

## The transparency rule

Every field weight **≥ 2** must have a matching entry in `notes` explaining *why* that background matters at that company. The validator fails without it. Weights mean:

- `3` — core match: the background is central to what the company builds or sells
- `2` — strong match: recurring roles or product areas use it
- `1` — related: adjacent relevance (no note required)

## Tiers

Every company carries a `tier` (validator-enforced):

- `verified` — Sydney presence confirmed **and** at least one of: publicly confirmed funding, named third-party evidence, or an established operating history.
- `watchlist` — a real Sydney company worth tracking, but facts are thin or very early stage. Watchlist entries let the dataset grow in breadth without pretending to more certainty than the evidence supports. Promote to `verified` only with sources.

## Adding a field (major)

Fields live in the `fields` array: `id` (kebab-case), `en` / `zh` labels, and at least 3 aliases covering common English and Chinese ways students name the major. Keep the taxonomy coarse — this is a radar, not a syllabus.

## Scope

Sydney-based startups and growth-stage companies with a verified Sydney team. Big-4 firms, banks and pure job-board aggregation are out of scope.

/* Sydney Startup Radar — transparent field-to-startup matching.
   Matching is rule-based and explainable: each company carries per-field
   weights (1–3) and a written reason for every weight >= 2. */

(function () {
  "use strict";

  var DATA = null;
  var LANG = "en";

  var UI = {
    en: {
      title: "Find Sydney startups that match your degree",
      sub: "Open data on verified Sydney startups, matched to your field with transparent, explainable rules — no black box.",
      match: "Match",
      placeholder: "e.g. accounting, law, 计算机, data science…",
      try_: "Try:",
      all: "All companies (A–Z)",
      matchesFor: function (n) { return n + (n === 1 ? " match for " : " matches for "); },
      noMatch: "No direct match for that input — showing all companies. Supported fields:",
      why: "Why it matches",
      sydney: "Sydney presence",
      traction: "Traction",
      funding: "Funding",
      hiring: "Hiring",
      website: "Website",
      careers: "Careers",
      tier: { verified: "Verified", watchlist: "Watchlist" },
      verified: function (d) { return "Facts verified against official sources on " + d + "."; },
      disclaimer: "Startup facts change fast. Always re-check roles on the company's official careers page before applying. Claims marked “company-reported” were not independently verified. This is an open dataset, not career advice.",
      researchCard: "Research card ↓",
      methodTitle: "For students: a two-step search method",
      methodBody:
        "<p><b>Step 1 — Discover (this page).</b> Type your degree and get Sydney companies with a written reason for every match and facts checked on official sources. That answers one question only: <i>why is this company worth researching?</i> It is not a quality score.</p>" +
        "<p><b>Step 2 — Research (the card).</b> Every company has a <b>Research card ↓</b> download: a structured worksheet that pre-fills what this dataset knows and leaves the judgement to you, in four honest sections — company quality (4 dimensions: moat, commercialization, resilience, growth), material risk (independent — never averaged away), role value (per actual vacancy), and personal fit (work rights &amp; visa hour caps, semester availability, graduation timing). Ratings are weak / moderate / strong / <b>unknown</b> — missing information stays unknown; it never silently becomes a score.</p>" +
        "<p><b>Action ladder:</b> candidate → research_next → contact_priority → offer comparison. Defer on any unresolved critical risk; <i>not_fit</i> is a statement about you, not the company. The tool never says “join”.</p>" +
        "<p class=\"method-credit\">Methodology ported from the author's Unicorn Scout CN v0.2 — a company-research framework for job seekers built for the China market — re-targeted at Sydney students. Blank card ≠ no risk; unknown ≠ bad.</p>",
      langBtn: "中文"
    },
    zh: {
      title: "输入你的专业，找到对口的悉尼初创公司",
      sub: "一份经核实的悉尼初创公司开放数据集，用透明、可解释的规则匹配你的专业——没有黑箱。",
      match: "匹配",
      placeholder: "例如：会计、法律、computer science、数据科学…",
      try_: "试试：",
      all: "全部公司（A–Z）",
      matchesFor: function (n) { return "匹配到 " + n + " 家 · "; },
      noMatch: "没有直接匹配——已显示全部公司。目前支持的专业：",
      why: "为什么匹配",
      sydney: "悉尼团队",
      traction: "商业化证据",
      funding: "融资",
      hiring: "招聘状态",
      website: "官网",
      careers: "招聘页",
      tier: { verified: "已核实", watchlist: "观察名单" },
      verified: function (d) { return "数据于 " + d + " 在官方渠道核实。"; },
      disclaimer: "初创公司信息变化很快，申请前请一定在公司官方招聘页重新核实。标注 “company-reported” 的内容为公司自述、未经第三方核实。本项目是开放数据集，不构成求职建议。",
      researchCard: "研究卡 ↓",
      methodTitle: "学生怎么用：两步求职法",
      methodBody:
        "<p><b>第一步·发现（本页）。</b>输入专业，得到一组悉尼公司：每个匹配都有书面理由，事实都在官方渠道核实过。它只回答一个问题——<i>这家公司为什么值得研究？</i>——不是质量评分。</p>" +
        "<p><b>第二步·研究（研究卡）。</b>每家公司都可下载<b>研究卡 ↓</b>：一份结构化工作表，预填本数据集已知的事实，判断留给你自己，分四个诚实板块——公司质量（竞争优势、商业化、持续经营、成长质量四维）、重大风险（独立判断，不能被平均抵消）、岗位价值（按真实职位评估）、个人匹配（工签工时、学期时间、毕业与入职窗口）。评级只用 弱/中/强/<b>未知</b>——查不到的信息保持未知，绝不悄悄变成分数。</p>" +
        "<p><b>行动阶梯：</b>纳入候选 → 继续调查 → 优先联系 → Offer 比较。有未解决的重大风险就暂缓；<i>不匹配</i>说的是你，不是公司。本工具永远不会输出「应该加入」。</p>" +
        "<p class=\"method-credit\">方法论移植自作者的 Unicorn Scout CN v0.2（面向中国市场的求职者公司研究框架），为悉尼学生重新适配。空白卡 ≠ 无风险；未知 ≠ 差。</p>",
      langBtn: "EN"
    }
  };

  var EXAMPLES = [
    { en: "Accounting & Audit", zh: "会计/审计", q: "accounting" },
    { en: "Law", zh: "法律", q: "law" },
    { en: "Computer Science", zh: "计算机", q: "computer science" },
    { en: "Data Science", zh: "数据科学", q: "data science" },
    { en: "Cybersecurity", zh: "网络安全", q: "cybersecurity" },
    { en: "Finance", zh: "金融", q: "finance" },
    { en: "Medicine & Health", zh: "医学", q: "medicine" },
    { en: "Engineering", zh: "工程", q: "engineering" }
  ];

  function $(id) { return document.getElementById(id); }

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function escRe(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }

  function hasCJK(s) { return /[一-鿿]/.test(s); }

  /* Return [{field, alias}] for every taxonomy field the input mentions. */
  function detectFields(input) {
    var found = [];
    var lower = input.toLowerCase();
    DATA.fields.forEach(function (f) {
      var hit = null;
      for (var i = 0; i < f.aliases.length; i++) {
        var a = f.aliases[i];
        if (hasCJK(a)) {
          if (input.indexOf(a) !== -1) { hit = a; break; }
        } else {
          var re = new RegExp("(^|[^a-z])" + escRe(a.toLowerCase()) + "($|[^a-z])");
          if (re.test(lower)) { hit = a; break; }
        }
      }
      if (hit) found.push({ field: f, alias: hit });
    });
    /* Specificity rule: if one field matched via an alias that is a proper
       substring of another field's matched alias (e.g. 科学 inside 数据科学),
       the longer, more specific alias wins and the shorter match is dropped. */
    return found.filter(function (a) {
      return !found.some(function (b) {
        return b !== a && b.alias.length > a.alias.length && b.alias.indexOf(a.alias) !== -1;
      });
    });
  }

  function matchCompanies(fieldIds) {
    var out = [];
    DATA.companies.forEach(function (c) {
      var score = 0, best = 0, matched = [];
      fieldIds.forEach(function (id) {
        var w = c.fields[id];
        if (w) {
          score += w;
          if (w > best) best = w;
          matched.push({ id: id, weight: w, note: (c.notes || {})[id] || null });
        }
      });
      if (score > 0) out.push({ company: c, score: score, best: best, matched: matched });
    });
    out.sort(function (a, b) {
      return b.score - a.score || b.best - a.best || a.company.name.localeCompare(b.company.name);
    });
    return out;
  }

  function fieldLabel(f) { return LANG === "zh" ? f.zh : f.en; }

  function fieldById(id) {
    for (var i = 0; i < DATA.fields.length; i++) if (DATA.fields[i].id === id) return DATA.fields[i];
    return null;
  }

  function dots(w) { return "●".repeat(w) + "○".repeat(3 - w); }

  function metaRow(label, value, cls) {
    if (!value) return "";
    return '<div class="' + (cls || "") + '"><b>' + esc(label) + ":</b> " + esc(value) + "</div>";
  }

  function cardHTML(c, matched, score) {
    var t = UI[LANG];
    var whyHTML = "";
    if (matched && matched.length) {
      var items = matched
        .slice().sort(function (a, b) { return b.weight - a.weight; })
        .map(function (m) {
          var f = fieldById(m.id);
          var note = m.note ? " — " + esc(m.note) : "";
          return '<div class="why-item"><b>' + esc(fieldLabel(f)) + "</b> " +
            '<span class="dots">' + dots(m.weight) + "</span>" + note + "</div>";
        }).join("");
      whyHTML =
        '<div class="why"><span class="why-label">' + esc(t.why) + "</span>" + items + "</div>";
    }
    var scoreHTML = score
      ? '<div class="score"><span class="dots">' + dots(Math.min(3, Math.max(1, Math.round(score / (matched.length || 1))))) +
        "</span><br>" + score + " pts</div>"
      : "";
    var hiringCls = /caution|not eligible|0 australian/i.test(c.hiring || "") ? "warn" : "";
    return (
      '<article class="card">' +
      '<div class="card-top"><div><h3>' + esc(c.name) + "</h3>" +
      '<span class="sector">' + esc(LANG === "zh" ? c.sector.zh : c.sector.en) + "</span> " +
      '<span class="tier tier-' + esc(c.tier) + '">' + esc((t.tier && t.tier[c.tier]) || c.tier) + "</span></div>" +
      scoreHTML + "</div>" +
      '<p class="tagline">' + esc(c.tagline) + "</p>" +
      whyHTML +
      '<div class="meta">' +
      metaRow(t.sydney, c.sydney) +
      metaRow(t.traction, c.traction) +
      metaRow(t.funding, c.funding) +
      metaRow(t.hiring, c.hiring, hiringCls) +
      "</div>" +
      '<div class="card-links">' +
      '<a href="' + esc(c.links.website) + '" target="_blank" rel="noopener">' + esc(t.website) + " ↗</a>" +
      '<a href="' + esc(c.links.careers) + '" target="_blank" rel="noopener">' + esc(t.careers) + " ↗</a>" +
      '<a href="#" class="rc-btn" data-rc="' + esc(c.id) + '">' + esc(t.researchCard) + "</a>" +
      "</div></article>"
    );
  }

  /* ---- Research card (ported from the author's Unicorn Scout CN v0.2) ---- */

  function companyById(id) {
    for (var i = 0; i < DATA.companies.length; i++) if (DATA.companies[i].id === id) return DATA.companies[i];
    return null;
  }

  function researchCardMD(c) {
    var today = new Date().toISOString().slice(0, 10);
    var fieldLines = Object.keys(c.fields || {})
      .sort(function (a, b) { return c.fields[b] - c.fields[a]; })
      .map(function (id) {
        var f = fieldById(id);
        var note = (c.notes || {})[id];
        return "- " + (f ? f.en + " / " + f.zh : id) + " " + dots(c.fields[id]) + (note ? " — " + note : "");
      }).join("\n");
    return [
      "# Research card 研究卡 — " + c.name,
      "",
      "Generated " + today + " from Sydney Startup Radar v" + DATA.meta.version +
        " (dataset facts last verified " + DATA.meta.last_verified + ").",
      "Framework: AU Student Research Card v0.1, ported from Unicorn Scout CN v0.2.",
      "**Rule zero:** the pre-filled facts below are the dataset's; every `unknown` is yours to research.",
      "A blank section means *not researched yet* — never *no risk*. `unknown` never means bad.",
      "",
      "## 1 · Discovery 发现 — why research this company",
      "",
      "- Tier: **" + c.tier + "** (verified = Sydney presence + public funding / third-party evidence / operating history; watchlist = real but thin facts. Neither is a quality score.)",
      "- Sector: " + c.sector.en + " / " + c.sector.zh,
      "- What they do: " + c.tagline,
      "- Field match 专业匹配:",
      fieldLines,
      "- Sydney presence: " + c.sydney,
      "- Traction: " + c.traction,
      "- Public funding: " + (c.funding || "none public 无公开融资"),
      "- Hiring as last checked: " + c.hiring,
      "- Website: " + c.links.website,
      "- Careers: " + c.links.careers,
      "",
      "## 2 · Company quality 公司质量",
      "",
      "Rate each dimension **weak / moderate / strong / unknown**, evidence first.",
      "Missing information stays `unknown` — it is never weak, and checklists don't average into a score.",
      "",
      "### 2.1 Competitive advantage & substitutability 竞争优势与可替代性 — rating: unknown",
      "- [ ] advantage vs real alternatives 对照真实替代方案的优势",
      "- [ ] switching / requalification cost 客户切换与再认证成本",
      "- [ ] replication constraints 复制壁垒",
      "- [ ] value capture 价值捕获（优势是否变成公司的收入）",
      "",
      "### 2.2 Customers & commercialization 客户与商业化 — rating: unknown",
      "- [ ] paid delivery confirmed 有偿交付已确认",
      "- [ ] retention / repeat / expansion 复购·续约·扩单",
      "- [ ] customer concentration 客户集中度",
      "- [ ] payment quality 回款质量",
      "",
      "### 2.3 Going-concern resilience 持续经营能力 — rating: unknown",
      "",
      "> Announced funding ≠ available cash. Distinguish announced vs settled, equity vs debt,",
      "> free vs restricted. Never infer runway from the date of the last round alone.",
      "",
      "- [ ] available liquidity 可用流动性",
      "- [ ] operating cash consumption 经营消耗",
      "- [ ] near-term obligations 近期刚性义务",
      "- [ ] key liquidity events verified 关键资金事件已核实",
      "",
      "### 2.4 Growth quality 成长质量 — rating: unknown",
      "- [ ] repeatable demand 需求可重复",
      "- [ ] delivery scalability 交付可扩展",
      "- [ ] unit economics 单位经济性",
      "- [ ] growth constraints 增长约束",
      "",
      "## 3 · Material risk 重大风险 — independent judgement, never averaged away",
      "",
      "State: **needs_clarification** (= not yet researched; NOT a problem found).",
      "Scope to review: last 24 months — press, court lists, Fair Work actions, layoff reports, founder departures.",
      "",
      "| Event | Same legal entity? | Confirmed? | Severity | Resolved? | Employment impact |",
      "|---|---|---|---|---|---|",
      "| | | | | | |",
      "",
      "`hold` = a confirmed, unresolved critical event directly affecting employment or continuity — it overrides every positive signal.",
      "",
      "## 4 · Role value 岗位价值 — per actual vacancy, never inferred from company quality",
      "",
      "- Current vacancy: unknown",
      "- Employing entity (the name on the contract): unknown",
      "- Responsibilities & boundaries: unknown",
      "- Manager & team resources: unknown",
      "- Transferable skills & project exposure: unknown",
      "- Fixed compensation: unknown",
      "- Variable compensation: unknown",
      "- Equity terms: unknown — record grant / vesting / exercise / dilution / liquidity separately; never count equity at a marketing valuation as cash",
      "- Working conditions & intensity: unknown",
      "",
      "## 5 · Personal fit 个人匹配 — yours to fill; company quality never overrides a hard constraint",
      "",
      "- Work rights 工作权限（学生签工时上限、广告是否限 PR/citizen）— HARD constraint: unknown",
      "- Study timetable 学期时间（学期内 vs 假期可用工时、考试周）: unknown",
      "- Graduation timing 毕业与入职窗口（grad program intake vs 你的完成日期、实习转正）: unknown",
      "- Career goals 职业目标: unknown",
      "- Location & commute 地点通勤: unknown",
      "- Compensation floor 报酬底线: unknown",
      "- Working conditions 工作条件: unknown",
      "- Risk tolerance 风险承受: unknown",
      "",
      "## 6 · Evidence rules 证据规则",
      "",
      "1. **retrieved** — you read the original page, not just a search snippet.",
      "2. **supports** — the content supports the claim: same entity, same period, same scope.",
      "3. **corroborated** — an independent source matches, not reposts of one press release.",
      "",
      "*company-reported* = the company said it; that proves the statement was made, nothing more.",
      "",
      "## 7 · Decision 决定 — current action: research_next",
      "",
      "Ladder 行动阶梯: candidate → research_next → contact_priority → offer_comparison_conditional → offer_comparison · defer · not_fit",
      "",
      "- `contact_priority` needs: a traceable quality signal + a role that plausibly fits your goals + no `hold` + no unresolved major-risk lead.",
      "- `defer` whenever a `hold` or a decisive unknown exists. `not_fit` is about you, not the company.",
      "- This card never outputs \"you should join\" — that decision is yours, against a real offer.",
      "",
      "Next evidence to get:",
      "- [ ] open the careers page and record live roles: " + c.links.careers,
      "- [ ] last 12 months of news for " + c.name,
      "- [ ] LinkedIn: Sydney team size, recent joiners and leavers",
      ""
    ].join("\n");
  }

  function downloadResearchCard(id) {
    var c = companyById(id);
    if (!c) return;
    var blob = new Blob([researchCardMD(c)], { type: "text/markdown;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = c.id + "-research-card.md";
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 0);
  }

  function renderDirectory(prefixHTML) {
    var t = UI[LANG];
    var all = DATA.companies.slice().sort(function (a, b) { return a.name.localeCompare(b.name); });
    $("results").innerHTML =
      (prefixHTML || "") +
      '<div class="results-head"><h2>' + esc(t.all) + "</h2></div>" +
      '<div class="grid">' + all.map(function (c) { return cardHTML(c, null, 0); }).join("") + "</div>";
  }

  function renderSearch(query) {
    var t = UI[LANG];
    var hits = detectFields(query);
    if (!hits.length) {
      var supported = DATA.fields.map(function (f) { return esc(fieldLabel(f)); }).join(" · ");
      renderDirectory('<div class="hint">' + esc(t.noMatch) + "<br>" + supported + "</div>");
      return;
    }
    var ids = hits.map(function (h) { return h.field.id; });
    var results = matchCompanies(ids);
    var fieldNames = hits.map(function (h) { return fieldLabel(h.field); }).join(" + ");
    var head =
      '<div class="results-head"><h2>' + esc(t.matchesFor(results.length)) + esc(fieldNames) + "</h2></div>";
    $("results").innerHTML =
      head +
      '<div class="grid">' +
      results.map(function (r) { return cardHTML(r.company, r.matched, r.score); }).join("") +
      "</div>";
  }

  function applyLang() {
    var t = UI[LANG];
    $("t-title").textContent = t.title;
    $("t-sub").textContent = t.sub;
    $("t-match").textContent = t.match;
    $("t-try").textContent = t.try_;
    $("search-input").placeholder = t.placeholder;
    $("lang-toggle").textContent = t.langBtn;
    $("t-verified").textContent = t.verified(DATA.meta.last_verified);
    $("t-disclaimer").textContent = t.disclaimer;
    if ($("t-method-title")) {
      $("t-method-title").textContent = t.methodTitle;
      $("t-method-body").innerHTML = t.methodBody;
    }
    $("example-chips").innerHTML = EXAMPLES.map(function (e) {
      return '<button type="button" class="chip" data-q="' + esc(e.q) + '">' +
        esc(LANG === "zh" ? e.zh : e.en) + "</button>";
    }).join("");
    document.documentElement.lang = LANG === "zh" ? "zh-CN" : "en";
  }

  function run(query) {
    query = (query || "").trim();
    if (query) {
      try { history.replaceState(null, "", "#q=" + encodeURIComponent(query)); } catch (e) {}
      renderSearch(query);
    } else {
      try { history.replaceState(null, "", location.pathname); } catch (e) {}
      renderDirectory("");
    }
  }

  function init() {
    try { LANG = localStorage.getItem("ssr-lang") === "zh" ? "zh" : "en"; } catch (e) {}

    fetch("data/companies.json")
      .then(function (r) {
        if (!r.ok) throw new Error("HTTP " + r.status);
        return r.json();
      })
      .then(function (json) {
        DATA = json;
        applyLang();

        var fromHash = "";
        if (location.hash.indexOf("#q=") === 0) {
          try { fromHash = decodeURIComponent(location.hash.slice(3)); } catch (e) {}
        }
        if (fromHash) $("search-input").value = fromHash;
        run(fromHash);

        $("search-form").addEventListener("submit", function (ev) {
          ev.preventDefault();
          run($("search-input").value);
        });
        $("example-chips").addEventListener("click", function (ev) {
          var q = ev.target && ev.target.getAttribute("data-q");
          if (q) { $("search-input").value = q; run(q); }
        });
        $("results").addEventListener("click", function (ev) {
          var id = ev.target && ev.target.getAttribute("data-rc");
          if (id) { ev.preventDefault(); downloadResearchCard(id); }
        });
        $("lang-toggle").addEventListener("click", function () {
          LANG = LANG === "en" ? "zh" : "en";
          try { localStorage.setItem("ssr-lang", LANG); } catch (e) {}
          applyLang();
          run($("search-input").value);
        });
      })
      .catch(function (err) {
        $("results").innerHTML =
          '<div class="hint">Could not load data/companies.json (' + esc(err.message) +
          "). If you opened index.html directly from disk, serve the folder instead: " +
          "<code>python3 -m http.server</code></div>";
      });
  }

  init();
})();

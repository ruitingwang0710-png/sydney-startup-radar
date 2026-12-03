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
    return found;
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
      "</div></article>"
    );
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

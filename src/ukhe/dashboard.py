"""Assemble the panels into a single static page for GitHub Pages.

Output is one self-contained ``docs/index.html`` that pulls Plotly from a CDN.
No build step, no server, no framework -- the page is the artefact.
"""

from __future__ import annotations

import json
from datetime import date

import pandas as pd
import plotly.io as pio

from .charts import Panel
from .config import BASE_YEAR, REFERENCE_CYCLE
from .theme import theme_payload

TABS = [
    ("overview", "Overview"),
    ("demand", "Demand and supply"),
    ("domicile", "UK and international"),
    ("clearing", "Clearing"),
    ("teaching", "Teacher supply"),
    ("method", "Method and sources"),
]

SOURCE_ROWS = [
    (
        "UCAS end of cycle data resources 2025 (sector level)",
        "UCAS",
        "Applications, offers, acceptances and entry route by HECoS subject "
        "group, domicile, age and sex, cycles 2019 to 2025.",
        "https://www.ucas.com/data-and-analysis/undergraduate-statistics-and-reports/"
        "ucas-undergraduate-end-of-cycle-data-resources-2025",
    ),
    (
        "UCAS end of cycle data resources, 2021 to 2024 releases",
        "UCAS",
        "Earlier vintages of the same series, held so a cycle can be compared "
        "across releases.",
        "https://www.ucas.com/data-and-analysis/undergraduate-statistics-and-reports",
    ),
    (
        "Initial teacher training census 2025/26",
        "Department for Education",
        "Postgraduate ITT new entrants and recruitment targets by subject, "
        "England, 2015/16 to 2025/26.",
        "https://explore-education-statistics.service.gov.uk/find-statistics/"
        "initial-teacher-training-census",
    ),
    (
        "School workforce in England 2025",
        "Department for Education",
        "Secondary classroom teacher vacancies by subject, and hours taught by "
        "highest subject qualification, 2010/11 to 2025/26.",
        "https://explore-education-statistics.service.gov.uk/find-statistics/"
        "school-workforce-in-england",
    ),
]

CAVEATS = [
    "UCAS counts are rounded to the nearest 5 and small cells are suppressed, "
    "so totals assembled from several cells can differ from UCAS' own total by "
    "a few entrants.",
    "UCAS covers the great majority of full-time undergraduate entry in England, "
    "Wales and Northern Ireland. In Scotland roughly a third of young full-time "
    "undergraduate provision recruits outside UCAS and is not counted here.",
    "\"Applications\" are course choices, not people -- an applicant may make up "
    "to five. Ratios built on them are pressure indices, not odds of admission.",
    "The teacher supply panels are England-only and cover state-funded schools; "
    "the UCAS panels are UK-wide. The two are shown side by side, never divided "
    "into one another.",
    "From 2025/26 the ITT census counts self-funded trainees inside both entrant "
    "numbers and recruitment targets, having excluded them from both before. The "
    "size of that group is carried in the trainees-and-targets table.",
    "Entrants are a pipeline measure, not a stock of qualified people. A medical "
    "entrant in 2021 is not a doctor until the 2030s, and this analysis says "
    "nothing about how many finish or where they work afterwards.",
]

STYLE = """
:root {
  color-scheme: light;
  --surface: #fcfcfb;
  --page: #f9f9f7;
  --primary: #0b0b0b;
  --secondary: #52514e;
  --muted: #898781;
  --grid: #e1e0d9;
  --axis: #c3c2b7;
  --accent: #2a78d6;
  --border: rgba(11,11,11,0.10);
  --shadow: 0 1px 2px rgba(11,11,11,0.05);
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --surface: #1a1a19;
  --page: #0d0d0d;
  --primary: #ffffff;
  --secondary: #c3c2b7;
  --muted: #898781;
  --grid: #2c2c2a;
  --axis: #383835;
  --accent: #3987e5;
  --border: rgba(255,255,255,0.10);
  --shadow: none;
}
* { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0;
  background: var(--page);
  color: var(--primary);
  font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
  font-size: 16px;
  line-height: 1.55;
}
a { color: var(--accent); }
.wrap { max-width: 1180px; margin: 0 auto; padding: 0 20px 72px; }

header.masthead { border-bottom: 1px solid var(--border); background: var(--surface); }
.masthead .wrap { padding-top: 34px; padding-bottom: 26px; }
.eyebrow {
  font-size: 12px; letter-spacing: .09em; text-transform: uppercase;
  color: var(--muted); margin: 0 0 10px;
}
h1 { font-size: clamp(26px, 3.6vw, 40px); line-height: 1.15; margin: 0 0 12px; font-weight: 650; }
.standfirst { font-size: 17px; color: var(--secondary); max-width: 72ch; margin: 0; }
.masthead-row { display: flex; gap: 24px; align-items: flex-start; justify-content: space-between; flex-wrap: wrap; }

.theme-toggle {
  border: 1px solid var(--border); background: var(--surface); color: var(--secondary);
  border-radius: 999px; padding: 7px 15px; font: inherit; font-size: 13px;
  cursor: pointer; white-space: nowrap;
}
.theme-toggle:hover { border-color: var(--axis); }

nav.tabs {
  position: sticky; top: 0; z-index: 20; background: var(--page);
  border-bottom: 1px solid var(--border);
}
nav.tabs .wrap { padding-top: 0; padding-bottom: 0; display: flex; gap: 4px; overflow-x: auto; }
nav.tabs button {
  border: 0; background: none; color: var(--secondary); font: inherit; font-size: 14px;
  padding: 15px 14px; cursor: pointer; white-space: nowrap;
  border-bottom: 2px solid transparent;
}
nav.tabs button:hover { color: var(--primary); }
nav.tabs button[aria-selected="true"] { color: var(--primary); border-bottom-color: var(--accent); font-weight: 550; }

.tab-panel[hidden] { display: none; }
.intro { margin: 34px 0 8px; max-width: 76ch; color: var(--secondary); font-size: 16px; }
.intro strong { color: var(--primary); font-weight: 600; }

.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(215px, 1fr)); gap: 14px; margin: 26px 0 8px; }
.tile { background: var(--surface); border: 1px solid var(--border); border-radius: 10px; padding: 18px 18px 16px; box-shadow: var(--shadow); }
.tile .k { font-size: 12px; letter-spacing: .05em; text-transform: uppercase; color: var(--muted); margin-bottom: 8px; }
.tile .v { font-size: 31px; line-height: 1.05; font-weight: 640; letter-spacing: -0.015em; }
.tile .d { font-size: 13px; color: var(--secondary); margin-top: 7px; }

.card { background: var(--surface); border: 1px solid var(--border); border-radius: 12px; padding: 22px 22px 12px; margin: 26px 0; box-shadow: var(--shadow); }
.card h2 { font-size: 19px; margin: 0 0 4px; font-weight: 620; letter-spacing: -0.01em; }
.card .q { font-size: 14px; color: var(--muted); margin: 0 0 18px; }
.card .note { font-size: 14px; color: var(--secondary); margin: 16px 0 0; max-width: 82ch; }
.plot { width: 100%; }

details.tableview { margin: 14px 0 4px; border-top: 1px solid var(--border); padding-top: 10px; }
details.tableview summary { cursor: pointer; font-size: 13px; color: var(--muted); list-style: none; padding: 4px 0; }
details.tableview summary::-webkit-details-marker { display: none; }
details.tableview summary::before { content: "▸ "; }
details.tableview[open] summary::before { content: "▾ "; }
details.tableview summary:hover { color: var(--primary); }
.tablescroll { overflow-x: auto; margin-top: 10px; }
table { border-collapse: collapse; font-size: 13px; font-variant-numeric: tabular-nums; width: 100%; }
th, td { text-align: right; padding: 7px 12px; border-bottom: 1px solid var(--grid); white-space: nowrap; }
th:first-child, td:first-child { text-align: left; }
thead th { color: var(--muted); font-weight: 550; border-bottom: 1px solid var(--axis); position: sticky; top: 0; background: var(--surface); }

.prose { max-width: 78ch; }
.prose h2 { font-size: 20px; margin: 34px 0 10px; font-weight: 620; }
.prose h3 { font-size: 16px; margin: 24px 0 6px; font-weight: 600; }
.prose p, .prose li { color: var(--secondary); }
.prose li { margin-bottom: 7px; }
.prose code { background: var(--page); border: 1px solid var(--border); border-radius: 4px; padding: 1px 5px; font-size: 13px; }

footer { border-top: 1px solid var(--border); margin-top: 48px; padding-top: 22px; font-size: 13px; color: var(--muted); }

@media (max-width: 640px) {
  .card { padding: 16px 14px 10px; border-radius: 10px; }
  .tile .v { font-size: 26px; }
}
"""

SCRIPT = """
const THEME = __THEME__;

// Plotly stamps .js-plotly-plot on every div it renders into, so the figure
// list is discovered rather than registered -- the panel markup and this
// script cannot drift apart.
function figures() {
  return Array.from(document.querySelectorAll('.js-plotly-plot'));
}

function resizeVisible() {
  figures().forEach(function (gd) {
    if (gd.offsetParent !== null) { Plotly.Plots.resize(gd); }
  });
}

function applyTheme(mode) {
  const t = THEME[mode];
  document.documentElement.setAttribute('data-theme', mode);
  localStorage.setItem('ukhe-theme', mode);
  document.getElementById('theme-label').textContent = mode === 'dark' ? 'Light' : 'Dark';

  figures().forEach(function (gd) {
    if (!gd.data) return;

    // Re-colour by slot so a series keeps its identity across themes.
    gd.data.forEach(function (trace, i) {
      const meta = trace.meta || {};
      let c = null;
      if (meta.ramp === 'ordinal') {
        c = t.ordinal[meta.step % t.ordinal.length];
      } else if (meta.ramp === 'muted') {
        c = t.muted;
      } else if (meta.slot !== null && meta.slot !== undefined) {
        c = t.categorical[meta.slot % t.categorical.length];
      }
      if (c === null) return;
      const update = {};
      if (trace.line) { update['line.color'] = c; }
      if (trace.marker) {
        update['marker.color'] = c;
        if (trace.marker.line) { update['marker.line.color'] = t.ink.surface; }
      }
      Plotly.restyle(gd, update, [i]);
    });

    const axis = {
      gridcolor: t.ink.grid, linecolor: t.ink.axis, tickcolor: t.ink.axis,
      tickfont: { color: t.ink.muted },
      title: { font: { color: t.ink.secondary } }
    };
    const relayout = {
      paper_bgcolor: t.ink.surface,
      plot_bgcolor: t.ink.surface,
      'font.color': t.ink.secondary,
      'legend.font.color': t.ink.secondary,
      'hoverlabel.bgcolor': t.ink.surface,
      'hoverlabel.bordercolor': t.ink.axis,
      'hoverlabel.font.color': t.ink.primary
    };
    Object.keys(gd.layout).forEach(function (k) {
      if (/^[xy]axis/.test(k)) {
        Object.keys(axis).forEach(function (prop) { relayout[k + '.' + prop] = axis[prop]; });
      }
    });
    (gd.layout.annotations || []).forEach(function (a, i) {
      // Subplot titles are the only annotations using primary ink.
      const isTitle = a.yref === 'paper' && a.xref === 'paper' && a.showarrow === false && a.font && a.font.size === 13;
      relayout['annotations[' + i + '].font.color'] = isTitle ? t.ink.primary : t.ink.muted;
    });
    Plotly.relayout(gd, relayout);
  });
}

function initTabs() {
  const buttons = Array.from(document.querySelectorAll('nav.tabs button'));
  buttons.forEach(function (btn) {
    btn.addEventListener('click', function () {
      const target = btn.dataset.tab;
      buttons.forEach(function (b) { b.setAttribute('aria-selected', String(b === btn)); });
      document.querySelectorAll('.tab-panel').forEach(function (p) {
        p.hidden = (p.dataset.tab !== target);
      });
      history.replaceState(null, '', '#' + target);
      // Plotly cannot size a plot inside a hidden container, so anything
      // revealed by this click needs a resize once it is on screen.
      resizeVisible();
      window.scrollTo({ top: 0, behavior: 'instant' });
    });
  });

  function selectFromHash(fallbackToFirst) {
    const wanted = (location.hash || '').replace('#', '');
    const match = buttons.find(function (b) { return b.dataset.tab === wanted; });
    if (match) { match.click(); } else if (fallbackToFirst) { buttons[0].click(); }
  }

  selectFromHash(true);
  window.addEventListener('hashchange', function () { selectFromHash(false); });
}

window.addEventListener('DOMContentLoaded', function () {
  const stored = localStorage.getItem('ukhe-theme');
  const prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  applyTheme(stored || (prefersDark ? 'dark' : 'light'));
  initTabs();
  document.getElementById('theme-btn').addEventListener('click', function () {
    const now = document.documentElement.getAttribute('data-theme');
    applyTheme(now === 'dark' ? 'light' : 'dark');
  });
});

window.addEventListener('resize', resizeVisible);
"""


def _fmt_cell(value, fmt: str | None) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)) or value is pd.NA:
        return "&ndash;"
    if fmt == "pct":
        return f"{value * 100:+.1f}%"
    if fmt == "one_dp":
        return f"{value:.1f}"
    if isinstance(value, (int,)) or (hasattr(value, "item") and isinstance(value.item(), int)):
        return f"{int(value):,}"
    if isinstance(value, float):
        return f"{value:,.1f}" if abs(value) < 1000 else f"{value:,.0f}"
    return str(value)


def _table_html(frame: pd.DataFrame, formats: dict[str, str]) -> str:
    head = "".join(f"<th>{str(c).replace('_', ' ')}</th>" for c in frame.columns)
    rows = []
    for _, row in frame.iterrows():
        cells = "".join(
            f"<td>{_fmt_cell(row[c], formats.get(str(c)))}</td>" for c in frame.columns
        )
        rows.append(f"<tr>{cells}</tr>")
    return (
        '<div class="tablescroll"><table><thead><tr>'
        + head
        + "</tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table></div>"
    )


def _panel_html(panel: Panel) -> str:
    div_id = f"fig-{panel.key}"
    fig_html = pio.to_html(
        panel.figure,
        include_plotlyjs=False,
        full_html=False,
        div_id=div_id,
        config={
            "displaylogo": False,
            "responsive": True,
            "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
            "toImageButtonOptions": {"filename": panel.key, "scale": 2},
        },
    )
    return f"""
<section class="card" id="{panel.key}">
  <h2>{panel.title}</h2>
  <p class="q">{panel.question}</p>
  <div class="plot">{fig_html}</div>
  <p class="note">{panel.note}</p>
  <details class="tableview">
    <summary>Show the numbers</summary>
    {_table_html(panel.table, panel.table_formats)}
  </details>
</section>
"""


def _tiles(data: dict[str, pd.DataFrame]) -> str:
    ds = data["subject_demand_supply"]
    shares = data["subject_domicile_shares"]
    itt = data["itt_gap_summary"]

    def value(key, year, column):
        row = ds[(ds["group_key"] == key) & (ds["year"] == year)]
        return float(row[column].iloc[0])

    med_offer_2019 = value("medicine", BASE_YEAR, "offer_rate") * 100
    med_offer_low = ds[ds["group_key"] == "medicine"]["offer_rate"].min() * 100
    phys_2019 = value("physical_sciences", BASE_YEAR, "acceptances")
    phys_now = value("physical_sciences", REFERENCE_CYCLE, "acceptances")
    comp_2019 = value("computing", BASE_YEAR, "acceptances")
    comp_now = value("computing", REFERENCE_CYCLE, "acceptances")

    intl = shares[(shares["group_key"] == "computing")]
    intl_2019 = float(intl[intl["year"] == BASE_YEAR]["acceptances_international_share"].iloc[0]) * 100
    intl_now = float(intl[intl["year"] == REFERENCE_CYCLE]["acceptances_international_share"].iloc[0]) * 100

    physics_itt = itt[itt["subject"] == "Physics"].iloc[0]

    tiles = [
        (
            "Computing entrants",
            f"{comp_now:,.0f}",
            f"{(comp_now / comp_2019 - 1) * 100:+.0f}% on {BASE_YEAR}, "
            f"the largest gain of any STEM group",
        ),
        (
            "Physical sciences entrants",
            f"{phys_now:,.0f}",
            f"{(phys_now / phys_2019 - 1) * 100:+.0f}% on {BASE_YEAR} &mdash; "
            f"still below its pre-pandemic level",
        ),
        (
            "Medicine offer rate",
            f"{med_offer_low:.1f}%",
            f"at the 2022 low, down from {med_offer_2019:.1f}% in {BASE_YEAR}",
        ),
        (
            "Physics teacher training",
            f"{physics_itt['pct_of_target_overall']:.0f}%",
            f"of target recruited since 2019/20, a shortfall of "
            f"{physics_itt['cumulative_shortfall']:,.0f} trainees",
        ),
        (
            "International share, computing",
            f"{intl_now:.1f}%",
            f"of entrants, down from {intl_2019:.1f}% in {BASE_YEAR}",
        ),
    ]
    cards = "".join(
        f'<div class="tile"><div class="k">{k}</div><div class="v">{v}</div>'
        f'<div class="d">{d}</div></div>'
        for k, v, d in tiles
    )
    return f'<div class="tiles">{cards}</div>'


INTROS = {
    "overview": (
        "Five UCAS end of cycle releases and two DfE collections, reduced to one "
        "question: <strong>after the pandemic, did the disciplines the UK says it "
        "is short of actually take more people in?</strong> The short answer is "
        "that demand moved a great deal more than intake did, and that where "
        "intake grew it grew in computing and engineering rather than in the "
        "physical sciences."
    ),
    "demand": (
        "Applications are course choices and entrants are people, so the two are "
        "never plotted on a shared count axis here &mdash; they are indexed to "
        f"{BASE_YEAR} instead. What that exposes is how differently the two "
        "series moved once assessed grades, then a demographic bulge, then a "
        "falling international market ran through the system."
    ),
    "domicile": (
        "UK domiciled means England, Northern Ireland, Scotland or Wales. "
        "International is EU (excluding UK) plus non-EU, and the split between "
        "those two is the single biggest structural change in the period: 2021 "
        "was the first cycle in which EU applicants paid international fees."
    ),
    "clearing": (
        "Clearing is both a safety net and a recruitment channel, and which of "
        "the two it is depends entirely on the subject. These charts use Main "
        "scheme Clearing and Direct Clearing together, against all entrants in "
        "the same discipline and cycle."
    ),
    "teaching": (
        "The pipeline does not end at graduation. This tab follows the same four "
        "subjects into secondary teaching in England, where the training "
        "shortfall is severe enough that it now shows up in who is standing at "
        "the front of a physics classroom."
    ),
}


def _method_html(data: dict[str, pd.DataFrame]) -> str:
    definitions = data["subject_definitions"][
        ["group", "defined_at", "codes", "definition"]
    ]
    caveats = "".join(f"<li>{c}</li>" for c in CAVEATS)
    sources = "".join(
        f"<tr><td><a href=\"{url}\">{name}</a></td><td>{pub}</td><td>{desc}</td></tr>"
        for name, pub, desc, url in SOURCE_ROWS
    )
    return f"""
<div class="prose">
  <h2>How the subject groups are defined</h2>
  <p>UCAS publishes subject at two levels of the HECoS common aggregation
  hierarchy: 22 broad CAH1 groups and 167 detailed CAH3 lines. CAH1 is the
  convenient level but it is the wrong shape for several of the groups this
  analysis needs, so those are built from CAH3 lines instead. Every group and
  its exact codes:</p>
</div>
{_table_html(definitions, {})}
<div class="prose">
  <h3>The four that needed rebuilding</h3>
  <ul>
    <li><strong>Medicine</strong> is medicine only. Dentistry and medical
    sciences are excluded, and nothing from subjects allied to medicine &mdash;
    nursing, midwifery, pharmacy, physiotherapy &mdash; is in it. Those are
    reported as their own groups.</li>
    <li><strong>Physical sciences</strong> is physics, astronomy and chemistry
    plus the non-specific physical and natural science lines. Forensic and
    archaeological sciences sit inside the CAH1 group and are excluded here.</li>
    <li><strong>Engineering</strong> is all ten engineering disciplines in
    CAH10-01, from mechanical through to chemical and process. The CAH10-03
    technology lines are not engineering degrees and are excluded.</li>
    <li><strong>Computing</strong> is the whole of CAH11 &mdash; computer
    science, software engineering, artificial intelligence, information systems
    and technology, computer games, business computing.</li>
  </ul>

  <h2>Measures</h2>
  <ul>
    <li><strong>Applications</strong> &mdash; main scheme course choices. An
    applicant makes up to five.</li>
    <li><strong>Offers</strong> &mdash; main scheme offers made against those
    choices. <strong>Offer rate</strong> is offers divided by applications.</li>
    <li><strong>Entrants</strong> &mdash; accepted applicants at the end of the
    cycle, on any route. This is the supply measure throughout.</li>
    <li><strong>Applications per entrant</strong> &mdash; a pressure index. It
    is not an admission probability, because the numerator counts choices.</li>
    <li><strong>Clearing share</strong> &mdash; Main scheme Clearing plus Direct
    Clearing entrants, over all entrants in the same discipline and cycle.</li>
    <li><strong>Percentage of ITT target</strong> &mdash; DfE's own ratio of
    postgraduate ITT new entrants to the recruitment target set by the Teacher
    Workforce Model.</li>
  </ul>

  <h2>What this analysis does not show</h2>
  <ul>{caveats}</ul>

  <h2>Sources</h2>
</div>
<div class="tablescroll"><table>
  <thead><tr><th>Dataset</th><th>Publisher</th><th>Contents</th></tr></thead>
  <tbody>{sources}</tbody>
</table></div>
<div class="prose">
  <p style="margin-top:20px">Every figure on this page is rebuilt from those
  files by <code>scripts/fetch_data.py</code>, <code>scripts/build_datasets.py</code>
  and <code>scripts/build_dashboard.py</code>. The tidy datasets behind the
  charts are versioned in <code>data/processed/</code>.</p>
  <p>Contains public sector information licensed under the Open Government
  Licence v3.0. UCAS end of cycle data resources are published by UCAS.</p>
</div>
"""


def render(panels: list[Panel], data: dict[str, pd.DataFrame]) -> str:
    by_tab: dict[str, list[Panel]] = {slug: [] for slug, _ in TABS}
    for panel in panels:
        by_tab[panel.tab].append(panel)

    nav = "".join(
        f'<button data-tab="{slug}" role="tab" aria-selected="false">{label}</button>'
        for slug, label in TABS
    )

    sections = []
    for slug, _ in TABS:
        body = []
        if slug in INTROS:
            body.append(f'<p class="intro">{INTROS[slug]}</p>')
        if slug == "overview":
            body.append(_tiles(data))
        if slug == "method":
            body.append(_method_html(data))
        body.extend(_panel_html(p) for p in by_tab[slug])
        sections.append(
            f'<div class="tab-panel" data-tab="{slug}" role="tabpanel" hidden>'
            + "".join(body)
            + "</div>"
        )

    script = SCRIPT.replace("__THEME__", json.dumps(theme_payload()))
    built = date.today().isoformat()

    return f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>UK higher education: entry supply and demand by discipline, {BASE_YEAR}&ndash;{REFERENCE_CYCLE}</title>
<meta name="description" content="Applications, offers and entrants by discipline across the {BASE_YEAR} to {REFERENCE_CYCLE} UCAS cycles, UK against international domicile, Clearing dependence, and teacher training supply in shortage subjects.">
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js" charset="utf-8"></script>
<style>{STYLE}</style>
</head>
<body>

<header class="masthead">
  <div class="wrap">
    <div class="masthead-row">
      <div>
        <p class="eyebrow">UCAS end of cycle {BASE_YEAR}&ndash;{REFERENCE_CYCLE} &middot; DfE teacher supply</p>
        <h1>Who actually got in, and to what</h1>
        <p class="standfirst">Entry supply and demand across UK higher education by
        discipline &mdash; computing, physical sciences, engineering and medicine
        against health, business, arts and psychology &mdash; split by UK and
        international domicile, followed through Clearing, and traced into the
        secondary teaching workforce.</p>
      </div>
      <button id="theme-btn" class="theme-toggle" type="button">
        <span id="theme-label">Dark</span>
      </button>
    </div>
  </div>
</header>

<nav class="tabs" role="tablist"><div class="wrap">{nav}</div></nav>

<main class="wrap">
{"".join(sections)}
<footer>
  <p>Built {built} from UCAS end of cycle data resources and DfE Explore
  Education Statistics. Contains public sector information licensed under the
  Open Government Licence v3.0.</p>
</footer>
</main>

<script>{script}</script>
</body>
</html>
"""

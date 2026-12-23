"""Render the dashboard mock (design/mock.html) from the pipeline's DuckDB file.

The mock is the design reference for the Tableau Public build: same numbers, same layout.
Usage: python design/make_mock.py [role]   (default: Data engineer)
"""
import html
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
ROLES = ["Data engineer", "Data scientist", "Data analyst", "AI/ML engineer", "Software developer", "All respondents"]
PLURAL = {
    "Data engineer": "data engineers", "Data scientist": "data scientists", "Data analyst": "data analysts",
    "AI/ML engineer": "AI/ML engineers", "Software developer": "software developers",
}

W = 1200
PAD = 40
GAP = 32
PANEL_W = (W - 2 * PAD - 2 * GAP) // 3
LABEL_W = 132
ROW_H = 30

ACCENT = "#257de0"
CONTEXT = "#c9c9c9"
INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"


def esc(s) -> str:
    return html.escape(str(s))


def fetch(con, sql, params=()):
    return con.execute(sql, params).fetchall()


def bar_panel(rows, selected, fmt, max_v):
    """rows: {role: value}. Thin horizontal bars, fixed role order."""
    plot_w = PANEL_W - LABEL_W - 48
    out = []
    for i, role in enumerate(ROLES):
        v = rows[role]
        y = i * ROW_H
        w = max(2, plot_w * v / max_v)
        color = ACCENT if role == selected else CONTEXT
        weight = 600 if role == selected else 400
        out.append(f'<text x="0" y="{y + 15}" class="lab" font-weight="{weight}">{esc(role)}</text>')
        out.append(f'<path d="M{LABEL_W},{y + 6} h{w - 4} a4,4 0 0 1 4,4 v6 a4,4 0 0 1 -4,4 h-{w - 4} z" fill="{color}"/>')
        out.append(f'<text x="{LABEL_W + w + 8}" y="{y + 15}" class="val" font-weight="{weight}">{fmt(v)}</text>')
    h = len(ROLES) * ROW_H
    return f'<svg width="{PANEL_W}" height="{h}" role="img">{"".join(out)}</svg>'


def pay_panel(rows, selected, max_v):
    """rows: {role: {"Outside the US": median, "United States": median}}. One dumbbell per role."""
    plot_w = PANEL_W - LABEL_W - 16
    x = lambda v: LABEL_W + plot_w * v / max_v
    head = 0
    bottom = head + len(ROLES) * ROW_H
    out = []
    for t in (0, 50000, 100000, 150000, 200000):
        out.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="0" y2="{bottom - 4}" stroke="{GRID}"/>')
        out.append(f'<text x="{x(t):.1f}" y="{bottom + 10}" class="tick" text-anchor="middle">{"$0" if t == 0 else f"${t // 1000}k"}</text>')
    for i, role in enumerate(ROLES):
        out_us, us = rows[role]["Outside the US"], rows[role]["United States"]
        y = head + i * ROW_H + 11
        sel = role == selected
        color = ACCENT if sel else "#9e9e9e"
        weight = 600 if sel else 400
        out.append(f'<text x="0" y="{y + 4}" class="lab" font-weight="{weight}">{esc(role)}</text>')
        out.append(f'<line x1="{x(out_us):.1f}" x2="{x(us):.1f}" y1="{y}" y2="{y}" stroke="{AXIS}" stroke-width="2"/>')
        out.append(f'<circle cx="{x(out_us):.1f}" cy="{y}" r="5" fill="#fff" stroke="{color}" stroke-width="2"/>')
        out.append(f'<circle cx="{x(us):.1f}" cy="{y}" r="5.5" fill="{color}" stroke="#fff" stroke-width="2"/>')
    h = bottom + 14
    return f'<svg width="{PANEL_W}" height="{h}" role="img">{"".join(out)}</svg>'


def dumbbell(rows, selected):
    """rows: [(tech, share_role, share_all, gap_pp)]"""
    width = W - 2 * PAD
    label_w, gap_w = 230, 90
    plot_w = width - label_w - gap_w - 24
    x = lambda s: label_w + plot_w * s
    head = 26
    out = []
    for t in (0, 0.25, 0.5, 0.75, 1.0):
        out.append(f'<line x1="{x(t):.1f}" x2="{x(t):.1f}" y1="{head - 6}" y2="{head + len(rows) * ROW_H}" stroke="{GRID}"/>')
        out.append(f'<text x="{x(t):.1f}" y="{head - 12}" class="tick" text-anchor="middle">{int(t * 100)}%</text>')
    out.append(f'<text x="{width}" y="{head - 12}" class="tick" text-anchor="end">Gap</text>')
    for i, (tech, s_role, s_all, gap) in enumerate(rows):
        y = head + i * ROW_H + 15
        out.append(f'<text x="0" y="{y + 4}" class="lab">{esc(tech)}</text>')
        out.append(f'<line x1="{x(s_all):.1f}" x2="{x(s_role):.1f}" y1="{y}" y2="{y}" stroke="{AXIS}" stroke-width="2"/>')
        out.append(f'<circle cx="{x(s_all):.1f}" cy="{y}" r="5" fill="#fff" stroke="#8a8a8a" stroke-width="2"/>')
        out.append(f'<circle cx="{x(s_role):.1f}" cy="{y}" r="6" fill="{ACCENT}" stroke="#fff" stroke-width="2"/>')
        if i == 0:  # direct labels on the first row only
            out.append(f'<text x="{x(s_role) + 12:.1f}" y="{y + 4}" class="val">{s_role:.0%} of {esc(PLURAL[selected])}</text>')
            out.append(f'<text x="{x(s_all) - 12:.1f}" y="{y + 4}" class="val" text-anchor="end">{s_all:.0%} of all</text>')
        out.append(f'<text x="{width}" y="{y + 4}" class="val" text-anchor="end">+{gap:.0f} pts</text>')
    h = head + len(rows) * ROW_H + 4
    return f'<svg width="{width}" height="{h}" role="img">{"".join(out)}</svg>'


def main(selected: str = "Data engineer") -> Path:
    con = duckdb.connect(str(ROOT / "data" / "survey.duckdb"), read_only=True)
    plural = PLURAL[selected]

    total = fetch(con, "SELECT count(*) FROM respondents")[0][0]
    n_role = fetch(con, "SELECT count(*) FROM respondents WHERE role_group = ?", (selected,))[0][0]

    remote = dict(fetch(con, "SELECT role_group, share FROM mart_work_setting WHERE work_setting = 'Remote'"))
    remote_base = dict(fetch(con, "SELECT role_group, base_n FROM mart_work_setting WHERE work_setting = 'Remote'"))
    agents = dict(fetch(con, "SELECT role_group, share FROM mart_ai_use WHERE ai_use_level = 'Agents or automated workflows'"))
    agents_base = dict(fetch(con, "SELECT role_group, base_n FROM mart_ai_use WHERE ai_use_level = 'Agents or automated workflows'"))
    pay, pay_n = {}, {}
    for role, market, n, med in fetch(con, "SELECT role_group, market, n, median_usd FROM mart_comp_market"):
        pay.setdefault(role, {})[market] = med
        pay_n.setdefault(role, {})[market] = n
    tools = fetch(con, """
        SELECT tech, share, share_all, gap_pp FROM mart_tech_vs_all
        WHERE role_group = ? AND in_tools_view AND share >= 0.20
        ORDER BY gap_pp DESC LIMIT 10""", (selected,))
    tool_base = fetch(con, "SELECT min(base_n), max(base_n) FROM mart_tech_vs_all WHERE role_group = ?", (selected,))[0]

    pct = lambda v: f"{v:.0%}"
    panels = [
        (f"{remote[selected]:.0%} of {plural} work fully remote",
         f"Share fully remote · {plural}: n = {remote_base[selected]}",
         bar_panel(remote, selected, pct, 0.5)),
        (f"Median pay: ${pay[selected]['United States'] / 1000:.0f}k in the US, "
         f"${pay[selected]['Outside the US'] / 1000:.0f}k elsewhere",
         f"Yearly, USD, {plural} · ● US, n = {pay_n[selected]['United States']} · "
         f"○ elsewhere, n = {pay_n[selected]['Outside the US']}",
         pay_panel(pay, selected, 200000)),
        (f"{agents[selected]:.0%} of {plural} use AI agents at work",
         f"Use AI agents or automated workflows · n = {agents_base[selected]}",
         bar_panel(agents, selected, pct, 0.5)),
    ]
    panel_html = "".join(
        f'<section class="panel"><h2>{esc(h)}</h2><p class="sub">{esc(s)}</p>{svg}</section>'
        for h, s, svg in panels
    )

    doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Mock: {esc(plural)} in the 2026 Stack Overflow Developer Survey</title>
<style>
  body {{ margin: 0; background: #fff; color: {INK}; font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }}
  .page {{ width: {W - 2 * PAD}px; padding: 36px {PAD}px 28px; }}
  header {{ display: flex; justify-content: space-between; align-items: flex-end; gap: 24px; }}
  h1 {{ margin: 0; font-size: 26px; font-weight: 650; letter-spacing: -0.01em; }}
  .lede {{ margin: 6px 0 0; font-size: 15px; color: {INK_2}; }}
  .control {{ font-size: 13px; color: {INK_2}; white-space: nowrap; }}
  .control span {{ display: inline-block; margin-left: 8px; padding: 6px 30px 6px 10px; border: 1px solid {AXIS}; border-radius: 4px; color: {INK}; position: relative; }}
  .control span::after {{ content: ""; position: absolute; right: 11px; top: 11px; border: 5px solid transparent; border-top-color: {INK_2}; }}
  .row {{ display: flex; gap: {GAP}px; margin-top: 30px; }}
  .panel {{ width: {PANEL_W}px; }}
  h2 {{ margin: 0; font-size: 16px; font-weight: 600; line-height: 1.3; }}
  .sub {{ margin: 4px 0 14px; font-size: 12px; color: {INK_2}; }}
  .wide {{ margin-top: 36px; }}
  .legend {{ display: flex; gap: 20px; margin: 0 0 6px; font-size: 12px; color: {INK_2}; }}
  .legend i {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; vertical-align: -1px; }}
  svg text {{ font-family: inherit; }}
  .lab {{ font-size: 13px; fill: {INK}; }}
  .val {{ font-size: 12px; fill: {INK}; }}
  .tick {{ font-size: 11px; fill: {INK_2}; }}
  footer {{ margin-top: 28px; padding-top: 12px; border-top: 1px solid {GRID}; font-size: 11px; line-height: 1.5; color: {INK_2}; }}
</style></head>
<body><div class="page">
  <header>
    <div>
      <h1>{esc(plural.capitalize())} in the 2026 Stack Overflow Developer Survey</h1>
      <p class="lede">How they work, what they earn and which tools set them apart. {n_role:,} {esc(plural)} among {total:,} respondents.</p>
    </div>
    <div class="control">Role<span>{esc(selected)}</span></div>
  </header>
  <div class="row">{panel_html}</div>
  <section class="wide">
    <h2>Tools that set {esc(plural)} apart</h2>
    <p class="sub">Used in the past year: {esc(plural)} (n = {tool_base[0]}–{tool_base[1]} per question) vs all respondents. Top 10 by gap, among tools used by at least 20% of {esc(plural)}; package managers left out.</p>
    <div class="legend"><span><i style="background:{ACCENT}"></i>{esc(plural.capitalize())}</span><span><i style="border:2px solid #8a8a8a;width:6px;height:6px"></i>All respondents</span></div>
    {dumbbell(tools, selected)}
  </section>
  <footer>
    Source: Stack Overflow Developer Survey 2026 (Open Database License). A self-selected, unweighted sample: the shares describe these respondents, not every developer.
    Each share uses the respondents who answered that question. Pay: employed respondents, converted to USD, kept between $1k and $1M; split at the US because one global median mostly reflects the country mix.
    Data pipeline (Python, DuckDB, tests): github.com/&lt;user&gt;/data-roles-survey · Hugo Passos
  </footer>
</div></body></html>"""
    out = ROOT / "design" / "mock.html"
    out.write_text(doc, encoding="utf-8")
    return out


if __name__ == "__main__":
    print(main(*(sys.argv[1:2] or ["Data engineer"])))

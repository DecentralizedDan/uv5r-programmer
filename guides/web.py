"""Web version of the quick start guide for a channel list."""
import html
import json
import os

PAGE = r"""<title>__TITLE__</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@75..100,500..800&family=Source+Sans+3:wght@400;600;700&family=JetBrains+Mono:wght@500;700&display=swap">
<style>
/* Layout: single readable column; channel list is the main tool, steps and key sit beside it on wide screens. */
:root {
  --paper: #f4f6f5;
  --surface: #ffffff;
  --ink: #17201f;
  --muted: #56625f;
  --line: #d9dfdd;
  --accent: #d9541e;          /* safety orange, like the radio's PTT ring */
  --accent-ink: #ffffff;
  --lcd: #c9d8b6;             /* the UV-5R's backlit screen */
  --lcd-ink: #1d2a14;
  --talk: #1f6f4a;
  --talk-bg: #e2f1e8;
  --listen: #5a5f6e;
  --listen-bg: #e9ebf0;
  --emerg: #b3261e;
  --emerg-bg: #fdeceb;
  --key: #2a2f33;
  --key-ink: #f1f3f4;
  --f-display: "Archivo", "Arial Narrow", system-ui, sans-serif;
  --f-body: "Source Sans 3", "Segoe UI", system-ui, sans-serif;
  --f-mono: "JetBrains Mono", ui-monospace, "DejaVu Sans Mono", monospace;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --paper: #121716; --surface: #1a201f; --ink: #e8eeec; --muted: #9aa7a3;
    --line: #2c3533; --accent: #f07a43; --accent-ink: #1a0d06;
    --lcd: #a9c48c; --lcd-ink: #142010;
    --talk: #7fd3a5; --talk-bg: #19342a; --listen: #b5bac8; --listen-bg: #262a33;
    --emerg: #ff8a80; --emerg-bg: #3a1c1a; --key: #e3e7e9; --key-ink: #16191b;
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --paper: #121716; --surface: #1a201f; --ink: #e8eeec; --muted: #9aa7a3;
  --line: #2c3533; --accent: #f07a43; --accent-ink: #1a0d06;
  --lcd: #a9c48c; --lcd-ink: #142010;
  --talk: #7fd3a5; --talk-bg: #19342a; --listen: #b5bac8; --listen-bg: #262a33;
  --emerg: #ff8a80; --emerg-bg: #3a1c1a; --key: #e3e7e9; --key-ink: #16191b;
}
* { box-sizing: border-box; }
body {
  background: var(--paper); color: var(--ink);
  font: 16px/1.5 var(--f-body);
  padding-left: max(16px, env(safe-area-inset-left, 0px));
  padding-right: max(16px, env(safe-area-inset-right, 0px));
  padding-block: 28px 56px;
}
.wrap { max-width: 1120px; margin: 0 auto; display: grid; gap: 28px; }
header { display: grid; gap: 6px; }
.eyebrow { font: 600 12px/1 var(--f-mono); letter-spacing: .12em; text-transform: uppercase; color: var(--accent); }
h1 { font: 800 clamp(30px, 5vw, 46px)/1.05 var(--f-display); font-stretch: 85%; margin: 0; text-wrap: balance; letter-spacing: -.01em; }
.lede { color: var(--muted); max-width: 62ch; margin: 4px 0 0; }
h2 { font: 750 22px/1.2 var(--f-display); font-stretch: 88%; margin: 0; text-wrap: balance; }
h3 { font: 700 15px/1.3 var(--f-body); margin: 0; }

.layout { display: grid; grid-template-columns: minmax(0, 1fr) 360px; gap: 28px; align-items: start; }
@media (max-width: 900px) { .layout { grid-template-columns: 1fr; } }
.side { display: grid; gap: 20px; }

.panel { background: var(--surface); border: 1px solid var(--line); border-radius: 10px; padding: 20px; display: grid; gap: 14px; }

/* alerts */
.alerts { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 14px; }
.alert { border-radius: 10px; padding: 14px 16px; display: grid; gap: 4px; border: 1px solid var(--line); background: var(--surface); }
.alert.emerg { background: var(--emerg-bg); border-color: color-mix(in srgb, var(--emerg) 40%, transparent); }
.alert.emerg h3 { color: var(--emerg); }
.alert p { margin: 0; font-size: 15px; }

/* keys and lcd */
.key { display: inline-block; font: 700 12px/1 var(--f-mono); background: var(--key); color: var(--key-ink); padding: 4px 6px 3px; border-radius: 4px; vertical-align: 1px; white-space: nowrap; }
.key.ptt { background: var(--accent); color: var(--accent-ink); }
.lcd { display: inline-block; font: 700 13px/1 var(--f-mono); background: var(--lcd); color: var(--lcd-ink); padding: 4px 6px 3px; border-radius: 3px; letter-spacing: .04em; white-space: nowrap; }

/* steps: a real sequence, so numbered */
ol.steps { margin: 0; padding: 0; list-style: none; counter-reset: s; display: grid; gap: 12px; }
ol.steps li { counter-increment: s; display: grid; grid-template-columns: 26px 1fr; gap: 10px; font-size: 15px; }
ol.steps li::before { content: counter(s); font: 700 13px/26px var(--f-mono); text-align: center; width: 26px; height: 26px; border-radius: 50%; border: 1.5px solid var(--line); color: var(--muted); }
ol.steps b { font-weight: 700; }

/* channel tool */
.tools { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.chip { font: 600 14px/1 var(--f-body); border: 1px solid var(--line); background: var(--surface); color: var(--ink); padding: 8px 12px; border-radius: 999px; cursor: pointer; }
.chip:hover { border-color: var(--muted); }
.chip[aria-pressed="true"] { background: var(--ink); color: var(--paper); border-color: var(--ink); }
.chip:focus-visible, .search:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.search { flex: 1 1 200px; min-width: 0; font: 15px var(--f-body); padding: 8px 12px; border-radius: 8px; border: 1px solid var(--line); background: var(--paper); color: var(--ink); }

.group { display: grid; gap: 8px; }
.group + .group { margin-top: 10px; }
.ghead { display: flex; flex-wrap: wrap; gap: 4px 12px; align-items: baseline; padding-bottom: 6px; border-bottom: 2px solid var(--ink); }
.ghead p { margin: 0; color: var(--muted); font-size: 14px; flex: 1 1 260px; }
.tablewrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 15px; }
td { padding: 8px 8px; border-bottom: 1px solid var(--line); vertical-align: middle; }
td.n { font: 700 15px var(--f-mono); width: 3ch; text-align: right; color: var(--muted); font-variant-numeric: tabular-nums; }
td.nm { width: 1%; white-space: nowrap; }
td.f { font: 500 14px var(--f-mono); white-space: nowrap; font-variant-numeric: tabular-nums; width: 1%; }
td.f small { display: block; color: var(--muted); font-size: 12px; }
td.note { color: var(--muted); font-size: 14px; min-width: 160px; }
td.t { width: 1%; white-space: nowrap; text-align: right; }
.pill { font: 700 11px/1 var(--f-mono); letter-spacing: .06em; text-transform: uppercase; padding: 5px 7px 4px; border-radius: 4px; }
.pill.ham { background: var(--talk-bg); color: var(--talk); }
.pill.listen { background: var(--listen-bg); color: var(--listen); }
.pill.frs { background: color-mix(in srgb, var(--accent) 16%, var(--surface)); color: var(--accent); }
.empty { color: var(--muted); padding: 12px 0; }

/* glossary */
dl.gloss { margin: 0; display: grid; grid-template-columns: max-content 1fr; gap: 8px 12px; font-size: 14px; align-items: baseline; }
dl.gloss dt { margin: 0; }
dl.gloss dd { margin: 0; color: var(--muted); }

.small { font-size: 13px; color: var(--muted); margin: 0; }
footer { color: var(--muted); font-size: 13px; display: grid; gap: 4px; }
footer a { color: inherit; }
@media (max-width: 520px) {
  td.note { display: none; }
  td { padding: 8px 6px; }
}
</style>

<div class="wrap">
  <header>
    <span class="eyebrow">Baofeng UV-5R &middot; __COUNT__ channels</span>
    <h1>__TITLE__</h1>
    <p class="lede">__LEDE__</p>
  </header>

  <div class="alerts">
    <div class="alert emerg">
      <h3>In an emergency</h3>
      <p>__EMERG__</p>
    </div>
    <div class="alert">
      <h3>Who can talk where</h3>
      <p>__WHO__</p>
    </div>
  </div>

  <div class="layout">
    <section class="panel" aria-labelledby="ch-h">
      <h2 id="ch-h">Channels</h2>
      <div class="tools" role="toolbar" aria-label="Filter channels">
        <button class="chip" id="f-all" data-g="all" aria-pressed="true">All</button>
        __CHIPS__
        <input class="search" id="q" type="search" placeholder="Search name, frequency or use" aria-label="Search channels">
      </div>
      <div id="list"></div>
    </section>

    <aside class="side">
      <section class="panel" aria-labelledby="qs-h">
        <h2 id="qs-h">Quick start</h2>
        <ol class="steps">
          <li><div><b>Turn on.</b> Turn the top knob clockwise. It's also the volume.</div></li>
          <li><div><b>Read the screen.</b> The top line shows the channel name, like <span class="lcd">__EXNAME__</span>. The bottom line shows a frequency. If the top line shows a frequency too, you're in frequency mode: press <span class="key">VFO/MR</span>.</div></li>
          <li><div><b>Pick a channel.</b> Press <span class="key">▲</span> <span class="key">▼</span>, or type three digits: __DIGITS__ goes to __WHAT__.</div></li>
          <li><div><b>Talk.</b> Hold <span class="key ptt">PTT</span> on the side, wait a second, then speak across the mic from 2–3 inches. Let go to listen.</div></li>
          <li><div><b>Two lines on screen.</b> <span class="key">A/B</span> switches between them. The arrow marks the one you'll talk on.</div></li>
        </ol>
        <h3>Other buttons</h3>
        <dl class="gloss">
          <dt><span class="key">∗ SCAN</span> hold</dt><dd>Scan all channels. Any key stops.</dd>
          <dt><span class="key">#</span> hold</dt><dd>Lock or unlock the keypad.</dd>
          <dt><span class="key">MONI</span></dt><dd>Press for flashlight. Hold to hear weak signals.</dd>
          <dt><span class="key">CALL</span></dt><dd>Press for FM music radio. Hold for a loud alarm; press again to stop.</dd>
          <dt>Charging</dt><dd>Red light charging, green full.</dd>
        </dl>
        <p class="small">Side buttons can differ between UV-5R versions.</p>
      </section>

      <section class="panel" aria-labelledby="gl-h">
        <h2 id="gl-h">What the names mean</h2>
        <dl class="gloss">
__GLOSS__
        </dl>
      </section>

__NOTES__
    </aside>
  </div>

  <footer>
    __FOOTER__
    <span>Made with uv5r-programmer.</span>
  </footer>
</div>

<script>
const CH = __DATA__;
const GROUPS = __GROUPS__;
const list = document.getElementById("list");
const q = document.getElementById("q");
let active = "all";
try { active = localStorage.getItem("rg-filter") || "all"; } catch (e) {}

function esc(s) { return String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c])); }

function render() {
  const term = q.value.trim().toLowerCase();
  document.querySelectorAll(".chip").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.g === active)));
  let html = "", shown = 0;
  for (const g of GROUPS) {
    if (active !== "all" && active !== g.id) continue;
    const rows = CH.filter(c => c.g === g.id && (!term ||
      (c.name + " " + c.freq + " " + c.note + " " + c.n).toLowerCase().includes(term)));
    if (!rows.length) continue;
    shown += rows.length;
    html += `<div class="group"><div class="ghead"><h3>${esc(g.label)}</h3><p>${esc(g.blurb)}</p></div>
      <div class="tablewrap"><table><tbody>` +
      rows.map(c => `<tr>
        <td class="n">${c.n}</td>
        <td class="nm"><span class="lcd">${esc(c.name)}</span></td>
        <td class="f">${c.freq}${c.shift ? `<small>${c.shift} &middot; tone ${c.tone}</small>` : ""}</td>
        <td class="note">${esc(c.note)}</td>
        <td class="t"><span class="pill ${c.talk}">${({ham: "Ham", frs: "FRS", listen: "Listen"})[c.talk]}</span></td>
      </tr>`).join("") + `</tbody></table></div></div>`;
  }
  list.innerHTML = shown ? html : `<p class="empty">No channels match “${esc(term)}”.</p>`;
}
document.querySelectorAll(".chip").forEach(b => b.addEventListener("click", () => {
  active = b.dataset.g;
  try { localStorage.setItem("rg-filter", active); } catch (e) {}
  render();
}));
q.addEventListener("input", render);
render();
</script>
"""

PILLS = {
    "ham": '<span class="pill ham">Ham</span> channels need an FCC amateur '
           'license to transmit.',
    "frs": '<span class="pill frs">FRS</span> channels talk to regular '
           'walkie-talkies at low power.',
    "listen": '<span class="pill listen">Listen</span> channels are '
              'receive-only on this radio; it won\'t transmit on them.',
}


def build(chans, groups, gloss, cfg, standalone=True):
    kinds = {c["talk"] for c in chans}
    who = " ".join(PILLS[k] for k in ("ham", "frs", "listen") if k in kinds)
    who += " Some radios may be set up fully listen-only."
    digits, what = cfg["keypad_example"]
    exname = next((c["name"] for c in chans if c["n"] == int(digits)),
                  chans[0]["name"] if chans else "CH 1")
    chips = "\n        ".join(
        '<button class="chip" id="f-%s" data-g="%s" aria-pressed="false">%s'
        '</button>' % (g["id"], g["id"], html.escape(g["label"]))
        for g in groups) if len(groups) > 1 else ""
    gl = "\n".join(
        "          <dt>%s</dt><dd>%s</dd>" % (
            " ".join('<span class="lcd">%s</span>' % html.escape(w)
                     for w in ([k] if k in ("CH3 PRJ", "SOL ARS")
                               else k.split())),
            html.escape(v)) for k, v in gloss)
    notes = "\n".join(
        '      <section class="panel"><h2>%s</h2><p class="small" '
        'style="font-size:15px;color:var(--ink)">%s</p></section>'
        % (html.escape(n["title"]), n["html"]) for n in cfg["notes"])
    footer = ("<span>%s</span>" % cfg["footer"]) if cfg["footer"] else ""
    page = PAGE
    for key, val in (("__TITLE__", html.escape(cfg["title"])),
                     ("__LEDE__", html.escape(cfg["lede"])),
                     ("__EMERG__", cfg["emergency"]), ("__WHO__", who),
                     ("__DIGITS__", "".join('<span class="key">%s</span>' % d
                                            for d in digits)),
                     ("__WHAT__", html.escape(what)),
                     ("__EXNAME__", html.escape(exname)),
                     ("__GLOSS__", gl), ("__NOTES__", notes),
                     ("__FOOTER__", footer),
                     ("__COUNT__", str(len(chans))), ("__CHIPS__", chips),
                     ("__DATA__", json.dumps(chans)),
                     ("__GROUPS__", json.dumps(
                         [{"id": g["id"], "label": g["label"],
                           "blurb": g["blurb"]} for g in groups]))):
        page = page.replace(key, val)
    if standalone:
        page = ('<!doctype html>\n<html lang="en"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width, '
                'initial-scale=1, viewport-fit=cover">\n' +
                page.replace("</style>", "</style>\n</head><body>", 1) +
                "\n</body></html>\n")
    return page


def write(chans, groups, gloss, cfg, out_dir):
    path = os.path.join(out_dir, "radio-guide.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(build(chans, groups, gloss, cfg))
    return [path]

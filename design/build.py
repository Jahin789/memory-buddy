"""Builds DESIGN.md, tokens.css and index.html. Run: python3 design/build.py (standard library only)."""
import base64, colorsys, html, re, textwrap
from pathlib import Path
from screens import S
D = Path(__file__).parent
esc = html.escape

# name: (light, dark, meaning)
STATE = {
 "primary": ("#4a2545", "#e3bfdd", "You can press this"),
 "live": ("#872c70", "#efa9d8", "Happening right now: listening, or a task that is due"),
 "yes": ("#36551a", "#b9d99a", "Written down: he told me"),
 "open": ("#3a4a82", "#b9c6f3", "Not written down"),
 "two": ("#0e5561", "#93d3de", "Sarah has been asked or told"),
 "attention": ("#f2b33d", "#f2b33d", "Needs Sarah (caregiver screens only)")}
TINT = {"yes": ("#e6eeda", "#27311d"), "open": ("#e2e7f6", "#232944"), "two": ("#d9ecef", "#17333a"), "live": ("#f6e3f0", "#3a2134")}
PERSON = {"bg": ("#fff4e8", "#211820"), "card": ("#fffcf8", "#2e2430"), "line": ("#e8d5c1", "#54424f"),
          "ink": ("#2e1f2b", "#fbefe4"), "soft": ("#544350", "#dccbd3")}
CARE = {"bg": ("#f1f4f8", "#111820"), "card": ("#ffffff", "#1b2530"), "line": ("#ccd5e0", "#3a4757"),
        "ink": ("#17212e", "#eef3f8"), "soft": ("#414d5e", "#c3cedb")}

def lum(h):
    c = [int(h[i:i+2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
def ratio(a, b):
    a, b = sorted((lum(a), lum(b)), reverse=True)
    return (a + .05) / (b + .05)
def pairs(m):
    out = []
    for who, n in (("Person", PERSON), ("Caregiver", CARE)):
        for t in ("ink", "soft"):
            for b in ("bg", "card"):
                out.append((f"{who} {t} text on {b}", n[t][m], n[b][m]))
    for s in ("yes", "open", "two"):
        out += [(f"Person ink text on {s} tint", PERSON["ink"][m], TINT[s][m]), (f"Person soft text on {s} tint", PERSON["soft"][m], TINT[s][m])]
    on = (PERSON["card"][0], PERSON["bg"][1])[m]
    out.append(("Button text on primary", on, STATE["primary"][m]))
    out.append(("Primary text on person card", STATE["primary"][m], PERSON["card"][m]))
    out.append(("Primary text on caregiver card", STATE["primary"][m], CARE["card"][m]))
    out.append(("Dark text on attention", CARE["ink"][0], STATE["attention"][m]))
    return [(n, a, b, ratio(a, b)) for n, a, b in out]
CON = pairs(0), pairs(1)
for n, a, b, r in CON[0] + CON[1]:
    assert r >= 7, (n, a, b, round(r, 2))
for d in (STATE, TINT, PERSON, CARE):       # no red anywhere: hue 345-15 with real saturation
    for k, v in d.items():
        for h in v[:2]:
            hue, l, sat = colorsys.rgb_to_hls(*[int(h[i:i+2], 16) / 255 for i in (1, 3, 5)])
            assert not ((hue * 360 >= 345 or hue * 360 <= 15) and sat > .3 and l < .85), ("red", k, h)
BANNED = r"\b(error|fail\w*|wrong|missed|forg[eo]t\w*|invalid|patient|warning)\b|!"
for s in S:
    if s["id"][0] == "P":
        for e in s["els"]:
            for t in e[1:]:
                assert not re.search(BANNED, str(t), re.I), (s["id"], t)

# ---------- tokens ----------
def block(m):
    rows = [f"--{k}:{v[m]}" for k, v in STATE.items()] + [f"--{k}-tint:{v[m]}" for k, v in TINT.items()]
    rows += [f"--p-{k}:{v[m]}" for k, v in PERSON.items()] + [f"--c-{k}:{v[m]}" for k, v in CARE.items()]
    rows.append(f"--on-primary:{(PERSON['card'][0], PERSON['bg'][1])[m]}")
    return ";".join(rows) + ";"
FIXED = """--p-font:"Hind Siliguri",system-ui,sans-serif;--c-font:"Anek Bangla",system-ui,sans-serif;
  --p-headline:min(2.25rem,15.5vw);--p-body:1.5rem;--p-kind:1.375rem;--p-button:1.625rem;
  --c-h1:1.75rem;--c-h2:1.25rem;--c-body:1rem;--c-caption:.9375rem;--c-micro:.875rem;
  --s1:4px;--s2:8px;--s3:12px;--s4:16px;--s5:24px;--s6:32px;--s7:48px;--s8:64px;--s9:96px;
  --p-target:72px;--c-target:48px;--r-button:24px;--r-card:16px;--r-frame:32px;
  --shadow-press:0 2px 0 #2e1f2b40;--shadow-card:0 1px 3px #17212e24;
  --fast:200ms;--base:250ms;--answer:300ms;--breath:1200ms;--ease:cubic-bezier(.2,.8,.2,1);"""
TOKENS = (f"/* Made by design/build.py */\n:root{{\n  {block(0)}\n  {FIXED}\n}}\n"
          f"@media(prefers-color-scheme:dark){{:root:not([data-theme=light]){{\n  {block(1)}\n}}}}\n:root[data-theme=dark]{{\n  {block(1)}\n}}\n")
(D / "tokens.css").write_text(TOKENS)

# ---------- drawings ----------
RINGNAME = {"idle": "Talk to me", "listen": "Listening", "now": "Due now", "yes": "Written down", "open": "Not written down",
            "two": "Sarah has been asked", "look": "Looking", "pause": "Paused", "later": "Later today"}
def ring(s, cls="ring"):
    a = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    v = lambda c: f"var(--{c})"
    g = {
     "idle": f'<circle cx="60" cy="60" r="50" fill="{v("primary")}"/><g {a} stroke="var(--on-primary)" stroke-width="5"><rect x="50" y="34" width="20" height="33" rx="10" fill="var(--on-primary)"/><path d="M41 58a19 19 0 0 0 38 0M60 77v11"/></g>',
     "listen": f'<circle class="breath" cx="60" cy="60" r="55" fill="none" stroke="{v("live")}" stroke-width="3"/><circle cx="60" cy="60" r="42" fill="{v("live")}"/><path {a} stroke="var(--on-primary)" stroke-width="6" d="M42 54v12M54 44v32M66 50v20M78 54v12"/>',
     "now": f'<circle cx="60" cy="60" r="50" {a} stroke="{v("live")}" stroke-width="9"/><circle cx="60" cy="60" r="20" fill="{v("live")}"/>',
     "yes": f'<circle cx="60" cy="60" r="54" fill="{v("yes")}"/><path {a} stroke="var(--on-primary)" stroke-width="9" d="M38 62l15 15 30-33"/>',
     "open": f'<path {a} stroke="{v("open")}" stroke-width="12" d="M87 21.500A47 47 0 1 1 33 21.500"/>',
     "two": f'<g {a} stroke="{v("two")}" stroke-width="10"><circle cx="42" cy="60" r="32"/><circle cx="78" cy="60" r="32"/></g>',
     "look": f'<circle cx="60" cy="60" r="50" {a} stroke="var(--p-soft)" stroke-width="4"/><g fill="var(--p-soft)"><circle cx="42" cy="60" r="5"/><circle cx="60" cy="60" r="5"/><circle cx="78" cy="60" r="5"/></g>',
     "pause": f'<circle cx="60" cy="60" r="50" {a} stroke="var(--p-soft)" stroke-width="6"/><path {a} stroke="var(--p-soft)" stroke-width="10" d="M48 44v32M72 44v32"/>',
     "later": f'<circle cx="60" cy="60" r="46" {a} stroke="var(--c-soft)" stroke-width="7" stroke-dasharray="1 19"/>',
    }[s]
    return f'<svg class="{cls} {s}" viewBox="0 0 120 120" role="img" aria-label="{RINGNAME[s]}">{g}</svg>'
def photo(n):
    return "data:image/jpeg;base64," + base64.b64encode((D.parent / f"memory-lens/dist/photos/{n}.jpg").read_bytes()).decode()
def draw(e):
    k, a = e[0], e[1:]
    t = esc(a[0]) if a and isinstance(a[0], str) else ""
    if k == "sp": return '<div class="sp"></div>'
    if k == "ring":
        r = ring(a[0]); return f'<button class="mic" aria-label="Talk to me">{r}</button>' if a[0] == "idle" else r
    if k in ("kick", "p", "kind", "text"): return f'<p class="{k}">{t}</p>'
    if k in ("h", "h1", "h2"): return f'<div class="{k}">{t}</div>'
    if k in ("btn", "btn2"): return f'<button class="{k}">{t}</button>'
    if k == "cam": return f'<div class="cam {a[0]}"><i></i><i></i><i></i><i></i><span></span></div>'
    if k == "photo": return '<div class="photo" role="img" aria-label="Sarah, your daughter"></div>'
    if k == "day":
        names = "Mon Tue Wed Thu Fri Sat Sun".split() if len(a[0]) == 7 else ["Break­fast", "Medi­cine", "Lunch", "Medi­cine", "Prayer"]
        return '<div class="day">' + "".join(f"<div>{ring(x, 'mini')}<span>{n}</span></div>" for x, n in zip(a[0], names)) + "</div>"
    if k == "row":
        i = ('<span class="face"></span>' if a[0] == "photo" else '<span class="face f2"></span>' if a[0] == "photo2"
             else "" if a[0] == "none" else ring(a[0], "mini"))
        return f'<div class="row">{i}<div><b>{esc(a[1])}</b><span>{esc(a[2])}</span></div>' + (f'<em>{esc(a[3])}</em>' if a[3] else "") + "</div>"
    if k == "quote": return f'<div class="quote"><b>{t}</b><span>{esc(a[1])}</span></div>'
    if k == "field": return f'<label class="field">{t}<input value="{esc(a[1])}" readonly></label>'
    if k == "alert": return f'<div class="alert"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 22V3h13l-3 5 3 5H7"/></svg><div><b>{t}</b><span>{esc(a[1])}</span></div></div>'
def phone(s):
    who = "person" if s["id"][0] == "P" else "care"
    tint = f' style="background:var(--{s["tint"]}-tint)"' if s["tint"] else ""
    return f'<div class="phone {who}" id="{s["id"].lower()}"{tint}>' + "".join(draw(e) for e in s["els"]) + "</div>"

ART = {"idle": ["  .-----.  ", " /  mic  \\ ", " \\       / ", "  '-----'  "], "listen": [" ( .---. ) ", "( ( ||| ) )", " ( '---' ) "],
       "now": ["  .---.  ", " (  o  ) ", "  '---'  "], "yes": ["  .-----.  ", " /#######\\ ", " \\## v ##/ ", "  '-----'  "],
       "open": ["  .     .  ", " /       \\ ", " \\       / ", "  '-----'  "], "two": ["  .---.---.  ", " (   ( )   ) ", "  '---'---'  "],
       "look": ["  .---.  ", " ( ... ) ", "  '---'  "], "pause": ["  .---.  ", " ( | | ) ", "  '---'  "]}
MARK = {"yes": "(#)", "open": "( ", "two": "(()", "later": ":.:", "photo": "[@]", "photo2": "[@]", "none": "   "}
def ascii(s):
    W, L = 40, []
    c = lambda t: L.extend(x.center(W) for x in textwrap.wrap(t, W - 6))
    l = lambda t: L.extend(("  " + x).ljust(W) for x in textwrap.wrap(t, W - 4))
    for e in s["els"]:
        k, a = e[0], e[1:]
        if k == "sp": L.append(None); continue
        if k == "ring": L += [x.center(W) for x in ART[a[0]]]
        elif k == "h": c(a[0].upper() if False else a[0]); L[-1:] = [L[-1]]
        elif k in ("kick", "p", "kind"): c(a[0])
        elif k in ("h1", "h2", "text"): l(a[0])
        elif k == "btn": L.append((" [=== " + a[0].center(26) + " ===] ").center(W))
        elif k == "btn2": L.append((" [    " + a[0].center(26) + "    ] ").center(W))
        elif k in ("cam", "photo"):
            m = {"ready": "one face here", "unclear": "soft, blurred photo"}.get(a[0], "photo of Sarah")
            L += [x.center(W) for x in (" __          __ ", "|              |", m, "|__          __|")]
        elif k == "day": L.append("  " + " ".join(MARK[x].ljust(3) for x in a[0]))
        elif k == "row": l(f"{MARK[a[0]]} {a[1]}"); L.append("      " + a[2]); 
        elif k == "quote": l("| " + a[0]); l("| " + a[1])
        elif k == "field": l(f"{a[0]}: [ {a[1]} ]")
        elif k == "alert": l("|> " + a[0]); l("   " + a[1])
    gaps = L.count(None); want = 17 - (len(L) - gaps)
    out = []
    for x in L:
        if x is None: out += [""] * max(1, -(-want // max(1, gaps)))
        else: out.append(x)
    while len(out) < 13: out.append("")
    out = [x[:W].ljust(W) for x in out]
    assert 13 <= len(out) <= 23, (s["id"], len(out))
    return "\n".join(["+" + "-" * W + "+"] + ["|" + x + "|" for x in out] + ["+" + "-" * W + "+"])

LABEL = {"kick": "small label 22", "h": "headline 36", "p": "body 24", "kind": "kindness 22", "btn": "button 26", "btn2": "button 26",
         "h1": "h1 28", "h2": "h2 20", "text": "body 16", "row": "body 16, caption 15", "quote": "h2 20, caption 15", "field": "body 16", "alert": "body 16, caption 15", "day": "micro 14"}
COMP = {"btn": "Primary button", "btn2": "Secondary button", "cam": "Camera overlay", "row": "Caregiver row", "quote": "Evidence quote", "alert": "Needs-you card", "day": "Day strip", "photo": "Portrait", "field": "Field"}
def spec(s):
    k = [e[0] for e in s["els"]]; person = s["id"][0] == "P"
    rings = [e[1] for e in s["els"] if e[0] == "ring"]
    names = {"idle": "primary (press here)", "listen": "live (now)", "now": "live (now)", "yes": "yes (written down)", "open": "open (not written down)", "two": "two (Sarah asked)"}
    st = set(rings) | {x for e in s["els"] if e[0] == "day" for x in e[1]} | {e[1] for e in s["els"] if e[0] == "row"}
    col = ([f"whole screen in the {s['tint']} tint"] if s["tint"] else [("peach" if person else "slate") + " surface"])
    col += [names[x] for x in names if x in st and not (x == "idle" and "btn" in k)] + (["attention (needs Sarah)"] if "alert" in k else [])
    if "btn" in k or "btn2" in k: col.append("primary on buttons")
    comps = (["Answer card" if s["tint"] else "Ring"] if rings else []) + [COMP[x] for x in COMP if x in k]
    copy = [t for e in s["els"] if e[0] not in ("ring", "cam", "photo", "day", "sp") for t in (e[2:] if e[0] == "row" else e[1:]) if t]
    if person: lay = "One centred column, 24px from the edges. " + ("Ring and answer in the middle, " if rings else "Picture above the words, ") + "actions full width at the bottom."
    else: lay = "One left-aligned column, 16px from the edges. Headline first, then " + ("what needs her, " if "alert" in k else "") + "the evidence, then the action."
    typ = dict.fromkeys(LABEL[x] for x in k if x in LABEL)
    return dict(layout=lay, color="; ".join(dict.fromkeys(col)), type="; ".join(typ), comps=", ".join(comps), copy=copy)
def md_screen(s):
    x = spec(s); n = "\n"
    return f"""### SCREEN {s['id']}: {s['name']}

- **USER:** {'person' if s['id'][0] == 'P' else 'caregiver'}
- **STATUS:** {'In the product today. Only the look changes.' if s['status'] == 'built' else 'GAP. The product cannot do this yet. Do not build the screen before the feature.'}
- **PURPOSE:** {s['purpose']}
- **LAYOUT:** {x['layout']}
- **COLOR:** {x['color']}
- **TYPE:** {x['type']}
- **COMPONENTS USED:** {x['comps']}
- **PRIMARY ACTION:** {s['primary']}
- **SECONDARY ACTION:** {s['secondary']}
- **MOTION:** {s['motion']}
- **COPY:** {' / '.join(x['copy'])}
- **MOBBIN REFERENCE:** {s['ref']}
- **ACCESSIBILITY NOTES:** {s['a11y']}{n + '- **NOTE:** ' + s['note'] if s['note'] else ''}

```text
{ascii(s)}
```
"""
def fill(t):
    con = "| Pair | Light | Dark |\n|---|---|---|\n" + "\n".join(f"| {a[0]} | {a[3]:.1f} | {b[3]:.1f} |" for a, b in zip(*CON))
    tab = lambda d: "\n".join(f"| `--{k}` | `{v[0]}` | `{v[1]}` | {v[2]} |" for k, v in d.items())
    neu = "\n".join(f"| {k} | `{PERSON[k][0]}` / `{PERSON[k][1]}` | `{CARE[k][0]}` / `{CARE[k][1]}` |" for k in PERSON)
    return (t.replace("{{STATE}}", tab(STATE)).replace("{{NEUTRAL}}", neu).replace("{{CONTRAST}}", con).replace("{{TOKENS}}", TOKENS.strip())
            .replace("{{MINL}}", f"{min(r[3] for r in CON[0]):.1f}").replace("{{MIND}}", f"{min(r[3] for r in CON[1]):.1f}")
            .replace("{{PERSON}}", "\n".join(md_screen(s) for s in S if s["id"][0] == "P"))
            .replace("{{CARE}}", "\n".join(md_screen(s) for s in S if s["id"][0] == "C")))
(D / "DESIGN.md").write_text(fill((D / "design.template.md").read_text()))

def fig(s):
    gap = '<span class="gap">Needs the feature first</span>' if s["status"] == "gap" else ""
    return (f'<figure>{phone(s)}<figcaption><b>{s["id"]}. {esc(s["name"])}</b>{gap}<p>{esc(s["purpose"])}</p>'
            + (f'<p>{esc(s["note"])}</p>' if s["note"] else "") + f'<p>Motion: {esc(s["motion"])}</p></figcaption></figure>')
sw = "".join(f'<div class="sw" style="background:var(--{k});color:{"#17212e" if k == "attention" else "var(--on-primary)"}"><b>{k}</b><span>{v[0]}</span><p>{v[2]}</p></div>' for k, v in STATE.items())
t = (D / "page.template.html").read_text()
hero = next(s for s in S if s["id"] == "P9")
page = (t.replace("/*TOKENS*/", TOKENS + f".photo,.face{{background-image:url({photo('daughter')})}}.face.f2{{background-image:url({photo('son')})}}")
         .replace("{{HERO}}", phone(hero).replace(' id="p9"', "")).replace("{{PERSON}}", "".join(fig(s) for s in S if s["id"][0] == "P"))
         .replace("{{CARE}}", "".join(fig(s) for s in S if s["id"][0] == "C")).replace("{{SW}}", sw)
         .replace("{{RINGS}}", "".join(f'<div>{ring(r)}<b>{h}</b><p>{p}</p></div>' for r, h, p in (
             ("yes", "Full", "He told me. It is written down, with the time."), ("open", "Open", "It isn't written down. The ring says so honestly, by leaving a space."),
             ("two", "Linked", "Sarah has been asked. He is not holding it alone.")))))
(D / "index.html").write_text(page)
print(len(S), "screens; lowest contrast light", round(min(r[3] for r in CON[0]), 2), "dark", round(min(r[3] for r in CON[1]), 2))

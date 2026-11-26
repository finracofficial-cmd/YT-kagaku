"""図表カード（MG）の HTML 生成。

episode.yaml の visual（type=title/number/bars/...）を 1920x1080 の HTML にし、
tools/capture-cards.mjs が PNG に書き出す。デザインは2テーマ：
  board = 黒板（深緑・チョーク）  … 章タイトル、説明、引用、人物、宿題、エンドカード
  note  = 方眼ノート（生成り・紺・赤）… 数字、グラフ、年表、箇条書き、比較、地名、通信簿
色やフォントを変えるときは THEME と BASE_CSS を直す（全カードに反映される）。
"""
from __future__ import annotations

import html
import os

CARD_VERSION = "1"  # デザインを変えたら上げる（カードのファイル名＝ハッシュが変わり、再書き出しされる）

THEME = {
    "board_bg": "#22362b",
    "board_bg2": "#1b2b22",
    "chalk": "#f3f0e4",
    "chalk_yellow": "#f2cf63",
    "chalk_pink": "#f2a0a0",
    "paper": "#f6f1e4",
    "grid": "#d9dfe6",
    "ink": "#1d2b4f",
    "ink_soft": "#5b6680",
    "accent": "#d7332b",
}

FONT_FILES = {
    "noto": "@fontsource/noto-sans-jp/{w}.css",
    "klee": "@fontsource/klee-one/{w}.css",
    "dela": "@fontsource/dela-gothic-one/400.css",
}


def font_links(node_modules_rel: str) -> str:
    sheets = [
        FONT_FILES["noto"].format(w=400),
        FONT_FILES["noto"].format(w=700),
        FONT_FILES["noto"].format(w=900),
        FONT_FILES["klee"].format(w=600),
        FONT_FILES["dela"],
    ]
    return "\n".join(
        f'<link rel="stylesheet" href="{node_modules_rel}/{s}">' for s in sheets
    )


BASE_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:%(w)dpx;height:%(h)dpx;overflow:hidden}
body{font-family:'Noto Sans JP',sans-serif;-webkit-font-smoothing:antialiased}
.board{background:
  radial-gradient(ellipse at 20%% 30%%,rgba(255,255,255,.06),transparent 55%%),
  radial-gradient(ellipse at 80%% 75%%,rgba(255,255,255,.045),transparent 50%%),
  linear-gradient(160deg,%(board_bg)s,%(board_bg2)s);color:%(chalk)s}
.board::after{content:"";position:absolute;inset:0;pointer-events:none;
  background:repeating-linear-gradient(115deg,rgba(255,255,255,.012) 0 3px,transparent 3px 9px)}
.note{background-color:%(paper)s;color:%(ink)s;background-image:
  linear-gradient(%(grid)s 1px,transparent 1px),linear-gradient(90deg,%(grid)s 1px,transparent 1px);
  background-size:48px 48px;background-position:-1px -1px}
.frame{position:absolute;inset:0;padding:110px 150px;display:flex;flex-direction:column}
.chalk{font-family:'Klee One',serif;font-weight:600}
.y{color:%(chalk_yellow)s}.p{color:%(chalk_pink)s}.r{color:%(accent)s}
.h-note{font-weight:900;font-size:64px;letter-spacing:.04em;border-left:16px solid %(accent)s;padding-left:28px;line-height:1.25}
.foot{position:absolute;left:150px;right:150px;bottom:56px;font-size:28px;display:flex;justify-content:space-between;opacity:.75}
.note .foot{color:%(ink_soft)s}
.chan{font-weight:700;letter-spacing:.08em}
.t,.q,.h-note,li,.l,.tx,.n,.cm{text-wrap:balance;line-break:strict}
"""


def esc(s) -> str:
    return html.escape("" if s is None else str(s))


def _doc(body_class: str, inner: str, ctx: dict, extra_css: str = "", foot: str = "", transparent=False) -> str:
    w, h = ctx.get("size", (1920, 1080))
    css = BASE_CSS % dict(THEME, w=w, h=h)
    bg = "body{background:transparent!important}" if transparent else ""
    foot_html = ""
    if foot or ctx.get("channel"):
        foot_html = f'<div class="foot"><span>{esc(foot)}</span><span class="chan">{esc(ctx.get("channel",""))}</span></div>'
    if transparent:
        foot_html = ""
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="capture-size" content="{w}x{h}">{'<meta name="capture-transparent" content="1">' if transparent else ''}
{font_links(ctx['node_modules_rel'])}
<style>{css}{extra_css}{bg}</style></head>
<body class="{body_class}"><div class="frame">{inner}</div>{foot_html}</body></html>"""


# ---------------------------------------------------------------- board cards

def card_title(v, ctx):
    kicker = v.get("kicker") or ctx.get("kicker") or ""
    title = v.get("title") or ctx.get("chapter_title") or ""
    size = 150 if len(title) <= 8 else 124 if len(title) <= 11 else 100
    css = f"""
.frame{{justify-content:center;align-items:flex-start;padding-left:200px}}
.k{{font-size:52px;letter-spacing:.2em;margin-bottom:34px}}
.t{{font-weight:900;font-size:{size}px;letter-spacing:.06em;line-height:1.2;position:relative;padding-bottom:30px}}
.t::after{{content:"";position:absolute;left:0;bottom:0;width:100%;height:14px;border-radius:8px;
  background:{THEME['chalk_yellow']};opacity:.9;transform:rotate(-.6deg)}}
"""
    inner = f'<div class="k chalk y">{esc(kicker)}</div><div class="t">{esc(title)}</div>'
    return _doc("board", inner, ctx, css)


def card_board(v, ctx):
    lines = v.get("lines") or []
    css = """
.frame{justify-content:center}
.t{font-weight:900;font-size:84px;margin-bottom:60px;letter-spacing:.04em}
.l{font-size:72px;line-height:1.5;margin:8px 0}
"""
    inner = f'<div class="t y">{esc(v.get("title",""))}</div>' + "".join(
        f'<div class="l chalk">{esc(x)}</div>' for x in lines
    )
    return _doc("board", inner, ctx, css)


def card_quote(v, ctx):
    text = v.get("text", "")
    size = 74 if len(text) <= 40 else 62 if len(text) <= 70 else 52
    who = esc(v.get("who", ""))
    role = esc(v.get("role", ""))
    css = f"""
.frame{{justify-content:center;padding:120px 220px}}
.q{{font-size:{size}px;line-height:1.6;position:relative}}
.q::before{{content:"“";position:absolute;left:-120px;top:-70px;font-size:220px;color:{THEME['chalk_yellow']};font-family:serif}}
.w{{margin-top:60px;font-size:44px;text-align:right}}
.w small{{font-size:34px;opacity:.8;margin-left:12px}}
"""
    inner = f'<div class="q chalk">{esc(text)}</div><div class="w">— {who}<small>{role}</small></div>'
    return _doc("board", inner, ctx, css, foot=v.get("note", ""))


PERSON_SVG = """<svg viewBox="0 0 200 200" width="360" height="360"><circle cx="100" cy="100" r="96" fill="none" stroke="#f3f0e4" stroke-width="5" stroke-dasharray="10 8" opacity=".8"/>
<circle cx="100" cy="78" r="34" fill="#f3f0e4" opacity=".85"/><path d="M38 168c8-36 34-54 62-54s54 18 62 54" fill="#f3f0e4" opacity=".85"/></svg>"""


def card_person(v, ctx):
    css = """
.frame{flex-direction:row;align-items:center;gap:90px;padding-left:220px}
.o{font-size:44px;opacity:.85;margin-bottom:18px}
.n{font-weight:900;font-size:120px;letter-spacing:.08em;line-height:1.1}
.rl{font-size:52px;margin-top:26px}
"""
    inner = f"""{PERSON_SVG}<div><div class="o chalk">{esc(v.get('org',''))}</div>
<div class="n">{esc(v.get('name',''))}</div><div class="rl chalk y">{esc(v.get('role',''))}</div></div>"""
    return _doc("board", inner, ctx, css, foot=v.get("note", "") or "※顔写真ではなくイメージです")


def card_question(v, ctx):
    choices = v.get("choices") or []
    css = f"""
.frame{{justify-content:center;align-items:center;text-align:center}}
.h{{font-size:60px;letter-spacing:.3em;margin-bottom:40px}}
.q{{font-weight:900;font-size:80px;line-height:1.4;margin-bottom:70px}}
.cs{{display:flex;gap:70px}}
.c{{border:5px solid {THEME['chalk']};border-radius:24px;padding:30px 60px;font-size:60px;min-width:520px}}
.c b{{color:{THEME['chalk_yellow']};margin-right:24px}}
"""
    letters = "AB CD".replace(" ", "")
    cs = "".join(f'<div class="c chalk"><b>{letters[i]}</b>{esc(c)}</div>' for i, c in enumerate(choices[:4]))
    inner = f'<div class="h chalk y">今日の宿題</div><div class="q">{esc(v.get("text",""))}</div><div class="cs">{cs}</div>'
    return _doc("board", inner, ctx, css, foot="コメント欄で教えてください")


def card_endcard(v, ctx):
    css = f"""
.frame{{justify-content:center;align-items:center;text-align:center}}
.k{{font-size:56px;letter-spacing:.25em;margin-bottom:30px}}
.t{{font-weight:900;font-size:84px;line-height:1.35;margin-bottom:80px;max-width:1500px}}
.s{{display:inline-block;background:{THEME['accent']};color:#fff;font-weight:900;font-size:56px;padding:24px 70px;border-radius:999px}}
"""
    nxt = v.get("next") or ""
    inner = (f'<div class="k chalk y">次の授業</div><div class="t">{esc(nxt)}</div>' if nxt else
             f'<div class="t">{esc(ctx.get("channel",""))}</div>') + '<div class="s">チャンネル登録</div>'
    return _doc("board", inner, ctx, css)


# ---------------------------------------------------------------- note cards

def card_number(v, ctx):
    value = str(v.get("value", ""))
    size = 300 if len(value) <= 4 else 230 if len(value) <= 6 else 170
    css = f"""
.frame{{justify-content:center;align-items:center;text-align:center}}
.l{{font-weight:700;font-size:64px;margin-bottom:10px}}
.v{{font-weight:900;font-size:{size}px;color:{THEME['accent']};line-height:1.1;letter-spacing:.02em}}
.u{{font-weight:900;font-size:90px;margin-left:16px;color:{THEME['ink']}}}
.s{{font-size:46px;margin-top:24px;color:{THEME['ink_soft']}}}
"""
    inner = (f'<div class="l">{esc(v.get("label",""))}</div>'
             f'<div><span class="v">{esc(value)}</span><span class="u">{esc(v.get("unit",""))}</span></div>'
             + (f'<div class="s">{esc(v.get("sub"))}</div>' if v.get("sub") else ""))
    return _doc("note", inner, ctx, css, foot=v.get("note", ""))


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def card_bars(v, ctx):
    items = v.get("items") or []
    hi = v.get("highlight")
    mx = max([_num(i.get("value")) for i in items] + [1e-9])
    n = max(len(items), 1)
    barw = min(260, int(1300 / n) - 60)
    bars = []
    for idx, it in enumerate(items):
        val = _num(it.get("value"))
        hpx = max(8, int(600 * val / mx))
        color = THEME["accent"] if (hi is not None and idx == hi) else THEME["ink"]
        disp = it.get("display", it.get("value", ""))
        bars.append(f"""<div class="b"><div class="bv" style="color:{color}">{esc(disp)}</div>
<div class="bb" style="height:{hpx}px;width:{barw}px;background:{color}"></div>
<div class="bl">{esc(it.get('label',''))}</div></div>""")
    css = f"""
.frame{{padding-top:90px}}
.chart{{flex:1;display:flex;align-items:flex-end;justify-content:center;gap:90px;padding-bottom:40px}}
.b{{display:flex;flex-direction:column;align-items:center}}
.bv{{font-weight:900;font-size:72px;margin-bottom:14px}}
.bb{{border-radius:10px 10px 0 0}}
.bl{{font-weight:700;font-size:52px;margin-top:20px;border-top:4px solid {THEME['ink']};padding-top:14px;min-width:{barw+60}px;text-align:center}}
.u{{font-size:36px;color:{THEME['ink_soft']};margin-top:10px;padding-left:44px}}
"""
    unit = f'<div class="u">単位：{esc(v.get("unit"))}</div>' if v.get("unit") else ""
    inner = f'<div class="h-note">{esc(v.get("title",""))}</div>{unit}<div class="chart">{"".join(bars)}</div>'
    return _doc("note", inner, ctx, css, foot=v.get("note", ""))


def card_bullets(v, ctx):
    items = v.get("items") or []
    size = 74 if len(items) <= 3 else 66 if len(items) <= 4 else 56
    css = f"""
.frame{{padding-top:110px}}
ul{{list-style:none;margin:auto 0;padding:0 0 60px 44px}}
li{{font-weight:700;font-size:{size}px;line-height:1.4;margin:0 0 40px 0;padding-left:80px;position:relative}}
li::before{{content:"";position:absolute;left:0;top:.38em;width:36px;height:36px;border-radius:50%;background:{THEME['accent']}}}
"""
    inner = f'<div class="h-note">{esc(v.get("title",""))}</div><ul>' + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"
    return _doc("note", inner, ctx, css, foot=v.get("note", ""))


def card_compare(v, ctx):
    def col(side, color):
        d = v.get(side) or {}
        lis = "".join(f"<li>{esc(i)}</li>" for i in d.get("items") or [])
        return f'<div class="col"><div class="ch" style="background:{color}">{esc(d.get("title",""))}</div><ul>{lis}</ul></div>'
    css = f"""
.frame{{padding-top:100px}}
.cols{{display:flex;gap:70px;margin-top:50px;flex:1;margin-bottom:40px}}
.col{{flex:1;background:rgba(255,255,255,.75);border:4px solid {THEME['ink']};border-radius:20px;overflow:hidden}}
.ch{{color:#fff;font-weight:900;font-size:68px;text-align:center;padding:26px}}
ul{{list-style:none;padding:40px 50px}}
li{{font-weight:700;font-size:60px;line-height:1.4;margin-bottom:30px}}
li::before{{content:"・"}}
"""
    title = f'<div class="h-note">{esc(v.get("title"))}</div>' if v.get("title") else ""
    inner = f'{title}<div class="cols">{col("left", THEME["ink"])}{col("right", THEME["accent"])}</div>'
    return _doc("note", inner, ctx, css, foot=v.get("note", ""))


def card_timeline(v, ctx):
    items = v.get("items") or []
    now = v.get("now")
    n = max(len(items), 1)
    pts = []
    for idx, it in enumerate(items):
        left = 6 + (88 * idx / (n - 1) if n > 1 else 44)
        is_now = now is not None and idx == now
        color = THEME["accent"] if is_now else THEME["ink"]
        tag = '<div class="now">いまここ</div>' if is_now else ""
        pts.append(f"""<div class="pt" style="left:{left}%">{tag}<div class="w" style="color:{color}">{esc(it.get('when',''))}</div>
<div class="dot" style="background:{color}"></div><div class="tx">{esc(it.get('text',''))}</div></div>""")
    css = f"""
.frame{{padding-top:100px}}
.line{{position:absolute;left:150px;right:150px;top:560px;height:8px;background:{THEME['ink']};border-radius:4px}}
.pts{{position:absolute;left:150px;right:150px;top:0;bottom:0}}
.pt{{position:absolute;top:400px;transform:translateX(-50%);width:{int(1500/n)}px;display:flex;flex-direction:column;align-items:center;text-align:center}}
.w{{font-weight:900;font-size:62px;height:110px;display:flex;align-items:flex-end;margin-bottom:28px}}
.dot{{width:44px;height:44px;border-radius:50%;border:8px solid {THEME['paper']};box-shadow:0 0 0 4px currentColor}}
.tx{{font-weight:700;font-size:48px;line-height:1.35;margin-top:38px}}
.now{{position:absolute;top:-64px;background:{THEME['accent']};color:#fff;font-weight:900;font-size:36px;padding:6px 18px;border-radius:999px}}
"""
    inner = f'<div class="h-note">{esc(v.get("title",""))}</div><div class="line"></div><div class="pts">{"".join(pts)}</div>'
    return _doc("note", inner, ctx, css, foot=v.get("note", ""))


PIN_SVG = f"""<svg viewBox="0 0 100 140" width="170" height="238"><path d="M50 4C25 4 6 23 6 47c0 34 44 87 44 87s44-53 44-87C94 23 75 4 50 4z" fill="{THEME['accent']}"/>
<circle cx="50" cy="47" r="17" fill="{THEME['paper']}"/></svg>"""


def card_place(v, ctx):
    css = """
.frame{flex-direction:row;align-items:center;justify-content:center;gap:70px}
.s{font-weight:700;font-size:58px;color:#5b6680;margin-bottom:6px}
.n{font-weight:900;font-size:150px;letter-spacing:.08em;line-height:1.15}
"""
    inner = f'{PIN_SVG}<div><div class="s">{esc(v.get("sub",""))}</div><div class="n">{esc(v.get("name",""))}</div></div>'
    return _doc("note", inner, ctx, css, foot=v.get("note", ""))


def stars(n) -> str:
    n = max(0, min(5, int(round(_num(n)))))
    return "★" * n + "☆" * (5 - n)


def card_reportcard(v, ctx):
    items = v.get("items") or []
    rows = "".join(
        f'<tr><th>{esc(i.get("label",""))}</th><td class="st">{stars(i.get("stars",0))}</td><td class="cm">{esc(i.get("comment",""))}</td></tr>'
        for i in items
    )
    avg = sum(_num(i.get("stars", 0)) for i in items) / max(len(items), 1)
    css = f"""
.frame{{padding-top:90px}}
table{{margin-top:50px;border-collapse:collapse;width:100%;background:rgba(255,255,255,.8)}}
th,td{{border:3px solid {THEME['ink']};padding:20px 30px;font-size:46px;text-align:left}}
th{{font-weight:900;width:420px;white-space:nowrap;background:rgba(29,43,79,.06)}}
.st{{color:{THEME['accent']};font-size:58px;letter-spacing:.06em;width:400px;white-space:nowrap}}
.cm{{font-weight:700;font-size:38px}}
.avg{{position:absolute;right:150px;top:96px;font-weight:900;font-size:46px}}
.avg span{{color:{THEME['accent']}}}
"""
    inner = (f'<div class="h-note">{esc(v.get("title") or "実用化の通信簿")}</div>'
             f'<div class="avg">総合 <span>{stars(avg)}</span></div><table>{rows}</table>')
    return _doc("note", inner, ctx, css, foot=v.get("note", ""))


# ---------------------------------------------------------------- overlays

def card_label(v, ctx):
    css = f"""
.frame{{justify-content:flex-end;padding:0 0 96px 96px}}
.lb{{align-self:flex-start;background:rgba(18,28,24,.78);color:#fff;font-weight:700;font-size:44px;
  padding:16px 34px 16px 30px;border-left:12px solid {THEME['chalk_yellow']};border-radius:6px;letter-spacing:.05em}}
"""
    inner = f'<div class="lb">{esc(v.get("text",""))}</div>'
    return _doc("", inner, ctx, css, transparent=True)


RENDERERS = {
    "title": card_title,
    "board": card_board,
    "quote": card_quote,
    "person": card_person,
    "question": card_question,
    "endcard": card_endcard,
    "number": card_number,
    "bars": card_bars,
    "bullets": card_bullets,
    "compare": card_compare,
    "timeline": card_timeline,
    "place": card_place,
    "reportcard": card_reportcard,
    "label": card_label,
}

REQUIRED = {
    "number": ["value", "label"],
    "bars": ["title", "items"],
    "bullets": ["title", "items"],
    "compare": ["left", "right"],
    "timeline": ["items"],
    "quote": ["text", "who"],
    "person": ["name", "role"],
    "place": ["name"],
    "board": ["title", "lines"],
    "reportcard": ["items"],
    "question": ["text", "choices"],
}


def render(card_type: str, v: dict, ctx: dict) -> str:
    return RENDERERS[card_type](v, ctx)


def node_modules_rel(from_dir: str, project_root: str) -> str:
    return os.path.relpath(os.path.join(project_root, "node_modules"), from_dir)


# ---------------------------------------------------------------- thumbnail

def thumbnail_html(bg_rel: str, line1: str, line2: str, badge: str, ctx: dict) -> str:
    ctx = dict(ctx, size=(1280, 720))
    def size_for(s):
        n = len(s)
        return 150 if n <= 5 else 128 if n <= 7 else 108 if n <= 9 else 92
    css = f"""
body{{background:#000 url('{bg_rel}') center/cover no-repeat}}
.frame{{padding:0;justify-content:flex-end}}
.shade{{position:absolute;left:0;right:0;bottom:0;height:62%;background:linear-gradient(transparent,rgba(0,0,0,.72))}}
.txt{{position:relative;padding:0 40px 34px;font-family:'Dela Gothic One',sans-serif;line-height:1.08;text-align:center}}
.l1{{font-size:{size_for(line1)}px;color:#fff;-webkit-text-stroke:16px #000;paint-order:stroke fill;letter-spacing:.02em}}
.l2{{font-size:{size_for(line2)}px;color:#e60012;-webkit-text-stroke:10px #fff;paint-order:stroke fill;
  filter:drop-shadow(0 0 0 #000) drop-shadow(5px 5px 0 #000) drop-shadow(-3px -3px 0 #000);letter-spacing:.02em}}
.badge{{position:absolute;left:28px;top:26px;background:{THEME['paper']};color:{THEME['ink']};border:5px solid {THEME['ink']};
  border-radius:12px;padding:8px 20px;font-weight:900;font-size:34px;font-family:'Noto Sans JP';box-shadow:6px 6px 0 rgba(0,0,0,.5)}}
.badge span{{color:{THEME['accent']};letter-spacing:.04em}}
"""
    badge_html = f'<div class="badge">実用化の通信簿 <span>{esc(badge)}</span></div>' if badge else ""
    inner = f'<div class="shade"></div><div class="txt"><div class="l1">{esc(line1)}</div><div class="l2">{esc(line2)}</div></div>'
    doc = _doc("", inner, dict(ctx, channel=""), css)
    return doc.replace("</body>", f"{badge_html}</body>")

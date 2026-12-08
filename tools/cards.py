"""図表カード（MG）と写真の上の重ね文字の HTML 生成。

episode.yaml の visual を 1920x1080 の HTML にし、tools/capture-cards.mjs が PNG に書き出す。
見た目は参考チャンネルの型（references/channel/STRUCTURE.md「映像の型」）に合わせている：
  dark  = 紺の方眼（章タイトル・数字・箇条書き・引用・人物・地図・エンドカード）
  light = 明るい背景（棒グラフ・比較・年表）。強調は金色、比較対象は灰色
  overlay（背景透明）= 写真の上に重ねる：label（左下の札）/ headline（中央の帯）/ panel（左の箇条書き）/ name（人物名）
色やフォントを変えるときは THEME と BASE_CSS を直し、CARD_VERSION を上げる。
"""
from __future__ import annotations

import html
import re
import json
import os
from functools import lru_cache
from pathlib import Path

CARD_VERSION = "6"
SAFE_BOTTOM = 0     # 焼き込み字幕のために画面下に空ける高さ（px）。ep.py が config の subtitles から設定する  # デザインを変えたら上げる（カードのファイル名＝ハッシュが変わり、再書き出しされる）

THEME = {
    "navy": "#0c1f3d",
    "navy2": "#081629",
    "grid_dark": "rgba(255,255,255,.065)",
    "white": "#ffffff",
    "mist": "#b8c3d6",
    "gold": "#e8b23a",
    "light": "#f2f1ec",
    "grid_light": "rgba(12,31,61,.06)",
    "ink": "#15243f",
    "ink_soft": "#5f6b7d",
    "grey_bar": "#a3abb6",
    "band": "rgba(6,14,28,.74)",
}

FONT_SHEETS = [
    "@fontsource/noto-sans-jp/300.css",
    "@fontsource/noto-sans-jp/400.css",
    "@fontsource/noto-sans-jp/700.css",
    "@fontsource/noto-sans-jp/900.css",
    "@fontsource/dela-gothic-one/400.css",
]


def font_links(node_modules_rel: str) -> str:
    return "\n".join(f'<link rel="stylesheet" href="{node_modules_rel}/{s}">' for s in FONT_SHEETS)


BASE_CSS = """
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:%(w)dpx;height:%(h)dpx;overflow:hidden}
body{font-family:'Noto Sans JP',sans-serif;-webkit-font-smoothing:antialiased}
.dark{color:%(white)s;background-color:%(navy)s;background-image:
  radial-gradient(ellipse at 50%% 45%%,rgba(40,80,140,.35),transparent 70%%),
  linear-gradient(%(grid_dark)s 1px,transparent 1px),linear-gradient(90deg,%(grid_dark)s 1px,transparent 1px),
  linear-gradient(180deg,%(navy)s,%(navy2)s);
  background-size:100%% 100%%,64px 64px,64px 64px,100%% 100%%}
.light{color:%(ink)s;background-color:%(light)s;background-image:
  linear-gradient(%(grid_light)s 1px,transparent 1px),linear-gradient(90deg,%(grid_light)s 1px,transparent 1px);
  background-size:64px 64px}
.frame{position:absolute;inset:0;padding:110px 150px %(pb)dpx;display:flex;flex-direction:column}
.gold{color:%(gold)s}
.h{font-weight:900;font-size:66px;letter-spacing:.04em;line-height:1.25;display:flex;align-items:center;gap:26px}
.h::before{content:"";width:14px;height:64px;background:%(gold)s;border-radius:3px;flex:none}
.foot{position:absolute;left:150px;right:150px;bottom:%(fb)dpx;font-size:28px;display:flex;justify-content:space-between;opacity:.7}
.t,.q,.h,li,.tx,.n,.v,.hl,.cm{text-wrap:balance;line-break:strict}
body{word-break:auto-phrase}   /* 日本語は文節で折り返す（「技／術」「補／助」のような語の途中で切らない） */
.ck{display:inline-block}
"""


def esc(s) -> str:
    """HTML に入れる文字。日本語の文に半角スペースがあれば、スペースで区切ったひとかたまりを折り返さない
    （「君津の実証 2026年1月→2026年度」が「2026年／1月」で切れないように。長すぎるかたまりは中で折り返す）。"""
    t = "" if s is None else str(s)
    if " " in t.strip() and not t.isascii():
        return " ".join(f'<span class="ck">{html.escape(c)}</span>' for c in t.split(" ") if c != "")
    return html.escape(t)


def _doc(body_class: str, inner: str, ctx: dict, extra_css: str = "", foot: str = "", transparent=False) -> str:
    w, h = ctx.get("size", (1920, 1080))
    css = BASE_CSS % dict(THEME, w=w, h=h, pb=110 + SAFE_BOTTOM, fb=54 + SAFE_BOTTOM)
    meta_t = '<meta name="capture-transparent" content="1">' if transparent else ""
    bg = "html,body{background:transparent!important}" if transparent else ""
    foot_html = "" if transparent or not foot else f'<div class="foot"><span>{esc(foot)}</span><span></span></div>'
    return f"""<!doctype html><html lang="ja"><head><meta charset="utf-8">
<meta name="capture-size" content="{w}x{h}">{meta_t}
{font_links(ctx['node_modules_rel'])}
<style>{css}{extra_css}{bg}</style></head>
<body class="{body_class}"><div class="frame">{inner}</div>{foot_html}</body></html>"""


def _num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


# ---------------------------------------------------------------- dark cards

def card_title(v, ctx):
    title = v.get("title") or ctx.get("chapter_title") or ""
    size = 140 if len(title) <= 7 else 120 if len(title) <= 10 else 100 if len(title) <= 13 else 84
    css = f"""
.frame{{justify-content:center;align-items:center;text-align:center}}
.t{{font-weight:900;font-size:{size}px;letter-spacing:.08em;line-height:1.25;padding:0 40px}}
.rule{{width:220px;height:6px;background:{THEME['gold']};margin:44px auto 0;border-radius:3px}}
"""
    return _doc("dark", f'<div class="t">{esc(title)}</div><div class="rule"></div>', ctx, css)


def card_number(v, ctx):
    value = str(v.get("value", ""))
    size = 300 if len(value) <= 4 else 230 if len(value) <= 6 else 170
    css = f"""
.frame{{justify-content:center;align-items:center;text-align:center}}
.l{{font-weight:700;font-size:58px;color:{THEME['mist']};margin-bottom:16px}}
.v{{font-weight:900;font-size:{size}px;line-height:1.05;letter-spacing:.01em}}
.u{{font-weight:900;font-size:86px;margin-left:18px;color:{THEME['gold']}}}
.s{{font-weight:700;font-size:52px;margin-top:30px;padding:10px 34px;border:3px solid {THEME['gold']};border-radius:8px;color:{THEME['gold']}}}
"""
    inner = (f'<div class="l">{esc(v.get("label",""))}</div>'
             f'<div><span class="v">{esc(value)}</span><span class="u">{esc(v.get("unit",""))}</span></div>'
             + (f'<div class="s">{esc(v.get("sub"))}</div>' if v.get("sub") else ""))
    return _doc("dark", inner, ctx, css, foot=v.get("note", ""))


def card_bullets(v, ctx):
    items = v.get("items") or []
    size = 70 if len(items) <= 3 else 62 if len(items) <= 4 else 54
    css = f"""
ul{{list-style:none;margin:auto 0;padding:0 0 40px 40px}}
li{{font-weight:700;font-size:{size}px;line-height:1.4;margin:0 0 38px;padding-left:72px;position:relative}}
li::before{{content:"";position:absolute;left:0;top:.42em;width:30px;height:30px;border-radius:4px;background:{THEME['gold']}}}
"""
    inner = f'<div class="h">{esc(v.get("title",""))}</div><ul>' + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"
    return _doc("dark", inner, ctx, css, foot=v.get("note", ""))


def card_quote(v, ctx):
    text = v.get("text", "")
    size = 72 if len(text) <= 40 else 62 if len(text) <= 70 else 52
    css = f"""
.frame{{justify-content:center;padding:120px 230px}}
.q{{font-weight:700;font-size:{size}px;line-height:1.65;position:relative}}
.q::before{{content:"「";position:absolute;left:-90px;top:-10px;color:{THEME['gold']}}}
.q::after{{content:"」";color:{THEME['gold']}}}
.w{{margin-top:64px;font-size:46px;text-align:right;font-weight:700}}
.w small{{font-size:34px;color:{THEME['mist']};margin-right:18px;font-weight:400}}
"""
    inner = (f'<div class="q">{esc(text)}</div>'
             f'<div class="w"><small>{esc(v.get("role", ""))}</small>{esc(v.get("who", ""))}</div>')
    return _doc("dark", inner, ctx, css, foot=v.get("note", ""))


PERSON_SVG = f"""<svg viewBox="0 0 200 200" width="340" height="340"><circle cx="100" cy="100" r="96" fill="rgba(255,255,255,.06)" stroke="{THEME['gold']}" stroke-width="4"/>
<circle cx="100" cy="80" r="34" fill="{THEME['mist']}"/><path d="M40 166c8-34 32-52 60-52s52 18 60 52" fill="{THEME['mist']}"/></svg>"""


def card_person(v, ctx):
    css = f"""
.frame{{flex-direction:row;align-items:center;gap:90px;padding-left:230px}}
.o{{font-size:46px;color:{THEME['mist']};margin-bottom:14px;font-weight:700}}
.n{{font-weight:900;font-size:124px;letter-spacing:.1em;line-height:1.1}}
.rl{{font-size:50px;margin-top:22px;color:{THEME['gold']};font-weight:700}}
"""
    inner = (f"{PERSON_SVG}<div><div class=\"o\">{esc(v.get('org',''))}</div>"
             f"<div class=\"n\">{esc(v.get('name',''))}</div><div class=\"rl\">{esc(v.get('role',''))}</div></div>")
    return _doc("dark", inner, ctx, css, foot=v.get("note", ""))


def card_endcard(v, ctx):
    nxt = v.get("next") or ""
    css = f"""
.frame{{justify-content:center;padding-left:150px;padding-right:900px}}
.k{{font-weight:700;font-size:50px;color:{THEME['gold']};letter-spacing:.2em;margin-bottom:24px}}
.t{{font-weight:900;font-size:70px;line-height:1.4}}
.c{{margin-top:60px;font-weight:700;font-size:40px;color:{THEME['mist']}}}
"""
    inner = (f'<div class="k">次回</div><div class="t">{esc(nxt)}</div>' if nxt else
             f'<div class="t">{esc(ctx.get("channel", ""))}</div>') + f'<div class="c">{esc(ctx.get("channel", ""))}</div>'
    return _doc("dark", inner, ctx, css)


# ---------------------------------------------------------------- Japan map

PREFS = {
    "北海道": "hokkaido", "青森": "aomori", "岩手": "iwate", "宮城": "miyagi", "秋田": "akita", "山形": "yamagata",
    "福島": "fukushima", "茨城": "ibaraki", "栃木": "tochigi", "群馬": "gunma", "埼玉": "saitama", "千葉": "chiba",
    "東京": "tokyo", "神奈川": "kanagawa", "新潟": "niigata", "富山": "toyama", "石川": "ishikawa", "福井": "fukui",
    "山梨": "yamanashi", "長野": "nagano", "岐阜": "gifu", "静岡": "shizuoka", "愛知": "aichi", "三重": "mie",
    "滋賀": "shiga", "京都": "kyoto", "大阪": "osaka", "兵庫": "hyogo", "奈良": "nara", "和歌山": "wakayama",
    "鳥取": "tottori", "島根": "shimane", "岡山": "okayama", "広島": "hiroshima", "山口": "yamaguchi",
    "徳島": "tokushima", "香川": "kagawa", "愛媛": "ehime", "高知": "kochi", "福岡": "fukuoka", "佐賀": "saga",
    "長崎": "nagasaki", "熊本": "kumamoto", "大分": "oita", "宮崎": "miyazaki", "鹿児島": "kagoshima", "沖縄": "okinawa",
}
MAP_CREDIT = "地図データ: Map of Japan by Victor Cazanave (svg-maps), CC BY 4.0"


def pref_id(name: str) -> str:
    s = str(name).strip()
    if s in PREFS.values():
        return s
    for suffix in ("県", "府", "都"):
        if s.endswith(suffix) and s != "北海道":
            s = s[: -len(suffix)]
    if s.startswith("北海道"):
        s = "北海道"
    if s not in PREFS:
        raise ValueError(f"都道府県名を認識できません: {name}")
    return PREFS[s]


@lru_cache(maxsize=1)
def japan_map(project_root: str) -> dict:
    src = Path(project_root) / "node_modules/@svg-maps/japan/index.js"
    text = src.read_text(encoding="utf-8")
    return json.loads(text[text.index("{"): text.rindex("}") + 1])


def card_map(v, ctx):
    prefs = v.get("pref")
    prefs = prefs if isinstance(prefs, list) else [prefs]
    ids = {pref_id(p) for p in prefs if p}
    m = japan_map(ctx["project_root"])
    paths = "".join(
        f'<path d="{loc["path"]}" fill="{THEME["gold"] if loc["id"] in ids else "#2b4469"}" '
        f'stroke="{THEME["navy"]}" stroke-width="0.8"/>'
        for loc in m["locations"]
    )
    name = v.get("name") or "・".join(str(p) for p in prefs if p)
    css = f"""
.frame{{flex-direction:row;align-items:center;padding:60px 120px 60px 170px}}
.txt{{flex:1}}
.s{{font-weight:700;font-size:52px;color:{THEME['mist']};margin-bottom:10px}}
.n{{font-weight:900;font-size:120px;letter-spacing:.06em;line-height:1.15}}
.rule{{width:180px;height:6px;background:{THEME['gold']};margin-top:36px;border-radius:3px}}
svg{{height:960px;width:auto;flex:none}}
.cr{{position:absolute;right:40px;bottom:{22 + SAFE_BOTTOM}px;font-size:20px;color:{THEME['mist']};opacity:.6}}
"""
    inner = (f'<div class="txt"><div class="s">{esc(v.get("sub",""))}</div><div class="n">{esc(name)}</div><div class="rule"></div></div>'
             f'<svg viewBox="{m["viewBox"]}" xmlns="http://www.w3.org/2000/svg">{paths}</svg><div class="cr">{esc(MAP_CREDIT)}</div>')
    return _doc("dark", inner, ctx, css, foot=v.get("note", ""))


# ---------------------------------------------------------------- light cards

def card_bars(v, ctx):
    items = v.get("items") or []
    hi = v.get("highlight")
    mx = max([_num(i.get("value")) for i in items] + [1e-9])
    n = max(len(items), 1)
    barw = min(250, int(1300 / n) - 70)
    # 枠（1080-上下110）から見出し・数値・項目名・下余白を引いた高さ。単位の行があるとその分低くする（出典と重ならないように）
    maxh = (430 if v.get("unit") else 490) - SAFE_BOTTOM
    bars = []
    for idx, it in enumerate(items):
        val = _num(it.get("value"))
        hpx = max(8, int(maxh * val / mx))
        is_hi = (hi is None and idx == n - 1) or (hi is not None and idx == hi)
        color = THEME["gold"] if is_hi else THEME["grey_bar"]
        disp = it.get("display", it.get("value", ""))
        bars.append(f"""<div class="b"><div class="bv" style="color:{THEME['ink'] if not is_hi else '#b07d10'}">{esc(disp)}</div>
<div class="bb" style="height:{hpx}px;width:{barw}px;background:{color}"></div>
<div class="bl">{esc(it.get('label',''))}</div></div>""")
    css = f"""
.chart{{flex:1;display:flex;align-items:flex-end;justify-content:center;gap:110px;padding-bottom:30px}}
.b{{display:flex;flex-direction:column;align-items:center}}
.bv{{font-weight:900;font-size:70px;margin-bottom:14px}}
.bb{{border-radius:6px 6px 0 0}}
.bl{{font-weight:700;font-size:50px;margin-top:18px;border-top:4px solid {THEME['ink']};padding-top:14px;min-width:{barw + 80}px;text-align:center}}
.u{{font-size:34px;color:{THEME['ink_soft']};margin-top:12px;padding-left:40px}}
.light .h::before{{background:{THEME['gold']}}}
"""
    unit = f'<div class="u">単位：{esc(v.get("unit"))}</div>' if v.get("unit") else ""
    inner = f'<div class="h">{esc(v.get("title",""))}</div>{unit}<div class="chart">{"".join(bars)}</div>'
    return _doc("light", inner, ctx, css, foot=v.get("note", ""))


def _fit_px(text, width_px: int, max_px: int, min_px: int) -> int:
    """全角1・半角0.6として、text が width_px に1行で収まる文字の大きさ（max_px〜min_px）。"""
    em = sum(0.6 if ord(c) < 0x2000 else 1.0 for c in str(text or "")) or 1
    return max(min_px, min(max_px, int(width_px / em)))


def card_compare(v, ctx):
    def col(side, head_bg, head_fg):
        d = v.get(side) or {}
        lis = "".join(f"<li>{esc(i)}</li>" for i in d.get("items") or [])
        t = d.get("title", "")
        fs = _fit_px(t, 700, 68, 46)   # 見出しは1行に収める（「（2021 / 年〜）」のような折り返しを防ぐ）
        return (f'<div class="col"><div class="ch" style="background:{head_bg};color:{head_fg};font-size:{fs}px">'
                f'{esc(t)}</div><ul>{lis}</ul></div>')
    css = f"""
.cols{{display:flex;gap:70px;margin-top:50px;flex:1;margin-bottom:40px}}
.col{{flex:1;background:#fff;border:3px solid {THEME['ink']};border-radius:14px;overflow:hidden}}
.ch{{font-weight:900;font-size:68px;text-align:center;padding:24px;line-break:strict;text-wrap:balance}}
ul{{list-style:none;padding:40px 54px}}
li{{font-weight:700;font-size:58px;line-height:1.4;margin-bottom:28px;padding-left:46px;position:relative}}
li::before{{content:"";position:absolute;left:0;top:.45em;width:22px;height:22px;border-radius:50%;background:{THEME['ink']}}}
"""
    title = f'<div class="h">{esc(v.get("title"))}</div>' if v.get("title") else ""
    inner = f'{title}<div class="cols">{col("left", THEME["grey_bar"], THEME["ink"])}{col("right", THEME["gold"], THEME["ink"])}</div>'
    return _doc("light", inner, ctx, css, foot=v.get("note", ""))


def card_timeline(v, ctx):
    items = v.get("items") or []
    now = v.get("now")
    n = max(len(items), 1)
    pts = []
    for idx, it in enumerate(items):
        left = 6 + (88 * idx / (n - 1) if n > 1 else 44)
        is_now = now is not None and idx == now
        color = "#b07d10" if is_now else THEME["ink"]
        dot = THEME["gold"] if is_now else THEME["ink"]
        tag = '<div class="now">いまここ</div>' if is_now else ""
        pts.append(f"""<div class="pt" style="left:{left}%">{tag}<div class="w" style="color:{color}">{esc(it.get('when',''))}</div>
<div class="dot" style="background:{dot}"></div><div class="tx">{esc(it.get('text',''))}</div></div>""")
    css = f"""
.line{{position:absolute;left:150px;right:150px;top:560px;height:8px;background:{THEME['ink']};border-radius:4px}}
.pts{{position:absolute;left:150px;right:150px;top:0;bottom:0}}
.pt{{position:absolute;top:400px;transform:translateX(-50%);width:{int(1500 / n)}px;display:flex;flex-direction:column;align-items:center;text-align:center}}
.w{{font-weight:900;font-size:60px;height:110px;display:flex;align-items:flex-end;margin-bottom:26px}}
.dot{{width:46px;height:46px;border-radius:50%;border:9px solid {THEME['light']};box-shadow:0 0 0 4px {THEME['ink']}}}
.tx{{font-weight:700;font-size:46px;line-height:1.35;margin-top:38px}}
.now{{position:absolute;top:-64px;background:{THEME['gold']};color:{THEME['ink']};font-weight:900;font-size:34px;padding:6px 18px;border-radius:6px}}
"""
    inner = f'<div class="h">{esc(v.get("title",""))}</div><div class="line"></div><div class="pts">{"".join(pts)}</div>'
    return _doc("light", inner, ctx, css, foot=v.get("note", ""))


# ---------------------------------------------------------------- overlays (transparent, over photos)

def card_label(v, ctx):
    """左下の地名札と、引き出し線つきのラベル（callouts: [{x, y, text}]、x/y は画面の%）。"""
    css = f"""
.frame{{justify-content:flex-end;padding:0 0 {90 + SAFE_BOTTOM}px 90px}}
.lb{{align-self:flex-start;background:{THEME['band']};color:#fff;font-weight:700;font-size:42px;
  padding:14px 34px 14px 28px;border-left:10px solid {THEME['gold']};letter-spacing:.05em}}
.co{{position:absolute;display:flex;align-items:center}}
.co .dot{{width:22px;height:22px;border-radius:50%;background:{THEME['gold']};box-shadow:0 0 0 5px rgba(255,255,255,.8)}}
.co .ln{{width:150px;height:3px;background:rgba(255,255,255,.9)}}
.co .tx{{background:rgba(6,14,28,.85);color:#fff;font-weight:700;font-size:38px;padding:10px 24px;border:2px solid rgba(255,255,255,.8);white-space:nowrap}}
"""
    parts = [f'<div class="lb">{esc(v["text"])}</div>'] if v.get("text") else []
    for c in v.get("callouts") or []:
        x, y = float(c.get("x", 50)), float(c.get("y", 50))
        left = x > 62
        order = '<div class="tx">{t}</div><div class="ln"></div><div class="dot"></div>' if left else \
                '<div class="dot"></div><div class="ln"></div><div class="tx">{t}</div>'
        pos = (f"right:{100 - x}%;margin-right:-11px" if left else f"left:{x}%;margin-left:-11px")
        parts.append(f'<div class="co" style="{pos};top:{y}%;margin-top:-11px">' + order.format(t=esc(c.get("text", ""))) + "</div>")
    return _doc("", "".join(parts), ctx, css, transparent=True)


def card_headline(v, ctx):
    """実写に重ねる文字。style: plain（中央に大きく）/ glitch（赤青ずれ）/ marker（黄色いマーカー）/
    box（角かっこの枠）/ band（暗い帯）"""
    text = v.get("text", "")
    style = v.get("style", "plain")
    size = 120 if len(text) <= 7 else 100 if len(text) <= 10 else 84 if len(text) <= 14 else 70
    sub = f'<div class="sb">{esc(v.get("sub"))}</div>' if v.get("sub") else ""
    base = f"""
.frame{{justify-content:center;align-items:center;padding:0;text-align:center}}
.hl{{font-weight:700;font-size:{size}px;color:#fff;letter-spacing:.06em;line-height:1.3}}
.sb{{font-weight:700;font-size:{int(size * .62)}px;color:{THEME['gold']};margin-top:10px;letter-spacing:.06em}}
.dim{{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,rgba(0,0,0,.45),rgba(0,0,0,.15) 70%)}}
"""
    if style == "glitch":
        css = base + """.hl{text-shadow:-6px 0 rgba(255,40,80,.85),6px 0 rgba(40,220,255,.85),0 4px 18px rgba(0,0,0,.6)}"""
        inner = f'<div class="dim"></div><div style="position:relative"><div class="hl">{esc(text)}</div>{sub}</div>'
    elif style == "marker":
        css = base + f""".mk{{display:inline;padding:0 .25em;background:linear-gradient(transparent 52%,rgba(232,178,58,.92) 52%,rgba(232,178,58,.92) 92%,transparent 92%);
-webkit-box-decoration-break:clone}}.hl{{text-shadow:0 3px 14px rgba(0,0,0,.75)}}"""
        inner = f'<div class="dim"></div><div style="position:relative"><div class="hl"><span class="mk">{esc(text)}</span></div>{sub}</div>'
    elif style == "box":
        c = THEME["gold"]
        css = base + f""".bx{{position:relative;display:inline-block;padding:34px 64px;background:rgba(6,14,28,.72)}}
.bx i{{position:absolute;width:44px;height:44px;border-color:{c};border-style:solid}}
.bx .a{{left:-8px;top:-8px;border-width:6px 0 0 6px}}.bx .b{{right:-8px;top:-8px;border-width:6px 6px 0 0}}
.bx .c{{left:-8px;bottom:-8px;border-width:0 0 6px 6px}}.bx .d{{right:-8px;bottom:-8px;border-width:0 6px 6px 0}}"""
        inner = f'<div class="bx"><i class="a"></i><i class="b"></i><i class="c"></i><i class="d"></i><div class="hl">{esc(text)}</div>{sub}</div>'
    elif style == "band":
        css = base + f""".band{{width:100%;background:{THEME['band']};padding:46px 80px 50px}}.hl{{font-weight:900}}"""
        inner = f'<div class="band"><div class="hl">{esc(text)}</div>{sub}</div>'
    else:
        css = base + """.hl{text-shadow:0 4px 22px rgba(0,0,0,.8),0 0 4px rgba(0,0,0,.6)}"""
        inner = f'<div class="dim"></div><div style="position:relative"><div class="hl">{esc(text)}</div>{sub}</div>'
    return _doc("", inner, ctx, css, transparent=True)


def card_chapter(v, ctx):
    """章タイトルを実写に重ねる（左を暗くして、細い白文字と金色の短い線）。"""
    title = v.get("title", "")
    size = 112 if len(title) <= 8 else 96 if len(title) <= 11 else 80
    css = f"""
.frame{{padding:0 0 0 160px;justify-content:center}}
.sh{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.72),rgba(0,0,0,.45) 55%,rgba(0,0,0,.2))}}
.t{{position:relative;font-weight:300;font-size:{size}px;color:#fff;letter-spacing:.1em;text-shadow:0 3px 16px rgba(0,0,0,.6)}}
.r{{position:relative;width:200px;height:4px;background:{THEME['gold']};margin-top:30px}}
"""
    return _doc("", f'<div class="sh"></div><div class="t">{esc(title)}</div><div class="r"></div>', ctx, css, transparent=True)


def card_bignum(v, ctx):
    """大きな数字を実写に重ねる（「95 / 水素の割合 %以上」）。"""
    value = str(v.get("value", ""))
    size = 260 if len(value) <= 4 else 200 if len(value) <= 6 else 150
    css = f"""
.frame{{justify-content:center;align-items:center;text-align:center;padding:0}}
.dim{{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 50%,rgba(0,0,0,.55),rgba(0,0,0,.2) 65%)}}
.v{{position:relative;font-weight:900;font-size:{size}px;color:#fff;line-height:1;text-shadow:0 6px 24px rgba(0,0,0,.6)}}
.u{{font-size:{int(size * .32)}px;margin-left:12px;color:{THEME['gold']}}}
.r{{position:relative;width:420px;height:3px;background:rgba(255,255,255,.85);margin:26px auto 18px}}
.l{{position:relative;font-weight:700;font-size:48px;color:#fff;text-shadow:0 2px 10px rgba(0,0,0,.7)}}
"""
    inner = (f'<div class="dim"></div><div class="v">{esc(value)}<span class="u">{esc(v.get("unit", ""))}</span></div>'
             f'<div class="r"></div><div class="l">{esc(v.get("label", ""))}</div>')
    return _doc("", inner, ctx, css, transparent=True)


def card_link(v, ctx):
    """2つの箱を点線でつなぐ（「重油 ---- 水素 4倍以上」）。"""
    css = f"""
.frame{{flex-direction:row;justify-content:center;align-items:center;padding:0;gap:0}}
.dim{{position:absolute;inset:0;background:rgba(0,0,0,.45)}}
.bx{{position:relative;min-width:330px;max-width:520px;padding:44px 40px;background:rgba(10,14,22,.82);border:3px solid rgba(255,255,255,.85);
  color:#fff;font-weight:700;font-size:64px;text-align:center;line-height:1.3}}
.ln{{position:relative;width:360px;border-top:5px dashed rgba(255,255,255,.9)}}
"""
    inner = (f'<div class="dim"></div><div class="bx">{esc(v.get("left", ""))}</div><div class="ln"></div>'
             f'<div class="bx">{esc(v.get("right", ""))}</div>')
    return _doc("", inner, ctx, css, transparent=True)


def card_panel(v, ctx):
    items = v.get("items") or []
    side = "right" if v.get("side") == "right" else "left"
    css = f"""
.frame{{padding:0}}
.p{{position:absolute;{side}:0;top:0;bottom:0;width:820px;background:{THEME['band']};padding:120px 70px 80px 100px;display:flex;flex-direction:column;justify-content:center}}
.pt{{font-weight:900;font-size:64px;color:#fff;line-height:1.3;padding-bottom:26px;border-bottom:5px solid {THEME['gold']};margin-bottom:44px}}
li{{list-style:none;font-weight:700;font-size:52px;color:#fff;line-height:1.4;margin-bottom:28px;padding-left:46px;position:relative}}
li::before{{content:"";position:absolute;left:0;top:.45em;width:22px;height:22px;background:{THEME['gold']}}}
"""
    lis = "".join(f"<li>{esc(i)}</li>" for i in items)
    return _doc("", f'<div class="p"><div class="pt">{esc(v.get("title",""))}</div><ul>{lis}</ul></div>', ctx, css, transparent=True)


def card_name(v, ctx):
    css = f"""
.frame{{justify-content:flex-end;padding:0 0 {110 + SAFE_BOTTOM}px 0}}
.nm{{align-self:flex-start;background:{THEME['band']};padding:26px 70px 30px 90px;border-left:12px solid {THEME['gold']}}}
.ro{{font-weight:700;font-size:40px;color:{THEME['mist']};letter-spacing:.04em}}
.nn{{font-weight:900;font-size:88px;color:#fff;letter-spacing:.12em;line-height:1.2;margin-top:4px}}
"""
    role = " ".join(x for x in (v.get("org"), v.get("role")) if x)
    return _doc("", f'<div class="nm"><div class="ro">{esc(role)}</div><div class="nn">{esc(v.get("name",""))}</div></div>',
                ctx, css, transparent=True)


def card_bg(v, ctx):
    """枠つき写真の背景: grid（紺の方眼）/ cork（コルクボード）/ dark（暗い星空）"""
    kind = v.get("kind", "grid")
    if kind == "cork":
        css = """body{background:#b98a55;background-image:
  radial-gradient(rgba(90,55,20,.35) 1.2px,transparent 1.6px),radial-gradient(rgba(255,235,200,.25) 1px,transparent 1.5px),
  radial-gradient(rgba(70,40,15,.25) 2px,transparent 2.5px);background-size:9px 9px,13px 13px,23px 23px;
  background-position:0 0,4px 6px,11px 3px}
body::after{content:"";position:absolute;inset:0;box-shadow:inset 0 0 220px rgba(40,20,0,.55)}"""
        return _doc("", "", ctx, css)
    if kind == "dark":
        import random
        rnd = random.Random(7)
        stars = ",".join(f"radial-gradient({rnd.choice([1, 1, 1.5, 2])}px {rnd.choice([1, 1, 1.5, 2])}px at {rnd.randint(0, 100)}% {rnd.randint(0, 100)}%,"
                         f"rgba(255,255,255,{rnd.choice([.25, .4, .6, .8])}),transparent)" for _ in range(140))
        css = f"body{{background:{stars},radial-gradient(ellipse at 50% 40%,#16213a,#05070d 75%)}}"
        return _doc("", "", ctx, css)
    return _doc("dark", "", ctx, "")


def card_pair(v, ctx):
    """2枚並べの背景とキャプション（写真は Hypit が左右の枠に置く）。"""
    css = f"""
.frame{{padding:0}}
.cap{{position:absolute;top:800px;width:740px;text-align:center;color:#fff;font-weight:700;font-size:52px;letter-spacing:.12em}}
.l{{left:173px}}.r{{right:173px}}
"""
    inner = f'<div class="cap l">{esc(v.get("left_caption", ""))}</div><div class="cap r">{esc(v.get("right_caption", ""))}</div>'
    return _doc("dark", inner, ctx, css)


def card_flash(v, ctx):
    return _doc("", "", ctx, "body{background:#fff}")


RENDERERS = {
    "title": card_title,
    "number": card_number,
    "bullets": card_bullets,
    "quote": card_quote,
    "person": card_person,
    "map": card_map,
    "bars": card_bars,
    "compare": card_compare,
    "timeline": card_timeline,
    "endcard": card_endcard,
    "label": card_label,
    "headline": card_headline,
    "panel": card_panel,
    "name": card_name,
    "chapter": card_chapter,
    "bignum": card_bignum,
    "link": card_link,
    "bg": card_bg,
    "pair": card_pair,
    "flash": card_flash,
}
OVERLAYS = ("headline", "panel", "name", "bignum", "link")   # 写真/動画の上に重ねる（1シーンに1つ）。label/callouts は併用可

REQUIRED = {
    "number": ["value", "label"],
    "bars": ["title", "items"],
    "bullets": ["title", "items"],
    "compare": ["left", "right"],
    "timeline": ["items"],
    "quote": ["text", "who"],
    "person": ["name", "role"],
    "map": ["pref"],
    "headline": ["text"],
    "panel": ["title", "items"],
    "name": ["name"],
    "bignum": ["value", "label"],
    "link": ["left", "right"],
}


def render(card_type: str, v: dict, ctx: dict) -> str:
    return RENDERERS[card_type](v, ctx)


def node_modules_rel(from_dir: str, project_root: str) -> str:
    return os.path.relpath(os.path.join(project_root, "node_modules"), from_dir)


# ---------------------------------------------------------------- thumbnail

def thumbnail_html(bg_rel: str, line1: str, line2: str, ctx: dict) -> str:
    """参考チャンネルの型：下部に2行の極太文字。1行目 黄→橙、2行目 水色→青のグラデーション、太い黒フチ。"""
    ctx = dict(ctx, size=(1280, 720))

    def size_for(s):
        return int(min(165, 1190 / max(len(s), 1)))   # 行が横幅いっぱいになる大きさ（参考チャンネルの型）

    def line(text, cls, grad):
        sz = size_for(text)
        return (f'<div class="ln" style="font-size:{sz}px"><span class="stroke">{esc(text)}</span>'
                f'<span class="fill" style="background-image:{grad}">{esc(text)}</span></div>')

    css = """
body{background:#000 url('%s') center/cover no-repeat}
.frame{padding:0 0 22px;justify-content:flex-end;align-items:center}
.ln{position:relative;font-family:'Dela Gothic One',sans-serif;line-height:1.06;letter-spacing:.01em;white-space:nowrap}
.ln span{display:block}
.stroke{color:#000;-webkit-text-stroke:22px #000;filter:drop-shadow(0 6px 4px rgba(0,0,0,.5))}
.fill{position:absolute;inset:0;color:transparent;-webkit-background-clip:text;background-clip:text}
""" % bg_rel
    inner = (line(line1, "l1", "linear-gradient(180deg,#fff7a8 0%,#ffd400 45%,#ff9500 100%)")
             + line(line2, "l2", "linear-gradient(180deg,#e9ffff 0%,#3fe0ff 45%,#0a8cff 100%)"))
    return _doc("", inner, dict(ctx, channel=""), css)


# ---------------------------------------------------------------- 「〇〇が消える!?」型（オーナーの公開版サムネで伸びた型）

GRAD_YELLOW = "linear-gradient(180deg,#fff7a8 0%,#ffd400 45%,#ff9500 100%)"
GRAD_CYAN = "linear-gradient(180deg,#ffffff 0%,#8ff3ff 40%,#19b6ff 100%)"
GRAD_WHITE = "linear-gradient(180deg,#ffffff 0%,#ffffff 60%,#dfe8f5 100%)"

_STACK_CSS = """
.ln{position:relative;font-family:'Dela Gothic One',sans-serif;line-height:1.08;letter-spacing:.01em;white-space:nowrap}
.ln span{display:block}
.ln .s1{color:#000;-webkit-text-stroke:var(--k1) #000;filter:drop-shadow(0 8px 6px rgba(0,0,0,.55))}
.ln .s2{position:absolute;inset:0;color:transparent;-webkit-text-stroke:var(--k2) var(--rim)}
.ln .f{position:absolute;inset:0;color:transparent;-webkit-background-clip:text;background-clip:text}
"""


def _fit_dela(text, width_px: int, max_px: int, min_px: int) -> int:
    """Dela Gothic One で1行に収まる大きさ。英数字も幅が広い（全角の約0.8）ので、_fit_px より控えめに見積もる。"""
    em = sum(0.8 if ord(c) < 0x2000 else 1.0 for c in str(text or "")) or 1
    return max(min_px, min(max_px, int(width_px / (em + 0.25))))


def _stack_line(text, px, grad, rim="#000", k1=None, k2=0, extra=""):
    """太い黒フチ（＋色のフチ）とグラデーションの塗りを重ねた1行。"""
    k1 = k1 or max(10, int(px * 0.16))
    return (f'<div class="ln" style="font-size:{px}px;--k1:{k1}px;--k2:{k2}px;--rim:{rim};{extra}">'
            f'<span class="s1">{esc(text)}</span><span class="s2">{esc(text)}</span>'
            f'<span class="f" style="background-image:{grad}">{esc(text)}</span></div>')


def thumbnail_kieru_html(bg_rel: str, th: dict, ctx: dict) -> str:
    """オーナーの公開版の型：左上に主語（白）、大きく「消える!?」（黄・赤フチ）、下に帯（場所/数字・水色）、右上に赤い札。
    th: {top, main, bottom, badge}"""
    ctx = dict(ctx, size=(1280, 720))
    top, main, bottom, badge = (th.get(k) or "" for k in ("top", "main", "bottom", "badge"))
    css = _STACK_CSS + """
body{background:#000 url('%s') center/cover no-repeat}
.frame{padding:0}
.shade{position:absolute;inset:0;background:linear-gradient(90deg,rgba(0,0,0,.42) 0%%,rgba(0,0,0,.12) 48%%,transparent 70%%)}
.tl{position:absolute;left:34px;top:26px;display:flex;flex-direction:column;align-items:flex-start;gap:0}
.bot{position:absolute;left:0;right:0;bottom:0;height:150px;display:flex;align-items:center;justify-content:center;
  background:linear-gradient(180deg,rgba(4,24,64,.0) 0%%,rgba(4,24,64,.82) 28%%,rgba(4,24,64,.92) 100%%)}
.badge{position:absolute;right:26px;top:24px;transform:rotate(-4deg);background:#e60012;color:#fff;
  font-family:'Dela Gothic One',sans-serif;padding:10px 26px 14px;border:5px solid #fff;border-radius:10px;
  box-shadow:0 8px 14px rgba(0,0,0,.45);white-space:nowrap}
""" % bg_rel
    parts = ['<div class="shade"></div><div class="tl">']
    if top:
        parts.append(_stack_line(top, _fit_dela(top, 700 if badge else 1080, 112, 60), GRAD_WHITE))
    if main:
        parts.append(_stack_line(main, _fit_dela(main, 1000, 236, 110), GRAD_YELLOW, rim="#d4001a",
                                 k1=44, k2=18, extra="margin-top:-6px"))
    parts.append("</div>")
    if bottom:
        parts.append(f'<div class="bot">{_stack_line(bottom, _fit_dela(bottom, 1180, 104, 52), GRAD_CYAN, rim="#0b2a66", k1=20, k2=8)}</div>')
    if badge:
        parts.append(f'<div class="badge" style="font-size:{_fit_dela(badge, 400, 60, 36)}px">{esc(badge)}</div>')
    return _doc("", "".join(parts), dict(ctx, channel=""), css)


# ---------------------------------------------------------------- ショート（縦 1080×1920）

SHORT_SIZE = (1080, 1920)
SHORT_VIDEO_Y = 660          # 横長の本編（1080×608）を置く位置
SHORT_CAPTION_Y = 1300       # 字幕の上端。右側の「高評価・コメント」ボタンを避けて少し左寄せ


def short_band_html(band: list, ctx: dict) -> str:
    """上の帯（3行：主語 白 / 主役 黄 / 場所・数字 水色）と、本編の枠の金の線。背景は透明。"""
    ctx = dict(ctx, size=SHORT_SIZE)
    band = (list(band) + ["", "", ""])[:3]
    vy, vh = SHORT_VIDEO_Y, 608
    css = _STACK_CSS + f"""
.frame{{padding:0}}
.shade{{position:absolute;left:0;right:0;top:0;height:{vy}px;background:linear-gradient(180deg,rgba(0,0,0,.55),rgba(0,0,0,.25) 85%,transparent)}}
.band{{position:absolute;left:0;right:0;top:150px;height:{vy - 170}px;display:flex;flex-direction:column;align-items:center;justify-content:center}}
.rule{{position:absolute;left:0;right:0;height:6px;background:{THEME['gold']}}}
"""
    rows = []
    if band[0]:
        rows.append(_stack_line(band[0], _fit_dela(band[0], 980, 104, 56), GRAD_WHITE))
    if band[1]:
        rows.append(_stack_line(band[1], _fit_dela(band[1], 1000, 200, 90), GRAD_YELLOW, rim="#d4001a", k1=38, k2=15))
    if band[2]:
        rows.append(_stack_line(band[2], _fit_dela(band[2], 980, 88, 46), GRAD_CYAN, rim="#0b2a66", k1=18, k2=7))
    inner = (f'<div class="shade"></div><div class="band">{"".join(rows)}</div>'
             f'<div class="rule" style="top:{vy - 6}px"></div><div class="rule" style="top:{vy + vh}px"></div>')
    return _doc("", inner, ctx, css, transparent=True)


_NUM_RE = re.compile(r"(約?[0-9０-９][0-9０-９,，.．]*(?:万|億|兆)?(?:パーセント|%|キロ|トン|メートル|センチ|リットル|立方メートル|倍|台|人|年|か月|日|時間|分|秒|円|ドル|ユーロ|件|か所|号機)?)")


def short_caption_html(text: str, ctx: dict) -> str:
    """字幕1枚（白・太い黒フチ、数字は黄色）。背景は透明。"""
    ctx = dict(ctx, size=SHORT_SIZE)
    t = esc(text)
    t = _NUM_RE.sub(lambda m: f'<b class="n">{m.group(1)}</b>', t)
    css = f"""
.frame{{padding:0}}
.cap{{position:absolute;left:80px;width:860px;top:{SHORT_CAPTION_Y}px;text-align:center;font-weight:900;font-size:66px;
  line-height:1.34;letter-spacing:.02em;text-wrap:balance;line-break:strict;word-break:auto-phrase}}
.cap .k{{color:#000;-webkit-text-stroke:16px #000;filter:drop-shadow(0 5px 4px rgba(0,0,0,.6))}}
.cap .w{{position:absolute;inset:0;color:#fff}}
.cap .w .n{{color:#ffd400}}
.cap b{{font-weight:900}}
"""
    plain = esc(text)
    inner = f'<div class="cap"><div class="k">{plain}</div><div class="w">{t}</div></div>'
    return _doc("", inner, ctx, css, transparent=True)


def short_end_html(question: str, ctx: dict) -> str:
    """最後の1〜2秒に出す「続きは本編で」。背景は透明（字幕の位置に重ねる）。"""
    ctx = dict(ctx, size=SHORT_SIZE)
    css = _STACK_CSS + f"""
.frame{{padding:0}}
.dim{{position:absolute;left:0;right:0;top:{SHORT_CAPTION_Y - 40}px;height:420px;background:linear-gradient(180deg,transparent,rgba(0,0,0,.55) 20%,rgba(0,0,0,.55) 80%,transparent)}}
.end{{position:absolute;left:60px;width:900px;top:{SHORT_CAPTION_Y - 10}px;display:flex;flex-direction:column;align-items:center;gap:14px}}
.sub{{font-weight:900;font-size:50px;color:#fff;-webkit-text-stroke:0;text-shadow:0 0 10px #000,0 4px 6px #000}}
"""
    rows = []
    if question:
        rows.append(_stack_line(question, _fit_dela(question, 880, 92, 52), GRAD_WHITE))
    rows.append(_stack_line("続きは本編で", 104, GRAD_YELLOW, rim="#d4001a", k1=26, k2=10))
    rows.append('<div class="sub">▼ 下の動画リンクから</div>')
    inner = f'<div class="dim"></div><div class="end">{"".join(rows)}</div>'
    return _doc("", inner, ctx, css, transparent=True)

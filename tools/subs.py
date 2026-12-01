"""字幕：台本の表示文と ElevenLabs の文字タイミングから、焼き込み用の ASS と YouTube 用の SRT を作る。

- 表示は台本の書き方（[[表記|よみ]] の表記、数字は算用数字）。時刻は読み上げた文字のタイミング。
- 表示文と読み上げ文を「、。！？」で区切ると、区切りの数は同じになる（読み辞書や日付のかな化は句読点を変えない）。
  区切りごとに読み上げ側の文字位置へ対応させ、その文字の開始・終了時刻を使う。数が合わないときは字数の比で割り振る。
- 1枚の字幕は1行（max_line 字）。長い句は max_cue 字を目安に分ける（それでも長いときだけ2行）。文末（。！？）では必ず区切る。
"""
from __future__ import annotations

import re
from pathlib import Path

SPLIT_RE = re.compile(r"[^、。！？]*[、。！？]+[」』）]*|[^、。！？]+$")   # 閉じかっこは前の句に付ける
END = "。！？"
HIRA = re.compile(r"[ぁ-ゖ]")
NO_START = set("、。！？」』）)ー〜ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮ・％%")
NO_END = set("「『（(")
PARTICLE = set("はがをにでともへやの")
ALNUM = re.compile(r"[0-9A-Za-z０-９,.．，]")


def _tokens(text: str) -> list[str]:
    return [t for t in SPLIT_RE.findall(text) if t]


def _break_score(s: str, i: int) -> float | None:
    """s を i の前で折り返すときの良さ（大きいほど良い）。折り返せないなら None。"""
    a, b = s[i - 1], s[i]
    if a == " " or b == " ":
        return 2.5          # 英字の語の切れ目
    if b in NO_START or a in NO_END:
        return None
    if ALNUM.match(a) and (ALNUM.match(b) or not b.isascii()):
        return None         # 数字・英字の途中や、数字と単位（2026年・3,500億円）の間では切らない
    if a == "、":
        return 3.0
    if a in PARTICLE and not HIRA.match(b):
        return 2.0 if a != "の" else 1.4   # 助詞の後ろで、次が漢字やカタカナ（「AのB」は少し下げる）
    if HIRA.match(a) and not HIRA.match(b):
        return 0.8          # 送りがなの後ろ（「ずれ込む」の途中などで切れやすいので控えめ）
    if HIRA.match(b):
        return 0.1          # 漢字・カタカナと、続く送りがな・助詞（「過去／のもの」）や、ひらがなの途中
    return 1.0


def best_break(s: str, lo: int, hi: int) -> int:
    """s[lo:hi] の範囲で、真ん中に近くて自然な折り返し位置（s の添字）を返す。"""
    mid = (lo + hi) / 2
    best, best_v = None, -1e9
    for i in range(max(lo + 1, 1), min(hi, len(s))):
        sc = _break_score(s, i)
        if sc is None:
            continue
        v = sc * 6 - abs(i - mid) * 0.5
        if v > best_v:
            best, best_v = i, v
    return best if best is not None else int(mid)


def _wrap(text: str, max_line: int) -> str:
    """2行までに折り返す（ASS の改行 \\N）。"""
    if len(text) <= max_line:
        return text
    i = best_break(text, max(1, len(text) - max_line), min(len(text) - 1, max_line))
    return text[:i].rstrip("、 ") + "\\N" + text[i:].lstrip()


def _strip(t: str) -> str:
    return t.strip().rstrip("、。").strip()


def scene_units(disp: str, spk: str, base: int) -> list[tuple[str, int, int]]:
    """1シーンを（表示の句, 読み上げの開始位置, 終了位置）に分ける。位置は章の読み上げ文の添字。"""
    dt, pt = _tokens(disp), _tokens(spk)
    if len(dt) != len(pt) or not dt:
        dt, pt = [disp], [spk]
    out, pos = [], base
    for d, p in zip(dt, pt):
        out.append((d, pos, pos + len(p)))
        pos += len(p)
    return out


def split_unit(d: str, a: int, b: int, max_cue: int) -> list[tuple[str, int, int]]:
    """長すぎる句を、自然な位置で max_cue 字以下に分ける。読み上げ側の位置は字数の比で割り振る。"""
    if len(d) <= max_cue:
        return [(d, a, b)]
    n = -(-len(d) // max_cue)
    cuts, start = [], 0
    for k in range(1, n):
        target = round(len(d) * k / n)
        i = best_break(d, max(start + 1, target - 6), min(len(d) - 1, target + 6))
        cuts.append(i)
        start = i
    pieces, prev = [], 0
    for c in cuts + [len(d)]:
        pieces.append((prev, c))
        prev = c
    out = []
    for s, e in pieces:
        pa = a + round((b - a) * s / len(d))
        pb = a + round((b - a) * e / len(d))
        out.append((d[s:e], pa, max(pa + 1, pb)))
    return out


def chapter_cues(scenes: list[dict], displayed, align: dict, offset: float,
                 max_line: int = 24, max_cue: int = 40) -> list[dict]:
    """章ひとつ分の字幕（開始秒・終了秒は動画の先頭から）。"""
    chars = align.get("characters") or []
    st = align.get("character_start_times_seconds") or []
    en = align.get("character_end_times_seconds") or []
    text = "".join(s["spoken"] for s in scenes)
    scale = 1.0 if "".join(chars) == text else len(chars) / max(len(text), 1)

    def t_at(i: int, end=False) -> float:
        j = min(max(int(round(i * scale)), 0), len(chars) - 1)
        return (en[j] if end else st[j]) + offset

    units, base = [], 0
    for s in scenes:
        units += scene_units(displayed(s["text"]), s["spoken"], base)
        base += len(s["spoken"])
    # 句をつないで1枚にする（文末では切る）。長い句は分ける
    cues, cur = [], None
    for d, a, b in units:
        for d2, a2, b2 in split_unit(d, a, b, max_cue):
            if cur and not cur["d"].rstrip().endswith(tuple(END)) and len(_strip(cur["d"] + d2)) <= max_line:
                cur["d"] += d2
                cur["b"] = b2
            else:
                if cur:
                    cues.append(cur)
                cur = {"d": d2, "a": a2, "b": b2}
    if cur:
        cues.append(cur)
    out = []
    for c in cues:
        txt = _strip(c["d"])
        if not txt:
            continue
        out.append({"start": t_at(c["a"]), "end": t_at(c["b"] - 1, end=True), "text": _wrap(txt, max_line)})
    return out


def finish(cues: list[dict], min_dur=0.8, hold=0.25, bridge=0.6) -> list[dict]:
    """短すぎる字幕を延ばし、少しの切れ目はつないで点滅を防ぐ。"""
    cues = sorted(cues, key=lambda c: c["start"])
    for i, c in enumerate(cues):
        nxt = cues[i + 1]["start"] if i + 1 < len(cues) else None
        end = max(c["end"] + hold, c["start"] + min_dur)
        if nxt is not None:
            if nxt - c["end"] <= bridge:
                end = nxt
            end = min(end, nxt)
        c["end"] = max(end, c["start"] + 0.2)
    return cues


def _ts_srt(t: float) -> str:
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms % 3600000 // 60000:02d}:{ms % 60000 // 1000:02d},{ms % 1000:03d}"


def _ts_ass(t: float) -> str:
    cs = int(round(t * 100))
    return f"{cs // 360000}:{cs % 360000 // 6000:02d}:{cs % 6000 // 100:02d}.{cs % 100:02d}"


def write_srt(cues: list[dict], path: Path):
    lines = []
    for i, c in enumerate(cues, 1):
        lines += [str(i), f"{_ts_srt(c['start'])} --> {_ts_srt(c['end'])}", c["text"].replace("\\N", "\n"), ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_ass(cues: list[dict], path: Path, style: dict, size=(1920, 1080)):
    w, h = size
    font = style.get("font", "Noto Sans JP")
    fs = int(style.get("size", 54))
    outline = style.get("outline", 4)
    shadow = style.get("shadow", 1)
    mv = int(style.get("margin_bottom", 40))
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,{font},{fs},&H00FFFFFF,&H00FFFFFF,&H00141414,&H96000000,-1,0,0,0,100,100,1,0,1,{outline},{shadow},2,160,160,{mv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows = [f"Dialogue: 0,{_ts_ass(c['start'])},{_ts_ass(c['end'])},Sub,,0,0,0,,{c['text']}" for c in cues]
    path.write_text(head + "\n".join(rows) + "\n", encoding="utf-8")

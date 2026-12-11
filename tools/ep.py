#!/usr/bin/env python3
"""ep.py — 1本の動画を episode.yaml から Hypit で組み立てるコマンド。

    python3 tools/ep.py new <slug> [--title T]       回のフォルダを作る
    python3 tools/ep.py scriptstats <slug>           script.md の字数と推定尺
    python3 tools/ep.py scriptcheck <slug>           script.md が参考チャンネルの骨組みとコメントの仕掛けを満たすか検査
    python3 tools/ep.py lint <slug>                  episode.yaml を検査（字数・尺・必須項目）
    python3 tools/ep.py animatic <slug> [--fast] [--range A:B]
                                                     無料のビデオコンテ（仮音声・仮画像）をローカルで書き出す
    python3 tools/ep.py gen <slug> voice|images|sources|thumb|all [--yes]
                                                     ElevenLabs（音声）・OpenAI（写真）・提携/公式の映像と写真・Pexels で素材を用意
    python3 tools/ep.py footage <url>                映像を取得してカット一覧（時刻つきコンタクトシート）を作る
    python3 tools/ep.py ytsearch "<検索語>"          YouTube で素材候補（公式・報道）を探す（ダウンロードしない）
    python3 tools/ep.py stocksearch "<英語の検索語>"  Pexels と Pixabay の候補を番号つきで一覧（stock・provider・pick を決める）
    python3 tools/ep.py pressphotos <slug>           facts.md の出典ページ（公式・報道）から写真を集めて一覧と台帳を作る
    python3 tools/ep.py commons "<検索語>"           Wikimedia Commons の自由ライセンスの写真・映像を一覧（作者・ライセンスつき）
    python3 tools/ep.py build <slug> voice|images|final|preview|thumb [--yes] [--range A:B]
                                                     コンパイル→check→plan→（有料なら承認確認）→Build投入
    python3 tools/ep.py wait <slug> [build-id]       Build完了まで待ち、成果物を記録（voice後は実測、final後は書き出し）
    python3 tools/ep.py record <slug> <build-id>     完了済みBuildの成果物を手動で記録
    python3 tools/ep.py pricing <slug> <stage>       有料リクエストの料金資料を表示
    python3 tools/ep.py contact <slug>               生成画像のコンタクトシート（review/contact-*.jpg）
    python3 tools/ep.py thumbnail <slug>             サムネイル（youtube/thumbnail.png）を合成
    python3 tools/ep.py thumbai <slug> [--only a,b]  文字まで入った AI 一枚絵のサムネ（meta の thumbnail_ai。有料・--yes）と ChatGPT 用プロンプト
    python3 tools/ep.py youtube <slug>               概要欄（チャプター入り）・タグ・字幕用テキストを書き出す
    python3 tools/ep.py shorts <slug> [--only ID]    youtube/shorts.yaml の区間から縦のショート（output/shorts/）と投稿文
                                  [--plan]       素材が無い回は区間と投稿文だけ（YouTube の「ショートを作成」用）
    python3 tools/ep.py qa <slug>                    完成動画の検査（尺・音量・黒画面・コマ一覧）
    python3 tools/ep.py render <slug> [--minutes 4]   本編を章の切れ目で区切って書き出し→つなぐ→字幕・音量（止まっても続きから）
    python3 tools/ep.py subs <slug> [--burn]         字幕（ASS・SRT）を作る。--burn で書き出し済みの本編に焼き込み直す（再レンダリング不要）
    python3 tools/ep.py status <slug>                この回の進捗
    python3 tools/ep.py voices [--all]               ElevenLabs の声の一覧と日本語の声の試聴ファイル（無料）
    python3 tools/ep.py voice-design [--n 3] [--yes] （HypiHub）ナレーターの声の候補をつくる（有料）
    python3 tools/ep.py voice-accept <file>          候補を channel/voice/narrator.wav として採用

episode.yaml の書き方は channel/style/storyboard-guide.md。
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import urllib.parse
import math
import os
import re
import shutil
import subprocess
import tempfile
import sys
import textwrap
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import cards  # noqa: E402
import gen  # noqa: E402

HYPIT = ["npm", "exec", "--no", "--", "hypit"]
PHOTO = "photo"
VIDEO = "video"
CARD_TYPES = set(cards.RENDERERS) - {"label", "endcard", "chapter", "bg", "pair", "flash", *cards.OVERLAYS}
FRAME_KINDS = ("blur", "grid", "cork", "dark")
MOTIONS = ["push-in", "pan-left", "pull-out", "pan-right"]
READING_RE = re.compile(r"\[\[([^\[\]|]+)\|([^\[\]]+)\]\]")
FACTREF_RE = re.compile(r"〔[^〕]*〕")
IMAGE_MODELS = {
    "nano-banana-2": ("nano", "@hypit/nano-banana@1", "Image"),
    "nano-banana-pro": ("nano", "@hypit/nano-banana@1", "ProImage"),
    "gpt-image-2": ("gpt", "@hypit/gpt-image@1", "Image"),
    "seedream-5-lite": ("seedream", "@hypit/seedream@1", "TextImage"),
}


# ------------------------------------------------------------------ utilities

class EpError(Exception):
    pass


def h8(*parts) -> str:
    return hashlib.sha1("\x1f".join(str(p) for p in parts).encode()).hexdigest()[:8]


def file_sha(path: Path) -> str:
    if not path.exists():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def rel(path: Path, start: Path) -> str:
    return os.path.relpath(path, start).replace(os.sep, "/")


def run(cmd, check=True, capture=False, cwd=ROOT, timeout=None):
    if capture:
        p = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, timeout=timeout)
    else:
        p = subprocess.run(cmd, cwd=cwd, text=True, timeout=timeout)
    if check and p.returncode != 0:
        out = (p.stdout or "") + (p.stderr or "") if capture else ""
        raise EpError(f"command failed ({p.returncode}): {' '.join(cmd)}\n{out[-3000:]}")
    return p


def hypit_json(args, check=True, timeout=None):
    p = run(HYPIT + args + ["--json"], check=False, capture=True, timeout=timeout)
    try:
        data = json.loads(p.stdout) if p.stdout.strip() else {}
    except json.JSONDecodeError:
        data = {}
    if check and p.returncode != 0 and not data:
        raise EpError(f"hypit {' '.join(args)} failed:\n{(p.stdout + p.stderr)[-3000:]}")
    return data, p


def load_config() -> dict:
    return yaml.safe_load((ROOT / "channel/config.yaml").read_text(encoding="utf-8"))


def ep_dir(slug: str) -> Path:
    d = ROOT / "productions" / slug
    return d


def load_episode(slug: str) -> dict:
    p = ep_dir(slug) / "episode.yaml"
    if not p.exists():
        raise EpError(f"{p} がありません。/yt-storyboard で作成してください。")
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def load_state(slug: str) -> dict:
    p = ep_dir(slug) / "state.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {"outputs": {}, "builds": [], "durations": {}}


def save_state(slug: str, state: dict):
    p = ep_dir(slug) / "state.json"
    p.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


# ------------------------------------------------------------------ text

CJK = r"\u3000-\u303f\u3040-\u30ff\u3400-\u9fff\uff00-\uffef"


def clean(text: str) -> str:
    """事実ID〔F01〕を除き、改行と、日本語の文字に隣接する空白を取り除く（YAML の折り返し対策）。"""
    text = FACTREF_RE.sub("", str(text or ""))
    text = re.sub(r"\s*\n\s*", "", text)
    text = re.sub(rf"(?<=[{CJK}])\s+|\s+(?=[{CJK}])", "", text)
    return text.strip()


_DIGIT = ["", "いち", "に", "さん", "よん", "ご", "ろく", "なな", "はち", "きゅう"]
_HUNDRED = {1: "ひゃく", 3: "さんびゃく", 6: "ろっぴゃく", 8: "はっぴゃく"}
_THOUSAND = {1: "せん", 3: "さんぜん", 8: "はっせん"}
_MONTH = {1: "いちがつ", 2: "にがつ", 3: "さんがつ", 4: "しがつ", 5: "ごがつ", 6: "ろくがつ", 7: "しちがつ", 8: "はちがつ",
          9: "くがつ", 10: "じゅうがつ", 11: "じゅういちがつ", 12: "じゅうにがつ"}
_DAY = {1: "ついたち", 2: "ふつか", 3: "みっか", 4: "よっか", 5: "いつか", 6: "むいか", 7: "なのか", 8: "ようか", 9: "ここのか",
        10: "とおか", 14: "じゅうよっか", 20: "はつか", 24: "にじゅうよっか"}


def kana_number(n: int) -> str:
    """0〜9999 の数を読みのひらがなにする（さんびゃく・ろっぴゃく・はっせん などの音の変化つき）。"""
    if n == 0:
        return "ぜろ"
    th, hu, te, on = n // 1000, n // 100 % 10, n // 10 % 10, n % 10
    out = _THOUSAND.get(th, _DIGIT[th] + "せん") if th else ""
    out += _HUNDRED.get(hu, _DIGIT[hu] + "ひゃく") if hu else ""
    out += ("" if te == 1 else _DIGIT[te]) + "じゅう" if te else ""
    return out + _DIGIT[on]


def _day_kana(d: int) -> str:
    if d in _DAY:
        return _DAY[d]
    unit = {4: "よっか", 7: "しち", 9: "く"}.get(d % 10, _DIGIT[d % 10])
    return ("" if d // 10 == 1 else _DIGIT[d // 10]) + "じゅう" + unit + ("" if d % 10 == 4 else "にち")


def kana_dates(text: str) -> str:
    """年・月・日を読みのひらがなにする（合成音声が「4日」を「よんにち」、「1901年」を数字の羅列で読むのを防ぐ）。"""
    text = re.sub(r"(?<![\d,])(\d{4})年(度)?", lambda m: kana_number(int(m.group(1))) + ("ねんど" if m.group(2) else "ねん"), text)
    text = re.sub(r"(?<![\d,])(1[0-2]|[1-9])月(?:([1-9]|[12]\d|3[01])日)?",
                  lambda m: _MONTH[int(m.group(1))] + (_day_kana(int(m.group(2))) if m.group(2) else ""), text)
    return text


_LEXICON: dict | None = None


def lexicon() -> dict:
    """channel/readings.yaml（表記: よみ）。台本で [[表記|よみ]] を付け忘れても、ここにある語は必ずこの読みで読み上げる。"""
    global _LEXICON
    if _LEXICON is None:
        p = ROOT / "channel" / "readings.yaml"
        _LEXICON = {str(k): str(v) for k, v in (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).items()} if p.exists() else {}
    return _LEXICON


def spoken(text: str, dates: bool = True) -> str:
    """読み上げる文。[[表記|よみ]] と読み辞書を当て、dates=True なら年月日もひらがなにする。
    字数の検査（scriptcheck / scriptstats）は参考チャンネルの字幕と同じ数え方にするため dates=False で数える。"""
    lex = lexicon()
    conv = kana_dates if dates else (lambda t: t)
    if not lex:
        return conv(READING_RE.sub(lambda m: m.group(2), clean(text)))
    words = "|".join(re.escape(w) for w in sorted(lex, key=len, reverse=True))
    pat = re.compile(READING_RE.pattern + "|" + words)
    return conv(pat.sub(lambda m: m.group(2) if m.group(1) is not None else lex[m.group(0)], clean(text)))


def displayed(text: str) -> str:
    return READING_RE.sub(lambda m: m.group(1), clean(text))


KANJI_RE = re.compile(r"[\u3400-\u9fff\uf900-\ufaff々〆〇ヵヶ]+")


def load_yomi(path: Path) -> dict:
    """回の読み表 research/yomi.yaml（表記: よみ）。読みが空の行は未記入として扱わない。"""
    if not path.exists():
        return {}
    d = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return {str(k): str(v) for k, v in d.items() if v not in (None, "")}


def yomi_pattern(table: dict):
    """長い表記から先に当てる。数字で始まる表記は数字の途中（21本 の 1本 など）では当てない。"""
    if not table:
        return None
    alts = [("(?<![0-9,.])" if k[0].isdigit() else "") + re.escape(k) for k in sorted(table, key=len, reverse=True)]
    return re.compile("|".join(alts))


def apply_yomi(text: str, table: dict, pat=None) -> str:
    """読み上げ文の漢字を読み表でかなに開く（ElevenLabs が漢字を中国語読みにするのを防ぐ。字幕は漢字のまま）。"""
    pat = pat or yomi_pattern(table)
    return pat.sub(lambda m: table[m.group(0)], text) if pat else text


def _esc_script(s: str, dual=False) -> str:
    s = s.replace("\\", "\\\\")
    for ch in "@<{}|" + (">" if dual else ""):
        s = s.replace(ch, "\\" + ch)
    return s


def script_prose(text: str) -> str:
    """episode の文を Hypit Script の本文に変換する（[[表記|よみ]] → <表記|よみ>）。"""
    t = clean(text)
    out, pos = [], 0
    for m in READING_RE.finditer(t):
        out.append(_esc_script(t[pos:m.start()]))
        out.append("<" + _esc_script(m.group(1), True) + "|" + _esc_script(m.group(2), True) + ">")
        pos = m.end()
    out.append(_esc_script(t[pos:]))
    return "".join(out).replace("&", "＆")


def xml_attr(s: str) -> str:
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;").replace("'", "&apos;"))


def prompt_text(s: str) -> str:
    # text:Value 本文。テンプレート記法と XML を壊す文字を除く
    s = re.sub(r"[{}<>&]", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# ------------------------------------------------------------------ model of an episode

class Episode:
    """episode.yaml を読み、シーン・章・画像・カードの一覧と、それぞれの安定ID（内容のハッシュ）を作る。"""

    def __init__(self, slug: str, cfg: dict, dryrun=False):
        self.slug = slug
        self.cfg = cfg
        self.dir = ep_dir(slug)
        self.data = load_episode(slug)
        # 読み表（research/yomi.yaml）で漢字をかなに開くのは voice.elevenlabs.kana が true のときだけ
        kana = cfg["voice"].get("provider") == "elevenlabs" and bool((cfg["voice"].get("elevenlabs") or {}).get("kana"))
        self.yomi = load_yomi(self.dir / "research" / "yomi.yaml") if kana else {}
        self.yomi_re = yomi_pattern(self.yomi)
        self.dryrun = dryrun
        sc = subtitle_cfg(cfg)
        cards.SAFE_BOTTOM = int(sc["safe_bottom"]) if sc["enabled"] else 0   # 字幕の帯の分、カードの下端を上げる
        v = cfg["video"]
        self.fps = int(v["fps"])
        self.xfade = int(v["crossfade_frames"])
        self.gap = float(v["chapter_gap_seconds"])
        self.outro = float(v["outro_seconds"])
        self.cps = float(v["chars_per_second"])
        vc = cfg["voice"]
        self.voice_provider = vc.get("provider", "hypihub")
        self.voice_ref = ROOT / vc["reference"]
        self.voice_sha = file_sha(self.voice_ref)
        self.clone_model = vc.get("clone_model", "fish")
        if self.voice_provider == "elevenlabs":
            el = vc["elevenlabs"]
            self.voice_key = ("eleven", el["voice_id"], el["model_id"], el.get("output_format", ""),
                              json.dumps(el.get("settings") or {}, sort_keys=True))
            if el.get("language_code"):
                self.voice_key += (el["language_code"],)
        else:
            self.voice_key = (self.clone_model, self.voice_sha)
        im = cfg["images"]
        self.image_provider = im.get("provider", "hypihub")
        self.image_model = im["model"]
        if self.image_provider == "openai":
            oi = im["openai"]
            self.image_key = ("openai", oi["model"], oi["size"], oi["quality"])
        else:
            if self.image_model not in IMAGE_MODELS:
                raise EpError(f"images.model={self.image_model} は未対応です: {list(IMAGE_MODELS)}")
            self.image_key = (self.image_model, im.get("resolution", "2K"))
        self.image_res = im.get("resolution", "2K")
        self.prefix = re.sub(r"\s+", " ", im.get("style_prefix", "")).strip()
        self.suffix = re.sub(r"\s+", " ", im.get("suffix", "")).strip()
        self.channel = cfg["channel"]["name"]
        self._build()

    def _build(self):
        chapters = self.data.get("chapters") or []
        if not chapters:
            raise EpError("chapters がありません")
        self.chapters = []
        self.scenes = []
        self.uses_map = False
        self.flash_card = None
        self.sources = {}      # 提携・公式の素材の台帳（url#区間 -> 情報）
        self.images = {}   # id -> prompt
        self.videos = {}   # id -> {"stock": query} | {"src": path} | {"source": {...}}
        self.src_images = {}   # id -> source（提携・公式の写真）
        self.cards = {}    # id -> (type, params, ctx)
        seen_vo = {}
        n = 0
        for ci, ch in enumerate(chapters, start=1):
            seg = f"ch{ci:02d}"
            title = ch.get("title")
            scenes = ch.get("scenes") or []
            if not scenes:
                raise EpError(f"{seg}: scenes がありません")
            ch_scenes = []
            for sc in scenes:
                n += 1
                sid = f"s{n:03d}"
                text = sc.get("text") or ""
                if not spoken(text):
                    raise EpError(f"{sid}: text が空です")
                vis = dict(sc.get("visual") or {})
                vtype = vis.get("type", PHOTO)
                chapter_over = None
                no_stock = not any(gen.has_key(k) for k in gen.STOCK_KEYS.values())
                if vtype == "title" and any(vis.get(k) for k in ("prompt", "stock", "src")):
                    # 章タイトルを実写/写真の上に重ねる（参考チャンネルの型）
                    chapter_over = vis.get("title") or title or ""
                    vtype = PHOTO if (vis.get("prompt") and (no_stock or not vis.get("stock"))) else VIDEO
                if vtype == VIDEO and vis.get("stock") and not vis.get("src") and not vis.get("source") and no_stock and vis.get("prompt"):
                    vtype = PHOTO          # 無料素材のキーが無いときは prompt の写真で代用（キーを入れれば実写になる）
                scene = {"id": sid, "chapter": seg, "text": text, "visual": vis, "type": vtype,
                         "spoken": apply_yomi(spoken(text), self.yomi, self.yomi_re), "index": n - 1,
                         "flash": (sc.get("transition") or vis.get("transition")) == "flash"}
                if vtype == PHOTO:
                    if vis.get("reuse"):
                        scene["image_ref"] = vis["reuse"]
                    elif vis.get("source"):
                        src = self._source(sid, vis["source"], "image")
                        # 同じ PDF の別ページ・別の切り抜きは別の写真として扱う
                        iid = "img-" + h8("source", src["url"], *[str(src[k]) for k in ("page", "image", "crop") if src.get(k) is not None])
                        self.src_images[iid] = src
                        scene["image"] = iid
                    else:
                        if not vis.get("prompt"):
                            raise EpError(f"{sid}: photo には prompt（AI写真）か source（提携・公式の写真）が必要です")
                        full = prompt_text(" ".join([self.prefix, vis["prompt"], self.suffix]))
                        iid = "img-" + h8(*self.image_key, full)
                        self.images[iid] = full
                        scene["image"] = iid
                    self._frame(scene, vis)
                    self._overlay(scene, vis)
                elif vtype == VIDEO:
                    if vis.get("source"):
                        src = self._source(sid, vis["source"], "video")
                        vid = "vid-" + h8("source", src["url"], src.get("start", 0), src.get("end"))
                        self.videos.setdefault(vid, {"source": src})
                    elif vis.get("src"):
                        vid = "vid-" + h8("src", vis["src"])
                        self.videos.setdefault(vid, {"src": vis["src"]})
                    elif vis.get("stock"):
                        prov = vis.get("provider", "pexels")
                        if prov not in gen.STOCK_KEYS:
                            raise EpError(f"{sid}: provider は {' / '.join(gen.STOCK_KEYS)} のどれか")
                        vid = "vid-" + h8(prov, vis["stock"].strip().lower(), vis.get("pick", 0))
                        self.videos.setdefault(vid, {"stock": vis["stock"].strip(), "pick": int(vis.get("pick", 0)), "provider": prov})
                    else:
                        raise EpError(f"{sid}: video には source（提携・公式の映像）か stock（無料素材の検索語）か src（ファイル）が必要です")
                    scene["video"] = vid
                    scene["video_start"] = float(vis.get("start", 0))
                    self._frame(scene, vis)
                    self._overlay(scene, vis)
                elif vtype == "pair":
                    ids = []
                    for side in ("left", "right"):
                        d = vis.get(side) or {}
                        if not d.get("prompt"):
                            raise EpError(f"{sid}: pair の {side} には prompt が必要です")
                        full = prompt_text(" ".join([self.prefix, d["prompt"], self.suffix]))
                        iid = "img-" + h8(*self.image_key, full)
                        self.images[iid] = full
                        ids.append(iid)
                    scene["pair"] = ids
                    scene["card"] = self._card("pair", {"left_caption": (vis.get("left") or {}).get("caption", ""),
                                                        "right_caption": (vis.get("right") or {}).get("caption", "")})
                elif vtype in CARD_TYPES:
                    params = {k: v for k, v in vis.items() if k not in ("type", "motion")}
                    if vtype == "title":
                        params.setdefault("title", title or "")
                    if vtype == "map":
                        prefs = params["pref"] if isinstance(params.get("pref"), list) else [params.get("pref")]
                        try:
                            [cards.pref_id(x) for x in prefs]
                        except ValueError as e:
                            raise EpError(f"{sid}: {e}")
                        self.uses_map = True
                    for req in cards.REQUIRED.get(vtype, []):
                        if req not in params:
                            raise EpError(f"{sid}: {vtype} には {req} が必要です")
                    scene["card"] = self._card(vtype, params)
                else:
                    raise EpError(f"{sid}: 未知の visual.type={vtype}")
                if chapter_over is not None:
                    if scene.get("overlay"):
                        raise EpError(f"{sid}: 背景つきの章タイトルには重ね文字を併用できません")
                    scene["overlay"] = self._card("chapter", {"title": chapter_over})
                    scene["overlay_kind"] = "chapter"
                if vtype in (PHOTO, VIDEO) and (vis.get("label") or vis.get("callouts")):
                    scene["label"] = self._card("label", {"text": vis.get("label", ""), "callouts": vis.get("callouts") or []})
                if scene["flash"]:
                    self.flash_card = self._card("flash", {})
                ch_scenes.append(scene)
                self.scenes.append(scene)
            speech = "".join(s["spoken"] for s in ch_scenes)
            vo = "vo-" + h8(*self.voice_key, speech)
            if vo in seen_vo:
                raise EpError(f"{seg} と {seen_vo[vo]} の文面が同一です")
            seen_vo[vo] = seg
            self.chapters.append({
                "seg": seg, "index": ci, "title": title, "scenes": ch_scenes, "speech": speech,
                "vo": vo, "vom": "vom-" + vo[3:], "al": "al-" + h8(vo, seg),
            })
        # reuse 参照の解決
        by_id = {s["id"]: s for s in self.scenes}
        for s in self.scenes:
            if "image_ref" in s:
                ref = by_id.get(s["image_ref"])
                if not ref or "image" not in ref:
                    raise EpError(f"{s['id']}: reuse={s['image_ref']} は photo のシーンを指していません")
                s["image"] = ref["image"]
        nxt = (self.data.get("next") or {}).get("title") if isinstance(self.data.get("next"), dict) else self.data.get("next")
        self.endcard = self._card("endcard", {"next": nxt or ""})

    def _source(self, sid, src, kind):
        if isinstance(src, str):
            src = {"url": src}
        if not src.get("url"):
            raise EpError(f"{sid}: source には url が必要です")
        src = dict(src, kind=kind, scenes=sorted(set(self.sources.get(src["url"], {}).get("scenes", [])) | {sid}))
        self.sources[src["url"] + f"#{src.get('start', '')}-{src.get('end', '')}"] = src
        return src

    def _frame(self, scene, vis):
        f = vis.get("frame")
        kind = "blur" if f is True else (f if f in FRAME_KINDS else None)
        if f and not kind:
            raise EpError(f"{scene['id']}: frame は true / {' / '.join(FRAME_KINDS)} のどれか")
        scene["framed"] = kind
        if kind and kind != "blur":
            scene["frame_bg"] = self._card("bg", {"kind": kind})

    def _overlay(self, scene, vis):
        kinds = [k for k in cards.OVERLAYS if vis.get(k)]
        if len(kinds) > 1:
            raise EpError(f"{scene['id']}: 重ね文字（headline/panel/name）は1シーンに1つまで: {kinds}")
        if kinds:
            k = kinds[0]
            params = vis[k] if isinstance(vis[k], dict) else {"text": vis[k]} if k == "headline" else {}
            for req in cards.REQUIRED.get(k, []):
                if req not in params:
                    raise EpError(f"{scene['id']}: {k} には {req} が必要です")
            scene["overlay"] = self._card(k, params)
            scene["overlay_kind"] = k

    def _card(self, ctype, params):
        cid = "card-" + h8(cards.CARD_VERSION, ctype, json.dumps(params, ensure_ascii=False, sort_keys=True),
                           self.channel, json.dumps(cards.THEME, sort_keys=True), cards.SAFE_BOTTOM)
        self.cards[cid] = (ctype, params)
        return cid

    # -------------------------------------------------- estimates
    def est_seconds(self, chars: int) -> float:
        return chars / self.cps

    def total_chars(self) -> int:
        return sum(len(c["speech"]) for c in self.chapters)


# ------------------------------------------------------------------ rendering of support files

def write_cards(ep: Episode, force=False) -> int:
    cdir = ep.dir / "cards"
    cdir.mkdir(parents=True, exist_ok=True)
    ctx = {"node_modules_rel": cards.node_modules_rel(str(cdir), str(ROOT)), "channel": ep.channel,
           "project_root": str(ROOT)}
    wanted = set()
    for cid, (ctype, params) in ep.cards.items():
        wanted.add(cid)
        html_path = cdir / f"{cid}.html"
        if not html_path.exists() or force:
            html_path.write_text(cards.render(ctype, params, ctx), encoding="utf-8")
    missing = [cid for cid in wanted if not (cdir / f"{cid}.png").exists()]
    if missing or force:
        run(HYPIT + ["capture", "run", "tools/capture-cards.mjs", "--", rel(cdir, ROOT)] + (["--force"] if force else []))
    still = [cid for cid in wanted if not (cdir / f"{cid}.png").exists()]
    if still:
        raise EpError(f"カードの書き出しに失敗: {still[:5]}")
    return len(wanted)


def write_placeholders(ep: Episode, skip: set = frozenset()) -> dict:
    """dryrun 用の仮音声（無音）・仮画像（プロンプトを書いた画像）・仮映像。skip の ID は作らない（本物がある）。"""
    from PIL import Image, ImageDraw, ImageFont
    pdir = ep.dir / "build" / "placeholders"
    pdir.mkdir(parents=True, exist_ok=True)
    files = {}
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 38)
        big = ImageFont.truetype("DejaVuSans-Bold.ttf", 64)
    except OSError:
        font = big = ImageFont.load_default()
    for iid, prompt in ep.images.items():
        if iid in skip:
            continue
        p = pdir / f"{iid}.png"
        if not p.exists():
            sids = [s["id"] for s in ep.scenes if s.get("image") == iid]
            im = Image.new("RGB", (1920, 1080), (58, 66, 74))
            d = ImageDraw.Draw(im)
            d.text((90, 80), f"IMAGE  {', '.join(sids)}", font=big, fill=(242, 207, 99))
            body = prompt.replace(ep.prefix, "").replace(ep.suffix, "").strip()
            d.multiline_text((90, 210), "\n".join(textwrap.wrap(body, 78)), font=font, fill=(235, 235, 235), spacing=14)
            im.save(p)
        files[iid] = p
    for iid, src in ep.src_images.items():
        if iid in skip:
            continue
        p = pdir / f"{iid}.png"
        if not p.exists():
            im = Image.new("RGB", (1920, 1080), (40, 52, 70))
            d = ImageDraw.Draw(im)
            d.text((90, 80), "SOURCE PHOTO", font=big, fill=(120, 200, 255))
            d.multiline_text((90, 210), "\n".join(textwrap.wrap(f"{src.get('owner', '')}  {src['url']}", 70)), font=font, fill=(235, 235, 235), spacing=14)
            im.save(p)
        files[iid] = p
    for vid, info in ep.videos.items():
        if vid in skip:
            continue
        p = pdir / f"{vid}.mp4"
        if not p.exists():
            sids = ",".join(s["id"] for s in ep.scenes if s.get("video") == vid)
            label = (info.get("stock") or info.get("src") or (info.get("source") or {}).get("owner") or "source")
            label = re.sub(r"[^\w\s./-]", " ", str(label))[:60]
            run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=30:d=8",
                 "-vf", f"drawbox=x=0:y=0:w=1920:h=200:color=black@0.7:t=fill,"
                        f"drawtext=text='VIDEO {sids}  {label}':x=60:y=70:fontsize=56:fontcolor=yellow",
                 "-pix_fmt", "yuv420p", "-an", str(p)])
        files[vid] = p
    for ch in ep.chapters:
        if ch["vo"] in skip:
            continue
        p = pdir / f"{ch['vo']}-silent.wav"     # 無音（ノイズにすると書き出しの音量そろえで「シャー」と大きくなる）
        secs = max(1.0, round(ep.est_seconds(len(ch["speech"])) * ep.fps) / ep.fps)
        if not p.exists():
            run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono",
                 "-t", f"{secs:.3f}", str(p)])
        files[ch["vo"]] = p
        ep.chapters[ch["index"] - 1]["placeholder_seconds"] = secs
    return files


# ------------------------------------------------------------------ SVML generation

def motion_xml(xf: int, fps: int = 30) -> str:
    """動きの型。フレーム数は 30fps で書いてあり、fps に合わせて縮める（--fast の 15fps で窓からはみ出さないように）。"""
    k = fps / 30
    def m(mid, poses):
        inner = "\n".join(f'    <visual:Pose {p}/>' for p in poses)
        return f'  <visual:Motion id="{mid}">\n{inner}\n  </visual:Motion>'
    fade = f"{xf}f"
    return "\n".join([
        m("push-in", [f'at="start" scale="1" opacity="0" easing="ease-out"', f'at="{fade}" scale="1.008" opacity="1"', 'at="end" scale="1.09" opacity="1"']),
        m("pull-out", [f'at="start" scale="1.09" opacity="0" easing="ease-out"', f'at="{fade}" scale="1.082" opacity="1"', 'at="end" scale="1" opacity="1"']),
        m("pan-left", [f'at="start" scale="1.12" x="60" opacity="0" easing="ease-out"', f'at="{fade}" scale="1.12" x="54" opacity="1"', 'at="end" scale="1.12" x="-60" opacity="1"']),
        m("pan-right", [f'at="start" scale="1.12" x="-60" opacity="0" easing="ease-out"', f'at="{fade}" scale="1.12" x="-54" opacity="1"', 'at="end" scale="1.12" x="60" opacity="1"']),
        m("still", [f'at="start" scale="1" opacity="0" easing="ease-out"', f'at="{fade}" scale="1" opacity="1"', 'at="end" scale="1" opacity="1"']),
        m("card-in", [f'at="start" scale="1" opacity="0" easing="ease-out"', f'at="{fade}" scale="1.003" opacity="1"', 'at="end" scale="1.035" opacity="1"']),
        m("inset-in", [f'at="start" scale="0.96" opacity="0" easing="ease-out"', f'at="{xf + max(1, round(6 * k))}f" scale="1" opacity="1"', 'at="end" scale="1.06" opacity="1"']),
        m("glitch-in", ['at="start" x="0" opacity="0"', f'at="{max(1, round(2 * k))}f" x="14" opacity="1"', f'at="{max(1, round(4 * k))}f" x="-12" opacity="0.4"',
                        f'at="{max(1, round(6 * k))}f" x="8" opacity="1"', f'at="{max(1, round(8 * k))}f" x="-4" opacity="0.7"', f'at="{max(1, round(10 * k))}f" x="0" opacity="1"', 'at="end" x="0" opacity="1"']),
        m("pop-in", ['at="start" scale="0.88" opacity="0"', f'at="{xf + max(1, round(4 * k))}f" scale="0.88" opacity="0" easing="ease-out"', f'at="{xf + max(1, round(16 * k))}f" scale="1" opacity="1"', 'at="end" scale="1.02" opacity="1"']),
        m("flash", ['at="start" opacity="0" easing="ease-out"', f'at="{max(1, round(4 * k))}f" opacity="1"', f'at="{max(1, round(10 * k))}f" opacity="1" easing="ease-in"', 'at="end" opacity="0"']),
        m("inset-in2", ['at="start" scale="0.96" opacity="0"', f'at="{xf + max(1, round(6 * k))}f" scale="0.96" opacity="0" easing="ease-out"', f'at="{xf + max(1, round(14 * k))}f" scale="1" opacity="1"', 'at="end" scale="1.03" opacity="1"']),
        m("slide-in", ['at="start" x="-90" opacity="0"', f'at="{xf + max(1, round(6 * k))}f" x="-90" opacity="0" easing="ease-out"', f'at="{xf + max(1, round(22 * k))}f" x="0" opacity="1"', 'at="end" x="0" opacity="1"']),
        m("overlay-in", ['at="start" opacity="0"', f'at="{xf + max(1, round(8 * k))}f" opacity="0" easing="ease-out"', f'at="{xf + max(1, round(20 * k))}f" opacity="1"', 'at="end" opacity="1"']),
    ])


def proportional_offsets(ep: Episode, ch: dict, seconds: float) -> list:
    """章内の各シーン開始位置（章の先頭からのフレーム数）を字数比で求める。"""
    lead, tail = 0.15, 0.25
    usable = max(0.5, seconds - lead - tail)
    total = sum(len(s["spoken"]) for s in ch["scenes"]) or 1
    acc, out = 0, []
    for s in ch["scenes"]:
        t = 0.0 if acc == 0 else lead + usable * acc / total
        out.append(int(round(t * ep.fps)))
        acc += len(s["spoken"])
    return out


def timestamp_offsets(ch: dict, align: dict) -> list:
    """ElevenLabs の文字単位タイミングから、各シーンの開始秒（章の先頭から）を求める。"""
    chars = align.get("characters") or []
    starts = align.get("character_start_times_seconds") or []
    text = ch["speech"]
    if not chars or len(chars) != len(starts):
        raise EpError(f"{ch['seg']}: タイミング情報が不正です")
    exact = "".join(chars) == text
    out, acc = [], 0
    for sc in ch["scenes"]:
        if acc == 0:
            out.append(0.0)
        else:
            idx = acc if exact else round(acc * len(chars) / max(len(text), 1))
            idx = min(max(idx, 0), len(chars) - 1)
            out.append(max(0.0, starts[idx] - 0.12))   # 言葉の少し前で絵を変える
        acc += len(sc["spoken"])
    return out


def build_svml(ep: Episode, mode: str, timing: str, durations: dict, preview=None, fast=False,
               estimate_ok=False, files: dict | None = None, offsets: dict | None = None, keep=None) -> str:
    """keep=(開始秒, 終了秒 or None) のとき、その区間に映らない実写シーンの映像素材は読み込まない（区間ごとの書き出し用。
    区間の中のコマは変わらない。映像の下ごしらえは Build ごとに全素材ぶん走るので、これで区間の書き出しが速くなる）。"""
    cfg = ep.cfg
    files = files or {}
    offsets = offsets or {}
    adir = ep.dir / "authors"
    W, H = (960, 540) if fast else (cfg["video"]["width"], cfg["video"]["height"])
    fps = 15 if fast else ep.fps
    xf = max(4, round(ep.xfade * fps / ep.fps))
    lang = cfg["timing"].get("language", "ja")
    alias, module, tag = IMAGE_MODELS[ep.image_model]
    L = []
    a = L.append
    a('<?svml using="@hypit/markup@1"?>')
    a(f"<!-- 自動生成: tools/ep.py compile ({mode}, timing={timing}). 手で編集しないこと。正本は episode.yaml -->")
    a("<svml>")
    for imp in [
        '<import as="audio" from="@hypit/audio-track@1"/>',
        '<import as="visual" from="@hypit/visual-track@1"/>',
        '<import from="@hypit/script@1"/>',
        '<import as="mediaop" from="@hypit/media-operations@1"/>',
        '<import as="media" from="@hypit/media@1"/>',
        '<import as="time" from="@hypit/timeline-author@1"/>',
        '<import as="space" from="@hypit/spatial@1"/>',
        '<import as="film" from="@hypit/film@1"/>',
        '<import as="html" from="@hypit/html-video@1"/>',
        '<import as="text" from="@hypit/text@1"/>',
    ]:
        a("  " + imp)
    need_fish = any(ch["vo"] not in files for ch in ep.chapters)
    need_gen_img = any(iid not in files for iid in ep.images)
    if need_fish:
        a('  <import as="fish" from="@hypit/fishaudio-speech@1"/>')
    if need_gen_img:
        a(f'  <import as="{alias}" from="{module}"/>')
    if timing == "align":
        a('  <import as="whisperx" from="@hypit/whisperx@1"/>')
        a('  <import as="semantic" from="@hypit/narrative-temporal@1"/>')
    a('  <import as="look" source="./look.svs"/>')
    a("")
    # Script
    a('  <script id="story">')
    for ch in ep.chapters:
        body = "".join(f"@{{{s['id']}!}}{script_prose(s['text'])}" for s in ch["scenes"])
        a(f"    <{ch['seg']}>{body}</{ch['seg']}>")
    a("  </script>")
    a("")
    a(f'  <space:Canvas id="canvas" width="{W}" height="{H}"/>')
    a(f'  <time:Clock id="clock" frame-rate="{fps}"/>')
    a('  <space:Extent id="wide" width="16" height="9"/>')
    if need_fish:
        a(f'  <media:Audio id="narrator" src="{rel(ep.voice_ref, adir)}"/>')
    a("")
    # Voice（生成済みファイルがあればそれを使い、無ければ Fish Audio で生成）
    for ch in ep.chapters:
        a(f"  <!-- {ch['seg']} {ch['title'] or '見出しなし'} ({len(ch['speech'])}字) -->")
        if ch["vo"] in files:
            a(f'  <media:Audio id="{ch["vo"]}" src="{rel(files[ch["vo"]], adir)}"/>')
            src = f"{{{ch['vo']}}}"
        else:
            a(f'  <fish:VoiceClone id="{ch["vo"]}" speech={{story.segment.{ch["seg"]}.speech}} voice={{narrator}}/>')
            src = f"{{{ch['vo']}.audio}}"
        a(f'  <mediaop:Normalize id="{ch["vom"]}" source={src} clock={{clock}} video="none" audio="default" span-authority="audio"/>')
        if timing == "align":
            a(f'  <whisperx:Alignment id="{ch["al"]}" narrative={{story}} segment={{story.segment.{ch["seg"]}}} '
              f'media={{{ch["vom"]}.media}} domain={{{ch["vom"]}.domain}} language="{lang}"/>')
    a("")
    # Timeline
    last = ep.chapters[-1]["seg"]
    gap_f = int(round(ep.gap * fps))          # 時間はすべてフレームで書く（15fps でも割り切れるように）
    a('  <time:Timeline id="program" clock={clock} end="outro.end">')
    for i, ch in enumerate(ep.chapters):
        frm = "start" if i == 0 else f"{ep.chapters[i - 1]['seg']}.end+{gap_f}f"
        a(f'    <time:Window id="{ch["seg"]}" from="{frm}" for={{{ch["vom"]}.extent}}/>')
    a(f'    <time:Window id="outro" from="{last}.end+{int(round(0.5 * fps))}f" for="{int(round(ep.outro * fps))}f"/>')
    a(f'    <time:Instant id="lastcut" at="outro.start+{xf}f"/>')
    starts = {}  # scene id -> (chapter, frame offset)
    fx_win, sfx_win = {}, {}       # 白フラッシュと効果音の Window
    fx_pre, fx_len = max(2, round(6 * fps / 30)), max(4, round(14 * fps / 30))
    sx_pre, sx_len = round(8 * fps / 30), round(21 * fps / 30)
    if timing in ("proportional", "timestamps"):
        for ch in ep.chapters:
            if timing == "timestamps" and ch["seg"] in offsets:
                offs = [int(round(t * fps)) for t in offsets[ch["seg"]]]
            else:
                secs = durations.get(ch["vo"])
                if secs is None:
                    if not estimate_ok:
                        raise EpError(f"{ch['seg']} の音声の長さが未計測です（音声の生成・記録の後に実行してください）")
                    secs = ep.est_seconds(len(ch["speech"]))   # 描画しないステージは推定でよい
                offs = [round(o * fps / ep.fps) for o in proportional_offsets(ep, ch, secs)]
            for s, o in zip(ch["scenes"], offs):
                starts[s["id"]] = (ch["seg"], o)
        for i, s in enumerate(ep.scenes):
            seg, o = starts[s["id"]]
            frm = "start" if i == 0 else f"{seg}.start+{o}f"
            if i + 1 < len(ep.scenes):
                nseg, no = starts[ep.scenes[i + 1]["id"]]
                until = f"{nseg}.start+{no + xf}f"
            else:
                until = "lastcut"
            a(f'    <time:Window id="w-{s["id"]}" from="{frm}" until="{until}"/>')
            if s.get("flash") and i > 0:
                def at(off):
                    v = o - off
                    return f"{seg}.start+{v}f" if v >= 0 else f"{seg}.start-{-v}f"
                a(f'    <time:Window id="fx-{s["id"]}" from="{at(fx_pre)}" for="{fx_len}f"/>')
                a(f'    <time:Window id="sx-{s["id"]}" from="{at(sx_pre)}" for="{sx_len}f"/>')
                fx_win[s["id"]], sfx_win[s["id"]] = f"program.fx-{s['id']}", f"program.sx-{s['id']}"
    a("  </time:Timeline>")
    win = {}
    if timing == "align":
        a('  <semantic:Projection id="story-time" narrative={story} timeline={program.timeline}>')
        for ch in ep.chapters:
            a(f'    <semantic:Map alignment={{{ch["al"]}.alignment}} domain={{{ch["vom"]}.domain}} window={{program.{ch["seg"]}}}/>')
        a("  </semantic:Projection>")
        for s in ep.scenes[1:]:
            a(f'  <semantic:Instant id="t-{s["id"]}" projection={{story-time}} at={{story.moment.{s["id"]}}}/>')
        for i, s in enumerate(ep.scenes):
            if i + 1 < len(ep.scenes):
                a(f'  <time:Instant id="x-{s["id"]}" timeline={{program.timeline}} at={{t-{ep.scenes[i + 1]["id"]}}} offset="+{xf}f"/>')
        for i, s in enumerate(ep.scenes):
            frm = '"start"' if i == 0 else f"{{t-{s['id']}}}"
            until = f"{{x-{s['id']}}}" if i + 1 < len(ep.scenes) else "{program.lastcut}"
            a(f'  <time:Window id="w-{s["id"]}" timeline={{program.timeline}} from={frm} until={until}/>')
            win[s["id"]] = f"w-{s['id']}"
            if s.get("flash") and i > 0:
                a(f'  <time:Instant id="fi-{s["id"]}" timeline={{program.timeline}} at={{t-{s["id"]}}} offset="-{fx_pre}f"/>')
                a(f'  <time:Window id="fx-{s["id"]}" timeline={{program.timeline}} from={{fi-{s["id"]}}} for="{fx_len}f"/>')
                a(f'  <time:Instant id="si-{s["id"]}" timeline={{program.timeline}} at={{t-{s["id"]}}} offset="-{sx_pre}f"/>')
                a(f'  <time:Window id="sx-{s["id"]}" timeline={{program.timeline}} from={{si-{s["id"]}}} for="{sx_len}f"/>')
                fx_win[s["id"]], sfx_win[s["id"]] = f"fx-{s['id']}", f"sx-{s['id']}"
    else:
        for s in ep.scenes:
            win[s["id"]] = f"program.w-{s['id']}"
    a("")
    drop = set()                     # 区間の外の実写シーン（keep のときだけ）
    if keep and starts:
        cst, t = {}, 0.0
        for ch in ep.chapters:
            cst[ch["seg"]] = t
            t += (durations.get(ch["vo"]) or ep.est_seconds(len(ch["speech"]))) + ep.gap
        k0, k1 = keep[0] - 3.0, (keep[1] + 3.0 if keep[1] is not None else float("inf"))
        t0s = [cst[starts[s["id"]][0]] + starts[s["id"]][1] / fps for s in ep.scenes]
        for i, s in enumerate(ep.scenes):
            e = t0s[i + 1] + xf / fps if i + 1 < len(ep.scenes) else float("inf")
            if s["type"] == VIDEO and (e < k0 or t0s[i] > k1):
                drop.add(s["id"])
    used_vids = {s["video"] for s in ep.scenes if s["type"] == VIDEO and s["id"] not in drop}
    # Images（生成済みファイル or Hypit で生成）
    img_ref = {}
    for iid in ep.src_images:                      # 提携・公式の写真
        if iid not in files:
            raise EpError(f"写真 {iid} のファイルがありません（python3 tools/ep.py gen <slug> sources）")
        a(f'  <media:Image id="{iid}" src="{rel(files[iid], adir)}"/>')
        img_ref[iid] = f"{{{iid}}}"
    for iid, prompt in ep.images.items():
        if iid in files:
            a(f'  <media:Image id="{iid}" src="{rel(files[iid], adir)}"/>')
            img_ref[iid] = f"{{{iid}}}"
            continue
        img_ref[iid] = f"{{{iid}.image}}"
        pid = "p-" + iid[4:]
        a(f'  <text:Value id="{pid}">{prompt}</text:Value>')
        if module == "@hypit/nano-banana@1":
            a(f'  <{alias}:{tag} id="{iid}" prompt={{{pid}}} aspect-ratio="16:9" resolution="{ep.image_res}" output-format="png"/>')
        elif module == "@hypit/gpt-image@1":
            a(f'  <{alias}:{tag} id="{iid}" prompt={{{pid}}} aspect-ratio="16:9" resolution="{ep.image_res}"/>')
        else:
            q = {"1K": "basic", "2K": "basic", "3K": "high", "4K": "ultra"}.get(ep.image_res, "basic")
            a(f'  <{alias}:{tag} id="{iid}" prompt={{{pid}}} aspect-ratio="16:9" quality="{q}" output-format="png" nsfw-check="true"/>')
    # Videos（実写の映像素材。音は使わない）
    for vid in ep.videos:
        if drop and vid not in used_vids:
            continue
        if vid not in files:
            raise EpError(f"映像 {vid} のファイルがありません（python3 tools/ep.py gen <slug> videos）")
        a(f'  <media:Video id="{vid}" src="{rel(files[vid], adir)}"/>')
        a(f'  <mediaop:Normalize id="{vid}-m" source={{{vid}}} clock={{clock}} video="primary-moving" audio="none" span-authority="video"/>')
    # Cards
    for cid in ep.cards:
        a(f'  <media:Image id="{cid}" src="../cards/{cid}.png"/>')
    a("")
    a(motion_xml(xf, fps))
    a("")
    # Picture
    # 同じ Window を1つの Track に2回置けないので、重ねるものは役割ごとに別 Track にする
    a('  <space:Frame id="pip-frame" within={canvas.bounds} left="16%" top="13%" right="84%" bottom="87%"/>')
    a('  <space:Frame id="pair-left" within={canvas.bounds} left="9.01%" top="27.78%" right="47.55%" bottom="66.30%"/>')
    a('  <space:Frame id="pair-right" within={canvas.bounds} left="52.45%" top="27.78%" right="90.99%" bottom="66.30%"/>')
    a('  <visual:Track id="picture" timeline={program.timeline}>')
    mi = 0
    extra = {"inset": [], "inset2": [], "overlays": [], "labels": [], "fx": []}
    OVERLAY_MOTION = {"panel": "slide-in", "name": "slide-in", "bignum": "pop-in", "chapter": "overlay-in"}

    def media_attr(s):
        if s["type"] == PHOTO:
            return f'image={img_ref[s["image"]]} extent={{wide}}', ""
        if s["id"] in drop:          # 区間の外：映らないので軽い絵で置いておく
            return f'image={{{ep.endcard}}} extent={{wide}}', ""
        vmap = (f'<visual:Map target-at="start" source-at="{int(round(s["video_start"] * fps))}f" rate="1" '
                f'wrap-from="start" wrap-until="end"/>')
        return f'media={{{s["video"]}-m.media}}', vmap

    def clip(cid, attr, inner, w, frame, z, motion, treatment=""):
        t = f" treatment={{{treatment}}}" if treatment else ""
        body = f'    <visual:Clip id="{cid}" {attr} during={{{w}}} frame={{{frame}}} z="{z}" fit="cover"{t} motion={{{motion}}}'
        return body + (f">{inner}</visual:Clip>" if inner else "/>")

    for i, s in enumerate(ep.scenes):
        z = 100 + 5 * i
        w = win[s["id"]]
        if s["type"] in (PHOTO, VIDEO):
            attr, inner = media_attr(s)
            motion = s["visual"].get("motion")
            if s["type"] == PHOTO and motion not in MOTIONS + ["still"]:
                motion = MOTIONS[mi % len(MOTIONS)]
                mi += 1
            elif s["type"] == VIDEO and motion not in MOTIONS:
                motion = "still"
            kind = s.get("framed")
            if kind == "blur":       # 同じ素材をぼかして暗くした背景＋白枠
                a(clip(f"c-{s['id']}", attr, inner, w, "canvas.bounds", z, "push-in" if s["type"] == PHOTO else "still", "look.visual.pip-bg"))
                extra["inset"].append(clip(f"i-{s['id']}", attr, inner, w, "pip-frame", z + 1, "inset-in", "look.visual.pip-inset"))
            elif kind:               # 紺の方眼・コルク・星空の背景＋白枠
                a(clip(f"c-{s['id']}", f"image={{{s['frame_bg']}}} extent={{wide}}", "", w, "canvas.bounds", z, "card-in"))
                extra["inset"].append(clip(f"i-{s['id']}", attr, inner, w, "pip-frame", z + 1, "inset-in", "look.visual.pip-inset"))
            else:
                a(clip(f"c-{s['id']}", attr, inner, w, "canvas.bounds", z, motion))
        elif s["type"] == "pair":
            a(clip(f"c-{s['id']}", f"image={{{s['card']}}} extent={{wide}}", "", w, "canvas.bounds", z, "card-in"))
            lft, rgt = s["pair"]
            extra["inset"].append(clip(f"i-{s['id']}", f"image={img_ref[lft]} extent={{wide}}", "", w, "pair-left", z + 1, "inset-in", "look.visual.pip-inset"))
            extra["inset2"].append(clip(f"j-{s['id']}", f"image={img_ref[rgt]} extent={{wide}}", "", w, "pair-right", z + 2, "inset-in2", "look.visual.pip-inset"))
        else:
            a(clip(f"c-{s['id']}", f"image={{{s['card']}}} extent={{wide}}", "", w, "canvas.bounds", z, "card-in"))
        if s.get("overlay"):
            kind = s.get("overlay_kind")
            om = OVERLAY_MOTION.get(kind, "overlay-in")
            if kind == "headline" and (s["visual"].get("headline") or {}).get("style") == "glitch":
                om = "glitch-in"
            extra["overlays"].append(clip(f"o-{s['id']}", f"image={{{s['overlay']}}} extent={{wide}}", "", w, "canvas.bounds", z + 3, om))
        if s.get("label"):
            extra["labels"].append(clip(f"l-{s['id']}", f"image={{{s['label']}}} extent={{wide}}", "", w, "canvas.bounds", z + 4, "overlay-in"))
        if s.get("flash") and i > 0:
            extra["fx"].append(clip(f"f-{s['id']}", f"image={{{ep.flash_card}}} extent={{wide}}", "", fx_win[s["id"]],
                                    "canvas.bounds", 100 + 5 * len(ep.scenes) + 20, "flash"))
    a(f'    <visual:Clip id="c-endcard" image={{{ep.endcard}}} extent={{wide}} during={{program.outro}} '
      f'frame={{canvas.bounds}} z="{100 + 5 * len(ep.scenes) + 10}" fit="cover" motion={{card-in}}/>')
    a("  </visual:Track>")
    tracks = ["picture"]
    for name in ("inset", "inset2", "overlays", "labels", "fx"):
        if extra[name]:
            a(f'  <visual:Track id="{name}" timeline={{program.timeline}}>')
            L.extend(extra[name])
            a("  </visual:Track>")
            tracks.append(name)
    # Sound
    bgm = ensure_bgm(cfg) or ROOT / cfg["audio"].get("bgm", "")
    has_bgm = bool(cfg["audio"].get("bgm")) and bgm.is_file()
    if has_bgm:
        a(f'  <media:Audio id="bgm" src="{rel(bgm, adir)}"/>')
        a('  <mediaop:Normalize id="bgm-media" source={bgm} clock={clock} video="none" audio="default" span-authority="audio"/>')
    flashes = [s for s in ep.scenes[1:] if s.get("flash")]
    if flashes:
        a(f'  <media:Audio id="whoosh" src="{rel(whoosh_file(), adir)}"/>')
        a('  <mediaop:Normalize id="whoosh-media" source={whoosh} clock={clock} video="none" audio="default" span-authority="audio"/>')
    a('  <audio:Track id="mix" timeline={program.timeline}>')
    for ch in ep.chapters:
        a(f'    <audio:Clip id="a-{ch["seg"]}" source={{{ch["vom"]}.media}} during={{program.{ch["seg"]}}} gain="{cfg["audio"].get("voice_gain", 1.0)}"/>')
    if has_bgm:
        voices = [files[c["vo"]] for c in ep.chapters if c["vo"] in files and files[c["vo"]].parent.name == "voice"]
        g = bgm_gain(cfg, bgm, voices)
        a(f"    <!-- BGM gain {g}（ナレーションより {cfg['audio'].get('bgm_below_voice_db', '?')} dB 下） -->")
        a(f'    <audio:Clip id="a-bgm" source={{bgm-media.media}} during={{program.window}} gain="{g}" fade-in="{fps}f" fade-out="{fps * 3}f">')
        a('      <audio:Map target-at="start" source-at="start" rate="1" wrap-from="start" wrap-until="end"/>')
        a("    </audio:Clip>")
    for s in flashes:
        a(f'    <audio:Clip id="x-{s["id"]}" source={{whoosh-media.media}} during={{{sfx_win[s["id"]]}}} gain="{cfg["audio"].get("sfx_gain", 0.5)}"/>')
    a("  </audio:Track>")
    a("")
    a('  <film:Film id="main" canvas={canvas.canvas} timeline={program.timeline} appearance={look.film.main}>')
    for name in tracks:
        a(f"    <film:Track source={{{name}.visual}}/>")
    a("    <film:Track source={mix.audio}/>")
    a("  </film:Film>")
    a('  <html:Video id="final" composition={main.composition} timeline={program.timeline}/>')
    if preview:
        s0, s1 = preview
        end = f' end-frame-exclusive="{int(round(s1 * fps))}"' if s1 is not None else ""
        a(f'  <html:Video id="preview" composition={{main.composition}} timeline={{program.timeline}} '
          f'start-frame="{int(round(s0 * fps))}"{end}/>')
    a("</svml>")
    return "\n".join(L) + "\n"


def whoosh_file() -> Path:
    """白フラッシュに合わせる「シュッ」（参考動画と同じ約0.3秒の全帯域ノイズ）。無ければ作る。"""
    p = ROOT / "channel" / "audio" / "sfx" / "whoosh.wav"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anoisesrc=d=0.6:c=white:a=0.9:r=48000",
             "-af", "highpass=f=250,lowpass=f=12000,afade=t=in:d=0.22:curve=exp,afade=t=out:st=0.24:d=0.36:curve=exp,"
                    "aecho=0.8:0.5:40:0.3,volume=0.9", "-ac", "2", str(p)])
    return p


def build_thumb_svml(ep: Episode, prompt: str) -> str:
    alias, module, tag = IMAGE_MODELS[ep.image_model]
    attrs = 'aspect-ratio="16:9" resolution="2K" output-format="png"' if module == "@hypit/nano-banana@1" else \
        'aspect-ratio="16:9" resolution="2K"' if module == "@hypit/gpt-image@1" else \
        'aspect-ratio="16:9" quality="basic" output-format="png" nsfw-check="true"'
    return f"""<?svml using="@hypit/markup@1"?>
<!-- 自動生成: サムネイル背景。正本は youtube/meta.yaml の thumbnail.prompt -->
<svml>
  <import as="text" from="@hypit/text@1"/>
  <import as="{alias}" from="{module}"/>
  <text:Value id="thumb-prompt">{prompt_text(prompt)}</text:Value>
  <{alias}:{tag} id="thumb-bg" prompt={{thumb-prompt}} {attrs}/>
</svml>
"""


LOOK_SVS = """<?svml using="@hypit/recipe@1"?>
<sheet version="1">
  film.main { background: #081629; }
  visual.pip-bg { blur: 26; brightness: 0.45; }
  visual.pip-inset { border-width: 8; border-style: solid; border-color: "#ffffff"; }
</sheet>
"""


def svrun(author: str, targets: list, reuse: list, files: list = ()) -> str:
    L = ['<?svml using="@hypit/markup/run@1"?>', '<svrun version="1">', f'  <author source="{author}"/>']
    for t in targets:
        L.append(f'  <target output="{t}"/>')
    for i, (name, build) in enumerate(reuse):
        L.append(f'  <build-record id="r{i}" build="{build}" output="{name}"/>')
        L.append(f'  <satisfy output="{name}" candidate="r{i}"/>')
    for i, (name, path, mtype) in enumerate(files):
        L.append(f'  <file id="f{i}" type="@hypit/blob@1#Blob" from="{path}" media-type="{mtype}"/>')
        L.append(f'  <satisfy output="{name}" candidate="f{i}"/>')
    L.append("</svrun>")
    return "\n".join(L) + "\n"


def stage_outputs(ep: Episode, stage: str, timing: str) -> list:
    if stage == "voice":
        outs = []
        for ch in ep.chapters:
            outs += [f"{ch['vo']}.audio", f"{ch['vom']}.media", f"{ch['vom']}.domain", f"{ch['vom']}.extent"]
            if timing == "align":
                outs.append(f"{ch['al']}.alignment")
        return outs
    if stage == "images":
        return [f"{iid}.image" for iid in ep.images]
    return []


def ensure_bgm(cfg: dict) -> Path | None:
    """BGM のファイルが無ければ config の audio.bgm_url から取得し、bgm_minutes 分に切って保存する（無料・初回だけ）。"""
    au = cfg.get("audio") or {}
    if not au.get("bgm"):
        return None
    p = ROOT / au["bgm"]
    if p.is_file() or not au.get("bgm_url"):
        return p if p.is_file() else None
    tmp = p.with_name(p.stem + ".download")
    print(f"BGM を取得: {au['bgm_url']}")
    try:
        gen.download(au["bgm_url"], tmp)
        secs = float(au.get("bgm_minutes", 30)) * 60
        run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(tmp), "-t", f"{secs:.0f}",
             "-af", f"afade=t=out:st={secs - 8:.0f}:d=8", "-ac", "2", "-b:a", "128k", str(p)])
    except Exception as e:  # noqa: BLE001
        print(f"  BGM を取得できませんでした（BGM なしで続けます）: {str(e)[:160]}")
        return None
    finally:
        tmp.unlink(missing_ok=True)
    return p


def lufs(path: Path) -> float | None:
    """ファイルの統合ラウドネス（LUFS）。結果は <file>.lufs に保存して再利用する（無料・ローカル）。"""
    try:
        st = path.stat()
    except OSError:
        return None
    key = f"{st.st_size}:{int(st.st_mtime)}"
    cache = path.with_name(path.name + ".lufs")
    if cache.exists():
        k, _, v = cache.read_text().partition(" ")
        if k == key:
            return float(v)
    p = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
            capture=True, check=False)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", p.stderr)
    if not m:
        return None
    cache.write_text(f"{key} {m[-1]}")
    return float(m[-1])


def bgm_gain(cfg: dict, bgm: Path, voice_files: list) -> float:
    """BGM の音量（倍率）。audio.bgm_below_voice_db があれば、ナレーションの音量からその dB だけ下げた大きさにそろえる。
    無ければ audio.bgm_gain をそのまま使う。仮の声（無音）のときは -16 LUFS のナレーションを想定する。"""
    au = cfg.get("audio") or {}
    below = au.get("bgm_below_voice_db")
    b = lufs(bgm) if below is not None else None
    if b is None:
        return float(au.get("bgm_gain", 0.04))
    vs = [x for x in (lufs(f) for f in voice_files) if x is not None]
    v = (sum(vs) / len(vs) if vs else -16.0) + 20 * math.log10(max(float(au.get("voice_gain", 1.0)), 1e-6))
    return round(10 ** ((v - float(below) - b) / 20), 4)


def media_for(slug: str, mid: str) -> Path | None:
    """生成済みの素材ファイル（media/voice|images|videos/<id>.*）を探す。"""
    sub = "voice" if mid.startswith("vo-") else "videos" if mid.startswith("vid-") else "images"
    for p in sorted((ep_dir(slug) / "media" / sub).glob(mid + ".*")):
        if p.suffix in MEDIA_TYPES or p.suffix == ".mp4":
            return p
    return None


def align_for(slug: str, vo: str) -> dict | None:
    p = ep_dir(slug) / "media" / "voice" / f"{vo}.align.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def compile_episode(slug: str, stage: str, dryrun=False, fast=False, preview=None, timing=None, keep=None) -> dict:
    cfg = load_config()
    ep = Episode(slug, cfg, dryrun=dryrun)
    state = load_state(slug)
    for sub in ("authors", "runs", "cards", "build", "output", "review", "youtube"):
        (ep.dir / sub).mkdir(parents=True, exist_ok=True)
    (ep.dir / "authors/look.svs").write_text(LOOK_SVS, encoding="utf-8")
    ncards = write_cards(ep)

    durations = dict(state.get("durations", {}))
    real = {}
    for mid in [c["vo"] for c in ep.chapters] + list(ep.images) + list(ep.src_images) + list(ep.videos):
        f = media_for(slug, mid)
        if f:
            real[mid] = f
    files = {}
    rendering = stage in ("final", "preview")
    if dryrun:
        files.update(real)                                    # 本物があれば使い、無いものだけ仮素材
        files.update(write_placeholders(ep, skip=set(real)))
        for ch in ep.chapters:
            if ch["vo"] not in real:
                durations[ch["vo"]] = ch["placeholder_seconds"]
    else:
        if ep.voice_provider == "elevenlabs":
            missing = [c["seg"] for c in ep.chapters if c["vo"] not in real]
            if missing and rendering:
                raise EpError(f"音声がまだありません: {missing}（python3 tools/ep.py gen {slug} voice）")
        elif not ep.voice_ref.exists() and stage != "thumb":
            raise EpError(f"声の基準ファイル {ep.voice_ref} がありません。/yt-setup voice を先に実行してください。")
        if ep.image_provider == "openai":
            missing = [i for i in ep.images if i not in real]
            if missing and rendering:
                raise EpError(f"画像がまだ {len(missing)}枚ありません（python3 tools/ep.py gen {slug} images）")
        missing = [v for v in list(ep.videos) + list(ep.src_images) if v not in real]
        if missing and rendering:
            raise EpError(f"映像・写真の素材がまだ {len(missing)}件ありません（python3 tools/ep.py gen {slug} sources）")
        for mid, f in real.items():
            if (mid.startswith("vo-") and ep.voice_provider == "elevenlabs") or \
               (mid.startswith("img-") and (ep.image_provider == "openai" or mid in ep.src_images)) or mid.startswith("vid-"):
                files[mid] = f
    state["placeholder_voice"] = any(c["vo"] in files and files[c["vo"]].parent.name == "placeholders" for c in ep.chapters)
    save_state(slug, state)
    # 実ファイルの音声の長さ（未記録なら測る）
    for ch in ep.chapters:
        f = files.get(ch["vo"])
        if f and f.parent.name == "voice" and ch["vo"] not in durations:
            durations[ch["vo"]] = probe_duration(f)
            state.setdefault("durations", {})[ch["vo"]] = durations[ch["vo"]]
            save_state(slug, state)

    # 絵を切り替えるタイミング
    aligns = {c["seg"]: align_for(slug, c["vo"]) for c in ep.chapters if c["vo"] in files}
    if not timing:
        if ep.chapters and all(aligns.get(c["seg"]) for c in ep.chapters):
            timing = "timestamps"                             # ElevenLabs の文字タイミング（最も正確・無料）
        elif dryrun or ep.voice_provider == "elevenlabs":
            timing = "proportional"
        else:
            timing = cfg["timing"].get("mode", "align")       # HypiHub の WhisperX
    offsets = {}
    if timing == "timestamps":
        offsets = {seg: timestamp_offsets(next(c for c in ep.chapters if c["seg"] == seg), al)
                   for seg, al in aligns.items() if al}

    author_name = "animatic.svml" if dryrun else "main.svml"
    author = ep.dir / "authors" / author_name
    author.write_text(build_svml(ep, "dryrun" if dryrun else "real", timing, durations, preview, fast,
                                 estimate_ok=not rendering and not dryrun, files=files, offsets=offsets, keep=keep),
                      encoding="utf-8")

    # Run の組み立て（HypiHub で生成するものだけ、記録済みの成果物を再利用する）
    def made_by_hypit(name: str) -> bool:
        base = name.split(".")[0]
        if base.startswith("vom-"):
            base = "vo-" + base[4:]
        return base.startswith("al-") or base not in files
    reusable = [n for n in stage_outputs(ep, "voice", timing) + stage_outputs(ep, "images", timing) if made_by_hypit(n)]
    recorded = state.get("outputs", {})
    reuse, cand = [], []
    if not dryrun and recorded:
        local = local_build_ids()
        for n in reusable:
            bid = recorded.get(n)
            if not bid or not bid.startswith("bld_"):
                continue
            if bid in local:
                reuse.append((n, bid))
            else:
                f = media_file(slug, n)
                if f:
                    cand.append((n, rel(f, ep.dir / "runs"), MEDIA_TYPES[f.suffix]))
    if stage == "thumb":
        meta = load_meta(slug)
        tp = (meta.get("thumbnail") or {}).get("prompt")
        if not tp:
            raise EpError("youtube/meta.yaml の thumbnail.prompt がありません")
        (ep.dir / "authors/thumb.svml").write_text(build_thumb_svml(ep, tp), encoding="utf-8")
        run_path = ep.dir / "runs/thumb.svrun"
        run_path.write_text(svrun("../authors/thumb.svml", ["thumb-bg.image"], []), encoding="utf-8")
        return {"ep": ep, "run": run_path, "author": ep.dir / "authors/thumb.svml", "timing": timing, "cards": ncards}
    if stage in ("voice", "images"):
        targets = [n for n in stage_outputs(ep, stage, timing) if n in reusable]
        reuse = [(n, b) for n, b in reuse if n in targets]
        cand = [f for f in cand if f[0] in targets]
        if not targets:
            raise EpError(f"{stage} は Hypit で生成するものがありません（生成済み、または外部APIで生成する設定です）")
    elif stage == "preview":
        targets = ["preview.video"]
    else:
        targets = ["final.video"]
    run_name = "animatic.svrun" if dryrun else f"{stage}.svrun"
    run_path = ep.dir / "runs" / run_name
    run_path.write_text(svrun(f"../authors/{author_name}", targets, reuse, cand), encoding="utf-8")
    manifest = {
        "compiled_at": dt.datetime.now().isoformat(timespec="seconds"),
        "stage": stage, "timing": timing, "dryrun": dryrun,
        "chapters": [{k: c[k] for k in ("seg", "title", "vo", "vom", "al")} | {"chars": len(c["speech"])} for c in ep.chapters],
        "scenes": [{"id": s["id"], "chapter": s["chapter"], "type": s["type"], "image": s.get("image"),
                    "video": s.get("video"), "card": s.get("card"), "chars": len(s["spoken"])} for s in ep.scenes],
        "images": ep.images, "videos": ep.videos,
        "files": {k: rel(v, ROOT) for k, v in files.items()},
    }
    (ep.dir / "build/manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"ep": ep, "run": run_path, "author": author, "timing": timing, "cards": ncards,
            "reused": len(reuse) + len(cand) + (0 if dryrun else len(files))}


# ------------------------------------------------------------------ commands

def cmd_new(args):
    d = ep_dir(args.slug)
    if d.exists() and any(d.iterdir()):
        print(f"既にあります: {rel(d, ROOT)}")
        return
    for sub in ("research", "youtube", "review"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    tpl = ROOT / "templates"
    title = args.title or "（仮）"
    (d / "BRIEF.md").write_text((tpl / "BRIEF.md").read_text(encoding="utf-8").replace("{{TITLE}}", title)
                                 .replace("{{SLUG}}", args.slug), encoding="utf-8")
    shutil.copy(tpl / "facts.md", d / "research/facts.md")
    shutil.copy(tpl / "footage.md", d / "research/footage.md")
    shutil.copy(tpl / "meta.yaml", d / "youtube/meta.yaml")
    print(f"作成しました: {rel(d, ROOT)}")


def cmd_lint(args):
    cfg = load_config()
    ep = Episode(args.slug, cfg)
    lo, hi = cfg["video"]["target_chars"]
    smin, smax = cfg["video"]["scene_chars"]
    # 目標字数は scriptstats / scriptcheck と同じ数え方（年月日は数字のまま）。推定尺は読み上げる文（かな）で計算する
    total = sum(len(spoken(s["text"], dates=False)) for s in ep.scenes)
    warns = []
    if not lo <= total <= hi:
        warns.append(f"ナレーション合計 {total}字（目標 {lo}〜{hi}字）")
    opening = 0                                  # 最初の30秒（約185字）は1ショット3〜5秒（15〜30字）で切る（storyboard-guide.md）
    if ep.scenes and ep.scenes[0]["type"] != VIDEO:
        warns.append(f"{ep.scenes[0]['id']}: 1ショット目はサムネの主役の動く実写（type: video）にしてください（建物の写真・地図から始めない）")
    for s in ep.scenes:
        n = len(s["spoken"])
        first30 = opening < 185
        opening += n
        if first30 and n > 34:
            warns.append(f"{s['id']}: 最初の30秒のショットが {n}字（15〜30字で切る）「{displayed(s['text'])[:24]}…」")
        elif not first30 and (n < smin or n > smax):
            warns.append(f"{s['id']}: {n}字（目安 {smin}〜{smax}字）「{displayed(s['text'])[:24]}…」")
        if re.search(r"[A-Za-z]{2,}", s["spoken"]) and "[[" not in s["text"]:
            warns.append(f"{s['id']}: 英字があります。読みを [[表記|よみ]] で指定してください: {re.findall(r'[A-Za-z][A-Za-z0-9]+', s['spoken'])[:4]}")
        if re.search(r"[%％→＝=/／]", s["spoken"]):
            warns.append(f"{s['id']}: 記号（% → = / など）は読み上げで不自然になりやすい")
    for src in ep.sources.values():
        if not src.get("owner") or not src.get("basis"):
            warns.append(f"{','.join(src['scenes'])}: source に owner（権利者）と basis（使用の根拠：提携・公式素材など）を書いてください")
        elif "要確認" in str(src.get("basis")):
            warns.append(f"{','.join(src['scenes'])}: 権利の根拠が「要確認」です（公開前にオーナーが確認）")
    for ch in ep.chapters:
        # 実写/写真の上の章タイトルは type が video/photo に変わるので、書かれた visual.type で見る
        if ch["title"] and (ch["scenes"][0]["visual"] or {}).get("type") != "title":
            warns.append(f"{ch['seg']}: 最初のシーンは type: title にしてください")
    photos = sum(1 for s in ep.scenes if s["type"] == PHOTO)
    videos = sum(1 for s in ep.scenes if s["type"] == VIDEO)
    flashes = sum(1 for s in ep.scenes if s.get("flash"))
    est = sum(ep.est_seconds(len(c["speech"])) for c in ep.chapters) + ep.gap * (len(ep.chapters) - 1) + ep.outro
    n_src = sum(1 for s in ep.scenes if (s["type"] == VIDEO and "source" in ep.videos.get(s.get("video"), {})) or s.get("image") in ep.src_images)
    print(f"章 {len(ep.chapters)} / シーン {len(ep.scenes)}（実写 {videos}・写真 {photos}・図表 {len(ep.scenes) - photos - videos}／うち提携・公式素材 {n_src}）"
          f" / 白フラッシュ {flashes}回"
          f" / 生成画像 {len(ep.images)}枚 / ナレーション {total}字 / 推定尺 {int(est // 60)}分{int(est % 60):02d}秒")
    for ch in ep.chapters:
        print(f"  {ch['seg']} {ch['title'] or '（見出しなし）':<14} {len(ch['speech']):>5}字  {len(ch['scenes']):>3}シーン  ~{ep.est_seconds(len(ch['speech'])):.0f}秒")
    if warns:
        print(f"\n注意 {len(warns)}件:")
        for w in warns:
            print("  - " + w)
    else:
        print("\n注意なし")


def plan_summary(run_path: Path) -> dict:
    data, p = hypit_json(["plan", rel(run_path, ROOT)], check=False, timeout=600)
    if not data:
        raise EpError(f"plan に失敗しました:\n{(p.stdout + p.stderr)[-3000:]}")
    return data


def preflight_ok(plan: dict) -> tuple[bool, str]:
    pf = plan.get("preflight") or {}
    issues = []
    for k in ("issues", "findings", "problems"):
        if isinstance(pf.get(k), list):
            issues += pf[k]
    txt = json.dumps(pf, ensure_ascii=False)
    ok = plan.get("ok", False)
    return ok, txt[:1500] if not ok else ""


def submit(slug: str, comp: dict, stage: str, yes: bool):
    run_path = comp["run"]
    run(HYPIT + ["check", rel(comp["author"], ROOT)])
    plan = plan_summary(run_path)
    paid = int(plan.get("providerRequestCount", 0))
    print(f"plan: リクエスト {plan.get('requestCount')}（有料 {paid}・ローカル {plan.get('localRequestCount')}）"
          f" / 再利用 {comp.get('reused', 0)}件")
    ok, why = preflight_ok(plan)
    if not ok:
        run(HYPIT + ["plan", rel(run_path, ROOT)], check=False)
        raise EpError("plan が ready ではありません（上の Runtime preflight を確認。HypiHub 未ログインなら "
                      "`npm exec --no -- hypit auth login hypihub.default`）")
    if paid and not yes:
        run(HYPIT + ["pricing", rel(run_path, ROOT)], check=False)
        print(f"\n有料リクエストが {paid}件あります。予算の範囲内であることを確認してから --yes を付けて再実行してください。")
        sys.exit(3)
    data, p = hypit_json(["build", rel(run_path, ROOT), "--title", f"{slug} {stage}"], timeout=600)
    bid = (data.get("build") or {}).get("id")
    if not bid:
        raise EpError(f"Build の投入に失敗:\n{(p.stdout + p.stderr)[-3000:]}")
    state = load_state(slug)
    state.setdefault("builds", []).append({"id": bid, "stage": stage, "paid_requests": paid,
                                            "submitted": dt.datetime.now().isoformat(timespec="seconds"),
                                            "status": "submitted", "run": rel(run_path, ROOT),
                                            "placeholder_voice": bool(state.get("placeholder_voice"))})
    save_state(slug, state)
    print(f"Build {bid} を投入しました。完了待ち: python3 tools/ep.py wait {slug}")
    return bid


def cmd_build(args):
    preview = parse_range(args.range) if args.range else None
    if args.stage == "preview" and not preview:
        preview = (0, 90)
    comp = compile_episode(args.slug, args.stage, preview=preview)
    print(f"compile: {rel(comp['author'], ROOT)} / {rel(comp['run'], ROOT)}（timing={comp['timing']}・カード {comp['cards']}枚）")
    submit(args.slug, comp, args.stage, args.yes)


def part_ranges(slug: str, max_secs: float) -> list:
    """本編を章の切れ目（章と章の間の無音の真ん中）で区切った書き出し区間（フレーム）。最後の区間は終わりまで（None）。"""
    cfg = load_config()
    ep = Episode(slug, cfg)
    fps = ep.fps
    cuts, last = [0], 0.0
    for t, ch in chapter_starts(slug, exact=False)[1:]:
        cut = t - ep.gap / 2
        if cut - last >= max_secs * 0.6 and cut - last >= max_secs - 30:
            cuts.append(int(round(cut * fps)))
            last = cut
    return [(a, b) for a, b in zip(cuts, cuts[1:] + [None])]


def cmd_render(args):
    """本編（1080p）を区間ごとに書き出してつなぎ、字幕の焼き込みと音量そろえをする。
    終わった区間は build/parts/ に残るので、止まっても同じコマンドで続きから進む（コンテナの再起動に強い）。"""
    slug = args.slug
    d = ep_dir(slug)
    fps = Episode(slug, load_config()).fps
    parts = part_ranges(slug, args.minutes * 60)
    pdir = d / "build" / "parts"
    pdir.mkdir(parents=True, exist_ok=True)
    files = []
    for k, (f0, f1) in enumerate(parts, 1):
        rng = (f0 / fps, None if f1 is None else f1 / fps)
        comp = compile_episode(slug, "preview", preview=rng)       # 区間の名前（key）は全体の内容から決める
        body = re.sub(r'\n  <html:Video id="preview"[^\n]*', "", comp["author"].read_text(encoding="utf-8"))
        key = h8(body, f0, f1)
        out = pdir / f"part{k:02d}-{key}.mp4"
        files.append(out)
        span = f"{f0 / fps / 60:.1f}〜{'終わり' if f1 is None else f'{f1 / fps / 60:.1f}'}分"
        if out.exists():
            print(f"区間 {k}/{len(parts)}（{span}）: 書き出し済み")
            continue
        state = load_state(slug)
        bid = (state.get("parts") or {}).get(key)
        if bid:
            info, _ = hypit_json(["inspect", bid], check=False)
            if ((info or {}).get("build") or {}).get("outcome") in ("failed", "cancelled") or not info:
                bid = None
        if not bid and f1 is None:
            # 最後の区間は終わりのフレームが要る（Hypit は start-frame だけを受け付けない）。前の区間の Build から本編の長さを読む
            tl = None
            for pb in (load_state(slug).get("parts") or {}).values():
                tl = record_timeline(slug, pb)
                if tl:
                    break
            if not tl:
                raise EpError("本編の長さ（フレーム）がわかりません。区間が1つだけの短い動画は ep.py build final を使ってください")
            rng = (f0 / fps, tl["frames"] / fps)
        if not bid:
            comp = compile_episode(slug, "preview", preview=rng, keep=rng)   # 投入するのは区間の素材だけ読む版
            bid = submit(slug, comp, "part", yes=False)
            state = load_state(slug)
            state.setdefault("parts", {})[key] = bid
            save_state(slug, state)
        print(f"区間 {k}/{len(parts)}（{span}）: Build {bid} を待っています…")
        run(HYPIT + ["status", bid, "--watch"], check=False)
        b = record_build(slug, bid)
        if b.get("outcome") != "complete":
            raise EpError(f"区間 {k} の Build が {b.get('outcome')} で終わりました（npm exec --no -- hypit logs {bid} --lines 80）")
        record_timeline(slug, bid)
        tmp = out.with_suffix(".tmp.mp4")
        run(HYPIT + ["get", bid, "--output", "preview.video", "--to", rel(tmp, ROOT)])
        tmp.rename(out)
        print(f"区間 {k}/{len(parts)}: {probe_duration(out):.1f}秒")
    for pb in (load_state(slug).get("parts") or {}).values():
        if record_timeline(slug, pb):
            break
    lst = pdir / "concat.txt"
    lst.write_text("".join(f"file '{f.name}'\n" for f in files), encoding="utf-8")
    # 映像はそのままつなぐ。音は区間ごとにほどいて映像と同じ長さ（サンプル単位）に切ってからつなぐ
    # （AAC のままつなぐと、各区間の末尾の詰め物で継ぎ目ごとに約20msの無音とずれが入る）
    raw = d / "build" / "final-parts.mkv"
    sr = 48000
    ins, chains = [], []
    for i, f in enumerate(files, 1):
        ins += ["-i", str(f)]
        n = int(round(probe_duration(f) * sr))
        chains.append(f"[{i}:a]aresample={sr},atrim=end_sample={n},asetpts=N/SR/TB[a{i}]")
    fc = ";".join(chains) + ";" + "".join(f"[a{i}]" for i in range(1, len(files) + 1)) + \
        f"concat=n={len(files)}:v=0:a=1[a]"
    run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst)] + ins +
        ["-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "pcm_f32le", str(raw)])
    final = d / "output" / f"{slug}.mp4"
    state = load_state(slug)
    state["final_raw"] = rel(raw, ROOT)
    save_state(slug, state)
    export_video(slug, raw, final)
    state = load_state(slug)
    state["final_video"] = rel(final, ROOT)
    save_state(slug, state)
    print(f"書き出し: {rel(final, ROOT)}（{probe_duration(final):.1f}秒）")


def cmd_animatic(args):
    preview = parse_range(args.range) if args.range else None
    comp = compile_episode(args.slug, "preview" if preview else "final", dryrun=True, fast=args.fast, preview=preview)
    print(f"compile(dryrun): {rel(comp['author'], ROOT)}")
    bid = submit(args.slug, comp, "animatic-preview" if preview else "animatic", yes=False)
    wait_build(args.slug, bid)


def cmd_pricing(args):
    comp = compile_episode(args.slug, args.stage)
    run(HYPIT + ["pricing", rel(comp["run"], ROOT)], check=False)


def parse_range(s: str):
    a, b = s.split(":")
    return (float(a), float(b))


def record_build(slug: str, bid: str) -> dict:
    data, _ = hypit_json(["inspect", bid])
    b = data.get("build") or {}
    state = load_state(slug)
    names = [o["name"] for o in b.get("outputs", [])]
    for n in names:
        if not n.endswith((".video",)):
            state.setdefault("outputs", {})[n] = bid
    for e in state.get("builds", []):
        if e["id"] == bid:
            e["status"] = b.get("outcome", "unknown")
            e["finished"] = b.get("finishedAt")
    save_state(slug, state)
    print(f"記録: {bid} の成果物 {len(names)}件（outcome={b.get('outcome')}）")
    exported = [p for p in (export_output(slug, bid, n) for n in names) if p]
    if exported:
        print(f"  media/ に {len(exported)}件を書き出し")
    return b


MEDIA_TYPES = {".wav": "audio/wav", ".mp3": "audio/mpeg", ".m4a": "audio/mp4", ".ogg": "audio/ogg", ".flac": "audio/flac",
               ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def media_file(slug: str, name: str) -> Path | None:
    """生成物のファイル（productions/<slug>/media/ に書き出したもの）を探す。"""
    base = name.rsplit(".", 1)[0]
    sub = "voice" if name.endswith(".audio") else "images"
    for p in sorted((ep_dir(slug) / "media" / sub).glob(base + ".*")):
        if p.suffix in MEDIA_TYPES:
            return p
    return None


def export_output(slug: str, bid: str, name: str) -> Path | None:
    """Build Result の音声・画像を media/ にファイルとして書き出す（別のマシン/セッションでも再利用できるように）。"""
    if not name.endswith((".audio", ".image")):
        return None
    have = media_file(slug, name)
    if have:
        return have
    base = name.rsplit(".", 1)[0]
    sub = "voice" if name.endswith(".audio") else "images"
    exts = [".wav", ".mp3", ".m4a", ".ogg"] if sub == "voice" else [".png", ".jpg", ".webp"]
    d = ep_dir(slug) / "media" / sub
    d.mkdir(parents=True, exist_ok=True)
    for ext in exts:
        dst = d / (base + ext)
        r = run(HYPIT + ["get", bid, "--output", name, "--to", rel(dst, ROOT)], check=False, capture=True)
        if r.returncode == 0 and dst.exists():
            return dst
    print(f"  注意: {name} を書き出せませんでした（{bid}）")
    return None


def local_build_ids() -> set:
    data, _ = hypit_json(["builds", "--limit", "1000"], check=False)
    if not data:
        data, _ = hypit_json(["builds"], check=False)
    return {b["id"] for b in data.get("builds", []) if b.get("outcome") in ("complete", "failed", "cancelled")}


def measure_voice(slug: str):
    """voice の成果物から章ごとの音声の長さを実測し、state.durations に保存する。"""
    state = load_state(slug)
    ep = Episode(slug, load_config())
    total_chars = total_secs = 0
    for ch in ep.chapters:
        name = f"{ch['vo']}.audio"
        bid = state.get("outputs", {}).get(name)
        if not bid:
            continue
        dst = media_file(slug, name) or export_output(slug, bid, name)
        if not dst:
            continue
        secs = probe_duration(dst)
        state.setdefault("durations", {})[ch["vo"]] = secs
        total_chars += len(ch["speech"])
        total_secs += secs
        print(f"  {ch['seg']}: {secs:.1f}秒（{len(ch['speech'])}字, {len(ch['speech']) / secs:.2f}字/秒） {rel(dst, ROOT)}")
    if total_secs:
        state["measured_cps"] = round(total_chars / total_secs, 2)
        print(f"実測の読み上げ速度: {state['measured_cps']}字/秒（config の chars_per_second={ep.cps}）")
    save_state(slug, state)


def probe_duration(path: Path) -> float:
    p = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)], capture=True)
    return float(p.stdout.strip())


def wait_build(slug: str, bid: str | None):
    state = load_state(slug)
    if not bid:
        pend = [b for b in state.get("builds", []) if b.get("status") == "submitted"]
        if not pend:
            print("待っている Build はありません")
            return
        bid = pend[-1]["id"]
    entry = next((b for b in state.get("builds", []) if b["id"] == bid), {"stage": "?"})
    print(f"Build {bid}（{entry.get('stage')}）の完了を待っています…")
    run(HYPIT + ["status", bid, "--watch"], check=False)
    b = record_build(slug, bid)
    if b.get("outcome") != "complete":
        print(f"Build は complete になりませんでした: {b.get('outcome')}。`npm exec --no -- hypit logs {bid} --lines 80` を確認。"
              "完了済みの成果物は記録済みなので、直してから同じステージを再実行すると続きから進みます。")
        sys.exit(2)
    stage = entry.get("stage")
    d = ep_dir(slug)
    if stage == "voice":
        measure_voice(slug)
    elif stage in ("final", "animatic", "animatic-preview", "preview"):
        out_name = "final.video"
        data, _ = hypit_json(["inspect", bid])
        names = [o["name"] for o in (data.get("build") or {}).get("outputs", [])]
        if "preview.video" in names:
            out_name = "preview.video"
        raw = d / "build" / f"{stage}-{bid[-6:]}.mp4"
        run(HYPIT + ["get", bid, "--output", out_name, "--to", rel(raw, ROOT)])
        final = d / "output" / (f"{slug}.mp4" if stage == "final" else f"{slug}-{stage}.mp4")
        state = load_state(slug)
        state[f"{stage}_raw"] = rel(raw, ROOT)
        save_state(slug, state)
        export_video(slug, raw, final, placeholder=bool(entry.get("placeholder_voice")))
        state = load_state(slug)
        state[f"{stage}_video"] = rel(final, ROOT)
        save_state(slug, state)
        print(f"書き出し: {rel(final, ROOT)}")
    elif stage == "thumb":
        compose_thumbnail(slug)


def subtitle_cfg(cfg: dict) -> dict:
    return dict({"enabled": False, "font": "Noto Sans JP", "size": 54, "outline": 4, "shadow": 1,
                 "max_line": 24, "max_cue": 40, "margin_bottom": 40, "safe_bottom": 100}, **(cfg.get("subtitles") or {}))


def make_subtitles(slug: str) -> tuple[Path, Path, int] | None:
    """ElevenLabs の文字タイミング（media/voice/*.align.json）から字幕を作る。
    build/subs.ass（焼き込み用）と youtube/captions.srt（YouTube の字幕ファイル用）。タイミングが無ければ None。"""
    import subs
    cfg = load_config()
    sc = subtitle_cfg(cfg)
    ep = Episode(slug, cfg)
    cues = []
    for t, ch in chapter_starts(slug):
        al = align_for(slug, ch["vo"])
        if not al:
            return None
        cues += subs.chapter_cues(ch["scenes"], displayed, al, t, int(sc["max_line"]), int(sc["max_cue"]))
    cues = subs.finish(cues)
    d = ep.dir
    (d / "build").mkdir(parents=True, exist_ok=True)
    (d / "youtube").mkdir(parents=True, exist_ok=True)
    ass, srt = d / "build" / "subs.ass", d / "youtube" / "captions.srt"
    subs.write_ass(cues, ass, sc, (cfg["video"]["width"], cfg["video"]["height"]))
    subs.write_srt(cues, srt)
    return ass, srt, len(cues)


def _rename_font(name: bytes, family: str, style: str) -> bytes:
    """name 表の書体名（1・4・6・16・17）を family / style に書き換える。"""
    import struct
    fmt, cnt, so = struct.unpack(">HHH", name[:6])
    if fmt != 0:
        return name
    new = {1: family, 2: style, 4: f"{family} {style}", 6: f"{family.replace(' ', '')}-{style}", 16: family, 17: style}
    recs, store = [], b""
    for i in range(cnt):
        pid, eid, lid, nid, ln, off = struct.unpack(">HHHHHH", name[6 + 12 * i: 18 + 12 * i])
        raw = name[so + off: so + off + ln]
        if nid in new:
            raw = new[nid].encode("utf-16-be" if pid in (0, 3) else "latin-1")
        recs.append(struct.pack(">HHHHHH", pid, eid, lid, nid, len(raw), len(store)))
        store += raw
    return struct.pack(">HHH", 0, cnt, 6 + 12 * cnt) + b"".join(recs) + store


def woff_to_sfnt(src: Path, dst: Path, rename: tuple[str, str] | None = None):
    """WOFF（1.0）を OTF/TTF に戻す（標準ライブラリだけ）。libass は WOFF のままだと名前で選べず、
    ほかの書体（中国語の WenQuanYi など）に置き換えてしまうため。"""
    import struct
    import zlib
    b = src.read_bytes()
    sig, flavor, _length, num = struct.unpack(">4sIIH", b[:14])
    if sig != b"wOFF":
        raise EpError(f"{src.name} は WOFF ではありません")
    tables = []
    for i in range(num):
        tag, off, comp, orig, csum = struct.unpack(">4sIIII", b[44 + 20 * i: 64 + 20 * i])
        data = b[off: off + comp]
        if comp < orig:
            data = zlib.decompress(data)
        tables.append((tag, csum, data))
    if rename:                           # 書体名を付け直す（@fontsource の太字は名前が「Noto Sans JP Thin」になっている）
        tables = [(t, c, _rename_font(d, *rename) if t == b"name" else d) for t, c, d in tables]
    tables.sort(key=lambda t: t[0])
    es = max(k for k in range(16) if 2 ** k <= num)
    sr = 16 * 2 ** es
    head = struct.pack(">IHHHH", flavor, num, sr, es, num * 16 - sr)
    off = 12 + 16 * num
    recs, body = [], b""
    for tag, csum, data in tables:
        recs.append(struct.pack(">4sIII", tag, csum, off + len(body), len(data)))
        body += data + b"\0" * (-len(data) % 4)
    dst.write_bytes(head + b"".join(recs) + body)


def subtitle_fonts() -> Path:
    """libass に渡すフォントの置き場（Noto Sans JP 太字。@fontsource の WOFF を OTF に戻して置く）。"""
    fdir = ROOT / "build" / "fonts"
    fdir.mkdir(parents=True, exist_ok=True)
    src = ROOT / "node_modules/@fontsource/noto-sans-jp/files/noto-sans-jp-japanese-700-normal.woff"
    dst = fdir / "NotoSansJP-Bold-japanese.otf"
    for old in fdir.glob("*.woff"):
        old.unlink()                     # WOFF が残っていると libass が先に読んで選び損ねる
    if src.exists() and not dst.exists():
        woff_to_sfnt(src, dst, rename=("Noto Sans JP", "Bold"))
    return fdir


def export_video(slug: str, raw: Path, final: Path, placeholder: bool = False):
    """Hypit の書き出しに、字幕の焼き込み（subtitles.enabled）と音量そろえ（-14 LUFS）をかけて output/ に置く。
    仮の声（無音）の下書きでは音量をそろえない（BGM だけが持ち上がるため）。"""
    cfg = load_config()
    sc = subtitle_cfg(cfg)
    made = make_subtitles(slug) if sc["enabled"] and not placeholder else None
    if not made:
        if placeholder:
            final.parent.mkdir(parents=True, exist_ok=True)
            run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-c", "copy", "-movflags", "+faststart", str(final)])
        else:
            loudnorm(raw, final)
        return
    ass, srt, n = made
    print(f"字幕 {n}枚を焼き込みます（{rel(srt, ROOT)} も書き出し）")
    # 時刻はコマ番号から作り直す（mkv の時刻はミリ秒単位なので、そのままだと固定30fpsへの変換でコマが1枚重複し、以後が1コマずれる）
    fps = int(cfg["video"].get("fps", 30))
    vf = f"setpts=N/({fps}*TB),subtitles=filename={ass}:fontsdir={subtitle_fonts()}"
    final.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-loglevel", "error", "-stats", "-y", "-i", str(raw), "-vf", vf,
         "-r", str(fps), "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
         "-af", loud_filter(raw), "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", str(final)])


def kanji_left(ep) -> dict:
    """読み表を当てた後も読み上げ文に残る漢字（シーンID → 漢字の並び）。"""
    return {s["id"]: KANJI_RE.findall(s["spoken"]) for s in ep.scenes if KANJI_RE.search(s["spoken"])}


def cmd_yomi(args):
    """読み上げ文の漢字が読み表（research/yomi.yaml）で全部かなになっているかを確かめ、確認表を書き出す。"""
    cfg = load_config()
    cfg["voice"].setdefault("elevenlabs", {})["kana"] = True    # この確認はかなに開く前提で行う
    ep = Episode(args.slug, cfg)
    path = ep.dir / "research" / "yomi.yaml"
    left = kanji_left(ep)
    if args.init and left:
        ctx = {}
        for s in ep.scenes:
            for m in KANJI_RE.finditer(s["spoken"]):
                ctx.setdefault(m.group(0), s["spoken"][max(0, m.start() - 4):m.end() + 4])
        head = "" if path.exists() else ("# 読み上げ用の読み表（表記: よみ）。ElevenLabs に渡す前に漢字をすべてひらがなに開く。字幕は漢字のまま。\n"
                                         "# 長い表記から先に当てる。送りがなで読みが変わる字は送りがなまで含めて書く（出す: だす / 出る: でる）。\n")
        add = [f'"{w}": ""   # …{c}…' for w, c in sorted(ctx.items(), key=lambda x: (-len(x[0]), x[0]))]
        with path.open("a", encoding="utf-8") as f:
            f.write(head + "\n# ---- 未記入（ep.py yomi --init が追加。読みを書く）\n" + "\n".join(add) + "\n")
        print(f"{path.relative_to(ROOT)} に未記入の語を {len(add)}件 追加しました。読みを書いてから、もう一度実行してください。")
        return
    # 確認表：どの表記をどう読ませたか（回数と例）
    table, pat = ep.yomi, ep.yomi_re
    used, example = {}, {}
    if pat:
        for s in ep.scenes:
            base = spoken(s["text"])
            for m in pat.finditer(base):
                k = m.group(0)
                used[k] = used.get(k, 0) + 1
                example.setdefault(k, base[max(0, m.start() - 6):m.end() + 6])
    lines = [f"# 読みの確認表: {args.slug}", "",
             "読み上げ（ElevenLabs）に渡す前に、漢字をこの読みでひらがなに開いています。字幕は漢字のままです。",
             "読みがおかしいものがあれば `research/yomi.yaml` を直して `ep.py gen voice` で作り直します（直した章だけ再課金）。", "",
             "| 表記 | よみ | 回数 | 例 |", "|---|---|---|---|"]
    for k in sorted(used, key=lambda k: (-used[k], k)):
        lines.append(f"| {k} | {table[k]} | {used[k]} | …{example[k]}… |")
    unused = [k for k in table if k not in used]
    if unused:
        lines += ["", f"台本に出てこない表記（{len(unused)}件）: " + "、".join(unused)]
    out = ep.dir / "research" / "yomi-check.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    chars = sum(len(c["speech"]) for c in ep.chapters)
    print(f"読み表 {len(table)}語（台本で使ったもの {len(used)}語）→ 確認表 {out.relative_to(ROOT)}")
    print(f"読み上げ文 {chars:,}字（{len(ep.chapters)}章）")
    if left:
        print(f"漢字が残っているシーン {len(left)}件（ep.py yomi {args.slug} --init で未記入の語を読み表に足せます）:")
        for sid, ws in left.items():
            print(f"  {sid}: {'、'.join(ws)}")
        raise SystemExit(1)
    print("漢字の残り: 0（すべてかなで読み上げます）")


def cmd_subs(args):
    """字幕を作り直す。--burn なら、記録してある書き出し（state の <stage>_raw）に焼き込み直す（本編の再レンダリング不要）。"""
    made = make_subtitles(args.slug)
    if not made:
        raise EpError("ElevenLabs の文字タイミング（media/voice/*.align.json）がありません。先に gen voice を実行してください。")
    ass, srt, n = made
    print(f"字幕 {n}枚: {rel(ass, ROOT)} / {rel(srt, ROOT)}")
    if args.burn:
        state = load_state(args.slug)
        raw = state.get(f"{args.stage}_raw")
        if not raw or not (ROOT / raw).exists():
            raise EpError(f"{args.stage} の書き出し（Hypit の出力）が記録されていません。先に build {args.stage} を実行してください。")
        d = ep_dir(args.slug)
        final = d / "output" / (f"{args.slug}.mp4" if args.stage == "final" else f"{args.slug}-{args.stage}.mp4")
        export_video(args.slug, ROOT / raw, final)
        print(f"書き出し: {rel(final, ROOT)}")


def loud_filter(src: Path, target: float = -14.0) -> str:
    """YouTube 向けに -14 LUFS へそろえる音声フィルタ。全体に一定の音量をかけ、ピークだけをリミッターで抑える。
    （loudnorm の動的モードは、ナレーションの合間に BGM を持ち上げて「ふわっ」と大きくするので使わない）
    リミッターは 4 倍にアップサンプリングしてからかける（サンプル間のピーク＝トゥルーピークも抑えるため。
    48kHz のままだと AAC にしたあとピークが 0 dBFS を超えることがあった）。"""
    i = lufs(src)
    if i is None:
        return "loudnorm=I=-14:TP=-1.5:LRA=11"
    return f"volume={target - i:.2f}dB,aresample=192000,alimiter=limit=0.84:level=false,aresample=48000"


def loudnorm(src: Path, dst: Path):
    """YouTube 向けに音量をそろえる（-14 LUFS・ピーク -1.5 dB）。映像は再エンコードしない。"""
    dst.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-c:v", "copy", "-af",
         loud_filter(src), "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", str(dst)])


def cmd_wait(args):
    wait_build(args.slug, args.build)


def cmd_record(args):
    b = record_build(args.slug, args.build)
    entry = next((x for x in load_state(args.slug).get("builds", []) if x["id"] == args.build), None)
    if entry and entry.get("stage") == "voice" and b.get("outcome") == "complete":
        measure_voice(args.slug)


def cmd_contact(args):
    from PIL import Image, ImageDraw, ImageFont
    cfg = load_config()
    ep = Episode(args.slug, cfg)
    state = load_state(args.slug)
    tiles = []
    for s in ep.scenes:
        if s["type"] == PHOTO:
            name = f"{s['image']}.image"
            bid = state.get("outputs", {}).get(name)
            dst = media_file(args.slug, name) or (export_output(args.slug, bid, name) if bid else None)
            tiles.append((s["id"], dst))
        elif s["type"] == VIDEO:
            v = media_for(args.slug, s["video"])
            fr = None
            if v:
                fr = ep.dir / "review" / f"_{s['video']}.jpg"
                run(["ffmpeg", "-loglevel", "error", "-y", "-ss", "1", "-i", str(v), "-frames:v", "1", "-vf", "scale=480:-1", str(fr)], check=False)
            tiles.append((s["id"], fr if fr and fr.exists() else None))
        else:
            p = ep.dir / "cards" / f"{s['card']}.png"
            tiles.append((s["id"], p if p.exists() else None))
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 26)
    except OSError:
        font = ImageFont.load_default()
    W, Hh, cols, per = 480, 270, 5, 30
    out = []
    for page in range(0, len(tiles), per):
        chunk = tiles[page:page + per]
        rows = math.ceil(len(chunk) / cols)
        sheet = Image.new("RGB", (cols * W + (cols + 1) * 8, rows * (Hh + 8) + 8), (40, 40, 40))
        for i, (sid, p) in enumerate(chunk):
            r, c = divmod(i, cols)
            x, y = 8 + c * (W + 8), 8 + r * (Hh + 8)
            if p:
                im = Image.open(p).convert("RGB")
                im = im.resize((W, int(W * im.height / im.width)))
                sheet.paste(im.crop((0, 0, W, Hh)), (x, y))
            d = ImageDraw.Draw(sheet)
            d.rectangle([x, y, x + 86, y + 34], fill=(0, 0, 0))
            d.text((x + 6, y + 3), sid, font=font, fill=(255, 230, 120))
        path = ep.dir / "review" / f"contact-{page // per + 1:02d}.jpg"
        sheet.save(path, quality=85)
        out.append(rel(path, ROOT))
    print("コンタクトシート: " + ", ".join(out))


def load_meta(slug: str) -> dict:
    p = ep_dir(slug) / "youtube/meta.yaml"
    if not p.exists():
        return {}
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {}


def compose_thumbnail(slug: str):
    d = ep_dir(slug)
    meta = load_meta(slug)
    th = meta.get("thumbnail") or {}
    state = load_state(slug)
    bid = state.get("outputs", {}).get("thumb-bg.image")
    bg = media_file(slug, "thumb-bg.image") or (export_output(slug, bid, "thumb-bg.image") if bid else None)
    if not bg:
        raise EpError("サムネ背景がありません。`python3 tools/ep.py build <slug> thumb --yes` → wait を先に実行")
    tdir = d / "build" / "thumb"
    tdir.mkdir(parents=True, exist_ok=True)
    ctx = {"node_modules_rel": cards.node_modules_rel(str(tdir), str(ROOT)), "channel": ""}
    for old in tdir.glob("thumbnail*.html"):
        old.unlink()

    def page(t):
        if t.get("style") == "kieru":           # 「〇〇が消える!?」型（オーナーの公開版で伸びた型）
            return cards.thumbnail_kieru_html(rel(bg, tdir), t, ctx)
        return cards.thumbnail_html(rel(bg, tdir), t.get("line1", ""), t.get("line2", ""), ctx)

    pages = {"thumbnail": th}
    for alt in meta.get("thumbnail_alt") or []:      # YouTube の「テストと比較」用の別案（背景は同じ・無料）
        pages[f"thumbnail-{alt.get('name', len(pages))}"] = alt
    for name, t in pages.items():
        (tdir / f"{name}.html").write_text(page(t), encoding="utf-8")
    run(HYPIT + ["capture", "run", "tools/capture-cards.mjs", "--", rel(tdir, ROOT), "--force"])
    for name in pages:
        shutil.copy(tdir / f"{name}.png", d / "youtube" / f"{name}.png")
        print(f"サムネイル: {rel(d / f'youtube/{name}.png', ROOT)}")


def cmd_thumbnail(args):
    state = load_state(args.slug)
    cfg = load_config()
    if cfg["images"].get("provider") == "openai" and not media_file(args.slug, "thumb-bg.image"):
        if not args.yes:
            print("サムネ背景の生成（OpenAI・有料1枚）が必要です。承認後に --yes を付けて再実行してください。")
            sys.exit(3)
        _gen_thumb(args.slug, cfg)
    if "thumb-bg.image" not in state.get("outputs", {}) and not media_file(args.slug, "thumb-bg.image"):
        comp = compile_episode(args.slug, "thumb")
        bid = submit(args.slug, comp, "thumb", args.yes)
        wait_build(args.slug, bid)
        return
    compose_thumbnail(args.slug)


# ---- AI 一枚絵のサムネ（ChatGPT と同じ OpenAI の画像モデルで、文字まで1枚で描く。参考チャンネルの型）

THUMB_AI_BASE = (
    "A YouTube thumbnail for a Japanese technology news channel, 16:9 landscape. "
    "Photorealistic, hyper-detailed commercial key visual with vivid saturated colors, bright midday sunlight, "
    "a deep blue sky with a few white clouds, high contrast and sharp focus. "
    "{scene} "
    "In the background: a clean modern Japanese factory or facility, and a large Japanese national flag "
    "(a plain white field with a single red disc, nothing else on it) waving prominently in the upper right. "
    "{fuji}"
    "The main subject is huge, fully visible and sharp, placed in the upper 60% of the frame, with glowing cyan-blue light accents. "
)
THUMB_AI_TEXT = {
    # 下に2行（黄色→水色）。参考チャンネルでいちばん多い型
    "bottom2": (
        "In the lower 38% of the frame, exactly two lines of enormous Japanese text, centered, each line spanning nearly the full width. "
        "Line 1: 「{line1}」 in an ultra-bold heavy Japanese gothic typeface, bright yellow-to-orange vertical gradient fill, "
        "thick black outline, thin white outer outline and a soft drop shadow. "
        "Line 2: 「{line2}」 in the same typeface, bright cyan-to-deep-blue vertical gradient fill, thick black outline, "
        "thin white outer outline and a soft drop shadow. "
    ),
    # 赤い札＋白い箱（参考チャンネルの新しい型：「人手不足／国産の人型ロボット」）
    "label": (
        "In the lower-left 40% of the frame, two stacked text boxes, slightly tilted: "
        "first a red rectangular label with 「{line1}」 in ultra-bold white Japanese gothic letters, "
        "then below it a larger white rectangular box with 「{line2}」 in ultra-bold black Japanese gothic letters, "
        "both boxes with a thin black border and a drop shadow. "
    ),
}
# 「〇〇が消える!?」型（EP1・EP2 で伸びた型）を一枚絵で：左に文字、右に主役。文字の配置は合成版（cards.thumbnail_kieru_html）と同じ
THUMB_AI_BASE_KIERU = (
    "A YouTube thumbnail for a Japanese technology news channel, landscape. "
    "Photorealistic, hyper-detailed commercial key visual with vivid saturated colors, bright daylight, "
    "a deep blue sky with a few white clouds, high contrast and sharp focus. "
    "{scene} "
    "{vanish}"
    "Composition: the main subject is huge, sharp and glowing with cyan-blue light accents, filling the right 55% of the frame. "
    "A large Japanese national flag (a plain white field with a single red disc, nothing else on it) waves behind the main subject, "
    "in the middle right. "
    "{fuji}"
    "The left 45% of the frame is simpler and slightly darker (a soft dark gradient from the left edge) so the text stands out. "
)
THUMB_AI_TEXT_KIERU = (
    "Exactly four text elements, all in an ultra-bold heavy Japanese gothic typeface like a TV variety-show caption, with drop shadows: "
    "(1) upper left: 「{top}」 in pure white with a thick black outline, about 12% of the frame height. "
    "(2) directly below it on the left, the largest element of the whole image: 「{main}」, about 28% of the frame height "
    "and up to 60% of the frame width, bright yellow-to-orange vertical gradient fill, a thick red outline and a thicker black outer outline, "
    "tilted slightly up to the right. "
    "(3) near the bottom: a full-width dark navy semi-transparent band, with 「{bottom}」 centered in it in a bright cyan-to-white "
    "gradient fill with a black outline, spanning most of the width. "
    "(4) upper right corner: a small red rectangular badge with a thick white border, tilted slightly counterclockwise, "
    "with 「{badge}」 in white. "
)
THUMB_AI_RULES = (
    "The picture will be cropped to 16:9 by cutting about 8% off the top and 8% off the bottom: keep every letter and the badge "
    "at least 11% of the image height away from the top and bottom edges. "
    "Render every Japanese character exactly as given, with no missing, extra or altered characters, no translation and no romaji. "
    "No other text anywhere in the image. No logos, brand names, emblems, signage, license plates or watermarks. "
    "No recognizable real person; any worker is small, seen from behind, face not visible."
)


def thumb_ai_items(meta: dict) -> list[dict]:
    return [t for t in (meta.get("thumbnail_ai") or []) if (t.get("line1") or t.get("main")) and t.get("scene")]


def thumb_ai_label(t: dict) -> str:
    if t.get("layout") == "kieru":
        return f"{t.get('top', '')}／{t['main']}／{t.get('bottom', '')}＋札「{t.get('badge', '')}」"
    return f"{t['line1']} ／ {t.get('line2', '')}"


def thumb_ai_prompt(t: dict) -> str:
    fuji = "Snow-capped Mount Fuji rises in the far distance. " if t.get("fuji") else ""
    if t.get("layout") == "kieru":
        vanish = (t.get("vanish") or "").strip()
        base = THUMB_AI_BASE_KIERU.format(scene=t["scene"].strip(), vanish=f"{vanish} " if vanish else "", fuji=fuji)
        text = THUMB_AI_TEXT_KIERU.format(top=t.get("top", ""), main=t["main"], bottom=t.get("bottom", ""), badge=t.get("badge", ""))
        return prompt_text(base + text + THUMB_AI_RULES)
    text = THUMB_AI_TEXT[t.get("layout", "bottom2")].format(line1=t["line1"], line2=t.get("line2", ""))
    return prompt_text(THUMB_AI_BASE.format(scene=t["scene"].strip(), fuji=fuji) + text + THUMB_AI_RULES)


def write_thumb_ai_prompts(slug: str, items: list[dict]) -> Path:
    """ChatGPT（画像生成）にそのまま貼れる形でも残す。オーナーが ChatGPT で作るときは API の料金がかからない。"""
    d = ep_dir(slug)
    lines = ["# AI サムネのプロンプト（ChatGPT にそのまま貼る）", "",
             "手順・チェック・直し方は `channel/style/chatgpt-thumbnail.md`（ChatGPT 用の指示書）。",
             "ChatGPT で「画像を作成」を選び、下の枠の中を1つずつ貼る。横長で出す。出来たら上下を切って 1280×720 にする。",
             "出来た画像は、文字が1字ずつ正しいか（とくに数字・送りがな・「!?」）を確かめてから使う。",
             f"API で作るとき: `python3 tools/ep.py thumbai {slug}`（有料・承認後に --yes）→ youtube/thumbnail-ai-<name>.jpg", ""]
    for t in items:
        lines += [f"## {t.get('name', '?')}：{thumb_ai_label(t)}", "", "```", thumb_ai_prompt(t), "```", ""]
    p = d / "youtube" / "thumbnail-prompts.md"
    p.write_text("\n".join(lines), encoding="utf-8")
    return p


def cmd_thumbai(args):
    """meta.yaml の thumbnail_ai から、文字まで入った1枚絵のサムネを OpenAI で作る（有料・1案1枚）。"""
    from PIL import Image
    slug, cfg = args.slug, load_config()
    items = thumb_ai_items(load_meta(slug))
    if args.only:
        items = [t for t in items if t.get("name") in args.only.split(",")]
    if not items:
        raise EpError("youtube/meta.yaml に thumbnail_ai（name・line1・line2・scene）がありません")
    print(f"プロンプト: {rel(write_thumb_ai_prompts(slug, items), ROOT)}（ChatGPT に貼る用）")
    oi = cfg["images"]["openai"]
    state = load_state(slug)
    done = state.setdefault("thumb_ai", {})
    todo = []
    for t in items:
        key = h8(thumb_ai_prompt(t), oi["model"])
        src = ep_dir(slug) / "media" / "images" / f"thumb-ai-{t['name']}-{key}.png"
        if src.exists() and not args.force:
            print(f"  {t['name']}: 作成済み（再利用）")
        else:
            todo.append((t, key, src))
    if todo and not args.yes:
        print(f"有料: {len(todo)}枚 → OpenAI {oi['model']} 1536x1024 quality={oi.get('thumbnail_quality', 'high')}"
              f"（1枚＝これまでのサムネ背景1枚と同じ）。承認後に --yes を付けて再実行してください。")
        sys.exit(3)
    for t, key, src in todo:
        img, usage = gen.openai_image(thumb_ai_prompt(t), oi["model"], "1536x1024", oi.get("thumbnail_quality", "high"))
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_bytes(img)
        done[t["name"]] = {"key": key, "file": src.name}
        state.setdefault("usage", []).append({"what": f"thumb-ai-{t['name']}", "model": oi["model"], "usage": usage})
        save_state(slug, state)
    for t in items:
        key = h8(thumb_ai_prompt(t), oi["model"])
        src = ep_dir(slug) / "media" / "images" / f"thumb-ai-{t['name']}-{key}.png"
        if not src.exists():
            continue
        im = Image.open(src).convert("RGB")
        w, h = im.size
        nh = int(w * 9 / 16)                     # 1536x1024 → 中央を 16:9 に（上下を少し切る）
        top = max(0, (h - nh) // 2)
        im = im.crop((0, top, w, top + nh)).resize((1280, 720), Image.LANCZOS)
        dst = ep_dir(slug) / "youtube" / f"thumbnail-ai-{t['name']}.jpg"
        im.save(dst, "JPEG", quality=92)       # YouTube のサムネは 2MB まで
        print(f"サムネイル（AI）: {rel(dst, ROOT)}  ← 文字が正しいか必ず目で確かめる")


def durations_key(slug: str, ep=None) -> str:
    ep = ep or Episode(slug, load_config())
    d = load_state(slug).get("durations", {})
    return h8(json.dumps([d.get(c["vo"]) for c in ep.chapters]), ep.gap, ep.fps)


def record_timeline(slug: str, bid: str) -> dict | None:
    """完了した Build から、本編の長さ（フレーム）と各章の開始フレームを読んで state に残す。
    音声の長さからの推定は1章あたり1フレームほどずれるので、字幕・チャプター・最後の区間の終わりはこちらを使う。"""
    ep = Episode(slug, load_config())
    key = durations_key(slug, ep)
    state = load_state(slug)
    if (state.get("timeline") or {}).get("key") == key:
        return state["timeline"]
    tmp = Path(tempfile.mkdtemp(prefix="tl-"))
    try:
        def value(name):
            run(HYPIT + ["get", bid, "--output", name, "--to", str(tmp / name)], check=False, capture=True)
            f = tmp / name / "value.json"
            return json.loads(f.read_text(encoding="utf-8"))["value"] if f.exists() else None
        tl = value("program.timeline")
        starts = {}
        for ch in ep.chapters:
            w = value(f"program.{ch['seg']}")
            if not w:
                return None
            starts[ch["seg"]] = w["span"]["startFrame"]
        if not tl:
            return None
        info = {"key": key, "build": bid, "frames": tl["frameCount"], "fps": ep.fps, "starts": starts}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    state = load_state(slug)
    state["timeline"] = info
    save_state(slug, state)
    return info


def chapter_starts(slug: str, exact: bool = True) -> list:
    """各章の開始秒。exact なら Hypit の実際の位置（record_timeline で記録済みのとき）、無ければ音声の長さからの推定。"""
    cfg = load_config()
    ep = Episode(slug, cfg)
    state = load_state(slug)
    tl = state.get("timeline") or {}
    if exact and tl.get("key") == durations_key(slug, ep) and all(c["seg"] in tl["starts"] for c in ep.chapters):
        return [(tl["starts"][c["seg"]] / tl["fps"], c) for c in ep.chapters]
    t, out = 0.0, []
    for ch in ep.chapters:
        secs = state.get("durations", {}).get(ch["vo"])
        if secs is None:
            secs = ep.est_seconds(len(ch["speech"]))
        out.append((t, ch))
        t += secs + ep.gap
    return out


def fmt_ts(t: float) -> str:
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}" if t >= 3600 else f"{t // 60}:{t % 60:02d}"


def cmd_youtube(args):
    d = ep_dir(args.slug)
    meta = load_meta(args.slug)
    if not meta.get("title"):
        raise EpError("youtube/meta.yaml の title が空です（/yt-meta で作成）")
    cfg = load_config()
    lines = []
    for i, (t, ch) in enumerate(chapter_starts(args.slug)):
        if i == 0:
            lines.append(f"0:00 {ch['title'] or meta.get('intro_chapter', 'はじめに')}")
        elif ch["title"]:                       # 見出しのない章（答え・CTA）は前の章に含める
            lines.append(f"{fmt_ts(t)} {ch['title']}")
    use_chapters = bool((cfg.get("publish") or {}).get("chapters"))
    block = ("▼チャプター\n" + "\n".join(lines)) if use_chapters else ""
    desc = (meta.get("description") or "").replace("{{CHAPTERS}}", block)
    desc = re.sub(r"\n{3,}", "\n\n", desc)
    ep = Episode(args.slug, cfg)
    if ep.uses_map and cards.MAP_CREDIT not in desc:
        desc = desc.rstrip() + "\n\n" + cards.MAP_CREDIT
    (d / "youtube/title.txt").write_text(meta["title"].strip() + "\n", encoding="utf-8")
    (d / "youtube/description.txt").write_text(desc.strip() + "\n", encoding="utf-8")
    tags = meta.get("tags") or []
    (d / "youtube/tags.txt").write_text("\n".join(tags) + "\n", encoding="utf-8")
    # 提携・公式素材の台帳（公開前にオーナーが権利を確認する）とクレジット
    if ep.sources:
        rows = ["| シーン | 種類 | 権利者 | 根拠 | 区間 | URL |", "|---|---|---|---|---|---|"]
        credits = []
        for src in ep.sources.values():
            seg = f"{src.get('start', 0)}-{src.get('end', '')}s" if src["kind"] == "video" else "—"
            rows.append(f"| {','.join(src['scenes'])} | {'映像' if src['kind'] == 'video' else '写真'} | {src.get('owner', '（未記入）')} | "
                        f"{src.get('basis', '**要確認**')} | {seg} | {src['url']} |")
            if src.get("credit") and src["credit"] not in credits:
                credits.append(src["credit"])
        (d / "youtube/sources.md").write_text("# 素材の権利台帳（公開前にオーナーが確認）\n\n" + "\n".join(rows) + "\n", encoding="utf-8")
        if credits and "▼映像・写真提供" not in desc:
            desc = desc.rstrip() + "\n\n▼映像・写真提供\n" + "\n".join(f"・{c}" for c in credits)
            (d / "youtube/description.txt").write_text(desc.strip() + "\n", encoding="utf-8")
        print(f"素材の権利台帳: youtube/sources.md（{len(ep.sources)}件）")
    # 無料素材（Pexels / Pixabay）も台帳に残す（表記は不要だが、どの素材を使ったかを確認できるように）
    vc = load_state(args.slug).get("video_credits", {})
    stock_rows = []
    for vid, c in vc.items():
        if c.get("stock_id") or c.get("pexels_id"):
            prov = c.get("provider", "pexels")
            scenes = ",".join(s["id"] for s in ep.scenes if s.get("video") == vid)
            if scenes:
                stock_rows.append(f"| {scenes} | 映像 | {c.get('user', '')}（{prov}） | {gen.STOCK_LICENSE.get(prov, '')} | — | {c.get('page_url', '')} |")
    if stock_rows:
        p = d / "youtube/sources.md"
        head = p.read_text(encoding="utf-8") if p.exists() else "# 素材の権利台帳（公開前にオーナーが確認）\n\n| シーン | 種類 | 権利者 | 根拠 | 区間 | URL |\n|---|---|---|---|---|---|\n"
        p.write_text(head.rstrip() + "\n" + "\n".join(stock_rows) + "\n", encoding="utf-8")
        print(f"無料素材: {len(stock_rows)}件を台帳に追記")
    # BGM の表記（CC BY などは作曲者とライセンスの表記が必須）
    au = cfg.get("audio") or {}
    if au.get("bgm") and (ROOT / au["bgm"]).exists() and au.get("bgm_credit") and "▼音楽" not in desc:
        desc = desc.rstrip() + "\n\n▼音楽\n・" + au["bgm_credit"].strip()
        (d / "youtube/description.txt").write_text(desc.strip() + "\n", encoding="utf-8")
    # YouTube の「文字起こしの自動同期」に使えるナレーション全文
    transcript = "\n".join(displayed(s["text"]) for s in ep.scenes)
    (d / "youtube/transcript.txt").write_text(transcript + "\n", encoding="utf-8")
    # 台本（完成動画と同じ文・章の見出しと開始時刻つき。人に渡す・コメントに貼る用）
    parts = [meta["title"], ""]
    starts = chapter_starts(args.slug)
    n_fixed_seen = 0
    for i, (t, ch) in enumerate(starts):
        # 見出しのない章：冒頭／自己紹介と約束（EP5 から最初の章の後ろ）／答え／おわりに
        n_fixed_seen += ch["title"] in ("では世界は",)
        head = ch["title"] or ("冒頭" if i == 0 else "おわりに" if i == len(starts) - 1
                               else "答え" if n_fixed_seen else "自己紹介と約束")
        parts += [f"【{fmt_ts(t)} {head}】", *(displayed(s["text"]) for s in ch["scenes"]), ""]
    (d / "youtube/script.txt").write_text("\n".join(parts).rstrip() + "\n", encoding="utf-8")
    warn = []
    if len(meta["title"]) > 100:
        warn.append("タイトルが100字を超えています")
    if len(",".join(tags)) > 500:
        warn.append("タグの合計が500字を超えています")
    if len(desc) > 5000:
        warn.append("概要欄が5000字を超えています")
    if use_chapters and "{{CHAPTERS}}" not in (meta.get("description") or ""):
        warn.append("概要欄に {{CHAPTERS}} がありません（チャプターが入りません）")
    print("書き出し: youtube/title.txt, description.txt, tags.txt, transcript.txt, script.txt（台本）")
    for w in warn:
        print("  注意: " + w)


def cmd_qa(args):
    d = ep_dir(args.slug)
    state = load_state(args.slug)
    video = ROOT / (state.get("final_video") or f"productions/{args.slug}/output/{args.slug}.mp4")
    if args.video:
        video = Path(args.video).resolve()
    if not video.exists():
        raise EpError(f"{video} がありません")
    report = []
    dur = probe_duration(video)
    report.append(f"尺: {fmt_ts(dur)}（{dur:.1f}秒）")
    p = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,r_frame_rate,codec_name",
             "-of", "csv=p=0", str(video)], capture=True)
    report.append(f"映像: {p.stdout.strip()}")
    p = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af", "ebur128=peak=true", "-f", "null", "-"],
            capture=True, check=False)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", p.stderr)
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", p.stderr)
    if m:
        report.append(f"音量: {m[-1]} LUFS（目標 -14 ±1） / ピーク {tp[-1] if tp else '?'} dBFS")
    p = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-vf", "blackdetect=d=0.8:pix_th=0.06", "-an", "-f", "null", "-"],
            capture=True, check=False)
    blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", p.stderr)
    report.append(f"黒画面（0.8秒以上）: {len(blacks)}か所 " + " ".join(f"{fmt_ts(float(a))}" for a, _ in blacks[:10]))
    p = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(video), "-af", "silencedetect=n=-45dB:d=2.5", "-vn", "-f", "null", "-"],
            capture=True, check=False)
    sil = re.findall(r"silence_start: ([\d.]+)", p.stderr)
    report.append(f"無音（2.5秒以上）: {len(sil)}か所 " + " ".join(fmt_ts(float(s)) for s in sil[:10]))
    rdir = d / "review"
    rdir.mkdir(parents=True, exist_ok=True)
    every = max(5, int(dur / 60))
    grid = rdir / "frames.jpg"
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-vf",
         f"fps=1/{every},scale=384:-1,tile=6x10:padding=4:color=gray", "-frames:v", "1", str(grid)])
    report.append(f"コマ一覧（{every}秒ごと）: {rel(grid, ROOT)}")
    (rdir / "qa.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    print("\n".join(report))


SHORTS_TAIL = 1.6        # 最後に止め絵で「続きは本編で」を出す秒数


def caption_cues(slug: str) -> list:
    """youtube/captions.srt の字幕（番号, 開始秒, 終了秒, 文）。"""
    f = ep_dir(slug) / "youtube" / "captions.srt"
    if not f.exists():
        raise EpError(f"{rel(f, ROOT)} がありません（本編を書き出すと作られます。ep.py subs {slug} でも作れます）")

    def sec(x):
        h, m, r = x.strip().split(":")
        s, ms = r.split(",")
        return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000
    out = []
    for blk in f.read_text(encoding="utf-8").strip().split("\n\n"):
        ln = blk.split("\n")
        a, b = ln[1].split(" --> ")
        out.append([int(ln[0]), sec(a), sec(b), "".join(ln[2:])])
    return out


def mend_split_words(cues: list) -> list:
    """「約98パーセ／ント」「10セン／チ」のように字幕の切れ目で割れたカタカナ語を、表示用につなぎ直す。"""
    kata = re.compile(r"^[゠-ヿー]+")
    out = [list(c) for c in cues]
    for i in range(len(out) - 1):
        a, b = out[i][3], out[i + 1][3]
        if a and re.match(r"[゠-ヿー]", a[-1]):
            m = kata.match(b)
            if m and len(m.group(0)) < len(b):
                out[i][3], out[i + 1][3] = a + m.group(0), b[len(m.group(0)):]
    return out


def _plain(s: str) -> str:
    s = re.sub(r"\[\[([^|\]]+)\|[^\]]*\]\]", r"\1", s or "")
    return re.sub(r"[\s、。，．・「」『』（）()！？!?…“”\"'-]", "", s)


def short_credits(slug: str, text: str) -> list:
    """ショートの区間に入るシーンの素材クレジット（CC BY など表記が要るもの）と地図データ。"""
    cfg = load_config()
    ep = Episode(slug, cfg)
    r = _plain(text)
    ids = set()
    for sc in ep.scenes:
        t = _plain(sc["text"])
        if t and (t[:10] in r or (len(t) >= 8 and t[-8:] in r)):
            ids.add(sc["id"])
    credits = []
    for src in (ep.sources or {}).values():
        if ids & set(src.get("scenes") or []) and src.get("credit") and src["credit"] not in credits:
            credits.append(src["credit"])
    if any((sc.get("visual") or {}).get("type") == "map" for sc in ep.scenes if sc["id"] in ids):
        credits.append(cards.MAP_CREDIT)
    return credits


def short_raw(slug: str, sid: str, a: float, b: float) -> Path:
    """本編の a〜b 秒を、字幕なしの横長（1920×1080）で書き出す（Hypit の区間書き出し。素材は再利用で有料0の想定）。"""
    d = ep_dir(slug)
    sdir = d / "build" / "shorts"
    sdir.mkdir(parents=True, exist_ok=True)
    rng = (a, b)
    comp = compile_episode(slug, "preview", preview=rng)
    body = re.sub(r'\n  <html:Video id="preview"[^\n]*', "", comp["author"].read_text(encoding="utf-8"))
    key = h8(body, round(a, 3), round(b, 3), "short")
    out = sdir / f"{sid}-{key}.mp4"
    if out.exists():
        return out
    state = load_state(slug)
    bid = (state.get("shorts") or {}).get(key)
    if bid:
        info, _ = hypit_json(["inspect", bid], check=False)
        if not info or ((info or {}).get("build") or {}).get("outcome") in ("failed", "cancelled"):
            bid = None
    if not bid:
        comp = compile_episode(slug, "preview", preview=rng, keep=rng)
        bid = submit(slug, comp, "short", yes=False)
        state = load_state(slug)
        state.setdefault("shorts", {})[key] = bid
        save_state(slug, state)
    print(f"ショート {sid}: Build {bid} を待っています…")
    run(HYPIT + ["status", bid, "--watch"], check=False)
    rec = record_build(slug, bid)
    if rec.get("outcome") != "complete":
        raise EpError(f"ショート {sid} の Build が {rec.get('outcome')} で終わりました（npm exec --no -- hypit logs {bid} --lines 80）")
    tmp = out.with_suffix(".tmp.mp4")
    run(HYPIT + ["get", bid, "--output", "preview.video", "--to", rel(tmp, ROOT)])
    tmp.rename(out)
    return out


WEAK_SHORT_OPENINGS = ("では", "さて", "ここで", "まず", "それでは", "次に")   # 章のつなぎ。ショートの1文目に来ると離れやすい


def compose_short(slug: str, sp: dict, cues: list, raw: Path, a: float) -> Path:
    """縦 1080×1920：ぼかした本編を背景に、上に3行の帯、中央に本編、下に大きな字幕、最後に「続きは本編で」。"""
    d = ep_dir(slug)
    sid = sp["id"]
    tdir = d / "build" / "shorts" / sid
    if tdir.exists():
        shutil.rmtree(tdir)
    tdir.mkdir(parents=True)
    ctx = {"node_modules_rel": cards.node_modules_rel(str(tdir), str(ROOT)), "channel": ""}
    (tdir / "band.html").write_text(cards.short_band_html(sp.get("band") or [], ctx), encoding="utf-8")
    (tdir / "end.html").write_text(cards.short_end_html(sp.get("end", ""), ctx), encoding="utf-8")
    for i, c in enumerate(cues, 1):
        (tdir / f"c{i:03d}.html").write_text(cards.short_caption_html(c[3], ctx), encoding="utf-8")
    run(HYPIT + ["capture", "run", "tools/capture-cards.mjs", "--", rel(tdir, ROOT), "--force"])
    run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=black@0.0:s=1080x1920,format=rgba",
         "-frames:v", "1", str(tdir / "blank.png")])
    dur = probe_duration(raw)
    lines, t = ["ffconcat version 1.0"], 0.0
    for i, c in enumerate(cues, 1):
        s, e = c[1] - a, c[2] - a
        if s - t > 0.02:
            lines += ["file 'blank.png'", f"duration {s - t:.3f}"]
            t = s
        nxt = cues[i][1] - a if i < len(cues) else e
        e2 = nxt if 0 <= nxt - e < 0.35 else e          # 次の字幕までの短い隙間は詰める（ちらつかないように）
        lines += [f"file 'c{i:03d}.png'", f"duration {max(e2 - t, 0.05):.3f}"]
        t = e2
    total = dur + SHORTS_TAIL
    lines += ["file 'blank.png'", f"duration {max(total - t, 0.1):.3f}", "file 'blank.png'"]
    (tdir / "caps.ffconcat").write_text("\n".join(lines) + "\n", encoding="utf-8")
    vy = cards.SHORT_VIDEO_Y
    te = max(dur - 0.15, 0)
    # 止め絵は終わりの 0.25 秒前のコマから（区間の終わりが次の章の白いフラッシュにかかると、最後のコマが白く飛ぶため）
    hold = 0.25 if dur > 1 else 0.0
    fc = (f"[0:v]fps=30,trim=end={dur - hold:.3f},setpts=PTS-STARTPTS,"
          f"tpad=stop_mode=clone:stop_duration={SHORTS_TAIL + hold:.3f},split[a][b];"
          f"[a]scale=-2:1920,crop=1080:1920,boxblur=28:2,eq=brightness=-0.22:saturation=0.85[bg];"
          f"[b]scale=1080:608:flags=lanczos[v];[bg][v]overlay=0:{vy}[m1];"
          f"[1:v]format=rgba[band];[m1][band]overlay=0:0[m2];"
          f"[2:v]fps=30,format=rgba[cp];[m2][cp]overlay=0:0:eof_action=pass[m3];"
          f"[3:v]format=rgba[end];[m3][end]overlay=0:0:enable='gte(t,{te:.3f})'[vout];"
          f"[0:a]afade=t=in:d=0.08,afade=t=out:st={max(dur - 0.45, 0):.3f}:d=0.45,apad=pad_dur={SHORTS_TAIL},"
          f"loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
    out = d / "output" / "shorts" / f"{slug}-{sid}.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw),
         "-loop", "1", "-framerate", "30", "-i", str(tdir / "band.png"),
         "-f", "concat", "-safe", "0", "-i", str(tdir / "caps.ffconcat"),
         "-loop", "1", "-framerate", "30", "-i", str(tdir / "end.png"),
         "-filter_complex", fc, "-map", "[vout]", "-map", "[aout]", "-t", f"{total:.3f}", "-r", "30",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)])
    return out


def cmd_shorts(args):
    """youtube/shorts.yaml のショート（本編の字幕番号の区間）を、縦 1080×1920 の動画にする。
    書き出し: output/shorts/<slug>-<id>.mp4、投稿用の文: youtube/shorts.md"""
    slug = args.slug
    d = ep_dir(slug)
    spec_f = d / "youtube" / "shorts.yaml"
    spec = yaml.safe_load(spec_f.read_text(encoding="utf-8")) or {}
    allc = mend_split_words(caption_cues(slug))
    byn = {c[0]: c for c in allc}
    meta = load_meta(slug)
    desc_full = (d / "youtube" / "description.txt").read_text(encoding="utf-8") if (d / "youtube/description.txt").exists() else ""
    music = re.search(r"▼音楽\n(.+?)(?:\n\n|\Z)", desc_full, re.S)
    md = [f"# ショート（{meta.get('title', slug)}）", "",
          "縦 1080×1920。アップロード後、各ショートの「関連動画」に本編を設定する（本編を公開してから）。", ""]
    main_mp4 = d / "output" / f"{slug}.mp4"
    main_len = f"約{round(probe_duration(main_mp4) / 60)}分" if main_mp4.exists() else "本編"   # 本編の実際の長さ（回ごとに違う）
    for sp in spec.get("shorts") or []:
        if args.only and sp["id"] != args.only:
            continue
        n0, n1 = sp["cues"]
        cues = [byn[n] for n in range(n0, n1 + 1)]
        first = cues[0][3].strip()
        if first.startswith(WEAK_SHORT_OPENINGS) or first.endswith(("？", "?")):
            # EP3 の world（出だし「では世界は…日本はどこにいるのでしょうか？」）は 51.6% がスワイプで離れた
            print(f"※ショート {sp['id']} の出だし「{first}」が弱い：最初の1文は数字か主張（つなぎの言葉・問いかけで始めない）")
        a = max(cues[0][1] - 0.05, 0.0)
        b = cues[-1][2] + 0.3
        span = f"{int(a // 60)}:{a % 60:04.1f}〜{int(b // 60)}:{b % 60:04.1f}"
        if args.plan:          # 素材が手元に無い回：区間と文だけ（YouTube の「ショートを作成」で本編から切り出す）
            secs, where = b - a, f"本編の {span}（YouTube アプリの本編の「リミックス」→「ショートに編集」で切り出す。60秒まで）"
        else:
            raw = short_raw(slug, sp["id"], a, b)
            out = compose_short(slug, sp, cues, raw, a)
            secs, where = probe_duration(out), f"`output/shorts/{slug}-{sp['id']}.mp4`（本編の {span}）"
            print(f"ショート {sp['id']}: {rel(out, ROOT)}（{secs:.1f}秒）" + ("  ※60秒を超えています" if secs > 60.5 else ""))
        text = "".join(c[3] for c in cues)
        credits = short_credits(slug, text)
        desc = re.sub(r"(?<=[^\x00-\x7f]) +(?=[^\x00-\x7f])|(?<=[。、」）]) +", "", (sp.get("description") or "").strip())   # 折り返しの空白を詰める
        body = [desc, "",
                f"▶ 本編（{main_len}）は、画面下の動画リンク（関連動画）から。".replace("（本編）", ""),
                "", "※語り手は架空の人物で、音声は合成音声です。数字や発言の出典は本編の概要欄にまとめています。"]
        if credits:
            body += ["", "▼映像・写真提供"] + [f"・{c}" for c in credits]
        if music:
            body += ["", "▼音楽", music.group(1).strip()]
        body += ["", " ".join(sp.get("hashtags") or ["#Shorts", "#日本の新技術"])]
        md += [f"## {sp['id']}（{secs:.0f}秒）", "", f"- 動画：{where}",
               f"- 画面の文字（上の帯）：{' ／ '.join(sp.get('band') or [])}　最後：{sp.get('end', '')} → 続きは本編で", "",
               f"**タイトル**：{sp.get('title', '')}", "", "**説明**：", "", "```", "\n".join(body).strip(), "```", ""]
    if args.plan:
        md[2] = ("この回は素材（音声・映像）がこの環境に無いため、本編から YouTube の「ショートを作成」で切り出す。"
                 "区間・画面に入れる文字・タイトル・説明は下のとおり。")
    if not args.only:
        (d / "youtube" / "shorts.md").write_text("\n".join(md), encoding="utf-8")
        print(f"投稿用の文: {rel(d / 'youtube/shorts.md', ROOT)}")


def cmd_status(args):
    d = ep_dir(args.slug)
    state = load_state(args.slug)
    have = lambda p: "✓" if (d / p).exists() else "·"
    print(f"[{args.slug}]")
    for p, label in [("BRIEF.md", "ブリーフ"), ("research/facts.md", "事実シート"), ("script.md", "台本"),
                     ("research/factcheck.md", "ファクトチェック"), ("episode.yaml", "絵コンテ"),
                     ("youtube/meta.yaml", "タイトル・概要欄"), (f"output/{args.slug}.mp4", "完成動画"),
                     ("youtube/thumbnail.png", "サムネイル"), ("youtube/description.txt", "概要欄（確定）"),
                     ("review/qa.txt", "QA")]:
        print(f"  {have(p)} {label:<14} {p}")
    outs = state.get("outputs", {})
    print(f"  記録済み成果物: 音声 {sum(1 for n in outs if n.startswith('vo-') and n.endswith('.audio'))}章 / "
          f"画像 {sum(1 for n in outs if n.startswith('img-'))}枚 / 映像 {sum(1 for n in outs if n.startswith('vid-'))}本")
    for b in state.get("builds", [])[-6:]:
        print(f"  build {b['id']} {b['stage']:<8} {b.get('status')} 有料{b.get('paid_requests', 0)}件")


# ------------------------------------------------------------------ direct generation (ElevenLabs / OpenAI / Pexels)

def _gen_thumb(slug: str, cfg: dict) -> Path:
    meta = load_meta(slug)
    prompt = (meta.get("thumbnail") or {}).get("prompt")
    if not prompt:
        raise EpError("youtube/meta.yaml の thumbnail.prompt がありません（/yt-meta）")
    oi = cfg["images"]["openai"]
    img, usage = gen.openai_image(prompt_text(prompt), oi["model"], oi["size"], oi.get("thumbnail_quality", "high"))
    dst = ep_dir(slug) / "media" / "images" / "thumb-bg.jpg"
    gen.save_16x9(img, dst)
    state = load_state(slug)
    state.setdefault("outputs", {})["thumb-bg.image"] = "openai"
    state.setdefault("usage", []).append({"what": "thumb-bg", "model": oi["model"], "usage": usage})
    save_state(slug, state)
    return dst


def cmd_gen(args):
    """外部APIで素材を作る。有料のものは --yes が無ければ見積もりを出して止まる。"""
    import concurrent.futures as cf
    slug, what = args.slug, args.what
    cfg = load_config()
    ep = Episode(slug, cfg)
    if what == "videos":
        what = "sources"
    want = {"voice", "images", "sources", "thumb"} if what == "all" else {what}
    lines, paid = [], False
    need_vo = need_img = need_vid = []
    thumb_needed = False
    if "voice" in want:
        if ep.voice_provider != "elevenlabs":
            raise EpError("voice.provider が elevenlabs ではありません（HypiHub は ep.py build voice）")
        need_vo = [c for c in ep.chapters if not media_for(slug, c["vo"]) or not align_for(slug, c["vo"])]
        left = kanji_left(ep)
        if need_vo and cfg["voice"]["elevenlabs"].get("kana") and left:
            raise EpError(f"読み上げ文に漢字が残っています（{len(left)}シーン。例 {next(iter(left))}: {'、'.join(next(iter(left.values()))[:5])}）。"
                          f"ElevenLabs は漢字を読み違えるので、research/yomi.yaml に読みを書いてください（ep.py yomi {slug} --init）")
        chars = sum(len(c["speech"]) for c in need_vo)
        if need_vo:
            paid = True
            try:
                sub = gen.eleven_subscription()
                left = int(sub.get("character_limit", 0)) - int(sub.get("character_count", 0))
                quota = f"（ElevenLabs {sub.get('tier')} プランの今月の残り {left:,}字）"
                if chars > left:
                    raise EpError(f"ElevenLabs の残り文字数が足りません: 必要 {chars:,}字 / 残り {left:,}字")
            except gen.GenError as e:
                quota = f"（残り文字数を確認できませんでした: {e}）"
            el = cfg["voice"]["elevenlabs"]
            lines.append(f"音声: {len(need_vo)}章 {chars:,}字 → ElevenLabs {el['model_id']} / voice {el['voice_id']} {quota}")
    if "images" in want:
        if ep.image_provider != "openai":
            raise EpError("images.provider が openai ではありません（HypiHub は ep.py build images）")
        need_img = [i for i in ep.images if not media_for(slug, i)]
        if args.limit:
            need_img = need_img[: args.limit]
        if need_img:
            paid = True
            oi = cfg["images"]["openai"]
            lines.append(f"画像: {len(need_img)}枚 → OpenAI {oi['model']} {oi['size']} quality={oi['quality']}")
    need_srcimg = []
    if "sources" in want:
        need_vid = [v for v in ep.videos if not media_for(slug, v)]
        need_srcimg = [i for i in ep.src_images if not media_for(slug, i)]
        if need_vid or need_srcimg:
            n_stock = sum(1 for v in need_vid if ep.videos[v].get("stock"))
            n_src = sum(1 for v in need_vid if ep.videos[v].get("source"))
            lines.append(f"素材: 映像 {len(need_vid)}本（提携・公式 {n_src} / 無料素材 {n_stock} / ローカル {len(need_vid) - n_stock - n_src}）"
                         f"・写真 {len(need_srcimg)}枚（提携・公式）— 無料")
    if "thumb" in want and ep.image_provider == "openai" and not media_file(slug, "thumb-bg.image"):
        thumb_needed = paid = True
        lines.append(f"サムネ背景: 1枚 → OpenAI {cfg['images']['openai']['model']} quality={cfg['images']['openai'].get('thumbnail_quality', 'high')}")
    if not lines:
        print("生成が必要なものはありません（すべて media/ にあります）")
        return
    print("\n".join(lines))
    if paid and not args.yes:
        print("\n有料の生成があります。予算の範囲内であることを確認してから --yes を付けて再実行してください。")
        sys.exit(3)
    state = load_state(slug)
    failures = []
    if need_vo:
        el = cfg["voice"]["elevenlabs"]
        ext = ".mp3" if el.get("output_format", "mp3").startswith("mp3") else ".wav"
        idx = {c["seg"]: i for i, c in enumerate(ep.chapters)}

        def tts(ch):
            i = idx[ch["seg"]]
            prev = ep.chapters[i - 1]["speech"] if i > 0 else None
            nxt = ep.chapters[i + 1]["speech"] if i + 1 < len(ep.chapters) else None
            audio, align = gen.eleven_tts(ch["speech"], el["voice_id"], el["model_id"], el.get("output_format", "mp3_44100_192"),
                                          el.get("settings") or {}, prev, nxt, el.get("language_code"))
            d = ep.dir / "media" / "voice"
            d.mkdir(parents=True, exist_ok=True)
            (d / f"{ch['vo']}{ext}").write_bytes(audio)
            (d / f"{ch['vo']}.align.json").write_text(json.dumps(align, ensure_ascii=False), encoding="utf-8")
            return ch, probe_duration(d / f"{ch['vo']}{ext}")
        with cf.ThreadPoolExecutor(max_workers=3) as pool:
            for fut in cf.as_completed([pool.submit(tts, c) for c in need_vo]):
                try:
                    ch, secs = fut.result()
                    state.setdefault("durations", {})[ch["vo"]] = secs
                    state.setdefault("outputs", {})[f"{ch['vo']}.audio"] = "elevenlabs"
                    print(f"  音声 {ch['seg']} {ch['title'] or '見出しなし'}: {secs:.1f}秒（{len(ch['speech']) / secs:.2f}字/秒）")
                except Exception as e:  # noqa: BLE001
                    failures.append(f"音声: {e}")
        save_state(slug, state)
    if need_img:
        oi = cfg["images"]["openai"]

        def image(iid):
            img, usage = gen.openai_image(ep.images[iid], oi["model"], oi["size"], oi["quality"])
            gen.save_16x9(img, ep.dir / "media" / "images" / f"{iid}.jpg")
            return iid, usage
        with cf.ThreadPoolExecutor(max_workers=int(oi.get("concurrency", 4))) as pool:
            futs = {pool.submit(image, i): i for i in need_img}
            done = 0
            for fut in cf.as_completed(futs):
                try:
                    iid, usage = fut.result()
                    done += 1
                    state.setdefault("outputs", {})[f"{iid}.image"] = "openai"
                    state.setdefault("usage", []).append({"what": iid, "model": oi["model"], "usage": usage})
                    sids = ",".join(x["id"] for x in ep.scenes if x.get("image") == iid)
                    print(f"  画像 {done}/{len(need_img)} {sids}")
                except Exception as e:  # noqa: BLE001
                    failures.append(f"画像 {futs[fut]}（{','.join(x['id'] for x in ep.scenes if x.get('image') == futs[fut])}）: {e}")
        save_state(slug, state)
    cache = ROOT / "footage"
    for iid in need_srcimg:
        src = ep.src_images[iid]
        try:
            f = gen.fetch_source(src["url"], cache)
            gen.save_16x9(gen.source_image_bytes(f, src), ep.dir / "media" / "images" / f"{iid}.jpg")
            state.setdefault("outputs", {})[f"{iid}.image"] = "source"
            print(f"  写真 {iid}: {src.get('owner', '')} {src['url'][:70]}")
        except Exception as e:  # noqa: BLE001
            failures.append(f"写真 {src['url'][:80]}: {e}")
    if need_vid:
        used = {c.get("stock_id") or c.get("pexels_id") for c in state.get("video_credits", {}).values()}
        for vid in need_vid:
            info = ep.videos[vid]
            dst = ep.dir / "media" / "videos" / f"{vid}.mp4"
            try:
                if info.get("source"):
                    src = info["source"]
                    f = gen.fetch_source(src["url"], cache)
                    gen.cut_video(f, dst, float(src.get("start", 0)), float(src["end"]) if src.get("end") else None)
                    state.setdefault("video_credits", {})[vid] = {k: src.get(k) for k in ("url", "owner", "basis", "credit", "start", "end")}
                elif info.get("src"):
                    src = Path(info["src"])
                    src = src if src.is_absolute() else ROOT / src
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy(src, dst)
                    state.setdefault("video_credits", {})[vid] = {"src": info["src"]}
                else:
                    v = gen.stock_video(info["stock"], info.get("provider", "pexels"), exclude=used, pick=int(info.get("pick", 0)))
                    gen.download(v["url"], dst)
                    used.add(v["id"])
                    state.setdefault("video_credits", {})[vid] = {"query": info["stock"], "provider": v["provider"], "stock_id": v["id"],
                                                                 "page_url": v["page_url"], "user": v["user"]}
                state.setdefault("outputs", {})[f"{vid}.video"] = "stock"
                print(f"  映像 {vid}: {info.get('stock') or info.get('src') or info['source'].get('owner', '') + ' ' + info['source']['url'][:60]} → {probe_duration(dst):.1f}秒")
            except Exception as e:  # noqa: BLE001
                failures.append(f"映像 {info.get('stock') or info.get('src') or info['source']['url'][:80]}: {e}")
        save_state(slug, state)
    if thumb_needed:
        try:
            _gen_thumb(slug, cfg)
            print("  サムネ背景: media/images/thumb-bg.jpg")
        except Exception as e:  # noqa: BLE001
            failures.append(f"サムネ背景: {e}")
    if failures:
        print(f"\n失敗 {len(failures)}件（成功した分は保存済み。直して同じコマンドを再実行すると残りだけ作ります）:")
        for f in failures:
            print("  - " + str(f)[:400])
        sys.exit(2)
    print("完了")


def cmd_footage(args):
    """映像（URL）を取得して、カットごとの時刻つきコンタクトシートを作る。絵コンテで source の start/end を決めるため。"""
    from PIL import Image, ImageDraw, ImageFont
    f = gen.fetch_source(args.url, ROOT / "footage")
    print(f"取得: {rel(f, ROOT)}")
    if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
        return
    dur = probe_duration(f)
    p = run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(f), "-vf", "scale=320:-1,select='gt(scene,0.25)',showinfo",
             "-an", "-f", "null", "-"], capture=True, check=False)
    ts = [0.0] + [float(x) for x in re.findall(r"pts_time:([\d.]+)", p.stderr)] + [dur]
    shots = [(a, b) for a, b in zip(ts, ts[1:]) if b - a >= 0.5]
    sdir = ROOT / "footage" / "sheets"
    sdir.mkdir(parents=True, exist_ok=True)
    key = f.stem
    (sdir / f"{key}.shots.txt").write_text("\n".join(f"#{i} {a:.2f}-{b:.2f} ({b - a:.1f}s)" for i, (a, b) in enumerate(shots)) + "\n",
                                           encoding="utf-8")
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    W, H, cols, per = 384, 216, 6, 36
    outs = []
    for k in range(0, len(shots), per):
        chunk = shots[k:k + per]
        rows = math.ceil(len(chunk) / cols)
        sheet = Image.new("RGB", (cols * (W + 4) + 4, rows * (H + 4) + 4), (30, 30, 30))
        for i, (a, b) in enumerate(chunk):
            tmp = sdir / f"_{key}.jpg"
            run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{(a + b) / 2:.2f}", "-i", str(f), "-frames:v", "1",
                 "-vf", f"scale={W}:{H}", str(tmp)])
            im = Image.open(tmp)
            d = ImageDraw.Draw(im)
            d.rectangle([0, 0, 230, 26], fill=(0, 0, 0))
            d.text((4, 2), f"#{k + i} {a:.1f}-{b:.1f}s", font=font, fill=(255, 220, 80))
            r, c = divmod(i, cols)
            sheet.paste(im, (4 + c * (W + 4), 4 + r * (H + 4)))
        out = sdir / f"{key}-{k // per + 1:02d}.jpg"
        sheet.save(out, quality=85)
        outs.append(rel(out, ROOT))
    (sdir / f"_{key}.jpg").unlink(missing_ok=True)
    print(f"{fmt_ts(dur)}・{len(shots)}カット → {', '.join(outs)}（時刻一覧: {rel(sdir / (key + '.shots.txt'), ROOT)}）")
    print("episode.yaml の source に url と start/end（秒）を書いてください。")


UNTITLED = ("フック", "自己紹介と約束", "答え", "CTA")
FIXED = ("弱点と疑問", "いつ買えて、いくらなのか", "では世界は")


def _sections(path: Path) -> list:
    secs, cur, buf = [], None, []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            if cur is not None:
                secs.append((cur, "".join(buf)))
            cur, buf = line[3:].strip(), []
        elif cur is not None and not line.startswith(("#", "- ", ">")):
            buf.append(line.strip())
    if cur is not None:
        secs.append((cur, "".join(buf)))
    return secs


def cmd_scriptcheck(args):
    """script.md が参考チャンネルの骨組み（references/channel/STRUCTURE.md）とコメントの仕掛けを満たしているか検査する。"""
    cfg = load_config()
    p = ep_dir(args.slug) / "script.md"
    if not p.exists():
        raise EpError(f"{p} がありません")
    secs = _sections(p)
    names = [n for n, _ in secs]
    plain = {n: spoken(t, dates=False) for n, t in secs}
    raw = {n: t for n, t in secs}
    full = "".join(plain.values())
    total = len(re.sub(r"\s", "", full))
    lo, hi = cfg["video"]["target_chars"]
    topic = [n for n in names if n not in UNTITLED and n not in FIXED]
    results = []

    def check(ok, label, hint=""):
        results.append((bool(ok), label, hint))

    def sec(name):
        return plain.get(name, "")
    hook = sec("フック")
    check(lo <= total <= hi, f"字数 {total:,}字（目標 {lo:,}〜{hi:,}）")
    order = [n for n in names if n in FIXED]
    check(order == list(FIXED), "固定の章が順番どおり：弱点と疑問 → いつ買えて、いくらなのか → では世界は", f"今: {order}")
    check(3 <= len(topic) <= 5, f"本編の章（テーマ固有）が3〜5章（{len(topic)}章: {'、'.join(topic)}）")
    check(all(n in names for n in UNTITLED), "見出しなしブロック（フック・自己紹介と約束・答え・CTA）がある")
    check(250 <= len(hook) <= 380, f"フックの長さ {len(hook)}字（280〜330字・約50秒が目安。2026-12-08 改）")
    first = re.split(r"[。！？]", hook, maxsplit=1)[0]
    check(len(first) <= 32 and not re.match(r"\d{4}年", first),
          f"最初の1文でサムネの約束を言う（30字以内・日付より先）：「{first[:40]}」")
    check(re.search(r"\d{4}年|\d+月\d+日", hook[:130]), "フックの冒頭に日付")
    check(re.search(r"[都道府県市町村区]", hook[:170]), "フックの冒頭に地名")
    check(re.search(r"ただし|ではありません|でもありません", hook[:110]), "ひねり「ただし、〜ではありません」が15秒以内（冒頭110字以内）")
    check(re.search(r"後でお話し|後でします|後ほど", hook), "伏線「その理由は後でお話しします」")
    check(re.search(r"私の答え|答えをお話し", hook), "答えの予告「最後に私の答えを」")
    intro = sec("自己紹介と約束") + hook
    maxim = clean(cfg["channel"].get("maxim", ""))
    check(maxim and maxim[:8] in intro, "自己紹介で格言を言う")
    check(maxim and maxim[:8] in sec("答え"), "答えで格言を回収する")
    check(all(k in intro for k in ("会社の名前", "作っている場所", "今どこまで来ているか")), "3つの約束（会社の名前・作っている場所・今どこまで来ているか）")
    mid = "".join(sec(n) for n in topic[:2])
    check(re.search(r"コメント", mid), "途中の二択（本編の章の1〜2つ目＝5〜7分目にコメントの問い）")
    bridges = [n for n in topic + ["弱点と疑問", "いつ買えて、いくらなのか"] if re.search(r"でしょうか[？?]?\s*$", sec(n).strip()[-60:])]
    check(len(bridges) >= len(topic), f"章末の「では、〜でしょうか？」（{len(bridges)}/{len(topic) + 2}章）")
    weak = sec("弱点と疑問")
    check(len(weak) <= 800, f"弱点と疑問 {len(weak)}字（650〜750字。3点まで・1つ目はお金か中国）")
    check(re.search(r"(1|一)つ目", weak) and re.search(r"(2|二)つ目", weak) and re.search(r"(3|三)つ目", weak), "弱点を「1つ目・2つ目・3つ目」と数える")
    check(re.search(r"ネットでは|ネットで|と言われ|思う方も|思った方も", weak + hook + "".join(sec(n) for n in topic[:1])), "ネットの誇張・誤解の訂正")
    when = sec("いつ買えて、いくらなのか")
    check(when.count("いつ買えて") >= 2, "見出し「いつ買えて、いくらなのか」を2回読む")
    check("正直に" in when, "「正直にお話しします」")
    check(re.search(r"私の考え|私は.*と答え|私は.*思い", when), "値段と時期について語り手の考え")
    world = sec("では世界は")
    check("中国" in world and re.search(r"アメリカ|米国", world) and re.search(r"ヨーロッパ|欧州|ドイツ|イギリス|フランス|韓国", world),
          "世界：中国・米国・欧州（または韓国）")
    check(re.search(r"特許|輸出|規制|シェア", world), "世界：特許・輸出規制・シェアなど議論の種")
    ans = sec("答え")
    check(re.search(r"答えが出るのは", ans), "「答えが出るのは、あと◯年ほど先です」")
    check(re.search(r"(なれば|できれば|作れれば)", ans) and re.search(r"(つまずけば|できなければ|作れなければ)", ans), "条件付きの未来（できれば…／できなければ…）")
    cta = sec("CTA")
    check(re.search(r"か[、。？?]", cta) and "コメント" in cta, "最後の二択の質問")
    check("次回" in cta, "次回予告")
    check(re.search(r"取り上げてほしい", full), "次に取り上げてほしい技術の募集")
    check(re.search(r"億円|兆円", full) and re.search(r"(アメリカ|中国|ドイツ|欧州|韓国).{0,80}(億|兆)|(億|兆).{0,80}(アメリカ|中国|ドイツ|欧州|韓国)", full),
          "お金の比較（投資額と海外の金額）")
    unsourced = [n for n, t in raw.items() if re.search(r"\d", t) and not re.search(r"〔[^〕]*[FQ]\d", t) and n not in ("CTA", "自己紹介と約束")]
    check(not unsourced, "数字のある段落に事実ID〔F..〕", f"未記入: {unsourced}")
    eng = sorted(set(re.findall(r"[A-Za-z][A-Za-z0-9]{1,}", full)))
    check(not eng, "英字の読みを [[表記|よみ]] で指定", f"未指定: {eng[:8]}")
    ok = sum(1 for r in results if r[0])
    for good, label, hint in results:
        print(("  ✓ " if good else "  ✗ ") + label + ("" if good or not hint else f"  … {hint}"))
    print(f"\n構造チェック {ok}/{len(results)}。✗ を直してから /yt-factcheck へ。"
          "（質の採点は script-structure.md の「セルフレビュー」で別に行う）")


def cmd_ytsearch(args):
    """YouTube を検索して素材候補（公式チャンネル・報道）を一覧する。ダウンロードはしない。"""
    p = run(["yt-dlp", f"ytsearch{args.n}:{args.query}", "--flat-playlist", "-J"], capture=True, check=False, timeout=180)
    try:
        d = json.loads(p.stdout)
    except json.JSONDecodeError:
        raise EpError(f"検索に失敗しました: {(p.stderr or '')[-300:]}")
    marks = [m.strip() for m in (args.official or "").split(",") if m.strip()] + ["公式", "official", "Official", "NHK", "テレ東", "日経", "TBS", "ANN", "FNN", "JNN", "読売", "朝日", "毎日"]
    rows = []
    for e in d.get("entries", []):
        ch = e.get("channel") or e.get("uploader") or ""
        flag = "★" if any(m in ch for m in marks) else " "
        rows.append({"id": e.get("id"), "url": f"https://www.youtube.com/watch?v={e.get('id')}", "channel": ch,
                     "duration": e.get("duration"), "views": e.get("view_count"), "title": e.get("title"), "official": flag == "★"})
        dur = fmt_ts(e.get("duration") or 0)
        print(f"{flag} {rows[-1]['url']}  {dur:>6}  {ch[:24]:<24} {(e.get('title') or '')[:60]}")
    out = ROOT / "footage" / "search"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"yt-{gen.source_key(args.query)}.json").write_text(json.dumps({"query": args.query, "results": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("★＝公式・報道らしいチャンネル（--official で会社名などを追加）。素材にする候補は research/footage.md に記録し、ep.py footage <url> で取得。")


def cmd_stocksearch(args):
    """Pexels と Pixabay で検索して、候補の動画を番号つきのコンタクトシートで見る（stock・provider・pick を決めるため）。"""
    out = ROOT / "footage" / "search"
    out.mkdir(parents=True, exist_ok=True)
    provs = [p for p in (gen.STOCK_KEYS if args.provider == "both" else [args.provider]) if gen.has_key(gen.STOCK_KEYS[p])]
    if not provs:
        raise EpError("無料素材のキー（PEXELS_API_KEY / PIXABAY_API_KEY）がありません")
    items = []
    for prov in provs:
        try:
            # gen.pexels_video / pixabay_video と同じ件数で取る（Pixabay は per_page で並び順が変わり、pick がずれるため）
            pp = max(args.n, 15)
            hits = gen.pexels_search(args.query, per_page=pp) if prov == "pexels" else gen.pixabay_search(args.query, per_page=pp)
        except gen.GenError as e:
            print(f"  {prov}: {str(e)[:120]}")
            continue
        for i, v in enumerate(hits[: args.n]):
            if prov == "pexels":
                thumb, dur, page = v.get("image"), v.get("duration"), v.get("url")
                w = max((f.get("width") or 0) for f in v.get("video_files", [])) if v.get("video_files") else 0
            else:
                thumb = ((v.get("videos") or {}).get("medium") or {}).get("thumbnail") or f"https://i.vimeocdn.com/video/{v.get('picture_id')}_640x360.jpg"
                dur, page = v.get("duration"), v.get("pageURL")
                w = max((f.get("width") or 0) for f in (v.get("videos") or {}).values()) if v.get("videos") else 0
            # 一時ファイルは検索ごとに別の名前にする（同時に複数の検索を走らせても混ざらないように）
            tmp = out / f"_s-{gen.source_key(args.query)}-{os.getpid()}-{len(items)}.jpg"
            try:
                tmp.write_bytes(gen._request("GET", thumb, {}, raw=True, timeout=60))
            except Exception:  # noqa: BLE001
                tmp = None
            items.append((tmp, f"{prov} {i}  {dur}s {w}px"))
            print(f"provider: {prov:<7} pick: {i:<2} {dur}s {w}px {page}")
    path = _contact_sheet(items, out / f"stock-{gen.source_key(args.query)}.jpg")
    for tmp, _ in items:
        if tmp:
            tmp.unlink(missing_ok=True)
    print(f"候補の一覧: {rel(path, ROOT)}（episode.yaml に stock: <検索語>、provider: pexels/pixabay、pick: <番号>）")


NEWS_DOMAINS = ("nishinippon", "mynavi", "nhk", "jiji", "nikkei", "asahi", "yomiuri", "mainichi", "kyodo", "reuters", "kitco",
                "eurometal", "gmk.center", "canarymedia", "manufacturingdive", "steelorbis", "khan.co.kr", "heraldcorp",
                "sbbit", "industrialinfo", "wysu", "xinhuanet", "yzwb", "chinadaily", "bloomberg", "toyokeizai", "itmedia")
SKIP_IMG = re.compile(r"logo|icon|btn|button|banner|sns|share|arrow|cmn_|common/|header|footer|nav|bg_|spacer|blank|sprite|qr", re.I)


def _contact_sheet(items, path: Path, cols=5, W=384, H=216):
    """[(画像ファイル or None, ラベル)] を番号つきの一覧画像にする。"""
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 20)
    except OSError:
        font = ImageFont.load_default()
    rows = math.ceil(max(len(items), 1) / cols)
    sheet = Image.new("RGB", (cols * (W + 4) + 4, rows * (H + 4) + 4), (30, 30, 30))
    for i, (f, label) in enumerate(items):
        try:
            im = Image.open(f).convert("RGB")
            im.thumbnail((W, H))
            canvas = Image.new("RGB", (W, H), (45, 45, 45))
            canvas.paste(im, ((W - im.width) // 2, (H - im.height) // 2))
            im = canvas
        except Exception:  # noqa: BLE001
            im = Image.new("RGB", (W, H), (60, 60, 60))
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, W, 26], fill=(0, 0, 0))
        d.text((4, 2), label[:34], font=font, fill=(255, 220, 80))
        r, c = divmod(i, cols)
        sheet.paste(im, (4 + c * (W + 4), 4 + r * (H + 4)))
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path, quality=85)
    return path


def cmd_pressphotos(args):
    """research/facts.md の出典ページ（公式リリース・官公庁・報道）から本文の写真を集め、番号つきの一覧と台帳を作る（無料）。
    絵コンテで photo の source に使う（owner と basis は台帳の値を確かめて書く）。"""
    from PIL import Image
    d = ep_dir(args.slug)
    facts = (d / "research/facts.md").read_text(encoding="utf-8")
    srcs = []
    for m in re.finditer(r"\[((?:[A-Z]-)?S\d+|N-S\d+)\]\s*(.+?)\s(https?://\S+)", facts):
        sid, title, url = m.group(1), m.group(2).strip(), m.group(3).rstrip("）)")
        low = url.lower()
        if low.endswith(".pdf") or "youtube.com" in low or "kotobank" in low or any(x["url"] == url for x in srcs):
            continue
        if args.only and not any(k in low for k in args.only.split(",")):
            continue
        owner = re.split(r"[\s「（(]", title, maxsplit=1)[0]
        kind = "報道" if any(k in low for k in NEWS_DOMAINS) else "公式・官公庁"
        srcs.append({"sid": sid, "url": url, "owner": owner, "kind": kind, "title": title[:80]})
    out = ROOT / "footage" / "press"
    out.mkdir(parents=True, exist_ok=True)
    found, seen = [], set()
    for src in srcs[: args.max_pages]:
        try:
            html = gen._request("GET", src["url"], {}, raw=True, timeout=40).decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            print(f"  ✗ {src['sid']} {src['url'][:70]}: {str(e)[:60]}")
            continue
        urls = re.findall(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', html)
        urls += re.findall(r'<img[^>]+?src=["\']([^"\']+\.(?:jpe?g|png|webp))', html, re.I)
        n = 0
        for u in urls:
            u = urllib.parse.urljoin(src["url"], u.strip())
            if u in seen or SKIP_IMG.search(u):
                continue
            seen.add(u)
            f = out / f"{gen.source_key(u)}{Path(urllib.parse.urlparse(u).path).suffix.lower() or '.jpg'}"
            try:
                if not f.exists():
                    f.write_bytes(gen._request("GET", u, {}, raw=True, timeout=60))
                with Image.open(f) as im:
                    w, h = im.size
                    g = im.convert("L").resize((64, 64))
                    white = sum(1 for v in g.getdata() if v > 235) / 4096
            except Exception:  # noqa: BLE001
                f.unlink(missing_ok=True)
                continue
            if w < args.min_width or h < 250 or not (0.5 <= w / h <= 2.6) or white > 0.45:
                continue  # 小さすぎる・極端な形・白地のロゴや図（図は自前のカードで作る）
            found.append(dict(src, img=u, file=rel(f, ROOT), w=w, h=h))
            n += 1
            if n >= 8:
                break
        print(f"  {src['sid']:6s} {src['kind']:6s} {n}枚  {src['url'][:80]}")
    sheet = _contact_sheet([(ROOT / x["file"], f"#{i} {x['sid']} {x['w']}x{x['h']}{' 小' if x['w'] < 1200 else ''}") for i, x in enumerate(found)],
                           d / "review" / "press-photos.jpg")
    lines = ["# 出典ページの写真（自動収集・候補）", "",
             "絵コンテで photo の `source:` に使う候補。**使う前に**：画像の権利者がページの持ち主と同じか（他社提供・共同通信などの",
             "クレジットがないか）を確かめ、owner と basis を書く。報道の写真は提携の範囲か確認する。テレビ局のロゴや字幕が入った画像は使わない。",
             "幅1200px未満（一覧で「小」）は全画面だとぼやけるので `frame: blur`（枠つき）で使う。高解像度版は広報窓口・提携先に依頼できる。",
             "一覧画像: `review/press-photos.jpg`", "",
             "| # | 出典 | 種類 | 権利者（推定） | 大きさ | 画像URL | ページ |", "|---|---|---|---|---|---|---|"]
    lines += [f"| {i} | {x['sid']} | {x['kind']} | {x['owner']} | {x['w']}x{x['h']} | {x['img']} | {x['url']} |" for i, x in enumerate(found)]
    lines += ["", "episode.yaml の書き方（例）:", "```yaml",
              "visual: {type: photo, source: {url: <画像URL>, owner: <権利者>, basis: 公式プレスリリース画像, credit: \"写真：<権利者>\"}, prompt: <代わりのAI写真>}",
              "```"]
    (d / "research" / "press-photos.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(found)}枚 → {rel(sheet, ROOT)} / {rel(d / 'research' / 'press-photos.md', ROOT)}")


COMMONS_STEPS = (960, 1280, 1920)


def commons_use_url(url: str, width: int, height: int, mime: str = "") -> str:
    """Wikimedia の原寸ファイルはこの環境から 429 になる（2026-12 時点）。Wikimedia の案内どおり、
    標準サイズのサムネイル（https://www.mediawiki.org/wiki/Common_thumbnail_sizes）か、動画は変換済みの版を使う。"""
    u = urllib.parse.urlparse(url)
    path = u.path
    m = re.match(r"(/wikipedia/commons)/([0-9a-f])/([0-9a-f]{2})/([^/]+)$", path)
    if not m:
        return url
    base, a, ab, name = m.groups()
    host = f"{u.scheme}://{u.netloc}"
    if "video" in (mime or "") or name.lower().endswith((".webm", ".ogv", ".mpg", ".mpeg")):
        h = int(height or 0)
        p = next((q for q in (1080, 720, 480, 360) if h >= q), 240)
        return f"{host}{base}/transcoded/{a}/{ab}/{name}/{name}.{p}p.vp9.webm"
    w = int(width or 0)
    step = next((s for s in reversed(COMMONS_STEPS) if w > s), None)
    if not step:
        return url
    suffix = "" if name.lower().endswith((".jpg", ".jpeg", ".png", ".webp")) else ".jpg"
    return f"{host}{base}/thumb/{a}/{ab}/{name}/{step}px-{name}{suffix}"


def cmd_commons(args):
    """Wikimedia Commons で自由に使える写真・映像を探す（キー不要）。ライセンスと作者を一覧にし、番号つきの一覧画像を作る。
    CC BY / CC BY-SA は作者とライセンスの表記が必須（credit に書く → 概要欄の「映像・写真提供」に出る）。"""
    kinds = {"photo": "bitmap", "video": "video", "all": "bitmap|video"}[args.kind]
    q = urllib.parse.urlencode({"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
                                "gsrsearch": f"{args.query} filetype:{kinds}", "gsrlimit": args.n, "prop": "imageinfo",
                                "iiprop": "url|size|mime|extmetadata", "iiurlwidth": 640})
    data = gen._request("GET", f"https://commons.wikimedia.org/w/api.php?{q}", {"User-Agent": "video-research-tool/1.0"}, timeout=60)
    pages = sorted((data.get("query") or {}).get("pages", {}).values(), key=lambda p: p.get("index", 0))
    out = ROOT / "footage" / "search"
    out.mkdir(parents=True, exist_ok=True)
    strip = lambda h: re.sub(r"<[^>]+>", "", h or "").strip()
    rows, items = [], []
    for pg in pages:
        ii = (pg.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata") or {}
        lic = strip((meta.get("LicenseShortName") or {}).get("value"))
        if not lic or re.search(r"\bNC\b|\bND\b|non-?commercial|no derivatives", lic, re.I):
            continue
        artist = strip((meta.get("Artist") or {}).get("value"))[:60] or "不明"
        attrib = (meta.get("AttributionRequired") or {}).get("value", "")
        i = len(rows)
        orig = (ii.get("url") or "").split("?")[0]
        row = {"n": i, "title": pg.get("title"), "url": commons_use_url(orig, ii.get("width"), ii.get("height"), ii.get("mime")),
               "original": orig, "page": ii.get("descriptionurl"), "mime": ii.get("mime"),
               "w": ii.get("width"), "h": ii.get("height"), "license": lic, "artist": artist,
               "attribution_required": attrib != "false",
               "credit": f"{'映像' if 'video' in (ii.get('mime') or '') else '写真'}：{artist} / {lic}（Wikimedia Commons）"}
        rows.append(row)
        th = out / f"_c{i}.jpg"
        try:
            th.write_bytes(gen._request("GET", ii.get("thumburl") or ii.get("url"), {"User-Agent": "video-research-tool/1.0"}, raw=True, timeout=60))
        except Exception:  # noqa: BLE001
            th = None
        items.append((th, f"#{i} {row['w']}x{row['h']} {lic}"))
        print(f"#{i:<2} {row['w']}x{row['h']:<5} {lic:<14} {artist[:24]:<24} {row['title'][5:65]}")
    key = gen.source_key(args.kind + args.query)
    sheet = _contact_sheet(items, out / f"commons-{key}.jpg")
    for th, _ in items:
        if th:
            th.unlink(missing_ok=True)
    (out / f"commons-{key}.json").write_text(json.dumps({"query": args.query, "results": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(rows)}件（NC・ND は除外）→ {rel(sheet, ROOT)}（詳細 {rel(out / ('commons-' + key + '.json'), ROOT)}）")
    print("使うときは source: {url: <url>, owner: <作者>, basis: <ライセンス>（Wikimedia Commons）, credit: <credit>}")


def cmd_scriptstats(args):
    """script.md のナレーション字数と推定尺（見出し行・箇条書き・〔F..〕・読み指定を除いて数える）。"""
    cfg = load_config()
    p = ep_dir(args.slug) / "script.md"
    if not p.exists():
        raise EpError(f"{p} がありません")
    total, rows, cur, buf = 0, [], "（前置き）", []
    def flush():
        nonlocal total
        n = len(re.sub(r"\s", "", spoken("".join(buf), dates=False)))
        if n:
            rows.append((cur, n)); total += n
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            flush(); cur, buf = line[3:].strip(), []
        elif line.startswith("#") or line.startswith("- ") or line.startswith(">"):
            continue
        else:
            buf.append(line)
    flush()
    cps = float(cfg["video"]["chars_per_second"])
    lo, hi = cfg["video"]["target_chars"]
    for name, n in rows:
        print(f"  {name:<16} {n:>5}字  ~{n / cps / 60:.1f}分")
    print(f"合計 {total}字（目標 {lo}〜{hi}字） / 推定 {total / cps / 60:.1f}分（{cps}字/秒）")


def cmd_voices(args):
    """ElevenLabs の声の一覧を表示し、日本語の声の試聴ファイル（無料）を channel/voice/previews/ に保存する。"""
    import urllib.request
    d = gen._request("GET", f"{gen.ELEVEN}/voices", {"xi-api-key": gen._key("ELEVENLABS_API_KEY")}, timeout=60)
    out = ROOT / "channel" / "voice" / "previews"
    out.mkdir(parents=True, exist_ok=True)
    current = load_config()["voice"].get("elevenlabs", {}).get("voice_id")
    for v in d.get("voices", []):
        lab = v.get("labels") or {}
        if args.all or lab.get("language") == "ja":
            mark = "★" if v["voice_id"] == current else " "
            print(f"{mark} {v['voice_id']}  {v['name'][:40]:<40} {lab.get('gender', '')} {lab.get('age', '')}")
            if v.get("preview_url") and lab.get("language") == "ja":
                name = re.sub(r"[^A-Za-z0-9]+", "-", v["name"].split(" - ")[0]).strip("-").lower()
                dst = out / f"{name}-{v['voice_id']}.mp3"
                if not dst.exists():
                    urllib.request.urlretrieve(v["preview_url"], dst)
    print(f"試聴: {rel(out, ROOT)}/  （★＝config の voice.elevenlabs.voice_id）")


# ------------------------------------------------------------------ narrator voice (channel setup)

def cmd_voice_design(args):
    """config.yaml の design_description と sample_line から、声の候補を n 個つくる（有料）。"""
    cfg = load_config()
    vc = cfg["voice"]
    d = ROOT / "productions" / "_voice"
    for sub in ("authors", "runs"):
        (d / sub).mkdir(parents=True, exist_ok=True)
    model = vc.get("design_model", "fish")
    alias, module = ("fish", "@hypit/fishaudio-speech@1") if model == "fish" else ("eleven", "@hypit/elevenlabs-speech@1")
    desc = clean(vc["design_description"])
    sample = clean(vc["sample_line"])
    if model == "eleven" and not (100 <= len(sample) <= 1000 and 20 <= len(desc) <= 1000):
        raise EpError("ElevenLabs は sample_line 100〜1000字・design_description 20〜1000字が必要です")
    names = [f"narrator-{chr(97 + i)}" for i in range(args.n)]
    body = "".join(f'  <{alias}:VoiceDesign id="{n}" speech={{story.segment.sample.speech}}>{xml_attr(desc)}</{alias}:VoiceDesign>\n' for n in names)
    (d / "authors/voice.svml").write_text(f"""<?svml using="@hypit/markup@1"?>
<!-- 自動生成: python3 tools/ep.py voice-design。正本は channel/config.yaml の voice -->
<svml>
  <import from="@hypit/script@1"/>
  <import as="{alias}" from="{module}"/>
  <script id="story">
    <sample>{script_prose(vc["sample_line"])}</sample>
  </script>
{body}</svml>
""", encoding="utf-8")
    run_path = d / "runs/voice.svrun"
    run_path.write_text(svrun("../authors/voice.svml", [f"{n}.reference" for n in names], []), encoding="utf-8")
    comp = {"run": run_path, "author": d / "authors/voice.svml", "reused": 0}
    (d / "state.json").exists() or save_state("_voice", {"outputs": {}, "builds": [], "durations": {}})
    bid = submit("_voice", comp, "voice-design", args.yes)
    run(HYPIT + ["status", bid, "--watch"], check=False)
    b = record_build("_voice", bid)
    cdir = ROOT / "channel/voice/candidates"
    cdir.mkdir(parents=True, exist_ok=True)
    for n in names:
        dst = cdir / f"{n}-{bid[-6:]}.wav"
        r = run(HYPIT + ["get", bid, "--output", f"{n}.reference", "--to", rel(dst, ROOT)], check=False, capture=True)
        if r.returncode == 0:
            print(f"候補: {rel(dst, ROOT)}（{probe_duration(dst):.1f}秒）")
    print("試聴して、採用する候補を `python3 tools/ep.py voice-accept <ファイル>` で確定してください。")


def cmd_voice_accept(args):
    cfg = load_config()
    src = Path(args.file).resolve()
    if not src.exists():
        raise EpError(f"{src} がありません")
    dst = ROOT / cfg["voice"]["reference"]
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        backup = dst.with_name(f"narrator-replaced-{dt.datetime.now():%Y%m%d%H%M%S}{dst.suffix}")
        shutil.move(dst, backup)
        print(f"以前の声を退避: {rel(backup, ROOT)}（声を変えると全回の音声IDが変わります）")
    run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-ar", "48000", "-ac", "1", str(dst)])
    print(f"採用: {rel(dst, ROOT)}（{probe_duration(dst):.1f}秒）")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new"); p.add_argument("slug"); p.add_argument("--title"); p.set_defaults(f=cmd_new)
    p = sub.add_parser("lint"); p.add_argument("slug"); p.set_defaults(f=cmd_lint)
    p = sub.add_parser("scriptstats"); p.add_argument("slug"); p.set_defaults(f=cmd_scriptstats)
    p = sub.add_parser("scriptcheck"); p.add_argument("slug"); p.set_defaults(f=cmd_scriptcheck)
    p = sub.add_parser("animatic"); p.add_argument("slug"); p.add_argument("--fast", action="store_true")
    p.add_argument("--range"); p.set_defaults(f=cmd_animatic)
    p = sub.add_parser("build"); p.add_argument("slug"); p.add_argument("stage", choices=["voice", "images", "final", "preview"])
    p.add_argument("--yes", action="store_true"); p.add_argument("--range"); p.set_defaults(f=cmd_build)
    p = sub.add_parser("pricing"); p.add_argument("slug"); p.add_argument("stage", choices=["voice", "images", "final"]); p.set_defaults(f=cmd_pricing)
    p = sub.add_parser("gen"); p.add_argument("slug"); p.add_argument("what", choices=["voice", "images", "sources", "videos", "thumb", "all"])
    p.add_argument("--yes", action="store_true"); p.add_argument("--limit", type=int, default=0, help="画像を先頭から N 枚だけ作る（試し用）")
    p.set_defaults(f=cmd_gen)
    p = sub.add_parser("footage"); p.add_argument("url"); p.set_defaults(f=cmd_footage)
    p = sub.add_parser("ytsearch"); p.add_argument("query"); p.add_argument("--n", type=int, default=15)
    p.add_argument("--official", help="公式とみなすチャンネル名の一部（カンマ区切り）"); p.set_defaults(f=cmd_ytsearch)
    p = sub.add_parser("stocksearch"); p.add_argument("query"); p.add_argument("--n", type=int, default=10)
    p.add_argument("--provider", choices=["both", "pexels", "pixabay"], default="both"); p.set_defaults(f=cmd_stocksearch)
    p = sub.add_parser("pressphotos"); p.add_argument("slug"); p.add_argument("--only", help="URLに含まれる文字で絞る（カンマ区切り）")
    p.add_argument("--max-pages", type=int, default=60); p.add_argument("--min-width", type=int, default=500); p.set_defaults(f=cmd_pressphotos)
    p = sub.add_parser("commons"); p.add_argument("query"); p.add_argument("--kind", choices=["photo", "video", "all"], default="all")
    p.add_argument("--n", type=int, default=20); p.set_defaults(f=cmd_commons)
    p = sub.add_parser("wait"); p.add_argument("slug"); p.add_argument("build", nargs="?"); p.set_defaults(f=cmd_wait)
    p = sub.add_parser("record"); p.add_argument("slug"); p.add_argument("build"); p.set_defaults(f=cmd_record)
    p = sub.add_parser("contact"); p.add_argument("slug"); p.set_defaults(f=cmd_contact)
    p = sub.add_parser("thumbnail"); p.add_argument("slug"); p.add_argument("--yes", action="store_true"); p.set_defaults(f=cmd_thumbnail)
    p = sub.add_parser("thumbai"); p.add_argument("slug"); p.add_argument("--only"); p.add_argument("--yes", action="store_true")
    p.add_argument("--force", action="store_true"); p.set_defaults(f=cmd_thumbai)
    p = sub.add_parser("youtube"); p.add_argument("slug"); p.set_defaults(f=cmd_youtube)
    p = sub.add_parser("shorts"); p.add_argument("slug"); p.add_argument("--only"); p.add_argument("--plan", action="store_true")
    p.set_defaults(f=cmd_shorts)
    p = sub.add_parser("qa"); p.add_argument("slug"); p.add_argument("--video"); p.set_defaults(f=cmd_qa)
    p = sub.add_parser("render"); p.add_argument("slug"); p.add_argument("--minutes", type=float, default=4.0)
    p.set_defaults(f=cmd_render)
    p = sub.add_parser("yomi"); p.add_argument("slug"); p.add_argument("--init", action="store_true")
    p.set_defaults(f=cmd_yomi)
    p = sub.add_parser("subs"); p.add_argument("slug"); p.add_argument("--burn", action="store_true")
    p.add_argument("--stage", default="final"); p.set_defaults(f=cmd_subs)
    p = sub.add_parser("status"); p.add_argument("slug"); p.set_defaults(f=cmd_status)
    p = sub.add_parser("voices"); p.add_argument("--all", action="store_true"); p.set_defaults(f=cmd_voices)
    p = sub.add_parser("voice-design"); p.add_argument("--n", type=int, default=3); p.add_argument("--yes", action="store_true")
    p.set_defaults(f=cmd_voice_design)
    p = sub.add_parser("voice-accept"); p.add_argument("file"); p.set_defaults(f=cmd_voice_accept)
    args = ap.parse_args()
    try:
        args.f(args)
    except EpError as e:
        print(f"エラー: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()

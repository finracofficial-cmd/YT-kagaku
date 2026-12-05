"""音声・画像・映像素材を外部 API から直接生成/取得する（ElevenLabs・OpenAI・Pexels）。

キーは環境変数から読む（値はログに出さない）:
  ELEVENLABS_API_KEY  … ナレーション（text-to-speech with timestamps）
  OPENAI_API_KEY      … 写真・サムネ背景（Images API, gpt-image 系）
  PEXELS_API_KEY      … 実写の映像素材（任意。無料キー https://www.pexels.com/api/ ）
  PIXABAY_API_KEY     … 実写の映像素材（任意。無料キー https://pixabay.com/api/docs/ ）
生成物は productions/<slug>/media/ に内容ハッシュ名で保存され、tools/ep.py が Hypit の素材として読む。
"""
from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ELEVEN = "https://api.elevenlabs.io/v1"
OPENAI = "https://api.openai.com/v1"
PEXELS = "https://api.pexels.com"
PIXABAY = "https://pixabay.com/api/videos/"


class GenError(Exception):
    pass


def _key(name: str) -> str:
    """API キーを環境変数から読む。無ければ ~/.config/yt-kagaku/<name>.key（リポジトリの外・このマシンだけ）を読む。"""
    v = os.environ.get(name, "").strip()
    if not v:
        f = Path.home() / ".config" / "yt-kagaku" / f"{name.lower()}.key"
        if f.exists():
            v = f.read_text(encoding="utf-8").strip()
    if not v:
        raise GenError(f"環境変数 {name} が設定されていません（クラウド環境の設定で追加し、新しいセッションで実行してください）")
    return v


def has_key(name: str) -> bool:
    try:
        _key(name)
        return True
    except GenError:
        return False


def _request(method: str, url: str, headers: dict, payload=None, timeout=300, retries=4, raw=False):
    data = None
    headers = dict({"User-Agent": "Mozilla/5.0 (compatible; video-research-tool/1.0)"}, **headers)
    if payload is not None:
        data = json.dumps(payload).encode()
        headers = dict(headers, **{"Content-Type": "application/json"})
    last = None
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                body = r.read()
                return body if raw else json.loads(body)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:800]
            last = f"HTTP {e.code} {url.split('?')[0]}: {body}"
            if e.code in (429, 500, 502, 503, 504) and attempt < retries:
                try:
                    wait = float(e.headers.get("Retry-After") or 0)
                except ValueError:
                    wait = 0
                if wait > 60:   # 長い待ち（例: Wikimedia の 600 秒）は待たずに止める。後でもう一度実行すればよい
                    raise GenError(f"{last[:200]}（混雑のため {int(wait // 60)} 分ほど待ってから、同じコマンドをもう一度実行してください）")
                time.sleep(wait or min(60, 4 * 2 ** attempt))
                continue
            raise GenError(last)
        except (urllib.error.URLError, TimeoutError) as e:
            last = f"{url.split('?')[0]}: {e}"
            if attempt < retries:
                time.sleep(min(60, 4 * 2 ** attempt))
                continue
            raise GenError(last)
    raise GenError(last or "request failed")


# ---------------------------------------------------------------- ElevenLabs

def eleven_subscription() -> dict:
    return _request("GET", f"{ELEVEN}/user/subscription", {"xi-api-key": _key("ELEVENLABS_API_KEY")}, timeout=30)


def eleven_tts(text: str, voice_id: str, model_id: str, output_format: str, settings: dict,
               previous_text: str | None = None, next_text: str | None = None,
               language_code: str | None = None) -> tuple[bytes, dict]:
    """1章ぶんの読み上げ。音声（バイト列）と文字単位のタイミングを返す。language_code（ja など）で言語を固定できる。"""
    payload = {"text": text, "model_id": model_id, "voice_settings": settings or {}}
    if language_code:
        payload["language_code"] = language_code
    if previous_text:
        payload["previous_text"] = previous_text[-300:]
    if next_text:
        payload["next_text"] = next_text[:300]
    url = f"{ELEVEN}/text-to-speech/{voice_id}/with-timestamps?output_format={urllib.parse.quote(output_format)}"
    d = _request("POST", url, {"xi-api-key": _key("ELEVENLABS_API_KEY")}, payload, timeout=600)
    audio = base64.b64decode(d["audio_base64"])
    align = d.get("alignment") or d.get("normalized_alignment") or {}
    return audio, align


# ---------------------------------------------------------------- OpenAI Images

def openai_image(prompt: str, model: str, size: str, quality: str) -> tuple[bytes, dict]:
    payload = {"model": model, "prompt": prompt, "size": size, "quality": quality, "n": 1}
    d = _request("POST", f"{OPENAI}/images/generations", {"Authorization": f"Bearer {_key('OPENAI_API_KEY')}"},
                 payload, timeout=600)
    item = (d.get("data") or [{}])[0]
    if item.get("b64_json"):
        img = base64.b64decode(item["b64_json"])
    elif item.get("url"):
        img = _request("GET", item["url"], {}, raw=True, timeout=120)
    else:
        raise GenError(f"画像が返りませんでした: {json.dumps(d)[:300]}")
    return img, d.get("usage") or {}


def save_16x9(img_bytes: bytes, dst: Path, width=1920, height=1080, quality=92):
    """中央を 16:9 に切り抜いて 1920x1080 の JPEG で保存する。"""
    from PIL import Image
    im = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    w, h = im.size
    target = width / height
    if w / h > target:
        nw = int(h * target)
        im = im.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
    else:
        nh = int(w / target)
        im = im.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
    im = im.resize((width, height), Image.LANCZOS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst, "JPEG", quality=quality)


# ---------------------------------------------------------------- Pexels (stock video)

def pexels_search(query: str, per_page=15) -> list:
    q = urllib.parse.urlencode({"query": query, "orientation": "landscape", "size": "large", "per_page": per_page})
    d = _request("GET", f"{PEXELS}/videos/search?{q}", {"Authorization": _key("PEXELS_API_KEY")}, timeout=60)
    return d.get("videos", [])


def pexels_video(query: str, min_width=1920, per_page=15, exclude: set | None = None, pick: int = 0) -> dict:
    """検索語に合う横長の実写動画を選ぶ（pick 番目の候補）。{url, id, page_url, user, duration, width, height}"""
    exclude = exclude or set()
    best = None
    videos = pexels_search(query, per_page)
    if pick:
        videos = videos[pick:] + videos[:pick]
    for v in videos:
        if v.get("id") in exclude:
            continue
        files = [f for f in v.get("video_files", []) if (f.get("width") or 0) >= min_width
                 and (f.get("file_type") == "video/mp4")]
        files.sort(key=lambda f: (f.get("width") or 0))
        if not files:
            continue
        f = files[0]  # 1920 に一番近い（大きすぎない）もの
        cand = {"url": f["link"], "id": v["id"], "page_url": v.get("url"), "user": (v.get("user") or {}).get("name"),
                "duration": v.get("duration"), "width": f.get("width"), "height": f.get("height")}
        if (v.get("duration") or 0) >= 6:
            return cand
        best = best or cand
    if best:
        return best
    raise GenError(f"Pexels で「{query}」に合う横長の動画が見つかりませんでした")


# ---------------------------------------------------------------- Pixabay (stock video)

def pixabay_search(query: str, per_page=15) -> list:
    key = _key("PIXABAY_API_KEY")
    q = urllib.parse.urlencode({"key": key, "q": query[:100], "per_page": max(3, min(per_page, 200)), "safesearch": "true"})
    try:
        d = _request("GET", f"{PIXABAY}?{q}", {}, timeout=60)
    except GenError as e:  # キーは URL に入るので、エラー文から消す
        raise GenError(str(e).replace(key, "***")) from None
    return d.get("hits", [])


def pixabay_video(query: str, min_width=1920, per_page=15, exclude: set | None = None, pick: int = 0) -> dict:
    """Pixabay で横長の実写動画を選ぶ（pexels_video と同じ形で返す。id は "pb<番号>"）。"""
    exclude = exclude or set()
    best = None
    hits = pixabay_search(query, per_page)
    if pick:
        hits = hits[pick:] + hits[:pick]
    for h in hits:
        vid = f"pb{h.get('id')}"
        if vid in exclude:
            continue
        files = [f for f in (h.get("videos") or {}).values() if f.get("url") and (f.get("width") or 0) >= min_width
                 and (f.get("width") or 0) > (f.get("height") or 0)]
        files.sort(key=lambda f: f.get("width") or 0)
        if not files:
            continue
        f = files[0]
        cand = {"url": f["url"], "id": vid, "page_url": h.get("pageURL"), "user": h.get("user"),
                "duration": h.get("duration"), "width": f.get("width"), "height": f.get("height")}
        if (h.get("duration") or 0) >= 6:
            return cand
        best = best or cand
    if best:
        return best
    raise GenError(f"Pixabay で「{query}」に合う横長の動画が見つかりませんでした")


STOCK_KEYS = {"pexels": "PEXELS_API_KEY", "pixabay": "PIXABAY_API_KEY"}
STOCK_LICENSE = {"pexels": "Pexels License（無料・表記不要）", "pixabay": "Pixabay Content License（無料・表記不要）"}


def stock_video(query: str, provider="pexels", exclude: set | None = None, pick: int = 0) -> dict:
    """無料の実写素材を取る。指定のサイトで見つからなければ、キーのある別のサイトで探す。"""
    order = [provider] + [p for p in STOCK_KEYS if p != provider]
    last = None
    for prov in order:
        if not has_key(STOCK_KEYS[prov]):
            continue
        try:
            fn = pexels_video if prov == "pexels" else pixabay_video
            return dict(fn(query, exclude=exclude, pick=pick if prov == provider else 0), provider=prov)
        except GenError as e:
            last = e
    raise last or GenError("無料素材のキー（PEXELS_API_KEY / PIXABAY_API_KEY）がありません")


def download(url: str, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    data = _request("GET", url, {"User-Agent": "Mozilla/5.0"}, raw=True, timeout=600)
    dst.write_bytes(data)


# ---------------------------------------------------------------- partner / official footage

MEDIA_EXT = (".mp4", ".mov", ".m4v", ".webm", ".mkv", ".jpg", ".jpeg", ".png", ".webp", ".pdf")


def source_key(url: str) -> str:
    return hashlib.sha1(url.strip().encode()).hexdigest()[:12]


def _drive_id(url: str) -> str | None:
    m = re.search(r"drive\.google\.com/(?:file/d/|open\?id=|uc\?id=)([A-Za-z0-9_-]{20,})", url)
    return m.group(1) if m else None


def fetch_source(url: str, cache_dir: Path) -> Path:
    """素材の元ファイルを取得してキャッシュする（同じURLは二度取らない）。
    Google Drive の共有リンク / 動画・画像ファイルの直リンク / 動画ページ（yt-dlp）に対応。"""
    cache_dir.mkdir(parents=True, exist_ok=True)
    key = source_key(url)
    for p in cache_dir.glob(key + ".*"):
        if p.suffix in MEDIA_EXT and p.stat().st_size > 0:
            return p
    did = _drive_id(url)
    if did:
        dst = cache_dir / f"{key}.mp4"
        download(f"https://drive.usercontent.google.com/download?id={did}&export=download&confirm=t", dst)
        head = dst.read_bytes()[:16]
        if b"<!DOCTYPE" in head or b"<html" in head.lower():
            dst.unlink()
            raise GenError("Google Drive のファイルを取得できませんでした（共有設定を「リンクを知っている全員」にしてください）")
        if head[:3] == b"\xff\xd8\xff":
            dst = dst.rename(dst.with_suffix(".jpg"))
        elif head[:8] == b"\x89PNG\r\n\x1a\n":
            dst = dst.rename(dst.with_suffix(".png"))
        return dst
    path = urllib.parse.urlparse(url).path.lower()
    ext = next((e for e in MEDIA_EXT if path.endswith(e)), None)
    if ext:
        dst = cache_dir / f"{key}{ext}"
        download(url, dst)
        return dst
    ytdlp = shutil.which("yt-dlp")
    if not ytdlp:
        raise GenError("動画ページの取得には yt-dlp が必要です（pip install yt-dlp）")
    out = str(cache_dir / f"{key}.%(ext)s")
    p = subprocess.run([ytdlp, "--no-playlist", "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]/b",
                        "--merge-output-format", "mp4", "-o", out, url], capture_output=True, text=True)
    for f in cache_dir.glob(key + ".*"):
        if f.suffix in MEDIA_EXT:
            return f
    err = (p.stderr or p.stdout)[-400:]
    raise GenError("動画ページから取得できませんでした。この環境では YouTube 等がダウンロードを制限することがあります。"
                   "ご自身のPCで取得して Google Drive に置き、その共有リンクを url に書いてください。\n" + err)


def source_image_bytes(f: Path, src: dict) -> bytes:
    """写真の素材ファイルを画像のバイト列にする。PDF（官公庁の公開資料など）は
    `page`（1始まり、既定1）のページを、`image: N` があればそのページに埋め込まれた N 番目の画像
    （pdfimages -list の num の並び。0始まり）を、無ければページ全体を 200dpi で画像にする。
    `crop: [左, 上, 右, 下]`（画像に対する%）で切り抜ける（PDF 以外の写真にも効く）。"""
    from PIL import Image
    if f.suffix.lower() == ".pdf":
        page = int(src.get("page") or 1)
        with tempfile.TemporaryDirectory() as td:
            if src.get("image") is not None:
                subprocess.run(["pdfimages", "-f", str(page), "-l", str(page), "-png", str(f), f"{td}/p"], check=True)
                imgs = sorted(Path(td).glob("p-*.png"))
                n = int(src["image"])
                if n >= len(imgs):
                    raise GenError(f"PDF の {page} ページに {n} 番目の画像がありません（{len(imgs)} 枚）")
                data = imgs[n].read_bytes()
            else:
                subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "200", "-png", "-singlefile", str(f), f"{td}/page"], check=True)
                data = (Path(td) / "page.png").read_bytes()
    else:
        data = f.read_bytes()
    if src.get("crop"):
        x0, y0, x1, y1 = (float(v) for v in src["crop"])
        im = Image.open(io.BytesIO(data)).convert("RGB")
        w, h = im.size
        im = im.crop((int(w * x0 / 100), int(h * y0 / 100), int(w * x1 / 100), int(h * y1 / 100)))
        buf = io.BytesIO(); im.save(buf, "PNG"); data = buf.getvalue()
    return data


def cut_video(src: Path, dst: Path, start: float, end: float | None, fps=30):
    """指定の区間を 1920x1080・30fps・音なしの H.264 に切り出す。"""
    dst.parent.mkdir(parents=True, exist_ok=True)
    dur = (end - start) if end else 15.0
    vf = f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps={fps}"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{dur:.3f}",
                    "-an", "-vf", vf, "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p",
                    str(dst)], check=True)

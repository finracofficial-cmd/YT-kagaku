"""音声・画像・映像素材を外部 API から直接生成/取得する（ElevenLabs・OpenAI・Pexels）。

キーは環境変数から読む（値はログに出さない）:
  ELEVENLABS_API_KEY  … ナレーション（text-to-speech with timestamps）
  OPENAI_API_KEY      … 写真・サムネ背景（Images API, gpt-image 系）
  PEXELS_API_KEY      … 実写の映像素材（任意。無料キー https://www.pexels.com/api/ ）
生成物は productions/<slug>/media/ に内容ハッシュ名で保存され、tools/ep.py が Hypit の素材として読む。
"""
from __future__ import annotations

import base64
import io
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ELEVEN = "https://api.elevenlabs.io/v1"
OPENAI = "https://api.openai.com/v1"
PEXELS = "https://api.pexels.com"


class GenError(Exception):
    pass


def _key(name: str) -> str:
    v = os.environ.get(name, "").strip()
    if not v:
        raise GenError(f"環境変数 {name} が設定されていません（クラウド環境の設定、または .env で設定してください）")
    return v


def _request(method: str, url: str, headers: dict, payload=None, timeout=300, retries=4, raw=False):
    data = None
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
                wait = float(e.headers.get("Retry-After") or 0) or min(60, 4 * 2 ** attempt)
                time.sleep(wait)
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
               previous_text: str | None = None, next_text: str | None = None) -> tuple[bytes, dict]:
    """1章ぶんの読み上げ。音声（バイト列）と文字単位のタイミングを返す。"""
    payload = {"text": text, "model_id": model_id, "voice_settings": settings or {}}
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

def pexels_video(query: str, min_width=1920, per_page=10, exclude: set | None = None) -> dict:
    """検索語に合う横長の実写動画を1本選ぶ。{url, id, page_url, user, duration, width, height}"""
    q = urllib.parse.urlencode({"query": query, "orientation": "landscape", "size": "large", "per_page": per_page})
    d = _request("GET", f"{PEXELS}/videos/search?{q}", {"Authorization": _key("PEXELS_API_KEY")}, timeout=60)
    exclude = exclude or set()
    best = None
    for v in d.get("videos", []):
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


def download(url: str, dst: Path):
    dst.parent.mkdir(parents=True, exist_ok=True)
    data = _request("GET", url, {"User-Agent": "Mozilla/5.0"}, raw=True, timeout=600)
    dst.write_bytes(data)

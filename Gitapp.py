import os
import json
import math
import requests
from PIL import Image, ImageDraw, ImageFont
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips

# ==============================================================================
# CONFIGURARE API-URI
# ==============================================================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "PUNE_AICI_GEMINI_API_KEY")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "PUNE_AICI_ELEVENLABS_API_KEY")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "PUNE_AICI_VOICE_ID_CLONAT")
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "")
POLLINATIONS_API_KEY = os.getenv("POLLINATIONS_API_KEY", "")

W, H = 1080, 1920
FPS = 30
OUT_DIR = "build_output"
os.makedirs(OUT_DIR, exist_ok=True)


def get_font(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def generate_script_from_topic(topic: str) -> dict:
    """Cerceteaza si structureaza un scenariu alert in romana folosind Gemini API."""
    prompt = f"""
Esti un scenarist pentru clipuri verticale rapide (9:16) in limba romana, pline de dinamica si informatii reale.
Subiect: "{topic}".
Creeaza un scenariu captivant impartit in 6-8 micro-scene scurte (fiecare de 3-6 secunde).
Returneaza DOAR un JSON valid cu structura:
{{
  "title": "Titlu scurt",
  "scenes": [
    {{
      "narration": "Text scurt rostit cu voce energica si clara.",
      "keyword": "CUVANT CHEIE",
      "visual_mode": "real_photo_or_3d",
      "search_query": "cuvinte cheie in engleza pentru imagini reale",
      "image_prompt": "descriere detaliata 3D CGI vertical 9:16 fara text"
    }}
  ]
}}
"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.8}
    }
    try:
        r = requests.post(url, json=payload, timeout=30)
        r.raise_for_status()
        txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
        s, e = txt.find("{"), txt.rfind("}") + 1
        if s != -1 and e > s:
            return json.loads(txt[s:e])
    except Exception as ex:
        print(f"[Info] Folosesc scenariu fallback ({ex})")

    return {
        "title": topic,
        "scenes": [
            {
                "narration": f"Ai auzit vreodata ce se intampla in spatele subiectului {topic}? Hai sa vedem detaliile.",
                "keyword": topic.upper()[:18],
                "visual_mode": "real_photo",
                "search_query": f"{topic} science technology",
                "image_prompt": f"3D CGI vertical scene 9:16 representing {topic}, dramatic studio lighting, no text"
            },
            {
                "narration": "La prima vedere pare simplu, dar cand intram in detalii apar conexiuni surprinzatoare.",
                "keyword": "DETALII CHEIE",
                "visual_mode": "3d",
                "search_query": "abstract data network light",
                "image_prompt": "Stylized 3D CGI vertical scene 9:16, glowing energy rings and mechanical gears in motion, dark background, no text"
            },
            {
                "narration": "Aici intervine diferenta majora fata de metodele clasice pe care le stim deja.",
                "keyword": "SCHIMBARE",
                "visual_mode": "real_photo",
                "search_query": "modern engineering workshop",
                "image_prompt": "3D CGI vertical scene 9:16, futuristic scale comparison with glowing neon accents, no text"
            },
            {
                "narration": "Pe scurt, intelegerea corecta iti economiseste timp si te ajuta sa iei decizii mai bune.",
                "keyword": "CONCLUZIE",
                "visual_mode": "3d",
                "search_query": "success light bulb concept",
                "image_prompt": "Stylized 3D CGI vertical scene 9:16, bright glowing core with dynamic light rays, no text"
            }
        ]
    }


def synthesize_voice_elevenlabs(text: str, out_mp3: str) -> str:
    """Genereaza vocea prin ElevenLabs API folosind Voice ID-ul setat."""
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"
    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg"
    }
    data = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.40, "similarity_boost": 0.85}
    }
    r = requests.post(url, headers=headers, json=data, timeout=45)
    r.raise_for_status()
    with open(out_mp3, "wb") as f:
        f.write(r.content)
    return out_mp3


def fetch_wikimedia_image(query: str, out_file: str) -> str | None:
    """Cauta o imagine reala/documentara in Wikimedia Commons API."""
    try:
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": f"{query} filetype:bitmap",
            "gsrnamespace": 6,
            "gsrlimit": 5,
            "prop": "imageinfo",
            "iiprop": "url",
            "format": "json"
        }
        r = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params=params,
            headers={"User-Agent": "VideoAnimatorBot/1.0"},
            timeout=20
        )
        r.raise_for_status()
        pages = r.json().get("query", {}).get("pages", {})
        for p in pages.values():
            infos = p.get("imageinfo", [])
            if infos and "url" in infos[0]:
                img_url = infos[0]["url"]
                if img_url.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                    ir = requests.get(img_url, headers={"User-Agent": "VideoAnimatorBot/1.0"}, timeout=25)
                    ir.raise_for_status()
                    with open(out_file, "wb") as f:
                        f.write(ir.content)
                    return out_file
    except Exception:
        return None
    return None


def fetch_pexels_photo(query: str, out_jpg: str) -> str | None:
    """Cauta si descarca o poza reala de pe Pexels API."""
    if not PEXELS_API_KEY:
        return None
    try:
        r = requests.get(
            "https://api.pexels.com/v1/search",
            headers={"Authorization": PEXELS_API_KEY},
            params={"query": query, "per_page": 5, "orientation": "portrait"},
            timeout=20
        )
        r.raise_for_status()
        photos = r.json().get("photos", [])
        if not photos:
            return None
        img_url = photos[0]["src"]["large2x"]
        ir = requests.get(img_url, timeout=25)
        ir.raise_for_status()
        with open(out_jpg, "wb") as f:
            f.write(ir.content)
        return out_jpg
    except Exception:
        return None


def fetch_pollinations_image(prompt: str, out_png: str) -> str | None:
    """Genereaza o imagine 3D prin Pollinations API."""
    try:
        safe_prompt = requests.utils.quote(prompt)
        url = f"https://image.pollinations.ai/prompt/{safe_prompt}?width={W}&height={H}&nologo=true"
        headers = {"Authorization": f"Bearer {POLLINATIONS_API_KEY}"} if POLLINATIONS_API_KEY else {}
        r = requests.get(url, headers=headers, timeout=45)
        r.raise_for_status()
        with open(out_png, "wb") as f:
            f.write(r.content)
        return out_png
    except Exception:
        return None


def draw_unique_character(canvas: Image.Image, t: float, pose_idx: int):
    """Deseneaza personajul original 3D-stilizat (inventator cu ochelari rotunzi si hanorac turcoaz)."""
    d = ImageDraw.Draw(canvas, "RGBA")
    cx = W // 2
    bob = int(math.sin(t * 6.5) * 14)
    base_y = int(H * 0.76) + bob

    d.ellipse([cx - 140, base_y + 135, cx + 140, base_y + 175], fill=(0, 0, 0, 130))
    d.rounded_rectangle([cx - 95, base_y - 45, cx + 95, base_y + 130], radius=45, fill=(14, 165, 233, 255), outline=(255, 255, 255, 80), width=3)

    wave = int(math.sin(t * 10) * 18)
    if pose_idx % 2 == 0:
        d.line([cx - 90, base_y - 10, cx - 165, base_y - 65 + wave], fill=(14, 165, 233, 255), width=28)
        d.ellipse([cx - 182, base_y - 82 + wave, cx - 148, base_y - 48 + wave], fill=(253, 186, 116, 255))
    else:
        d.line([cx + 90, base_y - 10, cx + 165, base_y - 75 - wave], fill=(14, 165, 233, 255), width=28)
        d.ellipse([cx + 148, base_y - 92 - wave, cx + 182, base_y - 58 - wave], fill=(253, 186, 116, 255))

    hy = base_y - 135
    d.ellipse([cx - 82, hy - 82, cx + 82, hy + 82], fill=(253, 186, 116, 255), outline=(120, 53, 15, 255), width=4)
    d.pieslice([cx - 75, hy - 95, cx + 75, hy + 10], start=195, end=345, fill=(245, 158, 11, 255))

    for ox in (cx - 32, cx + 32):
        d.ellipse([ox - 24, hy - 22, ox + 24, hy + 26], fill=(255, 255, 255, 255), outline=(15, 23, 42, 255), width=5)
        d.ellipse([ox - 10, hy - 8, ox + 10, hy + 12], fill=(15, 23, 42, 255))

    mouth_h = 10 + int(abs(math.sin(t * 14)) * 18)
    d.ellipse([cx - 24, hy + 34, cx + 24, hy + 34 + mouth_h], fill=(127, 29, 29, 255))


def render_scene_clip(scene: dict, idx: int, audio_path: str | None) -> ImageClip:
    """Genereaza animatia cadrului (poza reala din surse online sau 3D + personaj unic + subtitrare)."""
    real_img = None
    is_real_photo = False

    if scene.get("visual_mode") == "real_photo":
        q = scene.get("search_query", "")
        real_img = fetch_pexels_photo(q, os.path.join(OUT_DIR, f"pexels_{idx}.jpg"))
        if not real_img:
            real_img = fetch_wikimedia_image(q, os.path.join(OUT_DIR, f"wiki_{idx}.jpg"))
        if real_img:
            is_real_photo = True

    if not real_img:
        real_img = fetch_pollinations_image(scene.get("image_prompt", "3D abstract background"), os.path.join(OUT_DIR, f"gen3d_{idx}.png"))

    if audio_path and os.path.exists(audio_path):
        aclip = AudioFileClip(audio_path)
        duration = max(2.5, aclip.duration)
    else:
        aclip = None
        duration = max(3.0, len(scene["narration"].split()) * 0.36)

    font_kw = get_font(64, bold=True)
    font_sub = get_font(46, bold=True)
    font_badge = get_font(28, bold=True)

    frames = []
    num_frames = int(math.ceil(duration * FPS))
    for f_i in range(num_frames):
        t = f_i / FPS
        if real_img and os.path.exists(real_img):
            try:
                bg = Image.open(real_img).convert("RGB")
                zoom = 1.0 + 0.06 * (t / max(duration, 0.1))
                zw, zh = int(W * zoom), int(H * zoom)
                bg = bg.resize((zw, zh), Image.Resampling.LANCZOS)
                left, top = max(0, (zw - W) // 2), max(0, (zh - H) // 2)
                frame = bg.crop((left, top, left + W, top + H))
            except Exception:
                frame = Image.new("RGB", (W, H), (12, 18, 36))
        else:
            frame = Image.new("RGB", (W, H), (12, 18, 36))
            d = ImageDraw.Draw(frame)
            shift = int((t * 120) % 240)
            for y in range(0, H, 120):
                col = (20 + ((y + shift) % 50), 32 + ((y // 10) % 60), 72)
                d.rectangle([0, y, W, y + 120], fill=col)

        draw_unique_character(frame, t, idx)

        d = ImageDraw.Draw(frame, "RGBA")
        if is_real_photo:
            d.rounded_rectangle([40, 90, 275, 145], radius=16, fill=(255, 45, 85, 230))
            d.text((62, 103), "POZĂ REALĂ", font=font_badge, fill=(255, 255, 255, 255))

        kw = scene.get("keyword", "")
        if kw:
            bbox = d.textbbox((0, 0), kw, font=font_kw)
            tw = bbox[2] - bbox[0]
            d.text(((W - tw) // 2, 210), kw, font=font_kw, fill=(255, 230, 0, 255), stroke_width=6, stroke_fill=(5, 8, 18, 255))

        words = scene["narration"].split()
        if words:
            active_idx = min(len(words) - 1, int((t / duration) * len(words)))
            chunk = " ".join(words[max(0, active_idx - 2):min(len(words), active_idx + 3)])
            sb = d.textbbox((0, 0), chunk, font=font_sub)
            sw = sb[2] - sb[0]
            d.text(((W - sw) // 2, H - 250), chunk, font=font_sub, fill=(255, 255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0, 255))

        frames.append(frame)

    clip_parts = [ImageClip(img).with_duration(1.0 / FPS) for img in frames]
    vclip = concatenate_videoclips(clip_parts, method="chain").with_duration(duration)
    if aclip:
        vclip = vclip.with_audio(aclip)
    return vclip


def build_video(topic: str, output_mp4: str = "rezultat_final.mp4"):
    print(f"=== Generez video pentru: {topic} ===")
    data = generate_script_from_topic(topic)
    scenes = data.get("scenes", [])
    clips = []

    for i, sc in enumerate(scenes):
        mp3_file = os.path.join(OUT_DIR, f"voice_{i}.mp3")
        audio_ok = None
        if ELEVENLABS_API_KEY and not ELEVENLABS_API_KEY.startswith("PUNE_AICI") and ELEVENLABS_VOICE_ID and not ELEVENLABS_VOICE_ID.startswith("PUNE_AICI"):
            try:
                audio_ok = synthesize_voice_elevenlabs(sc["narration"], mp3_file)
            except Exception as ex:
                print(f"[Info] Scena {i+1} fara audio ElevenLabs ({ex}), folosesc ritm automat.")
        clips.append(render_scene_clip(sc, i, audio_ok))

    final_video = concatenate_videoclips(clips, method="compose")
    final_video.write_videofile(output_mp4, fps=FPS, codec="libx264", audio_codec="aac")
    print(f"=== Gata! Fisier salvat: {output_mp4} ===")


if __name__ == "__main__":
    subiect = input("Introdu subiectul clipului: ").strip() or "Cum functioneaza gaurile negre"
    build_video(subiect)

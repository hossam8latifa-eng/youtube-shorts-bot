import asyncio
import json
import os
import random
import re
import subprocess
import requests
import edge_tts
from google import genai

TOPICS_FILE = "topics.json"
OUTPUT_VIDEO = "output.mp4"
VOICE_FILE = "voice.mp3"
BG_VIDEO = "background.mp4"
METADATA_FILE = "metadata.json"


def select_niche(topics_data):
    niches = topics_data["niches"]
    # 1. Explore untested niches first
    untested = [n for n in niches if n["videos_count"] == 0]
    if untested:
        chosen = random.choice(untested)
        print(f"[Niche] Exploring untested niche: {chosen['name']}")
        return chosen

    # 2. 70% exploit best performing niches (weighted by avg_views), 30% explore
    if random.random() < 0.70:
        weights = [max(n["avg_views"], 1) for n in niches]
        chosen = random.choices(niches, weights=weights, k=1)[0]
        print(f"[Niche] Focusing on top-performing niche: {chosen['name']} (avg views: {chosen['avg_views']})")
        return chosen
    else:
        chosen = random.choice(niches)
        print(f"[Niche] Exploring random niche: {chosen['name']}")
        return chosen


def generate_script_with_gemini(niche_name):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("[Gemini] No GEMINI_API_KEY found, using fallback script.")
        return {
            "title": f"{niche_name} - معلومة سريعة #Shorts",
            "script": f"هَلْ تَعْلَمُ أَنَّ مَجَالَ {niche_name} مَلِيءٌ بِالْأَسْرَارِ الْمُذْهِلَةِ؟ تَابِعْنَا يَوْمِيّاً لِاكْتِشَافِ حَقَائِقَ جَدِيدَةٍ وَمُثِيرَةٍ فِي أَقَلَّ مِنْ دَقِيقَةٍ!",
            "description": f"فيديو قصير يومي عن {niche_name}.\n#Shorts #معلومات #حقائق"
        }

    client = genai.Client(api_key=api_key)
    prompt = f"""
أنت صانع محتوى محترف لفيديوهات YouTube Shorts باللغة العربية.
المطلوب: اكتب سكريبت لفيديو قصير (30 إلى 40 ثانية، حوالي 70-90 كلمة) في مجال: "{niche_name}".
ابدأ بجملة خطافية (Hook) تجذب الانتباه في أول 3 ثوانٍ، ثم قدم المعلومة أو القصة بأسلوب مشوق ومختصر، واختم بسؤال يحفز التعليقات.

مهم جداً لقراءة التعليق الصوتي (اللفظ والنطق السليم):
- اكتب النص في حقل "script" باللغة العربية الفصحى السليمة وبجمل قصيرة ومترابطة.
- اضبط النص بِالتَّشْكِيلِ الْكَامِلِ وَالدَّقِيقِ (الفتحة، الضمة، الكسرة، السكون، الشدة، والتنوين) على جميع الكلمات وأواخرها، مع الدقة التامة في الهمزات (أ، إ، آ) والتاء المربوطة (ة) والألف المقصورة (ى)؛ لكي يقرأها القارئ الصوتي بلفظ سليم 100% دون أي خطأ.
- استخدم علامات الترقيم العربية بوضوح (، و . و ؟ و !) لأن القارئ الصوتي يعتمد عليها في الوقفات والتنغيم الطبيعي.
- يُمنع منعاً باتاً وضع أي حروف إنجليزية أو رموز أو إيموجي أو أقواس أو علامات تنسيق داخل حقل "script". اكتب الأرقام والمصطلحات الأجنبية بالحروف العربية المشكولة (مثل: ثَلَاثَةٍ بدلاً من 3، وَالذَّكَاءُ الِاصْطِنَاعِيُّ بدلاً من AI).
- اكتب "title" و"description" بشكل طبيعي وجذاب (بدون تشكيل).

أعد النتيجة بصيغة JSON فقط بدون أي نص إضافي، بالشكل التالي:
{{
  "title": "عنوان جذاب أقل من 60 حرف مع #Shorts",
  "script": "النص الكامل للتعليق الصوتي بالتشكيل الكامل",
  "description": "وصف قصير للفيديو مع هاشتاجات مناسبة مثل #Shorts"
}}
"""
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    text = response.text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
    return json.loads(text)


def clean_script_for_tts(text):
    # Normalize punctuation to Arabic equivalents for natural TTS pauses
    text = text.replace(",", "،").replace("?", "؟").replace(";", "؛")
    # Remove markdown, brackets, quotes, and emojis/non-speech symbols
    text = re.sub(r"[*_#`~\"'()\[\]{}<>|\\/@$%^&+=]", " ", text)
    # Remove any stray Latin characters
    text = re.sub(r"[A-Za-z]+", " ", text)
    # Collapse multiple spaces
    text = re.sub(r"\s+", " ", text).strip()
    return text


async def generate_voice(text, output_path):
    cleaned_text = clean_script_for_tts(text)
    voice = "ar-SA-HamedNeural"
    communicate = edge_tts.Communicate(cleaned_text, voice, rate="+2%", volume="+0%")
    await communicate.save(output_path)
    print(f"[TTS] Voiceover saved to {output_path}")


def get_audio_duration(audio_path):
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", audio_path
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
    return float(result.stdout.strip())


def download_pixabay_video(query, output_path):
    api_key = os.environ.get("PIXABAY_API_KEY")
    if not api_key:
        return False

    params = {
        "key": api_key,
        "q": query,
        "video_type": "film",
        "per_page": 15,
        "safesearch": "true",
    }
    resp = requests.get("https://pixabay.com/api/videos/", params=params, timeout=30)
    if resp.status_code != 200:
        print(f"[Pixabay] API error: {resp.status_code}")
        return False

    hits = resp.json().get("hits", [])
    if not hits:
        print("[Pixabay] No videos found for query, skipping.")
        return False

    video = random.choice(hits)
    videos_dict = video.get("videos", {})
    # Prefer large, then medium, then small
    chosen_file = None
    for size in ("large", "medium", "small"):
        candidate = videos_dict.get(size, {})
        if candidate.get("url"):
            chosen_file = candidate
            break
    if not chosen_file:
        return False

    with requests.get(chosen_file["url"], stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(output_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
    print(f"[Pixabay] Downloaded background video: {output_path}")
    return True


def download_pexels_video(query, output_path):
    api_key = os.environ.get("PEXELS_API_KEY")
    if not api_key:
        return False

    headers = {"Authorization": api_key}
    params = {"query": query, "orientation": "portrait", "per_page": 10}
    resp = requests.get("https://api.pexels.com/videos/search", headers=headers, params=params, timeout=30)
    if resp.status_code != 200:
        print(f"[Pexels] API error: {resp.status_code}")
        return False

    videos = resp.json().get("videos", [])
    if not videos:
        return False

    video = random.choice(videos)
    video_files = sorted(video["video_files"], key=lambda x: x.get("width", 0), reverse=True)
    download_url = video_files[0]["link"]

    with requests.get(download_url, stream=True, timeout=60) as r:
        r.raise_for_status()
        with open(output_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
    print(f"[Pexels] Downloaded background video: {output_path}")
    return True


def create_fallback_background(duration, output_path):
    print("[FFmpeg] Creating fallback dark gradient background...")
    cmd = [
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"color=c=0x0f172a:s=1080x1920:d={duration}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", output_path
    ]
    subprocess.run(cmd, check=True)


def render_final_video(bg_path, audio_path, duration, output_path):
    print("[FFmpeg] Rendering final 1080x1920 Short...")
    cmd = [
        "ffmpeg", "-y",
        "-stream_loop", "-1", "-i", bg_path,
        "-i", audio_path,
        "-t", str(duration),
        "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", output_path
    ]
    subprocess.run(cmd, check=True)
    print(f"[FFmpeg] Final video ready: {output_path}")


def main():
    with open(TOPICS_FILE, "r", encoding="utf-8") as f:
        topics_data = json.load(f)

    niche = select_niche(topics_data)
    content = generate_script_with_gemini(niche["name"])

    asyncio.run(generate_voice(content["script"], VOICE_FILE))
    duration = get_audio_duration(VOICE_FILE) + 0.5

    if not download_pixabay_video(niche["search_query"], BG_VIDEO) and not download_pexels_video(niche["search_query"], BG_VIDEO):
        create_fallback_background(duration, BG_VIDEO)

    render_final_video(BG_VIDEO, VOICE_FILE, duration, OUTPUT_VIDEO)

    metadata = {
        "niche_id": niche["id"],
        "niche_name": niche["name"],
        "title": content["title"][:100],
        "description": content["description"]
    }
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)
    print("[Done] Generation complete.")


if __name__ == "__main__":
    main()

import asyncio
import json
import os
import random
import re
import shutil
import subprocess
import time
from pathlib import Path

import arabic_reshaper
import edge_tts
import requests
from bidi.algorithm import get_display
from google import genai
from PIL import Image, ImageDraw, ImageFont, features

TOPICS_FILE = "topics.json"
OUTPUT_VIDEO = "output.mp4"
METADATA_FILE = "metadata.json"
TMP_DIR = Path("build_tmp")

WIDTH = 1080
HEIGHT = 1920
FPS = 30

# Curated fallback scripts used only when GEMINI_API_KEY is not set
FALLBACK_SCRIPTS = [
    {
        "title": "لغز اختفاء مكتبة الإسكندرية الأعظم! #Shorts",
        "hook_badge": "لغز تاريخي",
        "description": "كيف اختفى أعظم صرح علمي في التاريخ القديم؟ وهل احترقت مكتبة الإسكندرية في ليلة واحدة أم تدريجياً؟\n#Shorts #تاريخ #معلومات #حقائق #مكتبة_الإسكندرية",
        "scenes": [
            {
                "narration": "هَلْ تَعْلَمُ أَنَّ الْبَشَرِيَّةَ خَسِرَتْ مِئَاتِ السِّنِينَ مِنَ التَّقَدُّمِ الْعِلْمِيِّ بِسَبَبِ كَارِثَةٍ وَاحِدَةٍ؟",
                "caption": "هل خسرت البشرية قروناً من العلم في كارثة واحدة؟",
                "visual_query": "ancient library dark mystery",
            },
            {
                "narration": "فِي مَدِينَةِ الْإِسْكَنْدَرِيَّةِ الْقَدِيمَةِ، بُنِيَتْ أَعْظَمُ مَكْتَبَةٍ فِي التَّارِيخِ، وَضَمَّتْ مِئَاتِ الْآلَافِ مِنَ الْمَخْطُوطَاتِ النَّادِرَةِ.",
                "caption": "مكتبة الإسكندرية ضمت مئات الآلاف من المخطوطات النادرة",
                "visual_query": "ancient egypt alexandria architecture",
            },
            {
                "narration": "كَانَتْ تَجْمَعُ كُلَّ مَعَارِفِ الْعَالَمِ الْقَدِيمِ فِي الْفَلَكِ وَالطِّبِّ وَالْهَنْدَسَةِ، لَكِنَّهَا اخْتَفَتْ تَمَاماً فِي ظُرُوفٍ غَامِضَةٍ.",
                "caption": "جمعت علوم الفلك والطب والهندسة ثم اختفت تماماً",
                "visual_query": "old scrolls parchment history",
            },
            {
                "narration": "يَعْتَقِدُ الْكَثِيرُونَ أَنَّهَا احْتَرَقَتْ مَرَّةً وَاحِدَةً، لَكِنَّ الْمُؤَرِّخِينَ يَرَوْنَ أَنَّهَا تَعَرَّضَتْ لِحَرَائِقَ مُتَتَالِيَةٍ عَبْرَ الْقُرُونِ.",
                "caption": "الحقيقة أنها لم تحترق مرة واحدة بل عبر قرون",
                "visual_query": "fire flames dark night",
            },
            {
                "narration": "ضَاعَتْ مَعَهَا كُتُبٌ لَا نَعْرِفُ عَنْهَا شَيْئاً حَتَّى الْيَوْمِ، وَمَا زَالَ مَكَانُهَا الْأَصْلِيُّ مَدْفُوناً تَحْتَ الْأَرْضِ.",
                "caption": "ضاعت معها أسرار لا نعرفها حتى اليوم",
                "visual_query": "archaeology ruins underground",
            },
            {
                "narration": "بِرَأْيِكَ، كَيْفَ كَانَ سَيَكُونُ عَالَمُنَا الْيَوْمَ لَوْ بَقِيَتْ تِلْكَ الْمَكْتَبَةُ؟ اشْتَرِكْ فِي الْقَنَاةِ لِتَكْتَشِفَ الْمَزِيدَ!",
                "caption": "كيف كان سيكون عالمنا لو بقيت؟ اشترك للمزيد!",
                "visual_query": "futuristic city universe stars",
            },
        ],
    },
    {
        "title": "آلة عمرها 2000 عام حيّرت العلماء! #Shorts",
        "hook_badge": "اكتشاف غامض",
        "description": "ما هي آلة أنتيكيثيرا التي عُثر عليها في قاع البحر وسبقت عصرها بألف وخمسمئة عام؟\n#Shorts #حقائق #تاريخ #اكتشافات #غرائب",
        "scenes": [
            {
                "narration": "فِي عَامِ أَلْفٍ وَتِسْعِمِئَةٍ وَوَاحِدٍ، عَثَرَ غَوَّاصُونَ فِي قَاعِ الْبَحْرِ عَلَى جِسْمٍ بُرُونْزِيٍّ غَرِيبٍ جِدّاً.",
                "caption": "في عام 1901 عثر غواصون على جسم غريب في قاع البحر",
                "visual_query": "underwater ocean diving shipwreck",
            },
            {
                "narration": "عِنْدَمَا فَحَصَهُ الْعُلَمَاءُ بِالْأَشِعَّةِ السِّينِيَّةِ، صُدِمُوا بِوُجُودِ ثَلَاثِينَ تُرْساً مَعْدِنِيّاً دَقِيقاً دَاخِلَهُ.",
                "caption": "صُدم العلماء بوجود 30 ترساً معدنياً دقيقاً داخله",
                "visual_query": "clockwork gears mechanism macro",
            },
            {
                "narration": "إِنَّهَا آلَةُ أَنْتِيكِيثِيرَا، أَقْدَمُ حَاسُوبٍ مِيكَانِيكِيٍّ فِي التَّارِيخِ، وَيَعُودُ عُمْرُهَا إِلَى أَكْثَرَ مِنْ أَلْفَيْ عَامٍ.",
                "caption": "آلة أنتيكيثيرا: أقدم حاسوب ميكانيكي عمره 2000 عام",
                "visual_query": "ancient greece temple ruins",
            },
            {
                "narration": "كَانَتْ تَحْسُبُ مَوَاقِعَ الشَّمْسِ وَالْقَمَرِ وَالْكَوَاكِبِ وَمَوَاعِيدَ الْكُسُوفِ بِدِقَّةٍ تُنَافِسُ الْعَصْرَ الْحَدِيثَ.",
                "caption": "كانت تحسب الكسوف وحركة الكواكب بدقة مذهلة",
                "visual_query": "solar system planets cosmos",
            },
            {
                "narration": "الْمُدْهِشُ أَنَّ التِّقْنِيَّةَ الْمُشَابِهَةَ لَهَا لَمْ تَظْهَرْ فِي أُورُوبَّا إِلَّا بَعْدَ أَلْفٍ وَخَمْسِمِئَةِ عَامٍ.",
                "caption": "هذه التقنية لم تظهر مجدداً إلا بعد 1500 عام!",
                "visual_query": "ancient clock tower mystery",
            },
            {
                "narration": "مَنِ الَّذِي صَنَعَ هَذِهِ التُّحْفَةَ الْعَبْقَرِيَّةَ؟ اكْتُبْ رَأْيَكَ فِي التَّعْلِيقَاتِ وَاشْتَرِكْ مَعَنَا!",
                "caption": "من صنع هذه العبقرية؟ شاركنا رأيك واشترك!",
                "visual_query": "stars night sky galaxy",
            },
        ],
    },
    {
        "title": "سر بناء أهرامات الجيزة الذي حيّر العالم! #Shorts",
        "hook_badge": "حقيقة مذهلة",
        "description": "هل تعلم أن دقة بناء الهرم الأكبر تفوق بعض المباني الحديثة؟ إليك أسراراً لا يعرفها الكثيرون!\n#Shorts #الأهرامات #مصر #تاريخ #حقائق",
        "scenes": [
            {
                "narration": "هَلْ تَعْلَمُ أَنَّ الْهَرَمَ الْأَكْبَرَ فِي الْجِيزَةِ ظَلَّ أَطْوَلَ بِنَاءٍ صَنَعَهُ الْإِنْسَانُ لِأَرْبَعَةِ آلَافِ عَامٍ؟",
                "caption": "ظل الهرم الأكبر أطول بناء بشري لمدة 4000 عام",
                "visual_query": "egypt pyramids giza sunset",
            },
            {
                "narration": "يَتَكَوَّنُ الْهَرَمُ مِنْ أَكْثَرَ مِنْ مِلْيُونَيْنِ وَثَلَاثِمِئَةِ أَلْفِ كُتْلَةٍ حَجَرِيَّةٍ، تَزِنُ بَعْضُهَا عَشَرَاتِ الْأَطْنَانِ.",
                "caption": "يتكون من 2.3 مليون كتلة حجرية تزن عشرات الأطنان",
                "visual_query": "desert stones ancient monument",
            },
            {
                "narration": "الْأَكْثَرُ إِثَارَةً أَنَّ زَوَايَا الْهَرَمِ مُوَجَّهَةٌ نَحْوَ الشَّمَالِ الْحَقِيقِيِّ بِدِقَّةٍ تَصِلُ إِلَى جُزْءٍ صَغِيرٍ مِنَ الدَّرَجَةِ.",
                "caption": "زوايا الهرم موجهة نحو الشمال الحقيقي بدقة شبه تامة",
                "visual_query": "compass stars north sky",
            },
            {
                "narration": "وَرَغْمَ حَرَارَةِ الصَّحْرَاءِ الْقَاسِيَةِ خَارِجَهُ، تَبْقَى دَرَجَةُ الْحَرَارَةِ دَاخِلَهُ ثَابِتَةً طَوَالَ الْعَامِ عِنْدَ عِشْرِينَ دَرَجَةً.",
                "caption": "درجة الحرارة داخله ثابتة طوال العام عند 20 درجة",
                "visual_query": "ancient stone corridor dark",
            },
            {
                "narration": "وَعَلَى عَكْسِ الشَّائِعِ، بَنَاهُ عُمَّالٌ مَهَرَةٌ وَمُهَنْدِسُونَ مِصْرِيُّونَ مُحْتَرِفُونَ وَلَيْسَ الْعَبِيدُ.",
                "caption": "بناه مهندسون وعمال مصريون مهرة وليس العبيد",
                "visual_query": "egyptian hieroglyphs temple wall",
            },
            {
                "narration": "أَيُّ حَضَارَةٍ قَدِيمَةٍ تُثِيرُ فُضُولَكَ أَكْثَرَ؟ أَخْبِرْنَا فِي التَّعْلِيقَاتِ وَاشْتَرِكْ لِلْمَزِيدِ!",
                "caption": "أي حضارة قديمة تثير فضولك؟ اشترك للمزيد!",
                "visual_query": "night desert milky way",
            },
        ],
    },
]

# Distinct atmospheric palettes for procedural motion fallback (never static!)
SCENE_PALETTES = [
    ("0x0b132b", "0x1c2541", "0x3a506b"),  # Deep Midnight Blue
    ("0x1a0b2e", "0x3c1642", "0x6a1b4d"),  # Royal Mystery Purple
    ("0x1b120b", "0x3d2614", "0x7c4d25"),  # Ancient Bronze & Sand
    ("0x091e1a", "0x123c33", "0x1f6354"),  # Emerald Relic
    ("0x22090c", "0x4a1219", "0x781d26"),  # Crimson Drama
    ("0x0f172a", "0x1e293b", "0x334155"),  # Slate Cosmos
]


def find_arabic_font():
    candidates = [
        # Windows bold Arabic-capable fonts
        r"C:\Windows\Fonts\tahomabd.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\tahoma.ttf",
        # Linux (Ubuntu GitHub Actions) Arabic-capable fonts
        "/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansArabic-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
        "/usr/share/fonts/truetype/hosny-amiri/Amiri-Bold.ttf",
        "/usr/share/fonts/truetype/amiri/Amiri-Bold.ttf",
        "/usr/share/fonts/opentype/fonts-hosny-amiri/Amiri-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    # Dynamic Linux fallback via fc-match if path differs across Ubuntu versions
    try:
        for pattern in ("Noto Sans Arabic:bold", "Amiri:bold", "sans:bold:lang=ar"):
            res = subprocess.run(["fc-match", "-f", "%{file}", pattern], capture_output=True, text=True)
            found = res.stdout.strip()
            if found and os.path.exists(found):
                return found
    except Exception:
        pass
    return None


_RESHAPER = arabic_reshaper.ArabicReshaper(
    configuration={"delete_harakat": True, "support_ligatures": True}
)
HAS_RAQM = features.check("raqm")


def shape_arabic(text):
    # If Pillow has libraqm (e.g. Ubuntu GitHub Actions), HarfBuzz/FriBidi handles RTL + shaping natively.
    # Applying arabic_reshaper + get_display on top of raqm causes double-reversal and disconnected letters!
    if HAS_RAQM:
        return text
    reshaped = _RESHAPER.reshape(text)
    return get_display(reshaped)


def arabic_textbbox(draw, text, font):
    if HAS_RAQM:
        return draw.textbbox((0, 0), text, font=font, direction="rtl", language="ar")
    return draw.textbbox((0, 0), text, font=font)


def draw_arabic_text(draw, xy, text, font, fill):
    if HAS_RAQM:
        draw.text(xy, text, font=font, fill=fill, direction="rtl", language="ar")
    else:
        draw.text(xy, text, font=font, fill=fill)


def wrap_arabic_lines(text, font, draw, max_width):
    words = text.split()
    lines = []
    current = []
    for word in words:
        candidate = " ".join(current + [word])
        shaped = shape_arabic(candidate)
        bbox = arabic_textbbox(draw, shaped, font)
        if (bbox[2] - bbox[0]) <= max_width or not current:
            current.append(word)
        else:
            lines.append(" ".join(current))
            current = [word]
    if current:
        lines.append(" ".join(current))
    return lines


def select_niche(topics_data):
    niches = topics_data["niches"]
    untested = [n for n in niches if n["videos_count"] == 0]
    if untested:
        chosen = random.choice(untested)
        print(f"[Niche] Exploring untested niche: {chosen['name']}")
        return chosen

    if random.random() < 0.70:
        weights = [max(n["avg_views"], 1) for n in niches]
        chosen = random.choices(niches, weights=weights, k=1)[0]
        print(f"[Niche] Focusing on top-performing niche: {chosen['name']} (avg views: {chosen['avg_views']})")
        return chosen

    chosen = random.choice(niches)
    print(f"[Niche] Exploring random niche: {chosen['name']}")
    return chosen


def generate_script_with_gemini(niche_name):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("[Gemini] No GEMINI_API_KEY found, using curated multi-scene fallback script.")
        return random.choice(FALLBACK_SCRIPTS)

    client = genai.Client(api_key=api_key)
    prompt = f"""
أنت كاتب ومخرج محتوى وثائقي قصير (YouTube Shorts) باللغة العربية، تجمع بين الدقة العلمية والتاريخية الصارمة وأسلوب السرد المشوّق.
المطلوب: أنشئ سكريبت مشوقاً وسريع الإيقاع (28 إلى 38 ثانية فقط) في مجال: "{niche_name}".

قواعد الدقة والمصداقية (إلزامية 100%):
- يجب أن تكون جميع المعلومات والأرقام والتواريخ والأسماء والأماكن حقيقية وموثوقة علمياً أو تاريخياً 100%.
- يُمنع منعاً باتاً اختلاق قصص خيالية أو جزر وهمية أو مبالغات غير علمية أو نسب معلومات خاطئة للعلماء أو التاريخ.
- اصنع الإثارة والتشويق من حقائق مدهشة حقيقية فقط (مثل: ظواهر فيزيائية حقيقية، أحداث تاريخية موثقة، أو اكتشافات أثرية فعلية).

قسّم الفيديو إلى 6 مشاهد متتابعة مصمّمة لإبقاء المشاهد حتى آخر ثانية (scenes):
- المشهد 1 (الخطاف والوعد - Open Loop): ابدأ بحقيقة حقيقية مدهشة تثير الفضول في أول 3 ثوانٍ دون كشف تفسيرها الكامل بعد.
- المشهد 2 (البداية): قدّم خلفية الحقيقة أو الحدث بدقة وبأسلوب قصصي جذاب.
- المشهد 3 (إعادة الخطاف - Mid-Video Re-Hook): أضف تفصيلاً حقيقياً غير متوقع يرفع الفضول (مثل: لكن الجزء الأغرب لم يأتِ بعد...).
- المشهد 4 (التصعيد): اشرح السبب العلمي أو التاريخي الفعلي الذي يقرّبنا من الحل.
- المشهد 5 (الخلاصة المدهشة - Payoff): اكشف التفسير الكامل أو النتيجة الحقيقية الموثقة.
- المشهد 6 (خاتمة سريعة): سؤال ذكي يفتح النقاش في التعليقات مع دعوة سريعة للاشتراك (أقل من 12 كلمة).

لكل مشهد أعد 3 حقول:
1. "narration": نص التعليق الصوتي بالعربية الفصحى السليمة مع التشكيل الكامل والدقيق (فتحة، ضمة، كسرة، سكون، شدة، تنوين) على جميع الكلمات وأواخرها، مع علامات الترقيم (، . ؟ !). يُمنع وضع أرقام أو حروف إنجليزية أو إيموجي أو أقواس داخل "narration" (اكتب الأرقام بالحروف المشكولة).
2. "caption": جملة قصيرة وواضحة للقراءة السريعة على الشاشة (4 إلى 8 كلمات فقط، بدون تشكيل وبدون إيموجي).
3. "visual_query": عبارة بحث إنجليزية دقيقة ومباشرة من كلمتين إلى 3 كلمات تصف فيديو سينمائي حقيقي متوفر على Pixabay (مثل: "galaxy explosion space", "ancient temple fire", "storm lightning ocean").

أعد النتيجة بصيغة JSON فقط بدون أي نص إضافي:
{{
  "title": "عنوان جذاب ودقيق أقل من 55 حرف مع #Shorts",
  "hook_badge": "وسم قصير من كلمتين مثل: حقيقة علمية",
  "description": "وصف دقيق ومشوق للفيديو مع هاشتاجات عربية مناسبة و #Shorts",
  "tags": ["Shorts", "حقائق", "معلومات", "تاريخ", "علوم"],
  "scenes": [
    {{
      "narration": "...",
      "caption": "...",
      "visual_query": "..."
    }}
  ]
}}
"""
    env_model = os.environ.get("GEMINI_MODEL")
    models_to_try = [m for m in [env_model, "gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash"] if m]
    last_error = None
    for model_name in models_to_try:
        for attempt in range(1, 4):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                text = response.text.strip()
                if text.startswith("```"):
                    text = text.split("\n", 1)[1].rsplit("```", 1)[0].strip()
                data = json.loads(text)
                if isinstance(data.get("scenes"), list) and len(data["scenes"]) >= 3:
                    return data
                raise ValueError("Invalid scenes list in Gemini JSON response")
            except Exception as e:
                last_error = e
                wait_seconds = attempt * 8
                print(f"[Gemini] {model_name} attempt {attempt} failed: {e}. Retrying in {wait_seconds}s...")
                time.sleep(wait_seconds)

    raise RuntimeError(f"All Gemini attempts failed: {last_error}")


def clean_script_for_tts(text):
    text = text.replace(",", "،").replace("?", "؟").replace(";", "؛")
    text = re.sub(r"[*_#`~\"'()\[\]{}<>|\\/@$%^&+=]", " ", text)
    text = re.sub(r"[A-Za-z]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


async def synthesize_scene_audio(text, output_path):
    cleaned_text = clean_script_for_tts(text)
    voice = os.environ.get("TTS_VOICE", "ar-SA-HamedNeural")
    rate = os.environ.get("TTS_RATE", "+6%")
    pitch = os.environ.get("TTS_PITCH", "-4Hz")

    candidates = [voice]
    if voice != "ar-SA-HamedNeural":
        candidates.append("ar-SA-HamedNeural")

    last_error = None
    for candidate_voice in candidates:
        for attempt in range(1, 4):
            try:
                communicate = edge_tts.Communicate(
                    cleaned_text, candidate_voice, rate=rate, pitch=pitch, volume="+0%"
                )
                await communicate.save(str(output_path))
                return
            except Exception as e:
                last_error = e
                print(f"[TTS] {candidate_voice} attempt {attempt} failed: {e}")
                await asyncio.sleep(1.5 * attempt)

    raise RuntimeError(f"All TTS attempts failed: {last_error}")


def get_audio_duration(audio_path):
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=True)
    return float(result.stdout.strip())


def download_pixabay_video(query, output_path, used_urls):
    api_key = os.environ.get("PIXABAY_API_KEY")
    if not api_key:
        return False

    # Try full query first, then simplified 2-word and 1-word fallback for reliable real clips
    words = query.strip().split()
    search_queries = [query.strip()]
    if len(words) >= 2:
        search_queries.append(" ".join(words[:2]))
    if len(words) >= 1:
        search_queries.append(words[0])

    for q in dict.fromkeys(search_queries):
        params = {
            "key": api_key,
            "q": q,
            "video_type": "film",
            "per_page": 20,
            "safesearch": "true",
        }
        try:
            resp = requests.get("https://pixabay.com/api/videos/", params=params, timeout=25)
            if resp.status_code != 200:
                print(f"[Pixabay] API error {resp.status_code} for '{q}'")
                continue

            hits = [h for h in resp.json().get("hits", []) if h.get("duration", 0) >= 4]
            if not hits:
                continue
            random.shuffle(hits)
            for video in hits:
                videos_dict = video.get("videos", {})
                for size in ("medium", "large", "small"):
                    candidate = videos_dict.get(size, {})
                    url = candidate.get("url")
                    if url and candidate.get("width", 0) >= 640 and url not in used_urls:
                        used_urls.add(url)
                        with requests.get(url, stream=True, timeout=60) as r:
                            r.raise_for_status()
                            with open(output_path, "wb") as f:
                                for chunk in r.iter_content(chunk_size=8192):
                                    f.write(chunk)
                        print(f"[Pixabay] Downloaded clip ({candidate.get('width')}x{candidate.get('height')}) for '{q}'")
                        return True
        except Exception as e:
            print(f"[Pixabay] Download failed for '{q}': {e}")
    return False


def download_pexels_video(query, output_path, used_urls):
    api_key = os.environ.get("PEXELS_API_KEY")
    if not api_key:
        return False

    headers = {"Authorization": api_key}
    params = {"query": query, "orientation": "portrait", "per_page": 15}
    try:
        resp = requests.get("https://api.pexels.com/videos/search", headers=headers, params=params, timeout=25)
        if resp.status_code != 200:
            print(f"[Pexels] API error {resp.status_code} for '{query}'")
            return False

        videos = resp.json().get("videos", [])
        random.shuffle(videos)
        for video in videos:
            video_files = sorted(video.get("video_files", []), key=lambda x: x.get("width", 0), reverse=True)
            for vf in video_files:
                url = vf.get("link")
                if url and url not in used_urls:
                    used_urls.add(url)
                    with requests.get(url, stream=True, timeout=60) as r:
                        r.raise_for_status()
                        with open(output_path, "wb") as f:
                            for chunk in r.iter_content(chunk_size=8192):
                                f.write(chunk)
                    print(f"[Pexels] Downloaded clip for '{query}'")
                    return True
    except Exception as e:
        print(f"[Pexels] Download failed for '{query}': {e}")
    return False


def create_particle_overlay_png(output_path, seed=0):
    """Generates a seamlessly looping starlight/dust bokeh strip for animated motion backgrounds."""
    rng = random.Random(seed)
    base = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(base)
    for _ in range(65):
        x = rng.randint(20, WIDTH - 20)
        y = rng.randint(0, HEIGHT - 1)
        r = rng.randint(2, 9)
        alpha = rng.randint(40, 140)
        color = rng.choice([
            (255, 255, 255, alpha),
            (250, 204, 21, int(alpha * 0.85)),
            (147, 197, 253, int(alpha * 0.8)),
        ])
        for dy in (0, -HEIGHT, HEIGHT):
            draw.ellipse([x - r, y + dy - r, x + r, y + dy + r], fill=color)
            if r >= 6:
                gr = r * 2 + 4
                draw.ellipse([x - gr, y + dy - gr, x + gr, y + dy + gr], fill=(color[0], color[1], color[2], int(alpha * 0.22)))
    tiled = Image.new("RGBA", (WIDTH, HEIGHT * 2), (0, 0, 0, 0))
    tiled.paste(base, (0, 0))
    tiled.paste(base, (0, HEIGHT))
    tiled.save(output_path)


def create_motion_fallback_clip(duration, scene_idx, output_path):
    """Generates a smooth animated nebula video with drifting cinematic bokeh particles."""
    c1, c2, c3 = SCENE_PALETTES[scene_idx % len(SCENE_PALETTES)]
    r1, g1, b1 = int(c1[2:4], 16), int(c1[4:6], 16), int(c1[6:8], 16)
    r3, g3, b3 = int(c3[2:4], 16), int(c3[4:6], 16), int(c3[6:8], 16)

    particle_png = Path(output_path).with_name(f"particles_{scene_idx}.png")
    create_particle_overlay_png(particle_png, seed=101 + scene_idx * 17)

    phase = scene_idx * 1.3
    r_expr = f"clip({r1}+({r3}-{r1})*(0.5+0.5*sin(X/45+T*0.9+{phase})*cos(Y/70-T*0.6)),0,255)"
    g_expr = f"clip({g1}+({g3}-{g1})*(0.5+0.5*sin(X/55-T*0.7+{phase})*sin(Y/60+T*0.8)),0,255)"
    b_expr = f"clip({b1}+({b3}-{b1})*(0.5+0.5*cos(X/50+T*0.8+{phase})*cos(Y/65+T*0.5)),0,255)"

    filter_complex = (
        f"[0:v]geq=r='{r_expr}':g='{g_expr}':b='{b_expr}',"
        f"scale={WIDTH}:{HEIGHT}:flags=bicubic[bg];"
        f"[bg][1:v]overlay=x='0':y='-mod(t*85,{HEIGHT})':shortest=1,"
        f"vignette=PI/4,format=yuv420p[vout]"
    )
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"color=c={c2}:s=270x480:r={FPS}:d={duration:.3f}",
        "-loop", "1", "-t", f"{duration:.3f}", "-i", str(particle_png),
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        str(output_path),
    ]
    proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg fallback clip failed:\n{proc.stderr[-1500:]}")


def split_caption_chunks(caption, max_words=5):
    """Splits Arabic captions into natural, readable chunks without awkward breaks."""
    words = caption.strip().split()
    if len(words) <= max_words:
        return [caption.strip()]

    # Avoid ending a chunk with a dangling Arabic preposition/particle
    dangling_words = {"من", "في", "على", "إلى", "عن", "مع", "أو", "و", "ثم", "بل", "أن", "إن", "لا"}
    chunks = []
    current = []
    for word in words:
        current.append(word)
        ends_clause = word.endswith(("،", "؟", "!", ".", "؛", ":"))
        if (ends_clause and len(current) >= 2) or (len(current) >= max_words and word not in dangling_words):
            chunks.append(" ".join(current))
            current = []
        elif len(current) >= max_words + 1:
            chunks.append(" ".join(current))
            current = []
    if current:
        if chunks and len(current) == 1:
            chunks[-1] = f"{chunks[-1]} {current[0]}"
        else:
            chunks.append(" ".join(current))
    return chunks


def render_subtitle_png(text, font_path, output_path, accent=False):
    img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(font_path, 56) if font_path else ImageFont.load_default()

    lines = wrap_arabic_lines(text, font, draw, max_width=860)
    line_metrics = []
    for line in lines:
        shaped = shape_arabic(line)
        bbox = arabic_textbbox(draw, shaped, font)
        line_metrics.append((shaped, bbox[0], bbox[1], bbox[2] - bbox[0], bbox[3] - bbox[1]))

    pad_x = 48
    pad_y = 28
    line_gap = 20
    box_w = min(980, max((m[3] for m in line_metrics), default=200) + pad_x * 2)
    box_h = sum(m[4] for m in line_metrics) + line_gap * max(0, len(lines) - 1) + pad_y * 2

    box_x0 = (WIDTH - box_w) // 2
    box_y0 = 1230 - box_h // 2
    box_x1 = box_x0 + box_w
    box_y1 = box_y0 + box_h

    # Rounded dark glass pill with crisp border so captions pop over real stock videos
    draw.rounded_rectangle(
        [box_x0, box_y0, box_x1, box_y1],
        radius=28,
        fill=(8, 12, 22, 228),
        outline=(250, 204, 21, 235) if accent else (255, 255, 255, 110),
        width=4,
    )

    y = box_y0 + pad_y
    text_color = (250, 204, 21, 255) if accent else (255, 255, 255, 255)
    for shaped, bx0, by0, lw, lh in line_metrics:
        tx = (WIDTH - lw) // 2 - bx0
        ty = y - by0
        draw_arabic_text(draw, (tx + 2, ty + 3), shaped, font, (0, 0, 0, 235))
        draw_arabic_text(draw, (tx, ty), shaped, font, text_color)
        y += lh + line_gap

    img.save(output_path)


def render_hook_banner_png(hook_badge, font_path, output_path, bg_color=(220, 38, 38, 240), text_color=(255, 255, 255, 255), y_pos=150):
    img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(font_path, 44) if font_path else ImageFont.load_default()

    shaped = shape_arabic(hook_badge)
    bbox = arabic_textbbox(draw, shaped, font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    pad_x, pad_y = 44, 18
    bw = min(980, tw + pad_x * 2)
    bh = th + pad_y * 2
    x0 = (WIDTH - bw) // 2
    y0 = y_pos
    draw.rounded_rectangle(
        [x0, y0, x0 + bw, y0 + bh],
        radius=bh // 2,
        fill=bg_color,
        outline=(255, 255, 255, 200),
        width=3,
    )
    draw_arabic_text(draw, ((WIDTH - tw) // 2 - bbox[0], y0 + pad_y - bbox[1]), shaped, font, text_color)
    img.save(output_path)


def render_stepper_dots_png(current_idx, total_scenes, output_path):
    """Renders subtle chapter/progress dots near the top so viewers stay until all dots fill."""
    img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    gap = 26
    active_w = 54
    dot_r = 10
    total_w = (total_scenes - 1) * (dot_r * 2 + gap) + active_w
    x = (WIDTH - total_w) // 2
    cy = 68

    for i in range(total_scenes):
        if i == current_idx:
            draw.rounded_rectangle(
                [x, cy - dot_r, x + active_w, cy + dot_r],
                radius=dot_r,
                fill=(250, 204, 21, 245),
                outline=(255, 255, 255, 190),
                width=2,
            )
            x += active_w + gap
        elif i < current_idx:
            draw.ellipse([x, cy - dot_r, x + dot_r * 2, cy + dot_r], fill=(239, 68, 68, 235))
            x += dot_r * 2 + gap
        else:
            draw.ellipse(
                [x, cy - dot_r, x + dot_r * 2, cy + dot_r],
                fill=(255, 255, 255, 65),
                outline=(255, 255, 255, 130),
                width=2,
            )
            x += dot_r * 2 + gap
    img.save(output_path)


def render_subscribe_cta_png(font_path, output_path):
    img = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    font = ImageFont.truetype(font_path, 42) if font_path else ImageFont.load_default()

    label = "اشترك في القناة للمزيد من القصص والحقائق!"
    shaped = shape_arabic(label)
    bbox = arabic_textbbox(draw, shaped, font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    pad_x, pad_y = 46, 22
    bw = min(980, tw + pad_x * 2)
    bh = th + pad_y * 2
    x0 = (WIDTH - bw) // 2
    y0 = 1470
    draw.rounded_rectangle(
        [x0, y0, x0 + bw, y0 + bh],
        radius=bh // 2,
        fill=(220, 38, 38, 245),
        outline=(255, 255, 255, 210),
        width=3,
    )
    draw_arabic_text(draw, ((WIDTH - tw) // 2 - bbox[0], y0 + pad_y - bbox[1]), shaped, font, (255, 255, 255, 255))
    img.save(output_path)


def render_scene_clip(bg_path, audio_path, duration, sub_items, extra_overlays, output_path, scene_idx=0):
    """
    Composites a single scene:
    - Loops/scales background video to 1080x1920 with alternating zoom-in/zoom-out pattern interrupts
    - Overlays timed Arabic subtitle PNGs + chapter progress dots + retention badges
    - Applies broadcast vocal EQ/compression and exact A/V sync padding
    """
    inputs = ["-stream_loop", "-1", "-i", str(bg_path), "-i", str(audio_path)]
    for item in sub_items:
        inputs.extend(["-loop", "1", "-t", f"{duration:.3f}", "-i", str(item["png"])])
    for ov in extra_overlays:
        inputs.extend(["-loop", "1", "-t", f"{duration:.3f}", "-i", str(ov["png"])])

    # Alternating zoom-in / zoom-out every scene creates a fresh pattern interrupt at each cut
    frames = max(1, int(round(duration * FPS)))
    if scene_idx % 2 == 0:
        zoom_expr = f"min(1.0+0.13*on/{frames},1.15)"
    else:
        zoom_expr = f"max(1.13-0.13*on/{frames},1.0)"
    base_vf = (
        f"[0:v]fps={FPS},"
        f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=increase,"
        f"crop={WIDTH}:{HEIGHT},"
        f"zoompan=z='{zoom_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={WIDTH}x{HEIGHT}:fps={FPS},"
        f"eq=contrast=1.13:saturation=1.24:brightness=-0.04,"
        f"vignette=PI/3.5,"
        f"fade=t=in:st=0:d=0.14:color=black,"
        f"setsar=1[v0]"
    )

    # Broadcast vocal EQ + warm documentary chest resonance + gentle de-ess + compression
    vocal_chain = (
        f"[1:a]aresample=44100,"
        f"highpass=f=75,"
        f"equalizer=f=170:t=q:w=1.2:g=2.5,"
        f"equalizer=f=3200:t=q:w=1.4:g=3.0,"
        f"equalizer=f=7500:t=q:w=2.0:g=-2.5,"
        f"acompressor=threshold=-20dB:ratio=3:attack=8:release=140:makeup=3.5,"
        f"apad=whole_dur={duration:.3f}[aout]"
    )
    filter_parts = [base_vf, vocal_chain]
    prev_label = "v0"
    input_idx = 2

    for i, item in enumerate(sub_items):
        next_label = f"vs{i}"
        s_t = item["start"]
        e_t = item["end"]
        filter_parts.append(
            f"[{prev_label}][{input_idx}:v]overlay=0:0:enable='between(t,{s_t:.3f},{e_t:.3f})'[{next_label}]"
        )
        prev_label = next_label
        input_idx += 1

    for j, ov in enumerate(extra_overlays):
        next_label = f"vo{j}"
        s_t = ov["start"]
        e_t = ov["end"]
        filter_parts.append(
            f"[{prev_label}][{input_idx}:v]overlay=0:0:enable='between(t,{s_t:.3f},{e_t:.3f})'[{next_label}]"
        )
        prev_label = next_label
        input_idx += 1

    filter_complex = ";".join(filter_parts)

    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", f"[{prev_label}]",
        "-map", "[aout]",
        "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-b:a", "192k",
        str(output_path),
    ]
    proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg render_scene_clip failed:\n{proc.stderr[-1500:]}")


def generate_ambient_music(duration, output_path, climax_time=None):
    """Synthesizes a dramatic suspense pad with bass impact hits at intro and climax reveal."""
    fade_out_start = max(0.0, duration - 1.5)
    t_climax = round(climax_time, 2) if climax_time else round(duration * 0.68, 2)
    # Subtle deep cinematic bass hit (65Hz decaying) at t=0.0 and right at the climax twist
    hit_env = f"0.22*exp(-t*3.2)+0.24*if(gte(t,{t_climax}),exp(-(t-{t_climax})*2.8),0)"
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", f"sine=frequency=73.42:sample_rate=44100:duration={duration:.3f}",
        "-f", "lavfi", "-i", f"sine=frequency=110.00:sample_rate=44100:duration={duration:.3f}",
        "-f", "lavfi", "-i", f"sine=frequency=146.83:sample_rate=44100:duration={duration:.3f}",
        "-f", "lavfi", "-i", f"sine=frequency=174.61:sample_rate=44100:duration={duration:.3f}",
        "-f", "lavfi", "-i", f"sine=frequency=233.08:sample_rate=44100:duration={duration:.3f}",
        "-f", "lavfi", "-i", f"sine=frequency=58.27:sample_rate=44100:duration={duration:.3f}",
        "-filter_complex",
        "[0:a]volume='0.062*(0.45+0.55*pow(sin(PI*t*1.25),4))':eval=frame[pulse];"
        "[1:a]volume=0.048[s1];"
        "[2:a]volume=0.036[s2];"
        "[3:a]volume=0.028[s3];"
        "[4:a]volume=0.018[s4];"
        f"[5:a]volume='{hit_env}':eval=frame,lowpass=f=140[boom];"
        "[s1][s2][s3][s4]amix=inputs=4:normalize=0,"
        "lowpass=f=560,"
        "aecho=0.8:0.75:260|480:0.28|0.20,"
        "volume='0.72+0.28*sin(2*PI*t/5.5)':eval=frame[pad];"
        "[pulse][pad][boom]amix=inputs=3:normalize=0,"
        f"afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out_start:.3f}:d=1.5[out]",
        "-map", "[out]",
        "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "128k",
        str(output_path),
    ]
    proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg generate_ambient_music failed:\n{proc.stderr[-1500:]}")


def assemble_final_video(scene_clips, total_duration, bg_music_path, output_path):
    concat_list = TMP_DIR / "concat.txt"
    with open(concat_list, "w", encoding="utf-8") as f:
        for clip in scene_clips:
            f.write(f"file '{clip.resolve().as_posix()}'\n")

    concat_raw = TMP_DIR / "concat_raw.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(concat_raw)],
        stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True,
    )

    # Mix voiceover + auto-ducked cinematic pad + final -14 LUFS mastering for YouTube Shorts
    # Also add smooth animated red Shorts progress bar at top (works across all FFmpeg versions)
    filter_complex = (
        f"color=c=0x000000@0.45:s={WIDTH}x10:r={FPS}:d={total_duration:.3f},format=rgba[barbg];"
        f"color=c=0xff0033@0.95:s={WIDTH}x10:r={FPS}:d={total_duration:.3f},format=rgba[barfg];"
        f"[0:v][barbg]overlay=x=0:y=0:shortest=1[vbg];"
        f"[vbg][barfg]overlay=x='-w+(w*t/{total_duration:.3f})':y=0:shortest=1[vout];"
        f"[0:a]asplit=2[voice_main][voice_sc];"
        f"[1:a]volume=0.80[bgm_raw];"
        f"[bgm_raw][voice_sc]sidechaincompress=threshold=0.04:ratio=6:attack=25:release=320:makeup=1[bgm_ducked];"
        f"[voice_main][bgm_ducked]amix=inputs=2:duration=first:normalize=0,"
        f"loudnorm=I=-14:TP=-1.0:LRA=9[aout]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", str(concat_raw),
        "-i", str(bg_music_path),
        "-filter_complex", filter_complex,
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "21", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(output_path),
    ]
    proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg assemble_final_video failed:\n{proc.stderr[-1500:]}")


def main():
    if TMP_DIR.exists():
        shutil.rmtree(TMP_DIR)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    font_path = find_arabic_font()
    print(f"[Font] Using Arabic font: {font_path or 'default'}")

    with open(TOPICS_FILE, "r", encoding="utf-8") as f:
        topics_data = json.load(f)

    niche = select_niche(topics_data)
    content = generate_script_with_gemini(niche["name"])
    scenes = content["scenes"]
    hook_badge = content.get("hook_badge", "حقيقة مذهلة")

    hook_png = TMP_DIR / "hook_badge.png"
    rehook_png = TMP_DIR / "rehook_badge.png"
    climax_png = TMP_DIR / "climax_badge.png"
    wait_png = TMP_DIR / "wait_badge.png"
    cta_png = TMP_DIR / "subscribe_cta.png"
    render_hook_banner_png(hook_badge, font_path, hook_png, bg_color=(220, 38, 38, 240))
    render_hook_banner_png("انتظر النهاية الصادمة!", font_path, wait_png, bg_color=(15, 23, 42, 230), text_color=(250, 204, 21, 255), y_pos=1470)
    render_hook_banner_png("المفاجأة بعد قليل...", font_path, rehook_png, bg_color=(217, 119, 6, 238))
    render_hook_banner_png("السر الصادم الآن!", font_path, climax_png, bg_color=(250, 204, 21, 245), text_color=(15, 23, 42, 255))
    render_subscribe_cta_png(font_path, cta_png)

    used_urls = set()
    scene_clips = []
    total_duration = 0.0
    climax_time = None
    total_scenes = len(scenes)
    climax_idx = max(1, total_scenes - 2)

    for idx, scene in enumerate(scenes):
        print(f"[Scene {idx + 1}/{total_scenes}] Processing...")
        if idx == climax_idx:
            climax_time = total_duration

        audio_path = TMP_DIR / f"voice_{idx}.mp3"
        asyncio.run(synthesize_scene_audio(scene["narration"], audio_path))
        speech_dur = get_audio_duration(audio_path)
        # Tight 0.06s gap keeps nonstop momentum so viewers never swipe away
        scene_dur = speech_dur + 0.06
        total_duration += scene_dur

        bg_path = TMP_DIR / f"bg_{idx}.mp4"
        query = scene.get("visual_query") or niche["search_query"]
        got_stock = (
            download_pixabay_video(query, bg_path, used_urls)
            or download_pexels_video(query, bg_path, used_urls)
        )
        if not got_stock:
            print(f"[Fallback] Generating animated motion background for scene {idx + 1}")
            create_motion_fallback_clip(scene_dur, idx, bg_path)

        # Split caption into crisp, fast-paced subtitle chunks
        chunks = split_caption_chunks(scene["caption"], max_words=4)
        total_chars = max(1, sum(len(c) for c in chunks))
        sub_items = []
        cursor = 0.02
        usable_dur = max(0.5, scene_dur - 0.04)

        for c_idx, chunk in enumerate(chunks):
            chunk_dur = usable_dur * (len(chunk) / total_chars)
            sub_png = TMP_DIR / f"sub_{idx}_{c_idx}.png"
            is_accent = (
                (idx == 0 and c_idx == 0)
                or (idx == climax_idx and c_idx == 0)
                or (idx == total_scenes - 1 and c_idx == len(chunks) - 1)
            )
            render_subtitle_png(chunk, font_path, sub_png, accent=is_accent)
            sub_items.append({
                "png": sub_png,
                "start": cursor,
                "end": min(scene_dur, cursor + chunk_dur),
            })
            cursor += chunk_dur

        stepper_png = TMP_DIR / f"stepper_{idx}.png"
        render_stepper_dots_png(idx, total_scenes, stepper_png)

        extra_overlays = [{"png": stepper_png, "start": 0.0, "end": scene_dur}]
        if idx == 0:
            extra_overlays.append({"png": hook_png, "start": 0.0, "end": min(scene_dur, 4.0)})
            extra_overlays.append({"png": wait_png, "start": 0.3, "end": min(scene_dur, 3.6)})
        elif idx == total_scenes // 2:
            extra_overlays.append({"png": rehook_png, "start": 0.0, "end": min(scene_dur, 3.2)})
        elif idx == climax_idx:
            extra_overlays.append({"png": climax_png, "start": 0.0, "end": min(scene_dur, 3.5)})
        if idx == total_scenes - 1:
            extra_overlays.append({"png": cta_png, "start": max(0.0, scene_dur - 3.8), "end": scene_dur})

        scene_clip = TMP_DIR / f"scene_{idx}.mp4"
        render_scene_clip(bg_path, audio_path, scene_dur, sub_items, extra_overlays, scene_clip, scene_idx=idx)
        scene_clips.append(scene_clip)

    bg_music = TMP_DIR / "ambient_bgm.m4a"
    generate_ambient_music(total_duration, bg_music, climax_time=climax_time)

    print(f"[FFmpeg] Assembling final {total_duration:.1f}s Short...")
    assemble_final_video(scene_clips, total_duration, bg_music, OUTPUT_VIDEO)

    raw_tags = content.get("tags")
    if isinstance(raw_tags, list) and raw_tags:
        tags = [str(t).strip() for t in raw_tags if str(t).strip()]
    else:
        tags = ["Shorts", "حقائق", "معلومات", "أسرار", "غرائب", niche["name"]]
    if "Shorts" not in tags:
        tags.insert(0, "Shorts")

    title = content["title"].strip()
    if "#shorts" not in title.lower():
        title = f"{title} #Shorts"
    description = content["description"].strip()
    if "#shorts" not in description.lower():
        description = f"{description}\n#Shorts"

    metadata = {
        "niche_id": niche["id"],
        "niche_name": niche["name"],
        "title": title[:100],
        "description": description,
        "tags": tags[:15],
    }
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print(f"[Done] Final video ready: {OUTPUT_VIDEO} ({total_duration:.1f}s)")


if __name__ == "__main__":
    main()

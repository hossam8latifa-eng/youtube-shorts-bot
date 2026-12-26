# نظام الإنتاج والنشر التلقائي اليومي لفيديوهات YouTube Shorts (يعمل 24/7 في السحابة)

هذا المشروع ينتج وينشر يومياً (حتى لو كان حاسوبك مغلقاً تماماً) فيديو **YouTube Shorts** عمودي كامل (`1080x1920`, `30fps`) وليس مجرد صور ثابتة، بالخطوات التالية:

1. **تحليل المشاهدات السابقة:** يجلب مشاهدات فيديوهاتك السابقة من YouTube ويكتشف المجال (Niche) الأكثر نجاحاً.
2. **اختيار المجال بذكاء:**
   - في البداية يجرب المجالات غير المختبرة في `topics.json` (تركيز على القصص التاريخية، الألغاز، عجائب العالم، الاكتشافات الأثرية، والحقائق الكونية).
   - بعد ذلك، يركز بنسبة **70%** على المجالات الأعلى في متوسط المشاهدات، و**30%** لاستكشاف مجالات أخرى.
3. **إنتاج فيديو احترافي كامل متعدد المشاهد تلقائياً:**
   - كتابة سكريبت من **6 مشاهد متسلسلة** بالذكاء الاصطناعي (**Gemini API**) مع جملة خطافية (Hook) في أول 3 ثوانٍ وخاتمة تحفز التعليقات والاشتراك.
   - تعليق صوتي عربي احترافي بالتشكيل الكامل (**Edge TTS** مجاناً - صوت `ar-SA-HamedNeural`) مع معايرة الصوت (`loudnorm`).
   - جلب **فيديو خلفية مختلف لكل مشهد** من **Pixabay** أو **Pexels** مع حركة تقريب سينمائية (`zoompan`)، أو توليد خلفية فيديو متحركة متدرجة ديناميكياً تلقائياً عند عدم توفر مفتاح.
   - **ترجمة عربية متزامنة وواضحة** بتشكيل حروف صحيح (`arabic-reshaper` + `python-bidi`) داخل بطاقة داكنة مع تمييز لوني للجمل المفتاحية والختامية.
   - **شارة Hook علوية** في بداية الفيديو، **شريط تقدم أحمر متحرك** أعلى الشاشة، **زر دعوة للاشتراك (CTA)** في نهاية الفيديو، و**موسيقى خلفية هادئة خالية من حقوق الملكية** مولدة تلقائياً عبر **FFmpeg**.
4. **النشر التلقائي:** رفع الفيديو إلى قناتك على YouTube وحفظ الإحصائيات تلقائياً في `topics.json` و `video_history.json`.

---

## التشغيل المحلي السريع (لتجربة فيديو الآن)

```bash
pip install -r requirements.txt
python generate_short.py
```

سينتج ملف `output.mp4` وملف `metadata.json`. (بدون `GEMINI_API_KEY` سيستخدم سكريبتات تاريخية احترافية جاهزة، ومع `PIXABAY_API_KEY` أو `PEXELS_API_KEY` سيجلب لقطات فيديو حقيقية لكل مشهد).

---

## خطوات التفعيل التلقائي اليومي على GitHub (مرة واحدة فقط)

### 1. رفع المشروع إلى GitHub
أنشئ مستودعاً (Repository) جديداً (يفضل أن يكون **Private**) على حسابك في GitHub وارفع ملفات المشروع إليه (بما فيها مجلد `.github/workflows/`).

### 2. استخراج مفاتيح API المطلوبة
1. **GEMINI_API_KEY** (مجاني): من [Google AI Studio](https://aistudio.google.com/apikey).
2. **PIXABAY_API_KEY** (مجاني وفوري - للخلفيات الحقيقية): من [Pixabay API](https://pixabay.com/api/docs/) (أو `PEXELS_API_KEY` كخيار بديل/إضافي).
3. **بيانات YouTube API** (`YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`):
   - من [Google Cloud Console](https://console.cloud.google.com/) أنشئ مشروعاً وفعّل **YouTube Data API v3**.
   - أنشئ **OAuth 2.0 Client ID** (نوع Desktop App) لتحصل على `Client ID` و `Client Secret`.
   - استخدم [OAuth 2.0 Playground](https://developers.google.com/oauthplayground/) (اختر الإعدادات واستخدم Client ID/Secret الخاصين بك) مع الصلاحيات:
     - `https://www.googleapis.com/auth/youtube.upload`
     - `https://www.googleapis.com/auth/youtube.readonly`
   - بعد تسجيل الدخول بقناتك، اضغط **Exchange authorization code for tokens** وانسخ الـ **Refresh Token**.

### 3. إضافة المفاتيح في GitHub Secrets
اذهب إلى المستودع في GitHub ثم:
`Settings` -> `Secrets and variables` -> `Actions` -> `New repository secret`

وأضف الأسرار التالية:
- `GEMINI_API_KEY`
- `PIXABAY_API_KEY` *(اختياري — يُنصح به بشدة للحصول على لقطات فيديو حقيقية)*
- `PEXELS_API_KEY` *(اختياري إضافي)*
- `YOUTUBE_CLIENT_ID`
- `YOUTUBE_CLIENT_SECRET`
- `YOUTUBE_REFRESH_TOKEN`

### 4. التشغيل التلقائي والتجربة
- سيعمل النظام تلقائياً كل يوم الساعة **15:00 بتوقيت غرينتش (18:00 بتوقيت مكة)** عبر GitHub Actions.
- للتجربة الفورية: اذهب إلى تبويب **Actions** في GitHub، اختر **Daily YouTube Shorts Auto-Publisher** واضغط **Run workflow**.

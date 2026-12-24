# نظام النشر التلقائي اليومي لفيديوهات YouTube Shorts (يعمل 24/7 في السحابة)

هذا المشروع يقوم يومياً (حتى لو كان حاسوبك مغلقاً تماماً) بالخطوات التالية:
1. **تحليل المشاهدات السابقة:** يجلب مشاهدات فيديوهاتك السابقة من YouTube ويكتشف المجال (Niche) الأكثر نجاحاً.
2. **اختيار المجال بذكاء:**
   - في البداية يجرب المجالات غير المختبرة في `topics.json`.
   - بعد ذلك، يركز بنسبة **70%** على المجالات الأعلى في متوسط المشاهدات، و**30%** لاستكشاف مجالات أخرى.
3. **صناعة الفيديو تلقائياً:**
   - كتابة سكريبت جذاب بالذكاء الاصطناعي (**Gemini API**).
   - تحويل النص إلى تعليق صوتي عربي احترافي (**Edge TTS** مجاناً).
   - جلب فيديو خلفية عمودي من **Pexels** (أو خلفية بديلة تلقائياً) ودمجها عبر **FFmpeg**.
4. **النشر التلقائي:** رفع الفيديو إلى قناتك على YouTube وحفظ الإحصائيات.

---

## خطوات التفعيل (مرة واحدة فقط)

### 1. رفع المشروع إلى GitHub
أنشئ مستودعاً (Repository) جديداً (يفضل أن يكون **Private**) على حسابك في GitHub وارفع هذه الملفات إليه.

### 2. استخراج مفاتيح API المطلوبة
1. **GEMINI_API_KEY** (مجاني): من [Google AI Studio](https://aistudio.google.com/apikey).
2. **PIXABAY_API_KEY** (مجاني وفوري - للخلفيات): من [Pixabay API](https://pixabay.com/api/docs/) (بعد تسجيل الدخول ستجد المفتاح مباشرة في قسم Parameters). *(تم دعمه بدلاً من Pexels لأن إصدار مفاتيح Pexels متوقف مؤقتاً، ويبقى `PEXELS_API_KEY` مدعوماً كخيار إضافي).*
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

وأضف الأسرار الخمسة التالية:
- `GEMINI_API_KEY`
- `PIXABAY_API_KEY` *(بديل مجاني وفوري لـ Pexels — اختياري)*
- `YOUTUBE_CLIENT_ID`
- `YOUTUBE_CLIENT_SECRET`
- `YOUTUBE_REFRESH_TOKEN`

### 4. التشغيل التلقائي والتجربة
- سيعمل النظام تلقائياً كل يوم الساعة **15:00 بتوقيت غرينتش (18:00 بتوقيت مكة)** عبر GitHub Actions.
- للتجربة الفورية: اذهب إلى تبويب **Actions** في GitHub، اختر **Daily YouTube Shorts Auto-Publisher** واضغط **Run workflow**.

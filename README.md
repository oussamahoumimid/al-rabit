# الرابط العجيب 🔗

لعبة كلمات جماعية على الهاتف لـ 3 إلى 8 لاعبين: كلمتان لا علاقة بينهما، لاعب يكتب رابطاً حقيقياً والباقون يكتبون روابط مزيفة مقنعة... ثم يصوّت الجميع! *اكذب بإتقان... واكشف الحقيقة!*

🎮 **العب الآن:** https://al-rabit.onrender.com

## المكونات

| الجزء | التقنية | المجلد |
|---|---|---|
| الخادم (منطق اللعبة + الاتصال الفوري) | Python, FastAPI, python-socketio | `server/` |
| الواجهة (ما يظهر على الهاتف) | Svelte 5 + Vite | `client/` |
| الكلمات وقائمة الفلتر (ملفات تعدّلها بنفسك) | JSON / TXT | `data/` |
| سكربتات مساعدة تعمل على جهازك فقط | Python | `tools/` |

## التشغيل على Windows (أول مرة)

### 1) ثبّت الأدوات
افتح **PowerShell** وثبّت الأدوات بالأوامر التالية (أو حمّلها من مواقعها الرسمية):

```powershell
winget install Python.Python.3.12
```

```powershell
winget install OpenJS.NodeJS.LTS
```

```powershell
winget install Git.Git
```

```powershell
winget install Microsoft.VisualStudioCode
```

أغلق PowerShell وافتحه من جديد بعد التثبيت.

### 2) جهّز الخادم (مرة واحدة)
من داخل مجلد المشروع:

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\Activate.ps1
```

```powershell
pip install -r server/requirements-dev.txt
```

> إذا ظهر خطأ "running scripts is disabled"، نفّذ مرة واحدة:
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`

### 3) جهّز الواجهة (مرة واحدة)

```powershell
cd client
npm install
cd ..
```

## التشغيل أثناء التطوير

تحتاج نافذتين من PowerShell:

**النافذة 1: الخادم**
```powershell
.venv\Scripts\Activate.ps1
uvicorn app.main:app --app-dir server --reload
```

**النافذة 2: الواجهة**
```powershell
cd client
npm run dev
```

ثم افتح `http://localhost:5173` في المتصفح. لتجربة عدة لاعبين افتح عدة نوافذ "تصفح خاص" (Incognito).

**للتجربة من هاتفك:** اجعل الهاتف والحاسوب على نفس شبكة Wi-Fi، وافتح العنوان الذي يظهر بجانب `Network:` في النافذة 2 (مثل `http://192.168.1.5:5173`). قد يسألك Windows عن السماح لـ Node في جدار الحماية، فاختر "السماح".

## الاختبارات

```powershell
python -m pytest server/tests -q
```

## النشر على Render

المشروع جاهز للنشر عبر `Dockerfile` و `render.yaml`:
1. ادخل [render.com](https://render.com) بحساب GitHub.
2. اختر **New → Blueprint** ثم هذا المستودع.
3. يبني Render المشروع ويعطيك رابطاً مثل `https://al-rabit.onrender.com`.

كل `git push` إلى الفرع `main` يعيد النشر تلقائياً.

> الخطة المجانية "تنام" بعد ~15 دقيقة بلا زوار، وأول فتح بعدها يستغرق ~30–60 ثانية.

## الكلمات والصعوبة

- **`data/words/ar.json`**: 240 كلمة عائلية في 6 فئات، ولكل فئة 3 مستويات: `easy` و`medium` و`hard`. أضف أو انقل الكلمات بحرية.
- **الصعوبة التدريجية** (الافتراضي): أول ~40% من الجولات سهلة، ثم متوسطة، ثم صعبة. يمكن للمضيف اختيار "سهل" فقط أو "صعب" فقط.
- **`data/words/pairs.json`**: أزواج جاهزة لكل مستوى، يبنيها السكربت `tools/build_pairs.py` باستخدام تمثيلات الكلمات في **ConceptNet Numberbatch**: يحذف الأزواج القريبة جداً (مثل مخبز/خبز) ويصنّف الباقي حسب قرب الكلمتين.

بعد تعديل الكلمات:

```powershell
python tools/validate_words.py
```

```powershell
pip install -r tools/requirements.txt
python tools/build_pairs.py --download numberbatch-ar.txt
```

(التحميل 3.2 GB مرة واحدة، ويُحفظ منه الجزء العربي فقط ~190 MB. في المرات القادمة استعمل `--vectors numberbatch-ar.txt` بدل `--download`.)

إذا لم يوجد `pairs.json`، تختار اللعبة أزواجاً عشوائية من فئتين مختلفتين حسب المستوى.

> بيانات الأزواج مشتقة من [ConceptNet Numberbatch](https://github.com/commonsense/conceptnet-numberbatch) (رخصة CC BY-SA 4.0).

## هيكل الخادم باختصار

- `server/app/config.py`: كل الأرقام القابلة للتعديل (عدد اللاعبين، المؤقتات، الألوان...).
- `server/app/game/engine.py`: محرك الجولات (الكتابة، التصويت، الكشف، حساب النقاط، المؤقتات).
- `server/app/game/rooms.py`: منطق الغرف (إنشاء، انضمام، مضيف، إعدادات). بدون أي شبكة، لذلك سهل الاختبار.
- `server/app/sockets.py`: يستقبل أحداث الهواتف ويستدعي منطق اللعبة ثم يرسل حالة الغرفة للجميع.
- `server/app/moderation/filter.py`: فلتر الألفاظ وقواعد الرابط (روابط إلكترونية، أرقام هواتف، نسبة الحروف العربية).
- `data/moderation/blocklist_ar.txt`: قائمة الكلمات الممنوعة. **عدّلها بنفسك**، وشرح الصيغة في أول الملف.
- `server/app/moderation/normalize.py`: تطبيع النص العربي (الهمزات، التشكيل...) للمقارنة والفلترة.

## خارطة الطريق

- [x] **M0** التجهيز والنشر الأول
- [x] **M1** الغرف والردهة
- [x] **M2** الجولة الكاملة (كتابة ← تصويت ← كشف ← نقاط)
- [x] **M3** الحماية والانقطاع
- [x] **M4** الكلمات (240 كلمة عائلية بثلاثة مستويات + أزواج Numberbatch + صعوبة متدرّجة)
- [x] **M5** التصميم والحركات والأصوات (مكتومة افتراضياً) + PWA قابل للتثبيت + مشاركة النتيجة كصورة
- [ ] **M6** الإطلاق التجريبي
- [ ] **M7** التحدي اليومي

# البلاغ — ALBALAGH

موقع مكتبة كتب تعريف بالإسلام. كل كتاب ملف بيانات واحد في `books/`، والبناء يولّد الصفحات.
**القواعد الثابتة للموقع (موبايل، البطاقة، المشاركة، اللغات…) في [`RULES.md`](RULES.md) — تُطبَّق على كل كتاب وكل لغة جديدة.**

## إضافة كتاب جديد

1. اعمل ملف `books/<slug>.json` بلغاته:

```json
{
  "slug": "my-book",
  "order": 2,
  "defaultLang": "ar",
  "locales": {
    "ar": {
      "title": "عنوان الكتاب",
      "description": "وصف قصير (يُستخدم في الوصف/الميتا).",
      "source": { "name": "byenah.com", "url": "https://byenah.com/ar/discover-islam/XXXXX" },
      "cover": null,
      "parts": [
        {
          "title": "عنوان الجزء الأول",
          "blocks": [
            { "type": "text", "text": "فقرة كاملة..." },
            { "type": "heading", "text": "عنوان فرعي داخل الجزء" },
            { "type": "text", "text": "فقرة تانية..." }
          ]
        }
      ]
    },
    "en": { "title": "…", "description": "…", "source": { "name": "byenah.com", "url": "…" }, "cover": null, "parts": [] },
    "es": { "title": "…", "description": "…", "source": { "name": "byenah.com", "url": "…" }, "cover": null, "parts": [] }
  }
}
```

- `parts` ممكن تكون عشرات الأجزاء. كل جزء يقدر يحتوي `heading` و`text` بأي ترتيب.
- نفس عدد الأجزاء وترتيبها في كل لغة؛ النص حرفي من مصدره في كل نسخة.
- لا تعديل على الكود: `node build.mjs` يبني الصفحات في `dist/`.

## البناء والنشر

```bash
node build.mjs          # يبني dist/
```

- الخطوط العربية في `src/fonts/` و`src/fonts.css` (مولّدة بـ `tools/getfonts.mjs`).
- اختبار سريع: `tools/shot.mjs` (سكرين شوت عبر Chrome headless على عرض محدد).

## هيكل الملفات

```
books/        ملف بيانات لكل كتاب (كل اللغات في ملف واحد)
src/app.js    النسخ والمشاركة ومحرر البطاقة الدعوية (خلفيات/خطوط/زخارف/اتجاه)
src/styles.css الهوية والتجاوب
build.mjs     مولّد الصفحات
RULES.md      القواعد الثابتة لكل كتاب/لغة
```

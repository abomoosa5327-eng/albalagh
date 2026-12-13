# النشر — خطوات جاهزة

الحالة: كل حاجة جاهزة، **مفيش نشر** غير لما حسام يقول «انشر».

## اللي هيتنشر
- ٣ كتب، ٩٩ لغة-كتاب، ٥٠ لغة في المبدّل.
- الكتاب التالت: ٢٤ لغة (منها ١٨ مطابقة للعربي بلوك ببلوك، ٦ مستنية قرار الآيات).
- الكتاب التاني: ٣٦ لغة، الكتاب الأول: ٣٩ لغة.
- واجهة الموقع مترجمة كاملة ٩٠/٩٠ مفتاح لكل اللغات ما عدا ar/en/es (الناقص فيهم ٧٦ مفتاح بترجع للإنجليزي — الشيت والتسميات المرئية متولّدة في HTML بلغة الصفحة، فالمشكلة في نصوص JS الديناميكية بس).

## فحوص قبل النشر (كلها عدّت)
1. `python3 tools/acceptance.py books/*.json` → `TOTAL FAILING LOCALES: 0`
2. اختبار النسخ في متصفح حقيقي: الكتاب ١ = ٣١٢/٣١٢، الكتاب ٢ = ٥٤٠/٥٤٠، الكتاب ٣ = ١٦٨/١٦٨ (صفر نسخة ناقصة).
3. صور عرض على ٣٩٠ لأمثلة: ar, uz, el, hr, om, th, gu.

## الخطوات
```bash
# 1) مزامنة نسخة النشر من dist
cd /home/sandbox/albalagh
rsync -a --delete --exclude='.vercel' --exclude='vercel.json' --exclude='.gitignore' \
  dist/ /home/sandbox/deploy/albalagh/

# 2) التوكن (من صندوق tools، مش من الوركسبيس)
tools vault write-file --name "Vercel token" --key password --return-channel whatsapp
# الناتج: /home/sandbox/.vault/vercel-token-*/password

# 3) النشر
cd /home/sandbox/deploy/albalagh
npx --yes vercel@latest deploy --prod --yes --token "$(cat /home/sandbox/.vault/vercel-token-*/password)"

# 4) امسح نسخة التوكن
rm -rf /home/sandbox/.vault/vercel-token-*
```

## بعد النشر
- لينك النسخة + رقم الكوميت في التقرير.
- صورتين من الموقع الحي على موبايل ٣٩٠ (الرئيسية + صفحة جزء).

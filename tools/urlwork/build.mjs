import fs from 'node:fs';
import path from 'node:path';
import url from 'node:url';

const ROOT = path.dirname(url.fileURLToPath(import.meta.url));
const SRC = path.join(ROOT, 'src');
const BOOKS = path.join(ROOT, 'books');
const DIST = path.join(ROOT, 'dist');

const SITE = {
  name: 'البلاغ',
  latin: 'ALBALAGH',
  base: process.env.SITE_URL || ''
};

const ORIGIN = process.env.SITE_ORIGIN || 'https://albalagh.vercel.app';
let PAGE_LANG = null;
const pageLang = () => PAGE_LANG || 'ar';

let LANGS = ['ar', 'en', 'es'];
const LANG_LABEL = {
  ar: 'العربية', en: 'English', es: 'Español', pt: 'Português', fr: 'Français', ur: 'اردو',
  id: 'Bahasa Indonesia', tr: 'Türkçe', hi: 'हिन्दी', ru: 'Русский', sw: 'Kiswahili',
  fa: 'فارسی', bn: 'বাংলা', zh: '中文', de: 'Deutsch', it: 'Italiano', nl: 'Nederlands',
  sv: 'Svenska', cs: 'Čeština', sq: 'Shqip', hu: 'Magyar', uk: 'Українська', bs: 'Bosanski',
  ps: 'پښتو', ka: 'ქართული', am: 'አማርኛ', as: 'অসমীয়া', th: 'ไทย', vi: 'Tiếng Việt',
  tl: 'Tagalog', si: 'සිංහල', ug: 'ئۇيغۇرچە', bm: 'Bamanankan', ak: 'Akan', ku: 'Kurdî',
  gu: 'ગુજરાતી', ha: 'Hausa', ln: 'Lingála', lg: 'Luganda', rw: 'Kinyarwanda', ky: 'Кыргызча',
  tg: 'Тоҷикӣ', az: 'Azərbaycanca', ro: 'Română', bg: 'Български', af: 'Afrikaans',
  mn: 'Монгол', my: 'မြန်မာ', ne: 'नेपाली', uz: 'Oʻzbekcha', yo: 'Yorùbá', sn: 'chiShona',
  wo: 'Wolof', om: 'Oromoo', ff: 'Fulfulde', ig: 'Igbo', kn: 'ಕನ್ನಡ', ta: 'தமிழ்', te: 'తెలుగు',
  hr: 'Hrvatski', el: 'Ελληνικά', lt: 'Lietuvių', fi: 'Suomi', da: 'Dansk', mg: 'Malagasy',
  mk: 'Македонски', lo: 'ລາວ', ml: 'മലയാളം', mos: 'Mooré', pl: 'Polski', prs: 'دری', sr: 'Српски', mn2: 'x'
};
delete LANG_LABEL.mn2;
Object.assign(LANG_LABEL, { km: 'ខ្មែរ', kn: 'ಕನ್ನಡ', ja: '日本語', ko: '한국어', sk: 'Slovenčina', no: 'Norsk', sl: "Slovenščina", bas: "Ɓàsàa" });
const LANG_NAME = (l) => LANG_LABEL[l] || l;
const RTL = ['ar', 'ur', 'fa', 'ps', 'ug', 'he'];
const LANG_DIR = new Proxy({}, { get: (t, k) => (RTL.indexOf(String(k)) >= 0 ? 'rtl' : 'ltr') });
function contentLangs(book) { return Object.keys(book.locales); }

const esc = (s) => String(s)
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  .replace(/"/g, '&quot;');

/* الترجمة: مفتاح كل نص هو نسخته الإنجليزية، والقيم في i18n.json */
const TR = JSON.parse(fs.readFileSync(path.join(ROOT, 'i18n.json'), 'utf8'));
const norm = (x) => String(x).replace(/\s+/g, ' ').trim();
const I18N = {};   /* lang -> { key: text } */
for (const [k, per] of Object.entries(TR)) {
  const key = norm(k);
  for (const [l, v] of Object.entries(per)) { (I18N[l] = I18N[l] || {})[key] = v; }
}
function tr(l, en, ar, es) {
  const hit = I18N[l] && I18N[l][norm(en)];
  if (hit) return hit;
  if (l === 'ar' && ar) return ar;
  if (l === 'es' && es) return es;
  return en;
}
/* نص بكل لغات الموقع: العربي ظاهر افتراضيًا، والباقي مخفي لحد ما JS يبدّله */
function T(ar, en, es, tag = 'span') {
  if (PAGE_LANG) {
    const l = PAGE_LANG;
    return `<${tag} class="loc" data-lang="${l}" dir="${LANG_DIR[l]}">${tr(l, en, ar, es)}</${tag}>`;
  }
  return LANGS.map((l, i) =>
    `<${tag} class="loc" data-lang="${l}" dir="${LANG_DIR[l]}"${i ? ' hidden' : ''}>${tr(l, en, ar, es)}</${tag}>`).join('');
}
/* نفس الترجمة كخصائص data-ph-XX / data-tt-XX */
function ATTR(prefix, ar, en, es) {
  const ls = PAGE_LANG ? [PAGE_LANG] : LANGS;
  return ls.map((l) => ` data-${prefix}-${l}="${esc(tr(l, en, ar, es))}"`).join('');
}

/* عنوان محتوى بكل لغات الكتاب: span لكل لغة موجودة، والعربي ظاهر افتراضيًا */
function TL(book, fn, extraCls = '') {
  const have = contentLangs(book);
  const fb = have.indexOf('en') >= 0 ? 'en' : have[0];
  if (PAGE_LANG) {
    const l = PAGE_LANG;
    const src = have.indexOf(l) >= 0 ? l : fb;
    const v = fn(src);
    return `<span class="loc${extraCls ? ' ' + extraCls : ''}" data-lang="${l}" dir="${LANG_DIR[src]}">${esc(v == null ? '' : v)}</span>`;
  }
  return LANGS.map((l, i) => {
    const src = have.indexOf(l) >= 0 ? l : fb;
    const v = fn(src);
    return `<span class="loc${extraCls ? ' ' + extraCls : ''}" data-lang="${l}" dir="${LANG_DIR[src]}"${i ? ' hidden' : ''}>${esc(v == null ? '' : v)}</span>`;
  }).join('');
}


/* مراجع الآيات: بنلفّها في <bdi dir="ltr"> عشان الأقواس والمدى ما يتقلبوش في نص RTL */
const REF_RE = /(\[[^\[\]]{0,80}\p{Nd}[^\[\]]{0,80}\]|\([^()]{0,80}\p{Nd}[^()]{0,80}\))/gu;
const REF_LIKE = /\p{Nd}\s*[:\-–—,،]/u;
const VERSE_RE = /(\uFD3F[\s\S]{1,1200}?\uFD3E)/g;
function wrapVerses(html) {
  return html.replace(VERSE_RE, (m) => `<span class="quran">${m}</span>`);
}
const AR_LETTER = /[\u0621-\u064A\u0660-\u0669\u06F0-\u06F9\u0671]/;
function wrapRefs(html) {
  return html.replace(REF_RE, (m) => {
    if (!REF_LIKE.test(m)) return m;
    m = m.replace(/ /g, '\u00a0');   // مسافات غير قابلة للكسر + تمنع تقليب الأرقام
    // مرجع فيه كلمة عربية: نعزله بس من غير ما نغيّر اتجاهه (يقرأ صح في RTL)
    return AR_LETTER.test(m) ? `<bdi class="ref">${m}</bdi>` : `<bdi class="ref" dir="ltr">${m}</bdi>`;
  });
}

function blocksOf(part) {
  return part.blocks || (part.paragraphs || []).map((p) => ({ type: 'text', text: p }));
}
function partText(part) {
  return blocksOf(part).map((b) => b.text).join('\n\n');
}
function loc(book, lang) {
  return book.locales[lang] || book.locales[book.defaultLang || 'ar'] || Object.values(book.locales)[0];
}
function bookTitle(book, lang) { return loc(book, lang).title; }

const ICON = `<svg viewBox="0 0 48 48" aria-hidden="true" focusable="false">
<rect x="1.5" y="1.5" width="45" height="45" rx="14" fill="#0B3A6C"/>
<rect x="6" y="6" width="36" height="36" rx="10" fill="none" stroke="#C49A52" stroke-opacity=".55"/>
<path d="M24 16.5c-2.3-1.7-5.1-2.5-9.2-2.5v17.6c4.1 0 6.9.8 9.2 2.5z" fill="#C49A52"/>
<path d="M24 16.5c2.3-1.7 5.1-2.5 9.2-2.5v17.6c-4.1 0-6.9.8-9.2 2.5z" fill="#F0D9A8"/>
</svg>`;

function head({ titles, description, canonical, alt = null, bodyClass = '', attrs = '' }) {
  const L = pageLang();
  const altLinks = alt
    ? Object.entries(alt).map(([l, href]) => `<link rel="alternate" hreflang="${l}" href="${esc(href)}">`).join('\n')
      + (alt['x-default'] ? '' : `\n<link rel="alternate" hreflang="x-default" href="${esc(alt.ar || canonical || '/')}">`)
    : '';
  return `<!doctype html>
<html lang="${L}" dir="${LANG_DIR[L]}" data-lang="${L}"${PAGE_LANG ? ` data-pagelang="${PAGE_LANG}"` : ''}${(PAGE_LANG ? [PAGE_LANG] : LANGS).map((l) => ` data-title-${l}="${esc(titles[l] || titles.en || titles.ar)}"`).join('')}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>${esc(titles[L] || titles.ar)}</title>
<meta name="description" content="${esc(description)}">
<meta name="theme-color" content="#0B3A6C" id="metaTheme">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="icon" href="/assets/icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/icon.svg">
<link rel="stylesheet" href="/styles.css">
<meta property="og:site_name" content="${SITE.name}">
<meta property="og:title" content="${esc(titles[L] || titles.ar)}">
<meta property="og:description" content="${esc(description)}">
<meta property="og:type" content="article">
<meta property="og:locale" content="${L}">
${altLinks}
${canonical ? `<link rel="canonical" href="${esc(canonical)}">` : ''}
</head>
<body class="${bodyClass}"${attrs}>`;
}

function header(active = '') {
  const opts = LANGS.map((l) => `<option value="${l}">${LANG_NAME(l)}</option>`).join('');
  return `<header class="top"><div class="wrap">
  <a class="brand" href="/" aria-label="${SITE.name}">
    ${ICON}
    <span><b>${SITE.name}</b><small>${SITE.latin}</small></span>
  </a>
  <nav><a href="/"${active === 'home' ? ' aria-current="page"' : ''}>${T('الكتب', 'Books', 'Libros')}</a></nav>
  <label class="langsel"><select id="langSel" aria-label="Language">${opts}</select></label>
  <button class="gearbtn" id="btnSearch" type="button" aria-label="search">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4.2-4.2"/></svg>
  </button>
  <button class="gearbtn" id="btnSettings" type="button" aria-label="settings">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.9l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.9-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.9.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.9 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.9l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.9.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.9-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.9V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/></svg>
  </button>
</div></header>`;
}

function footer() { return ''; }

function cover(book, cls = '') {
  const first = loc(book, 'ar');
  const inner = first.cover
    ? `<img src="${esc(first.cover)}" alt="" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover">`
    : `<div class="cover-in">
      <h4>${TL(book, (l) => bookTitle(book, l))}</h4>
      <span class="cover-rule"></span>
    </div>`;
  return `<div class="cover ${cls}">${inner}</div>`;
}

/* خيارات بطاقة الدعوة */
const CARD_THEMES = [
  ['paper', 'ورقي', '#FBF3DF'], ['white', 'أبيض', '#FFFFFF'], ['cream', 'كريمي', '#FDF4DE'],
  ['sand', 'رملي', '#EFDAB0'], ['gold', 'ذهبي', '#EDCE84'], ['mint', 'نعناعي', '#DDEEE2'],
  ['rose', 'وردي', '#F8DFD7'], ['sky', 'سماوي', '#DCE8F5'], ['navy', 'كحلي', '#0B3A6C'],
  ['green', 'أخضر', '#0C412C'], ['ink', 'حبري', '#17161E'], ['plum', 'برقوقي', '#2A1539']
];
const CARD_FONTS = [
  ['Lalezar', 'لاله زار'], ['Tajawal', 'تجوال'], ['Amiri', 'أميري'], ['Aref Ruqaa', 'عارف رقعة'],
  ['Reem Kufi', 'ريم كوفي'], ['El Messiri', 'المسيري'], ['Cairo', 'القاهرة'], ['Almarai', 'المراعي'],
  ['Noto Naskh Arabic', 'نسخ'], ['Rakkas', 'رقّاص'], ['Katibeh', 'كاتبة'], ['Marhey', 'مرح'],
  ['Harmattan', 'هرمتان'], ['Baloo Bhaijaan 2', 'بالو'], ['Scheherazade New', 'شهرزاد'],
  ['Lateef', 'لطيف'], ['Markazi Text', 'مركزي'], ['Alexandria', 'إسكندرية'], ['IBM Plex Sans Arabic', 'IBM بلكس'],
  ['Noto Kufi Arabic', 'كوفي'], ['Readex Pro', 'ريدكس'], ['Kufam', 'كوفام'], ['Changa', 'تشانغا'],
  ['Mada', 'مدى'], ['Gulzar', 'گلزار'], ['Noto Nastaliq Urdu', 'نستعليق أوردو']
];
const CARD_FONTS_LATIN = [
  ['Playfair Display', 'Playfair Display'], ['Cormorant Garamond', 'Cormorant Garamond'], ['Cinzel', 'Cinzel'],
  ['EB Garamond', 'EB Garamond'], ['Lora', 'Lora'], ['Merriweather', 'Merriweather'],
  ['Source Serif 4', 'Source Serif'], ['Libre Baskerville', 'Libre Baskerville'], ['Crimson Pro', 'Crimson Pro'],
  ['Spectral', 'Spectral'], ['Inter', 'Inter'], ['Manrope', 'Manrope'], ['Nunito Sans', 'Nunito Sans'],
  ['Montserrat', 'Montserrat'], ['Poppins', 'Poppins'],
  ['Bodoni Moda', 'Bodoni Moda'], ['DM Serif Display', 'DM Serif'], ['Fraunces', 'Fraunces'],
  ['Libre Caslon Text', 'Caslon'], ['Cardo', 'Cardo'], ['Alegreya', 'Alegreya'],
  ['Josefin Sans', 'Josefin Sans'], ['Outfit', 'Outfit'], ['Sora', 'Sora'], ['Barlow', 'Barlow']
];
const CARD_FRAMES = [
  ['corners', 'زوايا', 'Corners', 'Esquinas'], ['double', 'إطار مزدوج', 'Double frame', 'Marco doble'],
  ['arabesque', 'أرابيسك', 'Arabesque', 'Arabesco'], ['stars', 'نجوم', 'Stars', 'Estrellas'],
  ['bars', 'أشرطة', 'Bars', 'Barras'], ['arcs', 'أقواس', 'Arcs', 'Arcos'],
  ['khatam', 'خاتم', 'Khatam', 'Khatam'], ['dots', 'نقاط', 'Dots', 'Puntos'],
  ['none', 'بدون', 'None', 'Ninguno']
];
const CARD_DIVIDERS = [
  ['diamond', 'معيّن', 'Diamond', 'Rombo'], ['line', 'خط', 'Line', 'Línea'],
  ['dots', 'نقاط', 'Dots', 'Puntos'], ['star', 'نجمة', 'Star', 'Estrella'],
  ['ornament', 'زخرفة', 'Ornament', 'Ornamento'], ['wave', 'موجة', 'Wave', 'Onda'],
  ['none', 'بدون', 'None', 'Ninguno']
];
const DIRS = [['right', 'يمين', 'Right', 'Derecha'], ['center', 'وسط', 'Center', 'Centro'], ['left', 'شمال', 'Left', 'Izquierda']];

function cardOptions() {
  const THEME_EN = { paper: 'Paper', white: 'White', cream: 'Cream', sand: 'Sand', gold: 'Gold', mint: 'Mint',
    rose: 'Rose', sky: 'Sky', navy: 'Navy', green: 'Green', ink: 'Ink', plum: 'Plum' };
  const swatches = CARD_THEMES.map(([id, label, color]) =>
    `<button type="button" class="sw" data-theme="${id}" aria-pressed="${id === 'paper'}" title="${label}" aria-label="${label}"${ATTR('lbl', label, THEME_EN[id], label)}><i style="background:${color}"></i></button>`).join('');
  const fontPills = (attr) => {
    const arDefault = attr === 'data-title-font' ? 'Lalezar' : 'Tajawal';
    const laDefault = attr === 'data-title-font' ? 'Playfair Display' : 'Lora';
    const ar = CARD_FONTS.map(([id, label]) =>
      `<button type="button" class="pill" data-script="ar" ${attr}="${esc(id)}" aria-pressed="${id === arDefault}">${label}</button>`).join('');
    const la = CARD_FONTS_LATIN.map(([id, label]) =>
      `<button type="button" class="pill" data-script="latin" ${attr}="${esc(id)}" aria-pressed="${id === laDefault}">${label}</button>`).join('');
    return ar + la;
  };
  const framePills = CARD_FRAMES.map(([id, ar, en, es]) =>
    `<button type="button" class="pill" data-frame="${id}" aria-pressed="${id === 'corners'}">${T(ar, en, es)}</button>`).join('');
  const divPills = CARD_DIVIDERS.map(([id, ar, en, es]) =>
    `<button type="button" class="pill" data-divider="${id}" aria-pressed="${id === 'diamond'}">${T(ar, en, es)}</button>`).join('');
  const dirPills = DIRS.map(([id, ar, en, es]) =>
    `<button type="button" class="pill" data-dir="${id}" aria-pressed="${id === 'right'}">${T(ar, en, es)}</button>`).join('');
  return `<div class="opt-group"><span class="opt-label">${T('اتجاه النص', 'Text direction', 'Dirección del texto')}</span><div class="pills">${dirPills}</div></div>
      <div class="opt-group"><span class="opt-label">${T('الخلفية', 'Background', 'Fondo')}</span><div class="swatches">${swatches}</div></div>
      <div class="opt-group"><span class="opt-label">${T('خط العنوان', 'Title font', 'Fuente del título')}</span><div class="pills">${fontPills('data-title-font')}</div></div>
      <div class="opt-group"><span class="opt-label">${T('خط النص', 'Body font', 'Fuente del texto')}</span><div class="pills">${fontPills('data-body-font')}</div></div>
      <div class="opt-group"><span class="opt-label">${T('الزخرفة', 'Ornament', 'Ornamento')}</span><div class="pills">${framePills}</div></div>
      <div class="opt-group"><span class="opt-label">${T('الفاصل', 'Divider', 'Separador')}</span><div class="pills">${divPills}</div></div>`;
}

function settingsSheet() {
  const sigRows = LANGS.map((l) => `<div class="sigrow"><span class="siglang">${LANG_LABEL[l]}</span>
      <input class="siginput" data-sig-input="${l}" type="text" maxlength="40" autocomplete="off"
${ATTR('ph', 'التوقيع', 'Signature', 'Firma')}>
      <button class="pill" type="button" data-sig-add="${l}">+</button></div>
    <div class="pills siglist" data-sig-list="${l}"></div>`).join('');
  return `<div class="sheet" id="settingsSheet" role="dialog" aria-modal="true">
  <div class="sheet-box">
    <div class="sheet-top"><b>${T('الإعدادات', 'Settings', 'Ajustes')}</b>
      <button type="button" data-close-settings aria-label="close">×</button></div>
    <div class="sheet-edit">
      <div class="opt-group"><span class="opt-label">${T('المظهر', 'Appearance', 'Apariencia')}</span>
        <div class="pills">
          <button class="pill" type="button" data-set-theme="light" aria-pressed="true">${T('فاتح', 'Light', 'Claro')}</button>
          <button class="pill" type="button" data-set-theme="dark" aria-pressed="false">${T('مظلم', 'Dark', 'Oscuro')}</button>
        </div></div>
      <div class="opt-group"><span class="opt-label">${T('تثبيت التطبيق', 'Install the app', 'Instalar la app')}</span>
        <p class="hint">${T('ثبّت الموقع على الشاشة الرئيسية. كل نصوص الكتب بكل اللغات بتتحفظ على جهازك من أول زيارة، والموقع بيفتح ويشتغل من غير إنترنت.',
          'Install it on your home screen. Every book in every language is saved on your device from the first visit, and the site opens and works offline.',
          'Instálalo en tu pantalla de inicio. Todos los libros en todos los idiomas se guardan en tu dispositivo desde la primera visita, y el sitio funciona sin conexión.')}</p>
        <div class="pills"><button class="btn btn-navy" id="btnInstall" type="button" hidden>${T('تثبيت على الشاشة الرئيسية', 'Install on home screen', 'Instalar en la pantalla de inicio')}</button></div>
        <span class="hint" id="offlineState"></span></div>
      <div class="opt-group"><span class="opt-label">${T('الحجم الافتراضي لنص البطاقة', 'Default card text size', 'Tamaño por defecto del texto')}</span>
        <input type="range" id="sDefault" min="60" max="140" step="5" value="100"></div>
      <div class="opt-group"><span class="opt-label">${T('توقيعات افتراضية لكل لغة', 'Default signatures per language', 'Firmas por defecto por idioma')}</span>
        <p class="hint">${T('أي تصميم في اللغة دي بيتحط فيه أول توقيع تلقائيًا، وتقدر تختار غيره من محرر البطاقة.',
          'Every card in that language starts with the first signature, and you can pick another one in the card editor.',
          'Cada tarjeta en ese idioma empieza con la primera firma, y puedes elegir otra en el editor.')}</p>
        ${sigRows}</div>
    </div>
    <div class="sheet-actions"><button class="btn btn-soft" id="btnCloseSettings" type="button">${T('تم', 'Done', 'Listo')}</button></div>
  </div>
</div>`;
}

function bookUrl(book) { return `/book/${book.slug}`; }
function partUrl(book, i) { return `/book/${book.slug}/${i + 1}`; }
/* لما نبني نسخة لغة، الروابط الداخلية تفضل في نفس اللغة */
function langSuffix() { return PAGE_LANG && PAGE_LANG !== 'ar' ? '/' + PAGE_LANG : ''; }

function tocList(book, lang) {
  return `<ol class="toc loc" data-lang="${lang}" dir="${LANG_DIR[lang]}"${lang === 'ar' ? '' : ' hidden'}>${loc(book, lang).parts
    .map((p) => `<li>${esc(p.title)}</li>`).join('')}</ol>`;
}

function langPicker() {
  const names = { ar: 'العربية', en: 'English', es: 'Español', ur: 'اردو', pt: 'Português', fr: 'Français',
    id: 'Bahasa Indonesia', tr: 'Türkçe', hi: 'हिन्दी', ru: 'Русский', sw: 'Kiswahili', de: 'Deutsch',
    bn: 'বাংলা', fa: 'فارسی', zh: '中文', ja: '日本語', ml: 'മലയാളം', ta: 'தமிழ்', so: 'Soomaali',
    am: 'አማርኛ', ha: 'Hausa', yo: 'Yorùbá', ps: 'پښتو', ku: 'Kurdî', az: 'Azərbaycanca', uz: 'Oʻzbekcha',
    kk: 'Қазақша', bs: 'Bosanski', sq: 'Shqip', nl: 'Nederlands', it: 'Italiano', th: 'ไทย', vi: 'Tiếng Việt',
    fil: 'Filipino', ms: 'Bahasa Melayu', ne: 'नेपाली', si: 'සිංහල', ka: 'ქართული', hy: 'Հայերեն', tg: 'Тоҷикӣ' };
  const btns = LANGS.map((l) => `<button type="button" class="pickbtn" data-pick-lang="${l}" dir="${LANG_DIR[l]}">${names[l] || LANG_NAME(l)}</button>`).join('');
  return `<div class="sheet" id="langPick" role="dialog" aria-modal="true">
  <div class="pickbox">
    <div class="picktitle" id="pickTitle">اختر اللغة التي تفضلها</div>
    <div class="picklangs">${btns}</div>
  </div>
</div>`;
}

function searchSheet() {
  return `<div class="sheet" id="searchSheet" role="dialog" aria-modal="true" aria-label="search">
  <div class="sheet-box">
    <div class="sheet-top"><b>${T('بحث', 'Search', 'Buscar')}</b>
      <button type="button" data-close-search aria-label="close">×</button></div>
    <div class="search-bar">
      <input id="qInput" type="search" autocomplete="off" enterkeyhint="search" dir="auto"
${ATTR('ph', 'اكتب كلمة: الله، الإيمان، عيسى...', 'Type a word: god, faith, jesus...', 'Escribe una palabra: dios, fe, jesús...')}>
      <button class="qclear" id="qClear" type="button" aria-label="clear" hidden>×</button>
    </div>
    <div class="search-meta" id="qMeta"></div>
    <div class="search-results" id="qRes"></div>
  </div>
</div>`;
}

/* عدد اللغات المتاحة فعليًا لكل كتاب — من بيانات الكتاب نفسها */
function langChip(book) {
  const n = contentLangs(book).length;
  const GL = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M3 12h18"/><path d="M12 3c2.6 2.6 2.6 15.4 0 18-2.6-2.6-2.6-15.4 0-18z"/></svg>`;
  return `<span class="chip chip-lang" title="${n}">${GL}${n}</span>`;
}

/* ---------------- الصفحة الرئيسية ---------------- */
function homePage(books) {
  const cards = books.map((b) => {
    const n = loc(b, 'ar').parts.length;
    return `<a class="book-card" href="${bookUrl(b)}" data-has="${contentLangs(b).join(' ')}">
      ${cover(b)}
      <div class="book-info">
        <h3>${TL(b, (l) => bookTitle(b, l))}</h3>
        <div class="meta"><span class="chip">${T(`${n} أجزاء`, '%n parts', `${n} partes`).replace(/%n/g, n)}</span>${langChip(b)}</div>
      </div>
      <div class="toc-wrap">
        <span class="toc-title">${T('عناصر الكتاب', 'Contents', 'Contenido')}</span>
        ${contentLangs(b).map((l) => tocList(b, l)).join('')}
      </div>
    </a>`;
  }).join('\n');

  const body = `${header('home')}
<main>
  <section class="hero"><div class="wrap">
    <h1 class="banner">${T('مكتبة كتب تعريف بالإسلام', 'A library of books introducing Islam', 'Una biblioteca de libros sobre el islam')}</h1>
    <p class="lead">${T(
      'كتب تعريف بالإسلام، كل كتاب مقسّم إلى أجزاء بعناوينها. تفتح الجزء فتقرأ نصه كاملًا، وتنسخه أو تشاركه أو تعمل منه بطاقة دعوية.',
      'Books introducing Islam, each one divided into titled parts. Open a part to read its full text, copy it, share it, or turn it into a shareable card.',
      'Libros que presentan el islam, cada uno dividido en partes con título. Abre una parte para leer su texto completo, copiarlo, compartirlo o crear una tarjeta.')}</p>
  </div></section>
  <section><div class="wrap">
    <h2 class="sec-title">${T('الكتب', 'Books', 'Libros')}</h2>
    <div class="books">${cards}</div>
  </div></section>
</main>
${footer()}
${settingsSheet()}
${searchSheet()}
${langPicker()}
<script src="/i18n.js"></script>
<script src="/app.js" defer></script>
</body></html>`;

  return head({
    titles: {
      ar: `${SITE.name} — مكتبة كتب تعريف بالإسلام`,
      en: `${SITE.name} — A library of books introducing Islam`,
      es: `${SITE.name} — Una biblioteca de libros sobre el islam`
    },
    description: 'مكتبة كتب تعريف بالإسلام، مقسّمة إلى أجزاء بعناوينها، والنص كما هو من مصدره، مع نسخ ومشاركة وتصميم دعوي.',
    canonical: SITE.base + '/'
  }) + body;
}

/* ---------------- صفحة الكتاب ---------------- */
function bookPage(book) {
  const ar = loc(book, 'ar');
  const partsData = {};
  contentLangs(book).forEach((l) => { partsData[l] = loc(book, l).parts.map((p) => partText(p)); });
  for (const [l, arr] of Object.entries(partsData)) write(path.join('book', book.slug, 'parts', l + '.json'), JSON.stringify(arr));

  const rows = ar.parts.map((p, i) => `<li class="part-row">
    <a class="part-item" href="${partUrl(book, i)}${langSuffix()}">
      <span class="pnum">${i + 1}</span>
      <span class="ptxt">${ar.parts[i].sub ? `<span class="porig">${TL(book, (l) => loc(book, l).parts[i].title)}</span>` : ''}
      <h3>${TL(book, (l) => loc(book, l).parts[i].sub || loc(book, l).parts[i].title)}</h3></span>
      <span class="chev" aria-hidden="true">‹</span>
    </a>
    <button class="copy-mini" type="button" data-copy-part="${i + 1}">${T('نسخ', 'Copy', 'Copiar')}</button>
  </li>`).join('\n');

  const src = (ar.source && ar.source.id) ? ar.source : (book.source || ar.source || {});
  const EXT = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 4h6v6"/><path d="M20 4l-9 9"/><path d="M19 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h4"/></svg>`;
  const srcLangs = contentLangs(book);
  const srcHref = (l) => {
    const lang = srcLangs.includes(l) ? l : 'ar';
    const id = loc(book, lang).source?.id;
    return `https://byenah.com/${lang}/discover-islam/${Number.isSafeInteger(id) && id > 0 ? id : src.id}`;
  };
  const sourceLink = src.id ? `<div class="srcbox">${LANGS.map((l, i) => `<a class="srclink loc" data-lang="${l}" dir="${LANG_DIR[l]}"${l === pageLang() ? '' : ' hidden'} href="${srcHref(l)}" target="_blank" rel="noopener">${EXT}${tr(l, 'Source:', 'المصدر:', 'Fuente:')} ${tr(l, 'click here', 'اضغط هنا', 'haga clic aquí')}</a>`).join('')}</div>` : '';

  const body = `${header()}
<main><div class="wrap">
  <nav class="crumbs"><a href="/">${T('الكتب', 'Books', 'Libros')}</a><span>/</span><span>${TL(book, (l) => bookTitle(book, l))}</span></nav>
  <div class="book-head">
    ${cover(book, 'lg')}
    <div>
      <h1>${TL(book, (l) => bookTitle(book, l))}</h1>
      <div class="meta" style="display:flex;gap:8px;flex-wrap:wrap;margin-top:12px">
        <span class="chip">${T(`${ar.parts.length} أجزاء`, '%n parts', `${ar.parts.length} partes`).replace(/%n/g, ar.parts.length)}</span>
        ${langChip(book)}
      </div>
    </div>
  </div>

  <div class="parts-head">
    <h2 class="sec-title">${T('الأجزاء', 'Parts', 'Partes')}</h2>
    <label class="copylang"><span>${T('لغة النسخ', 'Copy language', 'Idioma de copia')}</span>
      <select id="copyLangSel">${contentLangs(book).map((l) => `<option value="${l}">${LANG_LABEL[l] || l}</option>`).join('')}</select>
    </label>
  </div>
  <ul class="parts">${rows}</ul>

  ${sourceLink}
</div></main>
${footer()}
${settingsSheet()}
${searchSheet()}
${langPicker()}
<script type="application/json" id="partsBase">{"base":"/book/${book.slug}/parts/"}</script>
<script src="/i18n.js"></script>
<script src="/app.js" defer></script>
</body></html>`;

  return head({
    titles: Object.fromEntries(contentLangs(book).map((l) => [l, `${bookTitle(book, l)} — ${SITE.name}`])),
    description: ar.description || ar.title,
    canonical: PAGE_LANG ? ORIGIN + bookUrl(book) + '/' + PAGE_LANG : SITE.base + bookUrl(book),
    alt: Object.assign(
      Object.fromEntries(contentLangs(book).map((l) => [l, l === 'ar' ? ORIGIN + bookUrl(book) : ORIGIN + bookUrl(book) + '/' + l])),
      { 'x-default': ORIGIN + bookUrl(book) }
    )
  }) + body;
}

/* ---------------- صفحة الجزء ---------------- */
function partPage(book, index) {
  const bodies = (PAGE_LANG ? [PAGE_LANG] : contentLangs(book)).map((l) => {
    const part = loc(book, l).parts[index];
    const inner = blocksOf(part).map((b) => b.type === 'heading'
      ? `<h3>${esc(b.text)}</h3>`
      : `<p>${wrapVerses(wrapRefs(esc(b.text)))}</p>`).join('\n');
    return `<div class="body ploc" data-lang="${l}" lang="${l}" dir="${LANG_DIR[l]}"${l === pageLang() ? '' : ' hidden'}>
${inner}
    </div>`;
  }).join('\n');

  const PAGER_LABEL = {
    prev: {
      ar: '‹ السابق', en: '‹ Previous', es: '‹ Anterior', de: '‹ Zurück', nl: '‹ Vorige',
      cs: '‹ Předchozí', bs: '‹ Prethodni', hr: '‹ Prethodni', el: '‹ Προηγούμενο',
      it: '‹ Precedente', pt: '‹ Anterior', tr: '‹ Önceki', sw: '‹ Iliyopita',
      ha: '‹ Baya', id: '‹ Sebelumnya', vi: '‹ Trước', uz: '‹ Oldingi',
      gu: '‹ પાછલું', si: '‹ පෙර', ps: '‹ مخکینی', am: '‹ ቀዳሚ', om: '‹ Duraa',
      th: '‹ ก่อนหน้า', yo: '‹ Ti tẹlẹ'
    },
    next: {
      ar: 'التالي ›', en: 'Next ›', es: 'Siguiente ›', de: 'Weiter ›', nl: 'Volgende ›',
      cs: 'Další ›', bs: 'Sljedeći ›', hr: 'Sljedeći ›', el: 'Επόμενο ›',
      it: 'Successivo ›', pt: 'Seguinte ›', tr: 'Sonraki ›', sw: 'Ifuatayo ›',
      ha: 'Gaba ›', id: 'Berikutnya ›', vi: 'Tiếp ›', uz: 'Keyingi ›',
      gu: 'આગળ ›', si: 'ඊළඟ ›', ps: 'بل ›', am: 'ቀጣይ ›', om: 'Itti aanu ›',
      th: 'ถัดไป ›', yo: 'Tókàn ›'
    }
  };
  const pagerItem = (l, i, kind) => {
    if (i < 0 || i >= loc(book, l).parts.length) {
      return `<span class="pager-empty loc" data-lang="${l}"${l === pageLang() ? '' : ' hidden'} aria-hidden="true"></span>`;
    }
    const title = loc(book, l).parts[i].title;
    return `<a class="loc" data-lang="${l}"${l === pageLang() ? '' : ' hidden'} href="${partUrl(book, i)}${langSuffix()}">${kind === 'prev'
      ? `‹ ${esc(title)}` : `${esc(title)} ›`}</a>`;
  };

  const pageLangs = PAGE_LANG ? [PAGE_LANG] : contentLangs(book);
  const prevCells = pageLangs.map((l) => pagerItem(l, index - 1, 'prev')).join('');
  const nextCells = pageLangs.map((l) => pagerItem(l, index + 1, 'next')).join('');

  const ar = loc(book, 'ar');
  const src = (ar.source && ar.source.id) ? ar.source : (book.source || ar.source || {});
  const EXT = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M14 4h6v6"/><path d="M20 4l-9 9"/><path d="M19 14v4a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h4"/></svg>`;
  const srcLangs = contentLangs(book);
  const srcHref = (l) => {
    const lang = srcLangs.includes(l) ? l : 'ar';
    const id = loc(book, lang).source?.id;
    return `https://byenah.com/${lang}/discover-islam/${Number.isSafeInteger(id) && id > 0 ? id : src.id}`;
  };
  const sourceLink = src.id ? `<div class="srcbox">${LANGS.map((l, i) => `<a class="srclink loc" data-lang="${l}" dir="${LANG_DIR[l]}"${l === pageLang() ? '' : ' hidden'} href="${srcHref(l)}" target="_blank" rel="noopener">${EXT}${tr(l, 'Source:', 'المصدر:', 'Fuente:')} ${tr(l, 'click here', 'اضغط هنا', 'haga clic aquí')}</a>`).join('')}</div>` : '';
  const SRC_LABEL = {};
  for (const l of LANGS) SRC_LABEL[l] = [tr(l, 'Source:', 'المصدر:', 'Fuente:'), tr(l, 'click here', 'اضغط هنا', 'haga clic aquí')];
  const srcByLang = (PAGE_LANG ? [PAGE_LANG] : contentLangs(book)).map((l) => {
    const s = loc(book, l).source || {};
    const SL = SRC_LABEL[l] || SRC_LABEL.en;
    return `<span class="loc" data-lang="${l}"${l === pageLang() ? '' : ' hidden'}>${SL[0]} <a href="${esc(s.url || '')}" target="_blank" rel="noopener">${SL[1]}</a></span>`;
  }).join('');

  const body = `${header()}
<main><div class="wrap">
  ${'<a class="backsearch" id="backSearch" href="/" hidden><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4.2-4.2"/></svg>'}${T('رجوع للبحث', 'Back to search', 'Volver a la búsqueda')}</a>
  <nav class="crumbs"><a href="/">${T('الكتب', 'Books', 'Libros')}</a><span>/</span><a href="${bookUrl(book)}${langSuffix()}">${TL(book, (l) => bookTitle(book, l))}</a><span>/</span><span>${T(`الجزء ${index + 1}`, 'Part %n', `Parte ${index + 1}`).replace(/%n/g, index + 1)}</span></nav>

  <article class="reader">
    <div class="part-head">
      <span class="pnum">${index + 1}</span>
      <h1>${TL(book, (l) => loc(book, l).parts[index].title, 'ploc')}</h1>
    </div>
    <div class="partlang partlang-2">
      <label for="partLangSel">${T('لغة العرض', 'Display language', 'Idioma de visualización')}
        <select id="partLangSel">${contentLangs(book).map((l) => `<option value="${l}"${l === pageLang() ? ' selected' : ''}>${LANG_LABEL[l] || l}</option>`).join('')}</select>
      </label>
      <label for="copyLangSel2">${T('لغة النسخ', 'Copy language', 'Idioma de copia')}
        <select id="copyLangSel2">${contentLangs(book).map((l) => `<option value="${l}"${l === pageLang() ? ' selected' : ''}>${LANG_LABEL[l] || l}</option>`).join('')}</select>
      </label>
    </div>
    <div id="partBody">
${bodies}
    </div>

    <div class="actions">
      <button class="btn btn-go" data-act="copy" type="button">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h8"/></svg>
        <span>${T('نسخ النص', 'Copy text', 'Copiar texto')}</span>
      </button>
      <button class="btn btn-gold" data-act="copy-title" type="button">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="11" height="11" rx="2"/><path d="M5 15V5a2 2 0 0 1 2-2h8"/><path d="M12 4h6"/></svg>
        <span>${T('نسخ النص + العنوان', 'Copy text + title', 'Copiar texto + título')}</span>
      </button>
      <button class="btn btn-gold" data-act="share" type="button">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg>
        <span>${T('مشاركة', 'Share', 'Compartir')}</span>
      </button>
      <button class="btn btn-navy" data-act="design" type="button">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M3 15l4-4 4 4 3-3 7 7"/><circle cx="8.5" cy="8.5" r="1.2"/></svg>
        <span>${T('تصميم دعوي', 'Card', 'Tarjeta')}</span>
      </button>
    </div>

    <p class="source">${srcByLang}</p>
  </article>

  <nav class="pager">${prevCells}${nextCells}</nav>
</div></main>
${footer()}
${settingsSheet()}
${searchSheet()}
${langPicker()}

<div class="sheet" id="designSheet" role="dialog" aria-modal="true" aria-label="card">
  <div class="sheet-box">
    <div class="sheet-top">
      <b>${T('تصميم دعوي', 'Card design', 'Diseño de tarjeta')}</b>
      <div class="topacts">
        <button class="iconbtn" id="btnDownload" type="button" ${ATTR('tt', 'تحميل الصورة', 'Download image', 'Descargar imagen')}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12"/><path d="M7 11l5 5 5-5"/><path d="M4 19h16"/></svg>
        </button>
        <button class="iconbtn" id="btnShareImg" type="button" ${ATTR('tt', 'مشاركة البطاقة', 'Share card', 'Compartir tarjeta')}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg>
        </button>
        <button class="iconbtn" id="btnReset" type="button" ${ATTR('tt', 'استعادة الافتراضي', 'Reset', 'Restablecer')}>
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 12a9 9 0 1 0 3-6.7"/><path d="M3 4v5h5"/></svg>
        </button>
      </div>
      <button type="button" data-close aria-label="close">×</button>
    </div>
    <div class="sheet-body" id="cardPreview"><canvas id="cardCanvas" width="1080" height="1350"></canvas></div>
    <div class="sheet-edit" id="cardEdit">
      <label class="field"><span>${T('التوقيع (اسمك أو اسم الصفحة)', 'Signature (your name or page)', 'Firma (tu nombre o página)')}</span>
        <input id="fSign" type="text" maxlength="40" autocomplete="off"
          ${ATTR('ph', 'اتركه فاضي لو مش عايزه', 'Leave it empty if you do not want it', 'Déjalo vacío si no lo quieres')}></label>
      <label class="field"><span>${T('العنوان', 'Title', 'Título')}</span>
        <input id="fTitle" type="text" maxlength="90" autocomplete="off"></label>
      <label class="field"><span>${T('النص', 'Text', 'Texto')}</span>
        <textarea id="fText" rows="7"></textarea></label>
      <div class="pills sigpick" id="sigPick"></div>
      <label class="field"><span>${T('سطر المصدر (اختياري)', 'Source line (optional)', 'Línea de fuente (opcional)')}</span>
        <input id="fSource" type="text" maxlength="70" autocomplete="off"
          ${ATTR('ph', 'اختياري', 'optional', 'opcional')}></label>
      <div class="opt-group"><span class="opt-label">${T('حجم العنوان', 'Title size', 'Tamaño del título')} <b class="val" id="vTitle">100%</b></span>
        <input type="range" id="sTitle" min="60" max="140" step="5" value="100"></div>
      <div class="opt-group"><span class="opt-label">${T('حجم النص', 'Text size', 'Tamaño del texto')} <b class="val" id="vBody">100%</b></span>
        <input type="range" id="sBody" min="60" max="140" step="5" value="100"></div>
      ${cardOptions()}
    </div>
  </div>
</div>
<script src="/i18n.js"></script>
<script src="/app.js" defer></script>
</body></html>`;

  return head({
    titles: Object.fromEntries(contentLangs(book).map((l) =>
      [l, `${loc(book, l).parts[index].title} — ${bookTitle(book, l)} — ${SITE.name}`])),
    description: partText(loc(book, 'ar').parts[index]).slice(0, 180),
    canonical: PAGE_LANG ? ORIGIN + partUrl(book, index) + '/' + PAGE_LANG : SITE.base + partUrl(book, index),
    alt: Object.assign(
      Object.fromEntries(contentLangs(book).map((l) => [l, l === 'ar' ? ORIGIN + partUrl(book, index) : ORIGIN + partUrl(book, index) + '/' + l])),
      { 'x-default': ORIGIN + partUrl(book, index) }
    ),
    bodyClass: 'part',
    attrs: ` data-slug="${esc(book.slug)}" data-part="${index + 1}"`
  }) + body;
}

/* ---------------- البناء ---------------- */
function rmrf(p) { fs.rmSync(p, { recursive: true, force: true }); }
function mkdirp(p) { fs.mkdirSync(p, { recursive: true }); }
function write(rel, content) {
  const p = path.join(DIST, rel);
  mkdirp(path.dirname(p));
  fs.writeFileSync(p, content);
}

rmrf(DIST);
mkdirp(DIST);

write('styles.css', fs.readFileSync(path.join(SRC, 'fonts.css')) + '\n' + fs.readFileSync(path.join(SRC, 'styles.css')));
write('app.js', fs.readFileSync(path.join(SRC, 'app.js')));
write('i18n.js', 'window.I18N = ' + JSON.stringify(I18N) + ';\n');
for (const f of fs.readdirSync(path.join(SRC, 'fonts'))) {
  write(path.join('fonts', f), fs.readFileSync(path.join(SRC, 'fonts', f)));
}
write('assets/icon.svg', ICON.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" '));
write('manifest.webmanifest', JSON.stringify({
  name: 'البلاغ — ALBALAGH',
  short_name: 'البلاغ',
  start_url: '/',
  scope: '/',
  display: 'standalone',
  dir: 'rtl',
  lang: 'ar',
  background_color: '#FBF3DF',
  theme_color: '#0B3A6C',
  icons: [
    { src: '/assets/icon.svg', sizes: 'any', type: 'image/svg+xml', purpose: 'any' },
    { src: '/assets/icon.svg', sizes: 'any', type: 'image/svg+xml', purpose: 'maskable' }
  ]
}, null, 2));
write('vercel.json', JSON.stringify({
  cleanUrls: true,
  trailingSlash: false,
  headers: [
    { source: '/fonts/(.*)', headers: [{ key: 'Cache-Control', value: 'public,max-age=31536000,immutable' }] },
    { source: '/assets/(.*)', headers: [{ key: 'Cache-Control', value: 'public,max-age=604800' }] },
    { source: '/(.*)', headers: [
      { key: 'X-Content-Type-Options', value: 'nosniff' },
      { key: 'Referrer-Policy', value: 'strict-origin-when-cross-origin' },
      { key: 'X-Frame-Options', value: 'SAMEORIGIN' },
      { key: 'Permissions-Policy', value: 'camera=(), microphone=(), geolocation=(), payment=()' },
      { key: 'Strict-Transport-Security', value: 'max-age=31536000; includeSubDomains' },
      { key: 'Cross-Origin-Opener-Policy', value: 'same-origin' }
    ] }
  ]
}, null, 2));

const files = fs.readdirSync(BOOKS).filter((f) => f.endsWith('.json'));
const books = files.map((f) => JSON.parse(fs.readFileSync(path.join(BOOKS, f), 'utf8')))
  .sort((a, b) => (a.order || 0) - (b.order || 0));

/* لغات الموقع = كل لغات الكتب، والعربي والإنجليزي والإسباني الأول */
LANGS = ['ar', 'en', 'es', ...new Set(books.flatMap((b) => contentLangs(b)))].filter((l, i, a) => a.indexOf(l) === i);

/* الرموز العربية (ﷺ / ﷻ) مش موجودة في الخطوط اللاتينية — بتتحول لنص مفهوم في اللغات اللاتينية */
const PBUH = {
  en: '(peace be upon him)', es: '(que la paz sea con él)', pt: '(que a paz esteja com ele)',
  sw: '(amani iwe juu yake)', fr: '(que la paix soit sur lui)', tr: '(sallallahu aleyhi ve sellem)',
  de: '(Friede sei mit ihm)', nl: '(vrede zij met hem)', cs: '(mír s ním)',
  bs: '(sallallahu alejhi ve sellem)', hr: '(sallallahu alejhi ve sellem)',
  el: '(η ειρήνη επ\' αυτόν)', id: '(shallallahu alaihi wa sallam)',
  uz: '(sallallohu alayhi vasallam)', ha: '(sallallahu alaihi wa sallam)',
  vi: '(cầu bình an cho người)', gu: '(સલ્લલ્લાહુ અલયહિ વસલ્લમ)',
  th: '(ศ็อลลัลลอฮุอะลัยฮิวะซัลลัม)'
};
/* اللغات اللي مفيش لها صيغة محلية: الصيغة العربية معروفة ومقروءة في كتب المسلمين هناك */
const PBUH_FALLBACK = '(صلى الله عليه وسلم)';
const SWT = {
  en: '(may He be glorified)', es: '(glorificado sea)', pt: '(glorificado seja)',
  sw: '(alíyetukuka Yeye)', tr: '(yücedir O)', de: '(erhaben ist Er)',
  nl: '(verheven is Hij)', cs: '(oslavený budiž)', bs: '(subhanehu ve teala)',
  hr: '(subhanehu ve teala)', el: '(δοξασμένος είναι)', id: '(subhanahu wa ta\'ala)',
  uz: '(subhonahu va taolo)', ha: '(subhanahu wa ta\'ala)', vi: '(vinh quang thay Người)'
};
const SWT_FALLBACK = '(سبحانه وتعالى)';
function fixSymbols(str, lang) {
  let out = String(str);
  out = out.replace(/[\uFDFA\u0FDA\u0FDF]a?/g, PBUH[lang] || PBUH_FALLBACK);
  out = out.replace(/[\uFDFB\u0FDB]/g, SWT[lang] || SWT_FALLBACK);
  return out;
}
for (const book of books) {
  for (const [lang, L] of Object.entries(book.locales)) {
    if (lang === 'ar') {
      L.parts.forEach((part) => {
        part.title = part.title.replace(/\u0FDA/g, '\uFDFA');
        if (part.paragraphs) part.paragraphs = part.paragraphs.map((t) => t.replace(/\u0FDA/g, '\uFDFA'));
        if (part.blocks) part.blocks.forEach((b) => { b.text = b.text.replace(/\u0FDA/g, '\uFDFA'); });
      });
      continue;
    }
    L.title = fixSymbols(L.title, lang);
    L.parts.forEach((part) => {
      part.title = fixSymbols(part.title, lang);
      if (part.paragraphs) part.paragraphs = part.paragraphs.map((t) => fixSymbols(t, lang));
      if (part.blocks) part.blocks.forEach((b) => { b.text = fixSymbols(b.text, lang); });
    });
  }
}

/* ---------------- صفحة 404 ---------------- */
function notFoundPage(books) {
  const list = books.map((b) => `<li><a href="${bookUrl(b)}">${TL(b, (l) => bookTitle(b, l))}</a></li>`).join('');
  const body = `<main class="wrap" style="padding:56px 0 40px;text-align:center">
  <p style="font:800 clamp(64px,18vw,140px)/1 'Lalezar',sans-serif;color:#0B3A6C;margin:0">404</p>
  <p style="margin:14px 0 26px"><a class="btn btn-navy" href="/">${T('الكتب', 'Books', 'Libros')}</a></p>
  <ul style="list-style:none;padding:0;margin:34px auto 0;max-width:420px;text-align:start">${list}</ul>
</main>`;
  return head({
    titles: { ar: `404 — ${SITE.name}`, en: `404 — ${SITE.name}`, es: `404 — ${SITE.name}` },
    description: '404',
    bodyClass: 'page-404'
  }) + header() + body + footer() + settingsSheet() + searchSheet() +
  `<script src="/i18n.js"></script>
<script src="/app.js" defer></script>
</body></html>`;
}

write('404.html', notFoundPage(books));
write('index.html', homePage(books));
for (const book of books) {
  PAGE_LANG = null;
  write(path.join('book', book.slug, 'index.html'), bookPage(book));
  for (const l of contentLangs(book)) {
    if (l === 'ar') continue;
    PAGE_LANG = l;
    write(path.join('book', book.slug, l, 'index.html'), bookPage(book));
  }
  PAGE_LANG = null;
  loc(book, 'ar').parts.forEach((p, i) => {
    write(path.join('book', book.slug, String(i + 1), 'index.html'), partPage(book, i));
    for (const l of contentLangs(book)) {
      if (l === 'ar') continue;
      PAGE_LANG = l;
      write(path.join('book', book.slug, String(i + 1), l, 'index.html'), partPage(book, i));
    }
    PAGE_LANG = null;
  });
}

const searchIndex = [];
for (const book of books) {
  for (const lang of contentLangs(book)) {
    const L = loc(book, lang);
    L.parts.forEach((p, i) => {
      searchIndex.push({
        l: lang, b: book.slug, n: i + 1, u: partUrl(book, i),
        bt: bookTitle(book, lang), t: p.title, x: partText(p)
      });
    });
  }
}
write('search-index.json', JSON.stringify(searchIndex));

const precache = ['/', '/styles.css', '/i18n.js', '/app.js', '/manifest.webmanifest', '/assets/icon.svg', '/search-index.json'];
const UI_FONTS = /^(Lalezar|Tajawal|SalahSymbol)/;
for (const f of fs.readdirSync(path.join(SRC, 'fonts'))) if (UI_FONTS.test(f)) precache.push('/fonts/' + f);
for (const book of books) {
  precache.push(bookUrl(book));
  loc(book, 'ar').parts.forEach((p, i) => precache.push(partUrl(book, i)));
}
write('sw.js', `const CACHE = 'albalagh-v3';
const PRECACHE = ${JSON.stringify(precache)};
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => Promise.all(PRECACHE.map((u) => c.add(new Request(u, { cache: 'reload' })).catch(() => null)))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  e.respondWith(
    caches.match(req).then((hit) => hit || fetch(req).then((res) => {
      const copy = res.clone();
      caches.open(CACHE).then((c) => c.put(req, copy)).catch(() => {});
      return res;
    }).catch(() => caches.match('/')))
  );
});`);

let pages = 1;
books.forEach((b) => { pages += 1 + loc(b, 'ar').parts.length; });
console.log(`built ${books.length} book(s), ${pages} pages -> ${DIST}`);

import fs from 'node:fs';
import path from 'node:path';

const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0 Safari/537.36';
const FONTS = [
  ['Amiri', [400, 700]],
  ['Aref Ruqaa', [400, 700]],
  ['Reem Kufi', [400, 700]],
  ['El Messiri', [400, 700]],
  ['Cairo', [400, 700]],
  ['Almarai', [400, 700]],
  ['Noto Naskh Arabic', [400, 700]],
  ['Rakkas', [400]],
  ['Katibeh', [400]],
  ['Marhey', [400, 700]],
  ['Harmattan', [400, 700]],
  ['Baloo Bhaijaan 2', [400, 700]],
  ['Lateef', [400, 700]],
  ['Markazi Text', [400, 700]],
  ['Alexandria', [400, 700]],
  ['IBM Plex Sans Arabic', [400, 700]],
  ['Noto Kufi Arabic', [400, 700]],
  ['Readex Pro', [400, 700]],
  ['Kufam', [400, 700]],
  ['Changa', [400, 700]],
  ['Mada', [400, 700]],
  ['Gulzar', [400]],
  ['Noto Nastaliq Urdu', [400, 700]]
];

const OUT = path.join(process.cwd(), 'src', 'fonts');
fs.mkdirSync(OUT, { recursive: true });

let css = '/* خطوط عربية — مولّدة بواسطة tools/getfonts.mjs */\n';
for (const [fam, weights] of FONTS) {
  const q = `family=${encodeURIComponent(fam)}:wght@${weights.join(';')}&display=swap`;
  const url = `https://fonts.googleapis.com/css2?${q}`;
  const res = await fetch(url, { headers: { 'User-Agent': UA } });
  const text = await res.text();
  // اقسم على تعليقات النطاقات
  const blocks = text.split('/*').map((b) => '/*' + b);
  for (const b of blocks) {
    if (!/\/\*\s*arabic\s*\*\//.test(b)) continue;
    const fam2 = (b.match(/font-family:\s*'([^']+)'/) || [])[1];
    const w = (b.match(/font-weight:\s*(\d+)/) || [])[1];
    const src = (b.match(/url\((https:[^)]+)\)/) || [])[1];
    const ur = (b.match(/unicode-range:\s*([^;]+);/) || [])[1];
    if (!fam2 || !w || !src) continue;
    const slug = fam2.replace(/\s+/g, '') + '-' + w + '-ar.woff2';
    const bin = Buffer.from(await (await fetch(src)).arrayBuffer());
    fs.writeFileSync(path.join(OUT, slug), bin);
    css += `@font-face{font-family:'${fam2}';font-style:normal;font-weight:${w};font-display:swap;
  src:url(/fonts/${slug}) format('woff2');
  unicode-range:${ur};}\n`;
    console.log(slug, bin.length);
  }
}
const cssPath = path.join(process.cwd(), 'src', 'fonts.css');
let prev = '';
try { prev = fs.readFileSync(cssPath, 'utf8'); } catch (e) { prev = ''; }
const latinPart = prev.includes('/* خطوط لاتينية') ? '/* خطوط لاتينية' + prev.split('/* خطوط لاتينية')[1] : '';
fs.writeFileSync(cssPath, css + (latinPart ? '\n' + latinPart : ''));

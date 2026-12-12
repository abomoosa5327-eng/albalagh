import fs from 'node:fs';
import path from 'node:path';

const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0 Safari/537.36';
const FONTS = [
  ['Playfair Display', [400, 700]],
  ['Cormorant Garamond', [400, 700]],
  ['Cinzel', [400, 700]],
  ['EB Garamond', [400, 700]],
  ['Lora', [400, 700]],
  ['Merriweather', [400, 700]],
  ['Source Serif 4', [400, 700]],
  ['Libre Baskerville', [400, 700]],
  ['Crimson Pro', [400, 700]],
  ['Spectral', [400, 700]],
  ['Inter', [400, 700]],
  ['Manrope', [400, 700]],
  ['Nunito Sans', [400, 700]],
  ['Montserrat', [400, 700]],
  ['Poppins', [400, 700]],
  ['Bodoni Moda', [400, 700]],
  ['DM Serif Display', [400]],
  ['Fraunces', [400, 700]],
  ['Libre Caslon Text', [400, 700]],
  ['Cardo', [400, 700]],
  ['Alegreya', [400, 700]],
  ['Josefin Sans', [400, 700]],
  ['Outfit', [400, 700]],
  ['Sora', [400, 700]],
  ['Barlow', [400, 700]]
];
const OUT = path.join(process.cwd(), 'src', 'fonts');
fs.mkdirSync(OUT, { recursive: true });
let css = '\n/* خطوط لاتينية — مولّدة بواسطة tools/getlatin.mjs */\n';
for (const [fam, weights] of FONTS) {
  const q = `family=${encodeURIComponent(fam)}:wght@${weights.join(';')}&display=swap`;
  const res = await fetch(`https://fonts.googleapis.com/css2?${q}`, { headers: { 'User-Agent': UA } });
  const text = await res.text();
  const blocks = text.split('/*').map((b) => '/*' + b);
  for (const b of blocks) {
    if (!/\/\*\s*latin\s*\*\//.test(b)) continue;
    const fam2 = (b.match(/font-family:\s*'([^']+)'/) || [])[1];
    const w = (b.match(/font-weight:\s*(\d+)/) || [])[1];
    const src = (b.match(/url\((https:[^)]+)\)/) || [])[1];
    const ur = (b.match(/unicode-range:\s*([^;]+);/) || [])[1];
    if (!fam2 || !w || !src) continue;
    const slug = fam2.replace(/\s+/g, '') + '-' + w + '-latin.woff2';
    const bin = Buffer.from(await (await fetch(src)).arrayBuffer());
    fs.writeFileSync(path.join(OUT, slug), bin);
    css += `@font-face{font-family:'${fam2}';font-style:normal;font-weight:${w};font-display:swap;
  src:url(/fonts/${slug}) format('woff2');
  unicode-range:${ur};}\n`;
    console.log(slug, bin.length);
  }
}
const p = path.join(process.cwd(), 'src', 'fonts.css');
let base = fs.readFileSync(p, 'utf8');
base = base.split('/* خطوط لاتينية')[0].replace(/\n+$/, '\n');
fs.writeFileSync(p, base + css);
console.log('fonts.css updated');

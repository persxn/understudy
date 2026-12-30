// Makes site/app.js and site/app.css, which are committed, and the notices of everything inside them.
import { build } from 'esbuild';
import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = dirname(fileURLToPath(import.meta.url)), site = join(here, '..', 'site');
const r = await build({ absWorkingDir: here, entryPoints: ['src/index.js'], bundle: true, minify: true, format: 'iife', target: 'es2022', jsx: 'automatic', charset: 'utf8', legalComments: 'none', define: { 'process.env.NODE_ENV': '"production"' }, write: false, metafile: true, logLevel: 'warning' });
let js = r.outputFiles[0].text.trim(); const css = (await build({ absWorkingDir: here, entryPoints: ['src/look.css'], minify: true, charset: 'utf8', write: false })).outputFiles[0].text.trim();
js = js.replace(/<\/(script)/gi, '<\\/$1').replaceAll('<!--', '<\\!--'); // it stands inside a <script> of the page
new Function(js); // still a program?
if (/<\/style/i.test(css)) throw Error('the style sheet would end its own <style>');
writeFileSync(join(site, 'app.js'), js + '\n'); writeFileSync(join(site, 'app.css'), css + '\n');

const names = [...new Set(Object.keys(Object.values(r.metafile.outputs)[0].inputs).map((p) => /^(?:.*node_modules\/)((?:@[^/]+\/)?[^/]+)/.exec(p)?.[1]).filter(Boolean))].sort();
const rows = names.map((n) => { const d = join(here, 'node_modules', n), p = JSON.parse(readFileSync(join(d, 'package.json'))), f = readdirSync(d).find((x) => /^licen[cs]e/i.test(x)); return { n, p, text: f ? readFileSync(join(d, f), 'utf8').trim() : '' }; });
const bare = rows.filter((x) => !x.text).map((x) => x.n);
writeFileSync(join(here, 'NOTICES.md'), `# Notices\n\n\`site/app.js\` contains these packages. \`build.mjs\` writes this file.\n\n| Package | Version | Licence |\n|---|---|---|\n${rows.map(({ n, p }) => `| ${n} | ${p.version} | ${p.license} |`).join('\n')}\n${rows.filter((x) => x.text).map(({ n, text }) => `\n## ${n}\n\n\`\`\`\n${text}\n\`\`\`\n`).join('')}`);
const kb = (s) => `${Math.round(Buffer.byteLength(s) / 1000)} KB (${Math.round(gzipSync(s).length / 1000)} gzipped)`;
console.log(`app.js ${kb(js)}, app.css ${kb(css)}, ${rows.length} packages${bare.length ? '; no licence text in: ' + bare.join(', ') : ''}`);

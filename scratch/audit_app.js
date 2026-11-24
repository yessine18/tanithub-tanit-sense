const fs = require('fs');

const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');

console.log('=== 1. VIEWS ===');
const views = [...html.matchAll(/id="([^"]*(?:View|view)[^"]*)"/g)].map(m => m[1]);
console.log(views);

console.log('=== 2. NAVIGATION ITEMS ===');
const navItems = [...html.matchAll(/data-nav="([^"]+)"/g)].map(m => m[1]);
console.log(Array.from(new Set(navItems)));

console.log('=== 3. PAGES (sections with class="page") ===');
const pages = [...html.matchAll(/<section[^>]*class="[^"]*page[^"]*"[^>]*id="([^"]+)"[^>]*data-page="([^"]+)"/g)].map(m => ({ id: m[1], page: m[2] }));
console.log(pages);

console.log('=== 4. HEADINGS IN PAGES ===');
pages.forEach(p => {
  const pIdx = html.indexOf(`id="${p.id}"`);
  const nextPIdx = html.indexOf('</section>', pIdx);
  const chunk = html.substring(pIdx, nextPIdx);
  const h1 = (chunk.match(/<h1[^>]*>([\s\S]*?)<\/h1>/) || [])[1]?.trim();
  const h2s = [...chunk.matchAll(/<h2[^>]*>([\s\S]*?)<\/h2>/g)].map(m => m[1].trim());
  console.log(`Page: ${p.page} (${p.id})`);
  console.log(`  H1: ${h1}`);
  console.log(`  H2s: ${h2s.join(' | ')}`);
});

console.log('=== 5. MODALS & OVERLAYS ===');
const modals = [...html.matchAll(/id="([^"]*(?:modal|Modal|toast|Toast|drawer|backdrop)[^"]*)"/g)].map(m => m[1]);
console.log(modals);

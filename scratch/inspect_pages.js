const fs = require('fs');
const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');

const pages = [
  'page-overview',
  'page-agent',
  'page-forecast',
  'page-cart',
  'page-alerts',
  'page-evidence',
  'page-feedback'
];

pages.forEach(p => {
  const start = html.indexOf('id="' + p + '"');
  if (start === -1) {
    console.log('Page NOT found:', p);
    return;
  }
  const nextIdx = pages.map(np => html.indexOf('id="' + np + '"')).filter(idx => idx > start).sort((a,b)=>a-b)[0] || html.indexOf('</main>');
  const snippet = html.substring(start, nextIdx);
  const classes = [...snippet.matchAll(/class="([^"]+)"/g)].map(m => m[1]);
  console.log('=== ' + p + ' ===');
  const layout = classes.filter(c => c.includes('grid') || c.includes('layout') || c.includes('panel') || c.includes('list') || c.includes('card'));
  console.log('Layout containers:', Array.from(new Set(layout)).join(', '));
});

const fs = require('fs');
const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');

const pages = [
  'page-agent',
  'page-forecast',
  'page-cart',
  'page-alerts',
  'page-evidence',
  'page-feedback'
];

pages.forEach(p => {
  const start = html.indexOf('id="' + p + '"');
  const nextIdx = pages.map(np => html.indexOf('id="' + np + '"')).filter(idx => idx > start).sort((a,b)=>a-b)[0] || html.indexOf('</main>');
  const snippet = html.substring(start, nextIdx);
  console.log('=============================');
  console.log('PAGE:', p);
  // Find top level children inside the page
  const articles = [...snippet.matchAll(/<(?:article|div)\s+class="([^"]*(?:panel|layout|grid|card)[^"]*)"/g)].map(m => m[1]);
  console.log(articles);
});

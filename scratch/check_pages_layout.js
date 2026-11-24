const fs = require('fs');
const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');

const pages = ['overview', 'agent', 'forecast', 'cart', 'alerts', 'evidence', 'feedback'];

pages.forEach(p => {
  const startTag = `id="page-${p}"`;
  const idx = html.indexOf(startTag);
  if (idx === -1) {
    console.log(`Page ${p}: NOT FOUND`);
    return;
  }
  let endIdx = html.indexOf('<section class="page"', idx + startTag.length);
  if (endIdx === -1) {
    endIdx = html.indexOf('</main>', idx);
  }
  const snippet = html.slice(idx, endIdx);
  
  const grids = snippet.match(/class="[^"]*(?:grid|layout|columns|panel-group|wrap|container)[^"]*"/g) || [];
  console.log(`\n=== Page ${p} ===`);
  console.log('Grids/Layouts:', grids);
});

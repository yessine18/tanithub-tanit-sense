const fs = require('fs');
const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');

function getSection(id) {
  const start = html.indexOf(`id="${id}"`);
  if (start === -1) return "NOT FOUND: " + id;
  const tagStart = html.lastIndexOf('<section', start);
  const nextSection = html.indexOf('<section', start + 1);
  const end = nextSection !== -1 ? nextSection : html.indexOf('</main>');
  return html.slice(tagStart, end);
}

['page-overview', 'page-agent', 'page-forecast', 'page-cart', 'page-alerts', 'page-evidence', 'page-feedback'].forEach(id => {
  console.log(`\n=================== ${id} ===================`);
  const content = getSection(id);
  console.log(content.slice(0, 1500));
});

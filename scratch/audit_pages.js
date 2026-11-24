const fs = require('fs');

const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');

const pages = [];
const pageRegex = /<section class="page"[^>]*id="([^"]+)"[^>]*data-page="([^"]+)"/g;
let match;
while ((match = pageRegex.exec(html)) !== null) {
  pages.push({ id: match[1], page: match[2], index: match.index });
}

console.log("Pages found:", pages);

for (let i = 0; i < pages.length; i++) {
  const start = pages[i].index;
  const end = (i + 1 < pages.length) ? pages[i+1].index : html.indexOf('</main>');
  const content = html.slice(start, end);
  
  // Find top level articles/panels or containers in this page
  const articles = [];
  const panelRegex = /<article class="([^"]+)"|<form class="([^"]+)"|<div class="([^"]*(?:layout|grid|list)[^"]*)"/g;
  let pMatch;
  while ((pMatch = panelRegex.exec(content)) !== null) {
    articles.push((pMatch[1] || pMatch[2] || pMatch[3]).trim());
  }
  console.log(`\n--- ${pages[i].id} (${pages[i].page}) ---`);
  console.log("Containers:", articles);
}

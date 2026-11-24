const fs = require('fs');
const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');

const idx = html.indexOf('class="feedback-layout"');
console.log(html.slice(idx, idx + 2500));

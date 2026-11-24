const fs = require('fs');
const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');

const idx = html.indexOf('class="feedback-layout"');
const formEnd = html.indexOf('</form>', idx);
console.log(html.slice(formEnd, formEnd + 1500));

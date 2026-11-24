const fs = require('fs');
const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');
const cards = html.match(/class="evidence-card[^"]*"/g) || [];
console.log('Evidence cards count:', cards.length);
console.log(cards);

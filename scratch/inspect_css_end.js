const fs = require('fs');
const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

const comments = [...css.matchAll(/\/\*([^*]|[\r\n]|(\*+([^*/]|[\r\n])))*\*+\//g)]
  .map(m => ({ index: m.index, text: m[0].split('\n')[0].replace(/\/\*|\*\//g, '').trim() }))
  .filter(c => c.index >= 25749 && c.text.length > 3);

console.log(comments);

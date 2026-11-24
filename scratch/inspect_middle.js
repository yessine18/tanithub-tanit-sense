const fs = require('fs');

const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');
const lines = css.split('\n');

console.log('--- Lines 500 to 600 ---');
console.log(lines.slice(500, 600).join('\n'));

console.log('--- Lines 1000 to 1100 ---');
console.log(lines.slice(1000, 1100).join('\n'));

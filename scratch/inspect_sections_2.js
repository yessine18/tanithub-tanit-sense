const fs = require('fs');

const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');
const lines = css.split('\n');

console.log('--- Lines 2000 to 2100 ---');
console.log(lines.slice(2000, 2100).join('\n'));

console.log('--- Lines 2200 to 2300 ---');
console.log(lines.slice(2200, 2300).join('\n'));

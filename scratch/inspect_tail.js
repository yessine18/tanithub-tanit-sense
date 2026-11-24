const fs = require('fs');

const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');
const lines = css.split('\n');

console.log('--- Lines 2800 to 2860 ---');
console.log(lines.slice(2800, 2860).join('\n'));

console.log('--- Lines 3080 to 3166 ---');
console.log(lines.slice(3080, 3166).join('\n'));

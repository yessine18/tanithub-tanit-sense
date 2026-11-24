const fs = require('fs');
const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

const lines = css.split('\n');
console.log('Total lines:', lines.length);

// Let's print line 1060 to 1200
console.log('--- Lines 1060 to 1200 ---');
console.log(lines.slice(1060, 1200).join('\n'));

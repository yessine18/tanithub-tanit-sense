const fs = require('fs');
let css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

// Replace the duplicate .forecast-summary block around line 1908
const target = `.forecast-summary {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  margin: 16px 0 6px;
}`;

const replacement = `.forecast-summary {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin: 14px 0 6px;
}`;

if (css.includes(target)) {
  css = css.replace(target, replacement);
  fs.writeFileSync('src/tanit_sense/dashboard/styles.css', css, 'utf8');
  console.log('Fixed forecast-summary duplicate to repeat(4, minmax(0, 1fr))!');
} else {
  console.log('Target not found!');
}

const fs = require('fs');
const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

const regex = /[^{}]*(?:explanation|action-panel|mini-driver)[^{}]*\{[^}]*\}/gi;
let match;
while ((match = regex.exec(css)) !== null) {
  console.log(match[0].trim());
  console.log('---');
}

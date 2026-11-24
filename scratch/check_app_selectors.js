const fs = require('fs');
const appJs = fs.readFileSync('src/tanit_sense/dashboard/app.js', 'utf8');

const regex = /\$\(["'`]([^"'`]+)["'`]\)/g;
let match;
const selectors = new Set();
while ((match = regex.exec(appJs)) !== null) {
  selectors.add(match[1]);
}

console.log("All selectors queried in app.js:");
console.log([...selectors].sort());

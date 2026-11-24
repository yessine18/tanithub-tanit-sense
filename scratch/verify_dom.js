const fs = require('fs');

const indexHtml = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');
const appJs = fs.readFileSync('src/tanit_sense/dashboard/app.js', 'utf8');

// Match $("#id") or document.getElementById("id")
const idRegex = /(?:\$\(["']#|getElementById\(["'])([a-zA-Z0-9_-]+)["']\)/g;
const ids = new Set();
let match;
while ((match = idRegex.exec(appJs)) !== null) {
  ids.add(match[1]);
}

let missing = 0;
for (const id of ids) {
  if (!indexHtml.includes(`id="${id}"`) && !indexHtml.includes(`id='${id}'`)) {
    console.error('Missing ID in index.html:', id);
    missing++;
  }
}

if (missing === 0) {
  console.log(`SUCCESS: All ${ids.size} DOM IDs exist in index.html!`);
} else {
  console.error(`FAILED: ${missing} IDs missing.`);
  process.exit(1);
}

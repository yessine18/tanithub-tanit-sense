const fs = require('fs');
let css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

// 1. Add [hidden] rule near the top of styles.css
if (!css.includes('[hidden]')) {
  css = `/* Hidden Attribute Utility */\n[hidden] {\n  display: none !important;\n}\n\n` + css;
}

// 2. Fix .modal-backdrop
const oldBackdrop = `.modal-backdrop {
  position: fixed;
  z-index: 120;
  inset: 0;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgba(20, 27, 52, 0.65);
  backdrop-filter: blur(4px);
}`;

const newBackdrop = `.modal-backdrop {
  position: fixed;
  z-index: 120;
  inset: 0;
  display: grid;
  place-items: center;
  padding: 20px;
  background: rgba(20, 27, 52, 0.65);
  backdrop-filter: blur(4px);
}
.modal-backdrop[hidden] {
  display: none !important;
}`;

if (css.includes(oldBackdrop)) {
  css = css.replace(oldBackdrop, newBackdrop);
  console.log('Fixed .modal-backdrop[hidden] rule!');
} else {
  console.log('Target oldBackdrop not matched directly, appending fallback rule.');
  css += `\n.modal-backdrop[hidden] { display: none !important; }\n`;
}

// 3. Bump cache-busting version in index.html
let html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');
html = html.replace(/\?v=[0-9a-zA-Z_-]+/g, '?v=20261124-v50');
fs.writeFileSync('src/tanit_sense/dashboard/index.html', html, 'utf8');

fs.writeFileSync('src/tanit_sense/dashboard/styles.css', css, 'utf8');
console.log('Successfully saved styles.css with [hidden] and modal-backdrop fixes!');

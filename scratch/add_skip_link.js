const fs = require('fs');
let css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

const skipLinkCss = `
/* Accessible Skip Link */
.skip-link {
  position: absolute;
  top: -9999px;
  left: -9999px;
  z-index: 999;
  padding: 8px 16px;
  background: var(--th-primary);
  color: #ffffff;
  border-radius: var(--radius-sm);
  font-weight: 700;
  text-decoration: none;
}

.skip-link:focus,
.skip-link:focus-visible {
  top: 12px;
  left: 12px;
}
`;

if (!css.includes('.skip-link')) {
  css = skipLinkCss + css;
  fs.writeFileSync('src/tanit_sense/dashboard/styles.css', css, 'utf8');
  console.log('Added accessible .skip-link rules to styles.css!');
}

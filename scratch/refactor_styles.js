const fs = require('fs');

let css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

// 1. Remove the tail duplicate section (from /* Final responsive precedence... to end)
const tailMarker = '/* Final responsive precedence for the quality milestone. */';
const tailIdx = css.indexOf(tailMarker);
if (tailIdx !== -1) {
  css = css.substring(0, tailIdx).trimEnd() + '\n';
  console.log('Removed tail duplicate media queries successfully.');
} else {
  console.log('Tail marker not found.');
}

// 2. Remove early media queries in the quality milestone section (around lines 180-240)
// Check if early @media (max-width: 1100px) exists near top
const earlyMarkerStart = '@media (max-width: 1100px) {\n  :root { --content-gutter: 24px; }';
const earlyMarkerEnd = '  .login-panel-wrap {\n';
const earlyStartIdx = css.indexOf(earlyMarkerStart);
if (earlyStartIdx !== -1) {
  // Find the closing brace of the 540px block in that early section
  // Let's find "/* ==========================================================================\n   Tabular numerals for numbers"
  const tabNumMarker = '/* ==========================================================================\n   Tabular numerals for numbers';
  const tabNumIdx = css.indexOf(tabNumMarker);
  if (tabNumIdx !== -1 && earlyStartIdx < tabNumIdx) {
    css = css.substring(0, earlyStartIdx).trimEnd() + '\n\n' + css.substring(tabNumIdx);
    console.log('Removed early media queries successfully, consolidating into bottom section.');
  }
}

// 3. Enrich :root with extended semantic tokens
const rootTokenTarget = `--th-danger-light: #FDF0ED;`;
const rootTokenAddition = `--th-danger-light: #FDF0ED;
  --th-success-border: #B8E7D1;
  --th-warning-border: #FDE4BA;
  --th-danger-border: #F8C3B8;
  --th-accent-border: #C5D4E8;
  --th-focus-ring: rgba(199, 77, 38, 0.2);
  --content-max: 1440px;
  --content-gutter: 32px;
  --touch-target: 44px;`;

if (css.includes(rootTokenTarget) && !css.includes('--th-success-border')) {
  css = css.replace(rootTokenTarget, rootTokenAddition);
  console.log('Added extended semantic tokens to :root.');
}

// 4. Ensure .empty-state is present and properly styled
if (!css.includes('.empty-state {')) {
  const emptyStateCss = `
/* Empty States */
.empty-state {
  display: grid;
  justify-items: center;
  min-height: 200px;
  padding: 32px 20px;
  text-align: center;
  place-content: center;
}
.empty-state-icon {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  margin-bottom: 12px;
  border-radius: 50%;
  background: var(--th-primary-light);
  color: var(--th-primary);
  font-size: 20px;
  font-weight: 800;
}
.empty-state p {
  max-width: 46ch;
  margin: 0 0 16px;
  color: var(--th-secondary-text);
  font-size: 13px;
}
`;
  css += emptyStateCss;
  console.log('Added .empty-state styling.');
}

// 5. Ensure .source-table snapshot styling is clean with sticky header
css = css.replace(
  /\.source-table\s*\{[^}]*\}/,
  `.source-table {
  overflow-x: auto;
  margin-top: 12px;
  max-height: 420px;
  border-radius: var(--radius-field);
  border: 1px solid var(--th-borders);
}`
);

css = css.replace(
  /\.source-table th\s*\{[^}]*\}/,
  `.source-table th {
  position: sticky;
  top: 0;
  z-index: 2;
  color: var(--th-secondary-text);
  font-size: 10.5px;
  font-weight: 700;
  text-transform: uppercase;
  background: var(--th-subtle-bg);
  border-bottom: 1px solid var(--th-borders);
  padding: 10px 14px;
}`
);

css = css.replace(
  /\.source-table td\s*\{[^}]*\}/,
  `.source-table td {
  padding: 10px 14px;
  border-bottom: 1px solid var(--th-borders);
  font-size: 12.5px;
  color: var(--th-main-text);
}`
);

// 6. Ensure focus-visible is universally polished across all interactive elements
if (!css.includes(':where(a, button, input, select, textarea, summary, [tabindex]):focus-visible')) {
  const focusVisibleRule = `
:where(a, button, input, select, textarea, summary, [tabindex]):focus-visible {
  outline: 3px solid var(--th-focus-ring);
  outline-offset: 2px;
  border-color: var(--th-primary);
}
`;
  // Insert right after :root block
  const rootEndIdx = css.indexOf('}\n', css.indexOf(':root'));
  if (rootEndIdx !== -1) {
    css = css.substring(0, rootEndIdx + 2) + focusVisibleRule + css.substring(rootEndIdx + 2);
    console.log('Added universal focus-visible rule.');
  }
}

// Write the refactored css
fs.writeFileSync('src/tanit_sense/dashboard/styles.css', css, 'utf8');
console.log('Styles refactored successfully!');

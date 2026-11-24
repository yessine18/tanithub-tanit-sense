const fs = require('fs');

const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

// Find .demand-panel, .explanation-panel, .action-panel, .category-panel
['.demand-panel', '.explanation-panel', '.action-panel', '.category-panel'].forEach(sel => {
  const regex = new RegExp(`(${sel}[^{]*\\{[^}]*\\})`, 'g');
  console.log(`=== ${sel} ===`);
  let m;
  while ((m = regex.exec(css)) !== null) {
    console.log(m[1].trim());
  }
});

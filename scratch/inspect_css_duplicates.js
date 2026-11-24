const fs = require('fs');
const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

const duplicates = [
  '.alert-card',
  '.scenario-state',
  '.cart-cost',
  '.conversation-panel',
  '.confidence-panel',
  '.narrative-title'
];

duplicates.forEach(sel => {
  console.log(`\n=================== ${sel} ===================`);
  const regex = new RegExp(`(?:^|[\\n\\r])\\s*(${sel.replace('.', '\\.')}\\s*\\{[\\s\\S]*?\\})`, 'g');
  let m;
  while ((m = regex.exec(css)) !== null) {
    console.log(m[1]);
  }
});

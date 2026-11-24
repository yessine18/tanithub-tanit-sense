const fs = require('fs');
const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

function findSelectors(selectors) {
  selectors.forEach(sel => {
    console.log(`\n=================== ${sel} ===================`);
    const regex = new RegExp(`(?:^|[\\n\\r])\\s*(${sel.replace('.', '\\.')}\\s*\\{[\\s\\S]*?\\})`, 'g');
    let m;
    while ((m = regex.exec(css)) !== null) {
      console.log(m[1]);
    }
  });
}

findSelectors([
  '.forecast-layout',
  '.forecast-summary',
  '.forecast-main',
  '.driver-panel',
  '.confidence-panel',
  '.narrative-panel',
  '.cart-layout',
  '.evidence-grid',
  '.feedback-layout'
]);

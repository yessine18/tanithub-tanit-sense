const fs = require('fs');
const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

const targets = [
  '.panel',
  '.briefing-card',
  '.kpi-grid',
  '.overview-grid',
  '.overview-col-main',
  '.overview-col-side',
  '.explanation-panel',
  '.driver-mini-list',
  '.action-panel',
  '.category-panel',
  '.conversation-panel',
  '.agent-context-layout',
  '.agent-identity-card',
  '.boundary-grid',
  '.forecast-layout',
  '.cart-layout',
  '.cart-summary',
  '.alerts-list',
  '.evidence-grid',
  '.market-evidence-card',
  '.feedback-layout'
];

targets.forEach(t => {
  const idx = css.indexOf(t + ' {') !== -1 ? css.indexOf(t + ' {') : css.indexOf(t + '{');
  if (idx !== -1) {
    const end = css.indexOf('}', idx);
    console.log(css.substring(idx, end + 1));
  } else {
    console.log(t + ' NOT FOUND in styles.css');
  }
});

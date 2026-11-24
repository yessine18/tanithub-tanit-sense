const fs = require('fs');

const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');
const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');
const js = fs.readFileSync('src/tanit_sense/dashboard/app.js', 'utf8');

const pages = [
  { id: 'page-overview', name: 'Overview', mainWidgets: ['briefing-card', 'kpi-grid', 'demand-panel', 'explanation-panel', 'action-panel', 'category-panel', 'conversation-panel'] },
  { id: 'page-agent', name: 'Store Agent Context', mainWidgets: ['agent-identity-card', 'agent-preference-form', 'context-boundary-panel'] },
  { id: 'page-forecast', name: 'Forecast Studio', mainWidgets: ['forecast-main', 'driver-panel', 'confidence-panel', 'narrative-panel'] },
  { id: 'page-cart', name: 'AI Cart', mainWidgets: ['cart-list', 'cart-summary'] },
  { id: 'page-alerts', name: 'Business Alerts', mainWidgets: ['alert-toolbar', 'alerts-list'] },
  { id: 'page-evidence', name: 'Data & Evidence', mainWidgets: ['evidence-grid', 'source-table-panel'] },
  { id: 'page-feedback', name: 'Structured Feedback', mainWidgets: ['feedback-form-panel', 'feedback-results-panel'] }
];

console.log('=== PAGE-BY-PAGE AUDIT AND VERIFICATION ===\n');

pages.forEach(p => {
  console.log(`PAGE: ${p.name} (#${p.id})`);
  const pageStart = html.indexOf(`id="${p.id}"`);
  if (pageStart === -1) {
    console.error(`  ERROR: #${p.id} NOT found in HTML`);
    return;
  }
  
  // Check main widgets
  p.mainWidgets.forEach(w => {
    const hasWidgetHtml = html.includes(w);
    const hasWidgetCss = css.includes(`.${w}`) || css.includes(`#${w}`);
    console.log(`  - Widget [${w}]: HTML=${hasWidgetHtml ? '✓' : '✗'}, CSS=${hasWidgetCss ? '✓' : '✗'}`);
  });
  console.log('');
});

console.log('=== GLOBAL SHELL & OVERLAYS ===');
['loginView', 'appView', 'sidebar', 'topbar', 'simulation-banner', 'scenario-state', 'toast', 'approvalModal'].forEach(id => {
  const hasHtml = html.includes(id);
  const hasCss = css.includes(id);
  console.log(`  - Element [${id}]: HTML=${hasHtml ? '✓' : '✗'}, CSS=${hasCss ? '✓' : '✗'}`);
});

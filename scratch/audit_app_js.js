const fs = require('fs');

const js = fs.readFileSync('src/tanit_sense/dashboard/app.js', 'utf8');

const functions = [
  'renderKpis',
  'renderOverviewDrivers',
  'renderCategories',
  'renderAgentView',
  'renderForecastView',
  'renderCartView',
  'renderAlertsView',
  'renderEvidenceView',
  'renderFeedbackView'
];

functions.forEach(fn => {
  const idx = js.indexOf(`function ${fn}`);
  if (idx !== -1) {
    const nextIdx = js.indexOf('\nfunction ', idx + 10);
    const snippet = js.substring(idx, nextIdx !== -1 ? nextIdx : idx + 1200);
    console.log(`=== FUNCTION ${fn} ===`);
    // Find template strings inside snippet
    const templates = [...snippet.matchAll(/`([\s\S]*?)`/g)].map(m => m[1].trim());
    console.log('Template count:', templates.length);
    templates.slice(0, 3).forEach((t, i) => console.log(`Template ${i+1}:\n`, t.slice(0, 200), '...'));
  }
});

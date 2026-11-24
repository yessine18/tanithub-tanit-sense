const fs = require('fs');

const js = fs.readFileSync('src/tanit_sense/dashboard/app.js', 'utf8');

const fns = [
  'renderOverview',
  'renderAgentContext',
  'renderForecast',
  'renderCart',
  'renderAlerts',
  'renderEvidence',
  'renderFeedback'
];

fns.forEach(fn => {
  const start = js.indexOf(`function ${fn}(`);
  if (start !== -1) {
    const end = js.indexOf('\nfunction ', start + 10);
    const code = js.substring(start, end !== -1 ? end : start + 3000);
    console.log(`========================================`);
    console.log(`FUNCTION: ${fn} (lines: ${code.split('\n').length})`);
    // Find innerHTML assignments
    const innerHTMLs = [...code.matchAll(/\.innerHTML\s*=\s*([\s\S]*?);/g)].map(m => m[1].trim());
    console.log('innerHTML assignments:', innerHTMLs.length);
    innerHTMLs.forEach((h, i) => {
      console.log(`  [Assignment ${i+1}] (len: ${h.length}):`, h.slice(0, 140).replace(/\n/g, ' '));
    });
  }
});

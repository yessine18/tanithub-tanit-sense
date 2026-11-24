const fs = require('fs');
const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');
const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

console.log('--- FORECAST LAYOUT ---');
const fIdx = html.indexOf('class="forecast-layout"');
console.log(html.slice(fIdx, fIdx + 2000));

console.log('\n--- CART LAYOUT ---');
const cIdx = html.indexOf('class="cart-layout"');
console.log(html.slice(cIdx, cIdx + 1500));

console.log('\n--- ALERTS LAYOUT ---');
const aIdx = html.indexOf('id="page-alerts"');
console.log(html.slice(aIdx, aIdx + 1500));

console.log('\n--- EVIDENCE LAYOUT ---');
const eIdx = html.indexOf('class="evidence-grid"');
console.log(html.slice(eIdx, eIdx + 1500));

console.log('\n--- FEEDBACK LAYOUT ---');
const fbIdx = html.indexOf('class="feedback-layout"');
console.log(html.slice(fbIdx, fbIdx + 1500));

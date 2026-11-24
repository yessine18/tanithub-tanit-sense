const fs = require('fs');
const app = fs.readFileSync('src/tanit_sense/dashboard/app.js', 'utf8');

const matches = app.match(/cartList[\s\S]*?addEventListener[\s\S]*?(?=\n\s*(?:function|\/\*))/g) || [];
console.log('Cart event listeners:');
matches.forEach(m => console.log(m.slice(0, 500)));

// Also search for data-line-action, data-qty, data-line-reason
console.log('\nAttributes checked in app.js:');
['data-line-action', 'data-qty', 'data-line-reason', 'data-line-id', 'simulateApproval'].forEach(attr => {
  const count = (app.match(new RegExp(attr, 'g')) || []).length;
  console.log(`${attr}: ${count} occurrences`);
});

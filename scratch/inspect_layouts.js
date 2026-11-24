const fs = require('fs');
const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

function getBlock(selector) {
  const start = css.indexOf(selector);
  if (start === -1) return "NOT FOUND: " + selector;
  return css.slice(start, start + 800);
}

console.log("=== FORECAST LAYOUT ===");
console.log(getBlock('.forecast-layout'));
console.log("=== AGENT CONTEXT LAYOUT ===");
console.log(getBlock('.agent-context-layout'));
console.log("=== CART LAYOUT ===");
console.log(getBlock('.cart-layout'));
console.log("=== EVIDENCE GRID ===");
console.log(getBlock('.evidence-grid'));
console.log("=== FEEDBACK LAYOUT ===");
console.log(getBlock('.feedback-layout'));

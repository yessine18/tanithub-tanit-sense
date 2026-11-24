const fs = require('fs');

const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');
const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

// Extract all class names from index.html
const classRegex = /class=["']([^"']+)["']/g;
const classes = new Set();
let match;
while ((match = classRegex.exec(html)) !== null) {
  const parts = match[1].split(/\s+/);
  parts.forEach(p => {
    if (p.trim()) classes.add(p.trim());
  });
}

const missing = [];
classes.forEach(c => {
  // Check if .c exists in css
  const regex = new RegExp('\\.' + c.replace(/[-[\]{}()*+?.,\\^$|#\s]/g, '\\$&') + '(?:[\\s,.:>~+{\\[]|$)', 'm');
  if (!regex.test(css)) {
    missing.push(c);
  }
});

console.log(`Total HTML classes: ${classes.size}`);
console.log(`Missing from styles.css: ${missing.length}`);
if (missing.length > 0) {
  console.log('Missing classes:', missing);
}

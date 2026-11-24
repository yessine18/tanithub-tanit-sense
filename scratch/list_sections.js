const fs = require('fs');

const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

// Find all comments that look like section titles
const sectionRegex = /\/\*+\s*([=*-]+)?\s*([A-Za-z0-9 &,/().—]+)\s*([=*-]+)?\s*\*+\//g;
let m;
const sections = [];
while ((m = sectionRegex.exec(css)) !== null) {
  if (m[2].trim().length > 2) {
    sections.push({ line: css.substring(0, m.index).split('\n').length, title: m[2].trim() });
  }
}

console.log('Sections in styles.css:');
sections.forEach(s => console.log(`Line ${s.line}: ${s.title}`));

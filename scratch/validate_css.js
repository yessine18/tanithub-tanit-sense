const fs = require('fs');

const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

let openBraces = 0;
let lines = css.split('\n');
let inComment = false;

for (let i = 0; i < lines.length; i++) {
  let line = lines[i];
  for (let j = 0; j < line.length; j++) {
    if (!inComment && line[j] === '/' && line[j+1] === '*') {
      inComment = true;
      j++;
    } else if (inComment && line[j] === '*' && line[j+1] === '/') {
      inComment = false;
      j++;
    } else if (!inComment) {
      if (line[j] === '{') openBraces++;
      if (line[j] === '}') openBraces--;
      if (openBraces < 0) {
        console.error(`Unexpected closing brace at line ${i+1}`);
        process.exit(1);
      }
    }
  }
}

if (openBraces === 0) {
  console.log('SUCCESS: CSS braces balanced!');
} else {
  console.error(`FAILED: ${openBraces} unclosed braces in CSS.`);
  process.exit(1);
}

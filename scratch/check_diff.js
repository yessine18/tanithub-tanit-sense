const { execSync } = require('child_process');
const diff = execSync('git diff src/tanit_sense/dashboard/index.html', { encoding: 'utf8' });
const lines = diff.split('\n');
let capturing = false;
for (const line of lines) {
  if (line.includes('overview-grid')) capturing = true;
  if (capturing) {
    console.log(line);
    if (line.includes('conversation-panel')) {
      // print 10 more lines
      capturing = false;
    }
  }
}

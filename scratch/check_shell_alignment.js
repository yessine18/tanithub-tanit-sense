const fs = require('fs');
const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

const classes = ['.app-shell', '.app-main', '.top-bar', '.simulation-banner', '.scenario-state', '.page'];
classes.forEach(c => {
  console.log(`\n=== ${c} ===`);
  const regex = new RegExp(`(?:^|[\\n\\r])\\s*(${c.replace('.', '\\.')}\\s*\\{[\\s\\S]*?\\})`, 'g');
  let m;
  while ((m = regex.exec(css)) !== null) {
    console.log(m[1]);
  }
});

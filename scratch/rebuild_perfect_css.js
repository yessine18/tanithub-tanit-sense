const fs = require('fs');

let css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

const targetOverview = `.overview-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(320px, 1fr);
  gap: 20px;
  align-items: start;
}

.conversation-panel {
  grid-column: 1 / -1;
}`;

const replacementOverview = `/* Overview Layout - Perfect 2x2 Bento with Zero Dead Space */
.overview-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(320px, 1fr);
  gap: 16px;
  align-items: stretch;
}

.demand-panel,
.action-panel {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.action-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.explanation-panel,
.category-panel {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.conversation-panel {
  grid-column: 1 / -1;
}`;

if (css.includes(targetOverview)) {
  css = css.replace(targetOverview, replacementOverview);
  console.log('Applied overview bento replacement successfully!');
} else {
  console.log('WARNING: targetOverview not matched');
}

// Ensure .chart-wrap
css = css.replace(
  /\.chart-wrap\s*\{\s*min-height:\s*260px;\s*margin-top:\s*14px;\s*\}/,
  `.chart-wrap { min-height: 200px; height: 200px; margin-top: 10px; }`
);

fs.writeFileSync('src/tanit_sense/dashboard/styles.css', css, 'utf8');
console.log('Saved styles.css! Total length:', css.length);

const fs = require('fs');

let css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

// 1. Update .panel base style
css = css.replace(
  /\.panel\s*\{[^}]*\}/,
  `.panel {
  border: 1px solid var(--th-borders);
  border-radius: var(--radius-card);
  background: var(--th-cards);
  box-shadow: var(--card-shadow);
  padding: 18px 20px;
  height: auto;
}`
);

// 2. Update .briefing-card and .briefing-metric
css = css.replace(
  /\.briefing-card\s*\{[^}]*\}/,
  `.briefing-card {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 20px;
  align-items: center;
  padding: 18px 22px;
  border-radius: var(--radius-card);
  background: linear-gradient(135deg, #141B34 0%, #1A2342 60%, #251D36 100%);
  color: #ffffff;
  box-shadow: 0 4px 20px rgba(20,27,52,0.12), 0 1px 3px rgba(20,27,52,0.08);
  margin-bottom: 16px;
  position: relative;
  overflow: hidden;
  border: 1px solid rgba(255, 255, 255, 0.08);
}`
);

css = css.replace(
  /\.briefing-metric\s*\{[^}]*\}/,
  `.briefing-metric {
  min-width: 180px;
  padding: 14px 18px;
  border-radius: var(--radius-field);
  background: rgba(255, 255, 255, 0.06);
  border: 1px solid rgba(255, 255, 255, 0.12);
  backdrop-filter: blur(8px);
  text-align: right;
  box-shadow: 0 4px 14px rgba(0,0,0,0.15);
}`
);

css = css.replace(
  /\.briefing-metric strong\s*\{[^}]*\}/,
  `.briefing-metric strong {
  display: block;
  margin: 4px 0 2px;
  font-family: var(--font-display);
  font-size: 28px;
  font-weight: 700;
  color: #ffffff;
}`
);

// 3. Update .kpi-grid and .kpi-card
css = css.replace(
  /\.kpi-grid\s*\{[^}]*\}/,
  `.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin: 0 0 16px;
}`
);

css = css.replace(
  /\.kpi-card\s*\{[^}]*\}/,
  `.kpi-card {
  padding: 14px 16px;
  border: 1px solid var(--th-borders);
  border-radius: var(--radius-card);
  background: var(--th-cards);
  box-shadow: var(--card-shadow);
  transition: transform var(--duration-fast) var(--ease), box-shadow var(--duration-fast) var(--ease), border-color var(--duration-fast) var(--ease);
}`
);

css = css.replace(
  /\.kpi-card strong\s*\{[^}]*\}/,
  `.kpi-card strong {
  display: block;
  margin: 6px 0 2px;
  font-family: var(--font-display);
  font-size: 22px;
  font-weight: 700;
  color: var(--th-sidebar-title);
  line-height: 1.2;
}`
);

// 4. Update Overview Layout & add .overview-col-main, .overview-col-side
const overviewSectionTarget = `/* Overview Layout */
.overview-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(320px, 1fr);
  gap: 20px;
  align-items: start;
}

.conversation-panel {
  grid-column: 1 / -1;
}`;

const overviewSectionReplacement = `/* Overview Layout - Zero Dead Space Bento */
.overview-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(320px, 1fr);
  gap: 16px;
  align-items: start;
}

.overview-col-main,
.overview-col-side {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.conversation-panel {
  grid-column: 1 / -1;
  margin-top: 0;
}`;

if (css.includes(overviewSectionTarget)) {
  css = css.replace(overviewSectionTarget, overviewSectionReplacement);
  console.log('Replaced Overview Layout successfully');
} else {
  console.log('WARNING: overviewSectionTarget not found verbatim');
}

// 5. Update .chart-wrap
css = css.replace(
  /\.chart-wrap\s*\{\s*min-height:\s*260px;\s*margin-top:\s*14px;\s*\}/,
  `.chart-wrap { min-height: 220px; margin-top: 10px; }`
);

css = css.replace(
  /\.chart-wrap\.large\s*\{\s*min-height:\s*330px;\s*\}/,
  `.chart-wrap.large { min-height: 280px; }`
);

// 6. Update .explanation-lead, .driver-mini-list, .mini-driver, .explanation-note
css = css.replace(
  /\.explanation-lead\s*\{[^}]*\}/,
  `.explanation-lead {
  margin: 0 0 10px;
  padding: 12px 14px;
  border-radius: var(--radius-field);
  background: linear-gradient(135deg, #FDF7F5 0%, #FFFBF9 100%);
  border: 1px solid rgba(199, 77, 38, 0.16);
  border-left: 4px solid var(--th-primary);
  font-size: 13.5px;
  line-height: 1.55;
  color: var(--th-sidebar-title);
  font-weight: 500;
  box-shadow: 0 1px 3px rgba(199, 77, 38, 0.04);
}`
);

css = css.replace(
  /\.driver-mini-list\s*\{[^}]*\}/,
  `.driver-mini-list {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 8px;
  margin: 0 0 8px;
}`
);

css = css.replace(
  /\.mini-driver\s*\{[^}]*\}/,
  `.mini-driver {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  border-radius: var(--radius-field);
  background: var(--th-subtle-bg);
  border: 1px solid var(--th-borders);
  font-size: 12px;
  font-weight: 600;
  transition: all var(--duration-fast) var(--ease);
}`
);

css = css.replace(
  /\.explanation-note\s*\{[^}]*\}/,
  `.explanation-note {
  margin: 4px 0 0;
  color: var(--th-secondary-text);
  font-size: 11px;
  line-height: 1.4;
}`
);

// 7. Update .action-number and button in .action-panel
css = css.replace(
  /\.action-number\s*\{[^}]*\}/,
  `.action-number {
  display: flex;
  align-items: baseline;
  gap: 10px;
  margin: 10px 0 4px;
}`
);

css = css.replace(
  /\.action-number strong\s*\{[^}]*\}/,
  `.action-number strong {
  font-family: var(--font-display);
  font-size: 34px;
  font-weight: 700;
  color: var(--th-sidebar-title);
  line-height: 1;
}`
);

// 8. Update .category-list
css = css.replace(
  /\.category-list\s*\{\s*display:\s*grid;\s*gap:\s*14px;\s*margin-top:\s*18px;\s*\}/,
  `.category-list { display: grid; gap: 8px; margin-top: 10px; }`
);

css = css.replace(
  /\.category-row\s*\{[^}]*\}/,
  `.category-row {
  display: grid;
  grid-template-columns: 95px 1fr 34px;
  align-items: center;
  gap: 10px;
  font-size: 12px;
  font-weight: 600;
}`
);

// 9. Update .agent-context-layout & identity card
css = css.replace(
  /\.agent-context-layout\s*\{[^}]*\}/,
  `.agent-context-layout {
  display: grid;
  grid-template-columns: minmax(280px, .75fr) minmax(0, 1.35fr);
  gap: 16px;
  align-items: start;
}`
);

css = css.replace(
  /\.agent-avatar\s*\{[^}]*\}/,
  `.agent-avatar {
  display: grid;
  place-items: center;
  width: 56px;
  height: 56px;
  margin: 8px auto 10px;
  border-radius: var(--radius-card);
  background: linear-gradient(135deg, var(--th-sidebar-title), var(--th-primary));
  color: #ffffff;
  font-family: var(--font-display);
  font-size: 20px;
  font-weight: 700;
  box-shadow: 0 4px 14px rgba(199, 77, 38, 0.25);
}`
);

css = css.replace(
  /\.agent-context-facts\s*\{[^}]*\}/,
  `.agent-context-facts { margin: 14px 0 0; text-align: left; }`
);

css = css.replace(
  /\.agent-form-note\s*\{[^}]*\}/,
  `.agent-form-note {
  margin: 0 0 12px;
  padding: 8px 12px;
  border-radius: var(--radius-field);
  background: var(--th-warning-light);
  border: 1px solid #FDE4BA;
  color: var(--th-main-text);
  font-size: 11.5px;
  line-height: 1.45;
}`
);

css = css.replace(
  /\.boundary-grid\s*\{[^}]*\}/,
  `.boundary-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; margin-top: 12px; }`
);

css = css.replace(
  /\.boundary-box\s*\{[^}]*\}/,
  `.boundary-box {
  padding: 14px 16px;
  border-radius: var(--radius-field);
  border: 1px solid var(--th-borders);
  background: var(--th-subtle-bg);
}`
);

// 10. Update Forecast Studio layout & panels to eliminate 250px dead space
const forecastLayoutTarget = `.forecast-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.5fr) minmax(300px, 0.8fr);
  gap: 18px;
}
.forecast-main { grid-row: span 2; }`;

const forecastLayoutReplacement = `/* Forecast Studio - Balanced Zero-Waste Grid */
.forecast-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(320px, 1fr);
  grid-template-areas:
    "main driver"
    "main confidence"
    "narrative narrative";
  gap: 16px;
  align-items: start;
}
.forecast-main { grid-area: main; height: auto; }
.driver-panel { grid-area: driver; height: auto; }
.confidence-panel { grid-area: confidence; height: auto; }
.narrative-panel {
  grid-area: narrative;
  grid-column: 1 / -1;
  height: auto;
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(320px, 1fr);
  gap: 16px 20px;
  align-items: start;
}
.narrative-title { grid-column: 1 / -1; }
#forecastNarrative { grid-column: 1; margin-bottom: 12px; }
#forecastEvidenceList { grid-column: 1; margin: 0 0 12px; }
#regenerateNarrative { grid-column: 1; }
.narrative-panel .xai-provenance {
  grid-column: 2;
  grid-row: 2 / span 3;
  margin: 0;
  padding: 14px 16px;
  border-radius: var(--radius-field);
  background: var(--th-subtle-bg);
  border: 1px solid var(--th-borders);
}`;

if (css.includes(forecastLayoutTarget)) {
  css = css.replace(forecastLayoutTarget, forecastLayoutReplacement);
  console.log('Replaced Forecast Layout successfully');
} else {
  console.log('WARNING: forecastLayoutTarget not found verbatim');
}

// 11. Update .cart-layout & .cart-summary
css = css.replace(
  /\.cart-layout\s*\{[^}]*\}/,
  `.cart-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(320px, 360px);
  gap: 16px;
  align-items: start;
}`
);

css = css.replace(
  /\.cart-summary\s*\{\s*position:\s*sticky;\s*top:\s*80px;\s*\}/,
  `.cart-summary {
  position: sticky;
  top: 76px;
  height: auto;
  padding: 18px 20px;
}`
);

// 12. Update .evidence-grid
css = css.replace(
  /\.evidence-grid\s*\{[^}]*\}/,
  `.evidence-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 14px;
  align-items: start;
}`
);

// 13. Update .feedback-layout & .feedback-results-panel
css = css.replace(
  /\.feedback-layout\s*\{[^}]*\}/,
  `.feedback-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.35fr) minmax(300px, 1fr);
  gap: 16px;
  align-items: start;
}`
);

css = css.replace(
  /\.feedback-results-panel\s*\{\s*position:\s*sticky;\s*top:\s*82px;\s*\}/,
  `.feedback-results-panel {
  position: sticky;
  top: 76px;
  height: auto;
}`
);

// 14. Update Media Queries for Laptop and Mobile
// In @media (max-width: 1100px):
const media1100Target = `  .overview-grid {
    grid-template-columns: 1fr;
    gap: 16px;
  }
  .demand-panel,
  .action-panel,
  .explanation-panel,
  .category-panel,
  .conversation-panel {
    grid-column: 1 / -1;
  }

  /* Forecast Studio */
  .forecast-layout {
    grid-template-columns: 1fr;
    gap: 16px;
  }
  .forecast-main {
    grid-row: auto;
  }`;

const media1100Replacement = `  .overview-grid {
    grid-template-columns: 1fr;
    gap: 14px;
  }
  .overview-col-main,
  .overview-col-side {
    display: flex;
    flex-direction: column;
    gap: 14px;
    grid-column: 1 / -1;
  }
  .demand-panel,
  .action-panel,
  .explanation-panel,
  .category-panel,
  .conversation-panel {
    grid-column: 1 / -1;
  }

  /* Forecast Studio */
  .forecast-layout {
    grid-template-columns: 1fr;
    grid-template-areas: none;
    gap: 14px;
  }
  .forecast-main,
  .driver-panel,
  .confidence-panel,
  .narrative-panel {
    grid-area: auto;
    grid-column: 1 / -1;
  }
  .narrative-panel {
    display: flex;
    flex-direction: column;
    gap: 12px;
  }
  .narrative-panel .xai-provenance {
    grid-column: auto;
    grid-row: auto;
    width: 100%;
  }`;

if (css.includes(media1100Target)) {
  css = css.replace(media1100Target, media1100Replacement);
  console.log('Replaced Media 1100 successfully');
} else {
  console.log('WARNING: media1100Target not found verbatim');
}

// Write updated css
fs.writeFileSync('src/tanit_sense/dashboard/styles.css', css, 'utf8');
console.log('Updated styles.css successfully!');

const fs = require('fs');

// 1. UPDATE index.html
let html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');

const targetHtml = `<div class="overview-grid">
            <div class="overview-col-main">
              <article class="panel demand-panel">
                <div class="panel-head">
                  <div>
                    <p class="eyebrow">Activity & Outlook</p>
                    <h2>Store velocity and demand signal</h2>
                  </div>
                  <div class="legend">
                    <span class="actual"><i class="leg-box leg-actual"></i> Platform activity</span>
                    <span class="forecast"><i class="leg-box leg-forecast"></i> Simulated outlook</span>
                  </div>
                </div>
                <div class="chart-container">
                  <div class="chart-wrap" id="overviewChart"></div>
                  <div class="chart-tooltip" id="overviewChartTooltip" hidden></div>
                </div>
                <div class="chart-foot">
                  <span id="chartBasis"></span>
                  <button class="text-button" data-nav="evidence">View source</button>
                </div>
              </article>

              <article class="panel explanation-panel">
                <div class="panel-head">
                  <div>
                    <p class="eyebrow">Explainable AI (XAI)</p>
                    <h2>Why this outlook?</h2>
                  </div>
                  <span class="ai-mark">XAI</span>
                </div>
                <p class="explanation-lead" id="explanationLead"></p>
                <div class="driver-mini-list" id="driverMiniList"></div>
                <p class="explanation-note">Generated deterministically from verified platform signals and BI baselines.</p>
              </article>
            </div>

            <div class="overview-col-side">
              <article class="panel action-panel">
                <div class="panel-head">
                  <div>
                    <p class="eyebrow">Next Action</p>
                    <h2>Proposed replenishment cart</h2>
                  </div>
                  <span class="status pending" id="overviewCartStatus">Manager Review</span>
                </div>
                <div class="action-number">
                  <strong id="overviewCartLines">0</strong>
                  <span>suggested product lines</span>
                </div>
                <p id="overviewCartText"></p>
                <button class="primary-button full" id="overviewCartButton" data-nav="cart">
                  <span id="overviewCartButtonText">Review simulated cart</span>
                  <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M5 12h14M12 5l7 7-7 7" />
                  </svg>
                </button>
              </article>

              <article class="panel category-panel">
                <div class="panel-head">
                  <div>
                    <p class="eyebrow">Product Mix</p>
                    <h2>Category pulse</h2>
                  </div>
                  <span class="tiny-tag">Units</span>
                </div>
                <div class="category-list" id="categoryList"></div>
              </article>
            </div>`;

const replacementHtml = `<div class="overview-grid">
            <!-- ROW 1, COL 1: VELOCITY DEMAND CHART -->
            <article class="panel demand-panel">
              <div class="panel-head">
                <div>
                  <p class="eyebrow">Activity & Outlook</p>
                  <h2>Store velocity and demand signal</h2>
                </div>
                <div class="legend">
                  <span class="actual"><i class="leg-box leg-actual"></i> Platform activity</span>
                  <span class="forecast"><i class="leg-box leg-forecast"></i> Simulated outlook</span>
                </div>
              </div>
              <div class="chart-container">
                <div class="chart-wrap" id="overviewChart"></div>
                <div class="chart-tooltip" id="overviewChartTooltip" hidden></div>
              </div>
              <div class="chart-foot">
                <span id="chartBasis"></span>
                <button class="text-button" data-nav="evidence">View source</button>
              </div>
            </article>

            <!-- ROW 1, COL 2: PROPOSED REPLENISHMENT CART -->
            <article class="panel action-panel">
              <div class="panel-head">
                <div>
                  <p class="eyebrow">Next Action</p>
                  <h2>Proposed replenishment cart</h2>
                </div>
                <span class="status pending" id="overviewCartStatus">Manager Review</span>
              </div>
              <div class="action-body">
                <div class="action-number">
                  <strong id="overviewCartLines">0</strong>
                  <span>suggested product lines</span>
                </div>
                <p id="overviewCartText"></p>
              </div>
              <button class="primary-button full" id="overviewCartButton" data-nav="cart">
                <span id="overviewCartButtonText">Review simulated cart</span>
                <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M5 12h14M12 5l7 7-7 7" />
                </svg>
              </button>
            </article>

            <!-- ROW 2, COL 1: WHY THIS OUTLOOK (XAI) -->
            <article class="panel explanation-panel">
              <div class="panel-head">
                <div>
                  <p class="eyebrow">Explainable AI (XAI)</p>
                  <h2>Why this outlook?</h2>
                </div>
                <span class="ai-mark">XAI</span>
              </div>
              <p class="explanation-lead" id="explanationLead"></p>
              <div class="driver-mini-list" id="driverMiniList"></div>
              <p class="explanation-note">Generated deterministically from verified platform signals and BI baselines.</p>
            </article>

            <!-- ROW 2, COL 2: CATEGORY PULSE -->
            <article class="panel category-panel">
              <div class="panel-head">
                <div>
                  <p class="eyebrow">Product Mix</p>
                  <h2>Category pulse</h2>
                </div>
                <span class="tiny-tag">Units</span>
              </div>
              <div class="category-list" id="categoryList"></div>
            </article>`;

if (html.includes(targetHtml)) {
  html = html.replace(targetHtml, replacementHtml);
  fs.writeFileSync('src/tanit_sense/dashboard/index.html', html, 'utf8');
  console.log('index.html updated with direct 2x2 bento grid children.');
} else {
  console.log('WARNING: targetHtml not matched in index.html');
}

// 2. UPDATE styles.css
let css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

// Replace .overview-grid styling
const overviewCssTarget = `/* Overview Layout - Zero Dead Space Bento */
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

const overviewCssReplacement = `/* Overview Layout - Perfect 2x2 Bento with Zero Dead Space */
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
  margin-top: 0;
}`;

if (css.includes(overviewCssTarget)) {
  css = css.replace(overviewCssTarget, overviewCssReplacement);
  console.log('Updated .overview-grid CSS successfully.');
} else {
  console.log('WARNING: overviewCssTarget not found');
}

// Ensure .chart-wrap in demand-panel is 200px
css = css.replace(
  /\.chart-wrap\s*\{\s*min-height:\s*220px;\s*margin-top:\s*10px;\s*\}/,
  `.chart-wrap { min-height: 200px; height: 200px; margin-top: 10px; }`
);

// Ensure .agent-form-grid uses repeat(auto-fit, minmax(200px, 1fr))
css = css.replace(
  /\.agent-form-grid\s*\{[^}]*\}/,
  `.agent-form-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-bottom: 12px; }`
);

// Ensure .forecast-summary uses repeat(4, minmax(0, 1fr))
css = css.replace(
  /\.forecast-summary\s*\{[^}]*\}/,
  `.forecast-summary {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  margin: 14px 0 6px;
}`
);

// Update responsive media query for 1050px
const mediaTarget = `@media (max-width: 1100px) {
  .login-view {
    grid-template-columns: 1fr;
  }
  .login-story {
    min-height: 480px;
    padding: 36px 32px;
  }
  .login-panel {
    padding: 36px 32px;
  }

  /* Shell */
  .page {
    padding: 24px 24px 60px;
  }

  /* Scenario Bar */
  .simulation-banner {
    padding: 8px 24px;
  }
  .scenario-state {
    margin-inline: 24px;
  }

  /* Overview & KPI */
  .kpi-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 14px;
  }
  .kpi-card {
    padding: 16px 18px;
  }
  .kpi-card strong {
    font-size: 24px;
  }
  .overview-grid {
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

const mediaReplacement = `@media (max-width: 1050px) {
  .login-view {
    grid-template-columns: 1fr;
  }
  .login-story {
    min-height: 480px;
    padding: 36px 32px;
  }
  .login-panel {
    padding: 36px 32px;
  }

  /* Shell */
  .page {
    padding: 24px 24px 60px;
  }

  /* Scenario Bar */
  .simulation-banner {
    padding: 8px 24px;
  }
  .scenario-state {
    margin-inline: 24px;
  }

  /* Overview & KPI */
  .kpi-grid {
    grid-template-columns: repeat(2, 1fr);
    gap: 14px;
  }
  .kpi-card {
    padding: 16px 18px;
  }
  .kpi-card strong {
    font-size: 24px;
  }
  .overview-grid {
    grid-template-columns: 1fr;
    gap: 14px;
  }
  .demand-panel,
  .action-panel,
  .explanation-panel,
  .category-panel,
  .conversation-panel {
    grid-column: 1 / -1;
  }

  /* Agent Context */
  .agent-context-layout {
    grid-template-columns: 1fr;
    gap: 14px;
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
  .forecast-summary {
    grid-template-columns: repeat(2, 1fr);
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

if (css.includes(mediaTarget)) {
  css = css.replace(mediaTarget, mediaReplacement);
  console.log('Updated media query for 1050px successfully.');
} else {
  console.log('WARNING: mediaTarget not found');
}

fs.writeFileSync('src/tanit_sense/dashboard/styles.css', css, 'utf8');
console.log('styles.css updated successfully.');

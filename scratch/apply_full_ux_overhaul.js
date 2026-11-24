const fs = require('fs');

// 1. UPDATE app.js
let appJs = fs.readFileSync('src/tanit_sense/dashboard/app.js', 'utf8');

const oldRenderCartTarget = `    const lines = state.model.cart;
    $("#cartList").innerHTML = lines.length ? lines.map((line) => \`
      <article class="cart-item \${line.decision} \${line.removed ? "removed" : ""}" data-line-id="\${line.id}">
        <div class="product-token">\${line.name.charAt(0)}</div>
        <div class="cart-product"><b>\${line.name}</b><span>\${line.color} · \${line.sku}</span><em class="line-state">\${readablePreference(line.decision)}</em></div>
        <div class="cart-evidence"><b>Simulated demand \${line.demand} · \${state.model.confidence}% confidence</b><span>Stock \${line.stock} · Pack \${line.pack} · MOQ \${line.moq}</span><span>\${line.simulatedAvailability} · \${line.simulatedDelivery}</span><span>Original proposal \${line.originalQuantity} units</span></div>
        <div class="qty-control" role="group" aria-label="Proposed quantity for \${line.name}"><button data-qty="minus" aria-label="Reduce \${line.name}" \${["rejected", "removed"].includes(line.decision) ? "disabled" : ""}>−</button><output aria-label="\${line.name} proposed quantity">\${line.quantity}</output><button data-qty="plus" aria-label="Increase \${line.name}" \${["rejected", "removed"].includes(line.decision) ? "disabled" : ""}>+</button></div>
        <div class="cart-cost"><small>Estimated line cost</small><b>\${formatCurrency(line.quantity * line.unitCost)}</b><span>\${formatCurrency(line.unitCost)} / unit</span></div>
        <button class="remove-line" data-line-action="\${line.removed ? "restore" : "remove"}" aria-label="\${line.removed ? "Restore" : "Remove"} \${line.name}">\${line.removed ? "↶" : "×"}</button>
        <div class="line-review-reason">
          <label for="reason-\${line.id}">Reason for override, rejection, or removal</label>
          <div class="custom-select-container">
            <select id="reason-\${line.id}" data-line-reason \${line.decision === "accepted" ? "disabled" : ""}>
              \${cartReasonOptions.map(([value, label]) => \`<option value="\${value}" \${line.reasonCode === value ? "selected" : ""}>\${label}</option>\`).join("")}
            </select>
          </div>
        </div>
        <div class="line-review-actions" role="group" aria-label="Review \${line.name}">
          <button data-line-action="accept" class="\${line.decision === "accepted" ? "active" : ""}">Accept</button>
          <button data-line-action="override" class="\${line.decision === "overridden" ? "active" : ""}">Override</button>
          <button data-line-action="\${line.decision === "rejected" ? "restore" : "reject"}" class="danger">\${line.decision === "rejected" ? "Restore" : "Reject"}</button>
          <details class="line-audit"><summary>Review history · \${line.auditHistory.length}</summary><ol>\${line.auditHistory.map((event) => \`<li>\${event}</li>\`).join("")}</ol></details>
        </div>
      </article>
    \`).join("") : '<article class="panel empty-state">`;

const newRenderCartReplacement = `    const lines = state.model.cart;
    $("#cartList").innerHTML = lines.length ? lines.map((line) => \`
      <article class="cart-item \${line.decision} \${line.removed ? "removed" : ""}" data-line-id="\${line.id}">
        <!-- 1. Header: Product identity, Status Badge, Pricing, Quick Remove -->
        <div class="cart-item-header">
          <div class="cart-product-badge">
            <div class="product-token">\${line.name.charAt(0)}</div>
            <div class="cart-product-info">
              <div class="cart-title-row">
                <h3 class="product-name">\${line.name}</h3>
                <span class="cart-line-badge \${line.decision}">\${readablePreference(line.decision)}</span>
              </div>
              <div class="product-subtext">
                <span class="product-variant">\${line.color}</span>
                <span class="product-sep">·</span>
                <span class="product-sku">SKU: \${line.sku}</span>
              </div>
            </div>
          </div>
          
          <div class="cart-item-financials">
            <div class="cart-cost-display">
              <span class="unit-rate">\${formatCurrency(line.unitCost)} / unit</span>
              <strong class="line-total-cost">\${formatCurrency(line.quantity * line.unitCost)}</strong>
            </div>
            <button class="remove-line-btn" data-line-action="\${line.removed ? "restore" : "remove"}" title="\${line.removed ? "Restore line" : "Exclude from proposal"}" aria-label="\${line.removed ? "Restore" : "Remove"} \${line.name}">
              \${line.removed ? "↺" : "×"}
            </button>
          </div>
        </div>

        <!-- 2. Body: Telemetry & constraints pills + Quantity stepper -->
        <div class="cart-item-body">
          <div class="cart-telemetry-grid">
            <div class="telemetry-pill demand-pill">
              <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 3v18h18M7 14l4-4 4 2 5-6"/></svg>
              <span>Demand: <b>\${line.demand} units</b> <small>(\${state.model.confidence}% conf)</small></span>
            </div>
            <div class="telemetry-pill constraint-pill">
              <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 16V8a2 2 0 00-1-1.73l-7-4a2 2 0 00-2 0l-7 4A2 2 0 003 8v8a2 2 0 001 1.73l7 4a2 2 0 002 0l7-4A2 2 0 0021 16z"/></svg>
              <span>Stock: <b>\${line.stock}</b> · Pack: <b>\${line.pack}</b> · MOQ: <b>\${line.moq}</b></span>
            </div>
            <div class="telemetry-pill delivery-pill">
              <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>
              <span>\${line.simulatedAvailability} · \${line.simulatedDelivery}</span>
            </div>
          </div>

          <div class="cart-stepper-box">
            <div class="stepper-wrap">
              <span class="stepper-label">Order quantity</span>
              <div class="qty-control" role="group" aria-label="Proposed quantity for \${line.name}">
                <button data-qty="minus" aria-label="Reduce \${line.name}" \${["rejected", "removed"].includes(line.decision) ? "disabled" : ""}>−</button>
                <output aria-label="\${line.name} proposed quantity">\${line.quantity}</output>
                <button data-qty="plus" aria-label="Increase \${line.name}" \${["rejected", "removed"].includes(line.decision) ? "disabled" : ""}>+</button>
                <span class="qty-unit-label">units</span>
              </div>
            </div>
            <span class="ai-proposal-baseline">AI baseline: <b>\${line.originalQuantity} units</b></span>
          </div>
        </div>

        <!-- 3. Footer: Review action pills, override reason, audit trail -->
        <div class="cart-item-footer">
          <div class="line-review-actions" role="group" aria-label="Review \${line.name}">
            <button data-line-action="accept" class="decision-pill accept \${line.decision === "accepted" ? "active" : ""}">
              <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2.5"><polyline points="20 6 9 17 4 12"/></svg>
              <span>Accept</span>
            </button>
            <button data-line-action="override" class="decision-pill override \${line.decision === "overridden" ? "active" : ""}">
              <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2"><path d="M11 4H4a2 2 0 00-2 2v14a2 2 0 002 2h14a2 2 0 002-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 013 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>
              <span>Override</span>
            </button>
            <button data-line-action="\${line.decision === "rejected" ? "restore" : "reject"}" class="decision-pill reject \${line.decision === "rejected" ? "active" : ""}">
              <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" stroke-width="2"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>
              <span>\${line.decision === "rejected" ? "Restore" : "Reject"}</span>
            </button>
          </div>

          <div class="line-review-reason">
            <label for="reason-\${line.id}">Override reason:</label>
            <div class="custom-select-container">
              <select id="reason-\${line.id}" data-line-reason \${line.decision === "accepted" ? "disabled" : ""}>
                \${cartReasonOptions.map(([value, label]) => \`<option value="\${value}" \${line.reasonCode === value ? "selected" : ""}>\${label}</option>\`).join("")}
              </select>
            </div>
          </div>

          <details class="line-audit">
            <summary>Audit history · \${line.auditHistory.length}</summary>
            <ol>\${line.auditHistory.map((event) => \`<li>\${event}</li>\`).join("")}</ol>
          </details>
        </div>
      </article>
    \`).join("") : '<article class="panel empty-state">`;

if (appJs.includes(oldRenderCartTarget)) {
  appJs = appJs.replace(oldRenderCartTarget, newRenderCartReplacement);
  fs.writeFileSync('src/tanit_sense/dashboard/app.js', appJs, 'utf8');
  console.log('Successfully updated app.js renderCart()!');
} else {
  console.log('WARNING: oldRenderCartTarget not found in app.js');
}

// 2. UPDATE styles.css
let css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');

// Replace old cart item styles
const oldCartItemRegex = /\/\* Cart Items \*\/[\s\S]*?(?=\/\* Cart Summary \*\/|\.cart-summary\s*\{)/;

const newCartItemCss = `/* Cart Layout & Items - Premium B2B Replenishment System */
.cart-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.45fr) minmax(320px, 360px);
  gap: 16px;
  align-items: start;
}

.cart-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.cart-item {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 18px 20px;
  border: 1px solid var(--th-borders);
  border-radius: var(--radius-card);
  background: var(--th-cards);
  box-shadow: var(--card-shadow);
  transition: all 140ms ease;
  border-left: 4px solid var(--th-accent);
}

.cart-item.accepted {
  border-left-color: var(--th-success);
  background: linear-gradient(to right, #FAFCFA 0%, #FFFFFF 100%);
}

.cart-item.overridden {
  border-left-color: #D97706;
  background: linear-gradient(to right, #FFFDF8 0%, #FFFFFF 100%);
}

.cart-item.rejected {
  border-left-color: var(--th-danger);
  opacity: 0.72;
  background: linear-gradient(to right, #FEFAF9 0%, #FFFFFF 100%);
}

.cart-item.removed {
  border-style: dashed;
  border-left-color: var(--th-secondary-text);
  opacity: 0.60;
  background: var(--th-subtle-bg);
}

/* Header Row */
.cart-item-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-bottom: 12px;
  border-bottom: 1px solid var(--th-borders);
}

.cart-product-badge {
  display: flex;
  align-items: center;
  gap: 12px;
  min-width: 0;
}

.product-token {
  width: 38px;
  height: 38px;
  border-radius: var(--radius-sm);
  background: var(--th-primary-light);
  color: var(--th-primary);
  font-family: var(--font-display);
  font-size: 16px;
  font-weight: 700;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  border: 1px solid #F9D8CE;
}

.cart-product-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.cart-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.product-name {
  margin: 0;
  font-size: 15px;
  font-weight: 700;
  color: var(--th-sidebar-title);
  font-family: var(--font-display);
  letter-spacing: -0.01em;
}

.cart-line-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: var(--radius-badge);
  font-size: 10.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.cart-line-badge.accepted {
  background: var(--th-success-light);
  color: var(--th-success);
  border: 1px solid #B8E7D1;
}

.cart-line-badge.overridden {
  background: #FEF3C7;
  color: #B45309;
  border: 1px solid #FDE68A;
}

.cart-line-badge.rejected {
  background: var(--th-primary-light);
  color: var(--th-primary);
  border: 1px solid #F8C3B8;
}

.cart-line-badge.pending {
  background: #EFF6FF;
  color: #2563EB;
  border: 1px solid #BFDBFE;
}

.product-subtext {
  font-size: 12px;
  color: var(--th-secondary-text);
  display: flex;
  align-items: center;
  gap: 6px;
}

.product-sep {
  color: var(--th-borders-dark);
}

.cart-item-financials {
  display: flex;
  align-items: center;
  gap: 14px;
  text-align: right;
  flex-shrink: 0;
}

.cart-cost-display {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  line-height: 1.25;
}

.unit-rate {
  font-size: 11.5px;
  color: var(--th-secondary-text);
  font-weight: 500;
}

.line-total-cost {
  font-size: 17px;
  font-weight: 700;
  color: var(--th-sidebar-title);
  font-family: var(--font-display);
  letter-spacing: -0.01em;
}

.remove-line-btn {
  width: 30px;
  height: 30px;
  border-radius: var(--radius-field);
  border: 1px solid var(--th-borders);
  background: var(--th-subtle-bg);
  color: var(--th-secondary-text);
  font-size: 15px;
  display: grid;
  place-items: center;
  cursor: pointer;
  transition: all 140ms ease;
  flex-shrink: 0;
  padding: 0;
}

.remove-line-btn:hover {
  background: #FEE2E2;
  border-color: #FCA5A5;
  color: #DC2626;
}

/* Body: Telemetry & Stepper */
.cart-item-body {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(220px, 1fr);
  gap: 14px;
  align-items: center;
  padding: 4px 0;
}

.cart-telemetry-grid {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.telemetry-pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  color: var(--th-main-text);
  background: var(--th-subtle-bg);
  border: 1px solid var(--th-borders);
  padding: 5px 10px;
  border-radius: var(--radius-field);
  width: fit-content;
  line-height: 1.3;
}

.telemetry-pill svg {
  color: var(--th-accent);
  flex-shrink: 0;
}

.telemetry-pill b {
  font-weight: 700;
  color: var(--th-sidebar-title);
}

.telemetry-pill small {
  color: var(--th-secondary-text);
}

.cart-stepper-box {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  justify-content: center;
  gap: 6px;
}

.stepper-wrap {
  display: flex;
  align-items: center;
  gap: 10px;
}

.stepper-label {
  font-size: 11.5px;
  font-weight: 600;
  color: var(--th-secondary-text);
  text-transform: uppercase;
  letter-spacing: 0.03em;
}

.qty-control {
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--th-borders);
  border-radius: var(--radius-field);
  background: #FFFFFF;
  overflow: hidden;
  height: 36px;
  box-shadow: 0 1px 2px rgba(20,27,52,.03);
}

.qty-control button {
  width: 34px;
  height: 100%;
  border: none;
  background: var(--th-subtle-bg);
  color: var(--th-sidebar-title);
  font-size: 16px;
  font-weight: 700;
  cursor: pointer;
  display: grid;
  place-items: center;
  transition: background 140ms ease;
  padding: 0;
}

.qty-control button:hover:not(:disabled) {
  background: #E5E8EF;
  color: var(--th-primary);
}

.qty-control button:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.qty-control output {
  min-width: 44px;
  padding: 0 8px;
  text-align: center;
  font-size: 15px;
  font-weight: 700;
  color: var(--th-sidebar-title);
  font-family: var(--font-mono);
}

.qty-unit-label {
  padding-right: 10px;
  font-size: 11.5px;
  color: var(--th-secondary-text);
  font-weight: 600;
}

.ai-proposal-baseline {
  font-size: 11.5px;
  color: var(--th-secondary-text);
}

.ai-proposal-baseline b {
  color: var(--th-sidebar-title);
}

/* Footer: Actions, Reason, Audit */
.cart-item-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding-top: 10px;
  border-top: 1px dashed var(--th-borders);
  flex-wrap: wrap;
}

.line-review-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.decision-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 32px;
  padding: 0 12px;
  border-radius: var(--radius-badge);
  font-size: 12px;
  font-weight: 700;
  border: 1px solid var(--th-borders);
  background: #FFFFFF;
  color: var(--th-secondary-text);
  cursor: pointer;
  transition: all 140ms ease;
}

.decision-pill svg {
  flex-shrink: 0;
}

.decision-pill.accept:hover,
.decision-pill.accept.active {
  background: var(--th-success-light);
  border-color: var(--th-success);
  color: var(--th-success);
}

.decision-pill.override:hover,
.decision-pill.override.active {
  background: #FEF3C7;
  border-color: #D97706;
  color: #B45309;
}

.decision-pill.reject:hover,
.decision-pill.reject.active {
  background: var(--th-primary-light);
  border-color: var(--th-primary);
  color: var(--th-primary);
}

.line-review-reason {
  display: flex;
  align-items: center;
  gap: 8px;
}

.line-review-reason label {
  font-size: 11.5px;
  font-weight: 600;
  color: var(--th-secondary-text);
  white-space: nowrap;
}

.line-review-reason select {
  height: 32px;
  min-height: 32px;
  padding: 0 28px 0 10px;
  font-size: 11.5px;
  border-radius: var(--radius-field);
  border: 1px solid var(--th-borders);
  background: #FFFFFF;
  font-weight: 500;
}

.line-audit {
  margin-left: auto;
  font-size: 11.5px;
  color: var(--th-accent);
  cursor: pointer;
}

.line-audit summary {
  font-weight: 600;
  user-select: none;
}

.line-audit ol {
  margin: 8px 0 0;
  padding-left: 18px;
  font-size: 11px;
  color: var(--th-secondary-text);
  line-height: 1.5;
}

`;

if (oldCartItemRegex.test(css)) {
  css = css.replace(oldCartItemRegex, newCartItemCss);
  console.log('Replaced old cart item CSS successfully!');
} else {
  // If no comment match, search for .cart-item
  console.log('Targeting .cart-item directly...');
  const directIdx = css.indexOf('.cart-item,');
  if (directIdx !== -1) {
    const nextSection = css.indexOf('.cart-summary dl', directIdx);
    css = css.slice(0, directIdx) + newCartItemCss + css.slice(nextSection);
    console.log('Replaced .cart-item styles via slice index!');
  }
}

// Ensure .cart-summary total looks dignified and elegant
css = css.replace(
  /\.cart-summary \.summary-total\s*\{[\s\S]*?\}/,
  `.cart-summary .summary-total {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 16px;
  margin-top: 10px;
  background: #FDF9F7;
  border: 1px solid #F5D5CB;
  border-radius: var(--radius-field);
}
.cart-summary .summary-total dt {
  font-weight: 700;
  color: var(--th-sidebar-title);
  font-size: 13.5px;
}
.cart-summary .summary-total dd {
  font-size: 19px;
  color: var(--th-primary);
  font-weight: 800;
  font-family: var(--font-display);
  letter-spacing: -0.01em;
}`
);

// Ensure .alert-card aligns nicely
css = css.replace(
  /\.alert-card\s*\{\s*display:\s*grid;\s*grid-template-columns:\s*6px\s*1fr\s*auto;\s*gap:\s*16px;\s*align-items:\s*center;/,
  `.alert-card {
  display: grid;
  grid-template-columns: 6px 1fr auto;
  gap: 16px;
  align-items: flex-start;`
);

// Ensure .evidence-card has equal heights in grid
css = css.replace(
  /\.evidence-card\s*\{[\s\S]*?box-shadow:\s*var\(--card-shadow\);\s*\}/,
  `.evidence-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  height: 100%;
  padding: 22px;
  border-radius: var(--radius-card);
  border: 1px solid var(--th-borders);
  background: var(--th-cards);
  box-shadow: var(--card-shadow);
}`
);

// Ensure .feedback-layout aligns neatly
css = css.replace(
  /\.feedback-layout\s*\{[\s\S]*?align-items:\s*start;\s*\}/,
  `.feedback-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.4fr) minmax(320px, 360px);
  gap: 16px;
  align-items: start;
}`
);

// Bump cache-busting version in index.html
let html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');
html = html.replace(/\?v=[0-9a-zA-Z_-]+/g, '?v=20261124-v45');
fs.writeFileSync('src/tanit_sense/dashboard/index.html', html, 'utf8');
console.log('Bumped cache busting version to v45 in index.html!');

fs.writeFileSync('src/tanit_sense/dashboard/styles.css', css, 'utf8');
console.log('Saved styles.css successfully!');

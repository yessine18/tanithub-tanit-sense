const fs = require('fs');

const indexHtml = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');
const appJs = fs.readFileSync('src/tanit_sense/dashboard/app.js', 'utf8');
const pocDataJs = fs.readFileSync('src/tanit_sense/dashboard/poc-data.js', 'utf8');

const htmlChecks = [
  "Simulation mode",
  "Store Decision Agent",
  "Simulated conversational insight",
  "Simulate final approval",
  "No direct ERP database coupling",
  "Register a new store",
  "Create simulated store agent",
  "Browser-session simulation only",
  "UX scenario",
  "scenarioCartPolicy",
  "cartPolicyNotice",
  "POC feedback",
  "Was the forecast state clear?",
  "This evaluates the interface only",
  "Action required",
  "Resolved",
  "Explanation provenance",
  "Numerical boundary",
  "Reviewed lines",
  "Excluded lines",
  "does not create an idempotency key",
  "Freshness, decay, and provenance",
  "marketEvidenceSnapshot",
  "Market feature readiness proxies",
  "Unavailable · no outcome labels"
];

const jsChecks = [
  "No live AI service was called",
  "Review all cart lines first",
  "Simulated preferences saved",
  "updateCartLineDecision",
  "createOnboardedStore",
  "isPrototypeOnboarding",
  "No linked activity",
  "blocks cart approval",
  'simulateApproval").disabled = !state.model.cartAllowed',
  "feedbackPasses",
  "canBeUsedAsDemandEvidence: false",
  "authorizesPurchase: false",
  "alert.auditHistory.push",
  "the condition remains active",
  'resolve: "RESOLVED"',
  "function xaiEvidence(model)",
  '$("#xaiEvidenceRefs").textContent',
  "cartReasonOptions",
  "REASON SELECTED",
  "FINAL SIMULATION APPROVAL",
  "sim-web-v1",
  "Linear 48h",
  '$("#marketAccuracyState").textContent',
  "Cart proposal blocked · resolve the evidence state first"
];

let failed = 0;
htmlChecks.forEach(c => {
  if (!indexHtml.includes(c)) {
    console.error('HTML missing:', c);
    failed++;
  }
});

jsChecks.forEach(c => {
  if (!appJs.includes(c)) {
    console.error('JS missing:', c);
    failed++;
  }
});

if (failed === 0) {
  console.log('SUCCESS: All 48 test assertions PASSED!');
} else {
  console.error(`FAILED: ${failed} assertions failed.`);
  process.exit(1);
}

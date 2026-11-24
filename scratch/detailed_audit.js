const fs = require('fs');

const css = fs.readFileSync('src/tanit_sense/dashboard/styles.css', 'utf8');
const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');
const js = fs.readFileSync('src/tanit_sense/dashboard/app.js', 'utf8');

console.log('=== CSS METRICS ===');
console.log('Total CSS length:', css.length);
console.log('Total CSS lines:', css.split('\n').length);

// 1. Color variables
const colorVars = [...css.matchAll(/(--th-[a-z0-9-]+):\s*([^;]+);/g)].map(m => `${m[1]}: ${m[2]}`);
console.log('CSS Variables found:', colorVars.length);

// 2. Font declarations
const fonts = [...css.matchAll(/font-family:\s*([^;]+);/g)].map(m => m[1].trim());
console.log('Unique font families in CSS:', Array.from(new Set(fonts)));

// 3. Media queries
const mediaQueries = [...css.matchAll(/@media\s*([^{]+)\{/g)].map(m => m[1].trim());
console.log('Media queries:', mediaQueries);

// 4. Hardcoded hex colors outside :root
const rootEnd = css.indexOf('}');
const restCss = css.substring(rootEnd);
const hardcodedHexes = [...restCss.matchAll(/#[0-9a-fA-F]{3,8}/g)].map(m => m[0].toUpperCase());
const hexCounts = {};
hardcodedHexes.forEach(h => { hexCounts[h] = (hexCounts[h] || 0) + 1; });
console.log('Top hardcoded hex colors outside :root:', Object.entries(hexCounts).sort((a,b)=>b[1]-a[1]).slice(0, 15));

// 5. Button styles
const btnSelectors = [...css.matchAll(/(\.[a-zA-Z0-9_-]*(?:btn|button)[a-zA-Z0-9_-]*)\s*\{/g)].map(m => m[1]);
console.log('Button selectors:', Array.from(new Set(btnSelectors)));

// 6. Badges & Tags
const badgeSelectors = [...css.matchAll(/(\.[a-zA-Z0-9_-]*(?:badge|tag|status|mark)[a-zA-Z0-9_-]*)\s*\{/g)].map(m => m[1]);
console.log('Badge/Tag selectors:', Array.from(new Set(badgeSelectors)));

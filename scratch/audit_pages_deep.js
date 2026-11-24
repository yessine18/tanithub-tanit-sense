const fs = require('fs');

const html = fs.readFileSync('src/tanit_sense/dashboard/index.html', 'utf8');

const pages = [
  'loginView',
  'page-overview',
  'page-agent',
  'page-forecast',
  'page-cart',
  'page-alerts',
  'page-evidence',
  'page-feedback'
];

pages.forEach(p => {
  console.log('====================================');
  console.log(`PAGE / VIEW: ${p}`);
  const start = html.indexOf(`id="${p}"`);
  if (start === -1) {
    console.log('NOT FOUND');
    return;
  }
  let end;
  if (p === 'loginView') {
    end = html.indexOf('id="appView"');
  } else {
    const nextPages = pages.filter(x => x !== 'loginView');
    const pIdx = nextPages.indexOf(p);
    if (pIdx < nextPages.length - 1) {
      end = html.indexOf(`id="${nextPages[pIdx + 1]}"`);
    } else {
      end = html.indexOf('</main>');
    }
  }
  const chunk = html.substring(start, end);
  
  // Count buttons
  const buttons = [...chunk.matchAll(/<button[^>]*>([\s\S]*?)<\/button>/g)].map(b => b[1].replace(/<[^>]+>/g, '').trim()).filter(Boolean);
  console.log(`Buttons (${buttons.length}):`, buttons.slice(0, 10));

  // Count inputs/selects/textareas
  const inputs = [...chunk.matchAll(/<(?:input|select|textarea)[^>]*id="([^"]+)"/g)].map(m => m[1]);
  console.log(`Form fields (${inputs.length}):`, inputs);

  // Cards / Panels
  const panels = [...chunk.matchAll(/class="([^"]*(?:panel|card|metric|grid|layout)[^"]*)"/g)].map(m => m[1]);
  console.log(`Panels/Containers (${panels.length}):`, Array.from(new Set(panels)));

  // Check accessibility
  const ariaLabels = [...chunk.matchAll(/aria-[a-z]+="[^"]*"/g)].map(m => m[0]);
  console.log(`ARIA attributes (${ariaLabels.length})`);
});

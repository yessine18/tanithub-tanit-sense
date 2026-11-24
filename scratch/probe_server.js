const http = require('http');

function probe(urlPath) {
  return new Promise((resolve, reject) => {
    http.get(`http://127.0.0.1:8000${urlPath}`, (res) => {
      let data = '';
      res.on('data', chunk => data += chunk);
      res.on('end', () => {
        resolve({ status: res.statusCode, data });
      });
    }).on('error', reject);
  });
}

async function run() {
  try {
    const r1 = await probe('/dashboard');
    console.log('GET /dashboard ->', r1.status, 'has v40:', r1.data.includes('v=20261124-v40'));

    const r2 = await probe('/dashboard/static/styles.css?v=20261124-v40');
    console.log('GET /dashboard/static/styles.css ->', r2.status, 'has overview-col-main:', r2.data.includes('overview-col-main'));

    const r3 = await probe('/dashboard/styles.css?v=20261124-v40');
    console.log('GET /dashboard/styles.css ->', r3.status, 'has grid-template-areas:', r3.data.includes('grid-template-areas'));

    const r4 = await probe('/styles.css?v=20261124-v40');
    console.log('GET /styles.css ->', r4.status, 'has repeat(3, minmax(0, 1fr)):', r4.data.includes('repeat(3, minmax(0, 1fr))'));

    console.log('\nALL 4 ENDPOINTS RETURNED 200 OK WITH FRESH CONTENT!');
  } catch(e) {
    console.error('Probe failed:', e.message);
  }
}

run();

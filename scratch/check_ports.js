const { execSync } = require('child_process');

try {
  const netstat8000 = execSync('netstat -ano | findstr :8000', { encoding: 'utf8' });
  console.log('Port 8000:\n', netstat8000);
} catch(e) {
  console.log('Nothing on port 8000');
}

try {
  const netstat8080 = execSync('netstat -ano | findstr :8080', { encoding: 'utf8' });
  console.log('Port 8080:\n', netstat8080);
} catch(e) {
  console.log('Nothing on port 8080');
}

try {
  const tasks = execSync('tasklist', { encoding: 'utf8' });
  const relevant = tasks.split('\n').filter(l => l.toLowerCase().includes('node') || l.toLowerCase().includes('python'));
  console.log('Relevant processes:\n', relevant.join('\n'));
} catch(e) {
  console.log('Error checking tasks');
}

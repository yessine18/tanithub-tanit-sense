const { execSync } = require('child_process');

try {
  const listening = execSync('netstat -ano | findstr LISTENING', { encoding: 'utf8' });
  const lines = listening.split('\n').filter(l => l.includes('127.0.0.1') || l.includes('0.0.0.0'));
  console.log('Listening local ports:');
  lines.forEach(l => console.log(l.trim()));
} catch(e) {
  console.log('Error checking listening ports');
}

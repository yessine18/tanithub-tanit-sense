const fs = require('fs');

const transcriptPath = 'C:\\Users\\Yessine.fakhfakh\\.gemini\\antigravity\\brain\\241c2982-325f-4ef8-9400-bf684697ca43\\.system_generated\\logs\\transcript.jsonl';
if (!fs.existsSync(transcriptPath)) {
  console.log('No transcript found at:', transcriptPath);
  process.exit(0);
}

const lines = fs.readFileSync(transcriptPath, 'utf8').split('\n');
console.log('Total transcript steps:', lines.length);

lines.forEach((line, i) => {
  if (line.includes('run_dashboard_poc') || line.includes('8000') || line.includes('8080') || line.includes('uvicorn') || line.includes('BypassSandbox')) {
    try {
      const obj = JSON.parse(line);
      console.log(`Step ${i}: source=${obj.source}, type=${obj.type}`);
      if (obj.tool_calls) {
        obj.tool_calls.forEach(tc => {
          if (tc.name === 'run_command') console.log('  Command:', tc.arguments?.CommandLine);
        });
      }
    } catch(e) {}
  }
});

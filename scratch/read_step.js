const fs = require('fs');

const transcriptPath = 'C:\\Users\\Yessine.fakhfakh\\.gemini\\antigravity\\brain\\241c2982-325f-4ef8-9400-bf684697ca43\\.system_generated\\logs\\transcript.jsonl';
const lines = fs.readFileSync(transcriptPath, 'utf8').split('\n');

[882, 884, 912, 914, 1361].forEach(step => {
  if (lines[step]) {
    try {
      const obj = JSON.parse(lines[step]);
      console.log(`=== Step ${step} ===`);
      console.log(JSON.stringify(obj.tool_calls, null, 2));
    } catch(e) {}
  }
});

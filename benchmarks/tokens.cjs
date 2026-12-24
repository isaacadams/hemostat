const fs=require('fs'),enc=require("js-tiktoken").getEncoding("o200k_base");
for(const line of fs.readFileSync("logs.jsonl","utf8").trim().split("\n")){
const row=JSON.parse(line);if(row.trial===0)console.log(JSON.stringify({case:row.case,tool:row.tool,tokens:enc.encode(row.output).length}));}

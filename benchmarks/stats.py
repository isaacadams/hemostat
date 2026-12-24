import json,statistics as s
def load(name):return [json.loads(l) for l in open(name+'.jsonl')]
ls=load('logs')
for tool in ('raw','Hemostat','err','test','summary'):
 rows=[r for r in ls if r['tool']==tool];first=rows[::25]
 print(tool,round(s.median(r['ms'] for r in rows),3),sum(len(r['found']) for r in first),sum(len(r['needles']) for r in first),sum(r['code']==r['expected'] for r in first),sum(r['tokens'] for r in load('tokens') if r['tool']==tool))

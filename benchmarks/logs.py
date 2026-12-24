import os,sys,random,subprocess as sp,time,json,tempfile
from pathlib import Path
rng=random.Random(41)
def cases():
    for count in (100,2500):
        passed=''.join('PASS tests/module_%04d.test.ts\n'%i for i in range(count))
        yield f'pass{count}',passed+f'{count} passed\n',0,[f'{count} passed']
        yield f'fail{count}',passed+'FAIL checkout.test.ts\nAssertionError: expected 200 got 503\n  at checkout.ts:37\n'+passed+f'{count*2} passed, 1 failed\n',1,['checkout.test.ts','expected 200 got 503','checkout.ts:37']
    yield 'warnings','warning: unused import widget\n'*2000+'Build complete\n',0,['unused import widget','Build complete']
    yield 'quiet','',0,[]
    yield 'plain','processing item\n'*1500+'Quota exceeded on node east-02\n'+'cleaning up\n'*8,42,['east-02']
    yield 'multi',''.join(f'error: MISSING_{i:02} in source\n'+'compiling\n'*50 for i in range(15)),2,[f'MISSING_{i:02}' for i in range(15)]
    Path('fixture.c').write_text('int main(void){return unknown_balance;}\n')
    p=sp.run(['gcc','-fsyntax-only','fixture.c'],capture_output=True,text=True)
    yield 'gcc',p.stderr,p.returncode,['unknown_balance','fixture.c:1:23']
    Path('test_example.py').write_text('import unittest\nclass Billing(unittest.TestCase):\n def test_refund(self):\n  self.assertEqual(217, 240)\n' + ''.join(f' def test_ok_{i}(self): pass\n' for i in range(100)))
    p=sp.run([sys.executable,'-m','unittest','-v','test_example'],capture_output=True,text=True)
    yield 'unittest',p.stderr,p.returncode,['test_refund','217 != 240','line 4']
with tempfile.TemporaryDirectory() as home,open('logs.jsonl','w') as out:
    os.environ.update(HOME=home,XDG_DATA_HOME=home+'/data',XDG_CONFIG_HOME=home+'/config',RTK_TELEMETRY_DISABLED='1',NO_COLOR='1',LC_ALL='C')
    Path('replay').write_text('#!/bin/sh\ncat input.txt\nexit "$1"\n')
    Path('replay').chmod(0o700)
    for name,raw,code,needles in cases():
        assert all(n in raw for n in needles)
        Path('input.txt').write_text(raw)
        for trial in range(-2,25):
            tools={'raw':[], 'Hemostat':['./hemostat','run','--'],'err':['./rtk','err','--'],'test':['./rtk','test','--'],'summary':['./rtk','summary','--']}
            for tool in rng.sample(list(tools),len(tools)):
                start=time.perf_counter_ns()
                p=sp.run(tools[tool]+['./replay',str(code)],capture_output=True)
                ms=(time.perf_counter_ns()-start)/1e6
                text=(p.stdout+p.stderr).decode()
                if tool=='raw':assert text==raw
                if trial>=0:print(json.dumps(dict(case=name,tool=tool,trial=trial,ms=ms,code=p.returncode,expected=code,needles=needles,found=[n for n in needles if n in text],output=text if trial==0 else None)),file=out)

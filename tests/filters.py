"""Run native filters and, optionally, the RTK 1.4.0 fixtures in a local checkout."""
from pathlib import Path
import os
import subprocess
import tempfile
import sys

exe = Path(__file__).resolve().parents[1] / 'hemostat'

def call(*args, data=b'', code=0):
    result = subprocess.run([exe, *args], input=data, capture_output=True, timeout=20)
    assert result.returncode == code, (args, result.returncode, result.stderr[:200])
    return result.stdout

def replay(*args, data, code=0):
    preview = call(*args, data=data, code=code)
    log_id = preview.split()[-1]
    assert len(log_id) == 12 and log_id.isalnum()
    return preview, call('show', log_id)

def pipe(mode, data, *terms):
    result = call('pipe', mode, data=data)
    assert len(result) <= len(data), (mode, len(result), len(data))
    for term in terms:
        assert term.encode() in result, (mode, term, result[:350])
    return result

def check_upstream(root):
    fixtures = root / 'tests' / 'fixtures'
    cases = [
        ('bun_test_failures_raw.txt','bun','t5 throws','Expected: 3','Received: 2','4 fail'),
        ('gradlew_test_failed_raw.txt','gradlew','testSubtraction','loadDataError'),
        ('pytest_captured_e_line_raw.txt','pytest','Captured total mismatch','1 failed'),
        ('pytest_deep_assertion_raw.txt','pytest','bad status','500','200'),
        ('deno_test_failures_raw.txt','test','fails_test.ts','3 passed','2 failed'),
        ('ctest_mixed_raw.txt','ctest','timeout_case','regex_fail'),
        ('tsc_pretty_raw.txt','tsc','TS2322','src/index.ts'),
        ('vitest_run_reporter_json_raw.json','vitest','fails','expected 2 to be 3'),
        ('playwright_test_reporter_json_raw.json','playwright','unexpected','fails'),
        ('ruff_check_repeated_raw.json','ruff-check','four.py','F401','E701'),
        ('phpstan_raw.json','phpstan','User.php','accept null'),
        ("sqlfluff_lint_v4_raw.json","sqlfluff-lint","orders.sql","LT09"),
        ("golangci_v2_issues_raw.json","golangci-lint","main.go","ineffassign"),
        ("ast_grep_lazylock_raw.json","ast-grep","detector.rs:51","LazyLock"),
        ("pnpm_outdated_raw.json","pnpm","lodash","4.18.1"),
        ('go_test_pipe/failure.jsonl','go-test','TestFail','capture_test.go:26'),
    ]
    for filename, mode, *terms in cases:
        data = (fixtures / filename).read_bytes()
        if mode == 'bun':
            result = call('filter', 'bun', 'test', data=data)
            assert all(term.encode() in result for term in terms)
        else:
            result = pipe(mode, data, *terms)
        print(f'{filename:50} {len(data):8} -> {len(result):8}')

with tempfile.TemporaryDirectory() as tmp:
    os.environ['HEMOSTAT_DIR'] = str(Path(tmp) / 'private')
    assert call('wc','-l',data=b'one\ntwo\n').strip() == b'2'
    call('wc','--invalid-hemostat-option',data=b'a\n',code=1)
    for wrapper in ("proxy","bypass"):
        assert call(wrapper,"--","cat",data=b"abc\0\xff") == b"abc\0\xff"
    assert replay("summary","--shell","sh","echo yes; exit 2",data=b"",code=2)[1] == b"yes\n"
    _, raw = replay('run','--','cat',data=b'abc\0\xff\n')
    assert raw == b'abc\0\xff\n'
    _, raw = replay('run','--','sh','-c','echo early; exit 7',data=b'x'*(8<<20),code=7)
    assert raw == b'early\n'
    for mode in ['test','err','summary']:
        preview, raw = replay(mode,'--','sh','-c','cat; exit 9',data=b'error: 23\n',code=9)
        assert raw == b'error: 23\n' and b'error: 23' in preview
    assert pipe('log',b'Error: disk\n'*1000,'[x1000]') == b'[x1000] Error: disk\n'
    assert pipe('env',b'TOKEN=private\nUSER=alice\n') == b'TOKEN\nUSER\n'
    assert b'implementation' not in pipe('smart',b'def checkout():\n    implementation()\n','def checkout')
    assert pipe('git-log',b'commit ffffffffffff\nAuthor: Example\nDate: now\n\n    fix checkout\n') == b'fffffff fix checkout\n'
    pipe('git-status',b'On branch main\nUntracked files:\n\tcheckout.py\n','main','checkout.py')
    pipe('git-diff',b'diff --git a/a b/a\nindex 000..222\n--- a/a\n+++ b/a\n@@ -1 +1 @@\n-x\n+y\n','-x','+y')
    pipe('grep',b'src/test/abc.ts:12:foo\nsrc/test/abc.ts:19:bar\n','abc.ts','12:foo','19:bar')
    pipe('find',b'app/src/cli/main.ts\napp/src/cli/index.ts\n','main.ts','index.ts')
    pipe('json',b'{  "name" : "a  b" }\n','a  b')
    assert pipe('json',b'not json\n') == b'not json\n'
    assert pipe('pytest',b'error\n') == b'error\n'
    case = b'PASS clean\n'*80 + b'FAIL checkout\nExpected: 42\nReceived: 40\n'
    for mode in ['pytest','go-test','cargo-test','vitest','ctest','test','phpunit']:
        result = pipe(mode,case,'checkout','Expected: 42','Received: 40')
        assert b'PASS clean' not in result
    payload = Path(tmp) / 'sample.py'
    payload.write_text('# comment\ndef api():\n    return 1\n')
    assert call('read',str(payload)) == b'def api():\n    return 1\n'
    call('pipe','unknown-filter',code=125)
    if len(sys.argv) > 1:
        check_upstream(Path(sys.argv[1]))
    print('Native filter and stdin checks passed')

"""gpt_review.py 시험. 가짜 codex로 돌려 실제 GPT 사용량을 쓰지 않는다.

python test_gpt_review.py
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAUNCHER = HERE / 'gpt_review.py'

FAKE = r'''
import sys, pathlib
args = sys.argv[1:]
mode = pathlib.Path(__file__).with_name('mode.txt').read_text().strip()
data = sys.stdin.buffer.read()
pathlib.Path(__file__).with_name('stdin.bin').write_bytes(data)
out = args[args.index('--output-last-message') + 1]
if mode == 'ok':
    pathlib.Path(out).write_text('STATUS: done\nstance: support\n', encoding='utf-8')
    print('{"type":"turn.completed","usage":{"input_tokens":120,"output_tokens":30}}')
elif mode == 'empty':
    pathlib.Path(out).write_text('', encoding='utf-8')
elif mode == 'fail':
    sys.exit(7)
'''


def run(tmp: Path, *extra, mode='ok', session='s1'):
    (tmp / 'mode.txt').write_text(mode)
    env = dict(os.environ, FUSIONFLOW_LEDGER=str(tmp / 'ledger.jsonl'), CLAUDE_CODE_SESSION_ID=session)
    argv = [sys.executable, str(LAUNCHER), '--request', str(tmp / 'request.md'), '--out-dir', str(tmp / 'out'),
            '--codex', str(tmp / 'codex.cmd'), '--cd', str(tmp), *extra]
    p = subprocess.run(argv, capture_output=True, env=env)
    return p.returncode, p.stdout.decode('utf-8', 'replace'), p.stderr.decode('utf-8', 'replace')


def main():
    results = []

    def check(name, cond):
        results.append((name, bool(cond)))

    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / 'fake.py').write_text(FAKE, encoding='utf-8')
        (tmp / 'codex.cmd').write_text(f'@"{sys.executable}" "%~dp0fake.py" %*\r\n', encoding='ascii')
        request = '# 검토 요청\n사용자 원문: "프로젝트 작업 효율을 높이기 위한"\n'
        (tmp / 'request.md').write_text(request, encoding='utf-8')

        code, out, _ = run(tmp)
        check('FF-5 성공하면 done과 리뷰 경로를 낸다', code == 0 and '"done"' in out)
        check('SH-29 한글 요청이 바이트 그대로 전달된다', (tmp / 'stdin.bin').read_bytes() == (tmp / 'request.md').read_bytes()
              and '검토'.encode('utf-8') in (tmp / 'stdin.bin').read_bytes())
        run_json = json.loads((tmp / 'out' / 'run.json').read_text(encoding='utf-8'))
        check('FF-6 사용량을 기록한다', run_json['usage'] == {'input_tokens': 120, 'output_tokens': 30})

        code, out, _ = run(tmp, mode='empty')
        check('FF-5 빈 답은 성공이 아니다', code == 1 and 'empty-output' in out)
        check('FF-5 이전 답을 새 답으로 읽지 않는다(이전 파일을 옮김)', any(tmp.joinpath('out').glob('gpt-review.prev-*.md')))

        code, _, err = run(tmp, mode='ok')
        check('FF-1 세션 예산 2회를 넘으면 부르지 않는다', code == 3 and 'BUDGET' in err)
        code, out, _ = run(tmp, '--user-approved-extra')
        check('FF-1 사용자 승인이 있으면 한 번 더 부른다', code == 0 and '"done"' in out)

        code, out, _ = run(tmp, mode='fail', session='s2')
        check('FF-5 실패한 호출도 한 번 쓴 것으로 센다', code == 1 and '"used": 1' in out)

        code, _, _ = run(tmp, '--model', 'gpt-6.3-astra', '--effort', 'max', session='s3')
        rows = [json.loads(l) for l in (tmp / 'ledger.jsonl').read_text(encoding='utf-8').splitlines()]
        check('FF-1 허용하지 않은 추론 단계는 모델에 닿기 전에 막고 세지 않는다', code == 2 and not any(r['session'] == 's3' for r in rows))

        code, out, _ = run(tmp, '--dry-run', session='s4')
        argv = json.loads(out)['argv']
        check('FF-5 읽기 전용, 기록 안 남김, 하위 에이전트 끔', all(x in argv for x in ['read-only', '--ephemeral', 'features.multi_agent=false']))

    for name, ok in results:
        print(('PASS ' if ok else 'FAIL ') + name)
    failed = [n for n, ok in results if not ok]
    print(f'{len(results) - len(failed)}/{len(results)} passed')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())

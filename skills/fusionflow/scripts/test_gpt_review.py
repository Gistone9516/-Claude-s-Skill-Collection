"""gpt_review.py 시험. 가짜 codex로 돌려 실제 GPT 사용량을 쓰지 않는다.

python test_gpt_review.py
관리자 권한에서 돌리면 일반 권한 재실행 경로도 한 번 시험한다(예약 작업을 실제로 만든다).
"""
import ctypes
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAUNCHER = HERE / 'gpt_review.py'

FAKE = r'''
import sys, pathlib, json
args = sys.argv[1:]
here = pathlib.Path(__file__).parent
mode = here.joinpath('mode.txt').read_text().strip()
data = sys.stdin.buffer.read()
here.joinpath('stdin.bin').write_bytes(data)
here.joinpath('args.json').write_text(json.dumps(args), encoding='utf-8')
out = args[args.index('--output-last-message') + 1]
if mode in ('ok', 'cmdfail'):
    if mode == 'cmdfail':
        print(json.dumps({'type': 'item.completed', 'item': {'type': 'command_execution', 'command': 'powershell Get-Content a.md', 'exit_code': -1073741502, 'status': 'failed'}}))
    print(json.dumps({'type': 'item.completed', 'item': {'type': 'command_execution', 'command': 'rg -n x a.md', 'exit_code': 0, 'status': 'completed'}}))
    pathlib.Path(out).write_text('검토 답\n', encoding='utf-8')
    print('{"type":"turn.completed","usage":{"input_tokens":120,"output_tokens":30}}')
elif mode == 'empty':
    pathlib.Path(out).write_text('', encoding='utf-8')
elif mode == 'fail':
    sys.exit(7)
'''


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def run(tmp: Path, *extra, mode='ok', session='s1', relaunch=False, request=True):
    (tmp / 'mode.txt').write_text(mode)
    env = dict(os.environ, FUSIONFLOW_LEDGER=str(tmp / 'ledger.jsonl'), CLAUDE_CODE_SESSION_ID=session)
    env.pop('FUSIONFLOW_CHILD', None)
    if relaunch:
        env.pop('FUSIONFLOW_NO_RELAUNCH', None)
    else:
        env['FUSIONFLOW_NO_RELAUNCH'] = '1'
    base = ['--request', str(tmp / 'request.md'), '--out-dir', str(tmp / 'out'),
            '--codex', str(tmp / 'codex.cmd'), '--cd', str(tmp)] if request else []
    p = subprocess.run([sys.executable, str(LAUNCHER), *base, *extra], capture_output=True, env=env, timeout=300)
    return p.returncode, p.stdout.decode('utf-8', 'replace'), p.stderr.decode('utf-8', 'replace')


def rows(tmp: Path, session: str):
    path = tmp / 'ledger.jsonl'
    if not path.exists():
        return []
    return [r for r in map(json.loads, path.read_text(encoding='utf-8').splitlines()) if r['session'] == session]


def main():
    results = []

    def check(name, cond):
        results.append((name, bool(cond)))

    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp / 'fake.py').write_text(FAKE, encoding='utf-8')
        (tmp / 'codex.cmd').write_text(f'@"{sys.executable}" "%~dp0fake.py" %*\r\n', encoding='ascii')
        (tmp / 'request.md').write_text('# 참고서\n사용자 원문: "프로젝트 작업 효율을 높이기 위한"\n', encoding='utf-8')
        (tmp / 'shot.png').write_bytes(b'\x89PNG\r\n')

        code, out, _ = run(tmp)
        check('성공하면 done과 리뷰 경로를 낸다', code == 0 and '"done"' in out)
        check('SH-29 한글 요청이 바이트 그대로 전달된다', (tmp / 'stdin.bin').read_bytes() == (tmp / 'request.md').read_bytes())
        run_json = json.loads((tmp / 'out' / 'run.json').read_text(encoding='utf-8'))
        check('사용량을 기록한다', run_json['usage'] == {'input_tokens': 120, 'output_tokens': 30})
        args = json.loads((tmp / 'args.json').read_text(encoding='utf-8'))
        check('기본 모델은 astra medium', 'gpt-6.3-astra' in args and 'model_reasoning_effort=medium' in args)
        check('읽기 전용, 기록 안 남김, 하위 에이전트 기본 끔', all(x in args for x in ['read-only', '--ephemeral', 'features.multi_agent=false']))

        code, out, _ = run(tmp, mode='cmdfail')
        res = json.loads(out)
        check('증거 열람: 명령 실패를 따로 세고 경고한다', code == 0 and res['commands'] == 2 and res['commands_failed'] == 1
              and 'evidence_warning' in res)

        code, out, _ = run(tmp, mode='empty')
        check('빈 답은 성공이 아니다', code == 1 and 'empty-output' in out)
        check('이전 답을 새 답으로 읽지 않는다(이전 파일을 옮김)', any(tmp.joinpath('out').glob('gpt-review.prev-*.md')))

        code, out, _ = run(tmp, '--image', str(tmp / 'shot.png'), '--agents', session='s5')
        args = json.loads((tmp / 'args.json').read_text(encoding='utf-8'))
        check('그림은 -i 로, --agents 는 하위 에이전트를 켠다', code == 0 and args[args.index('-i') + 1] == str((tmp / 'shot.png').resolve())
              and 'features.multi_agent=true' in args)
        code, _, _ = run(tmp, '--image', str(tmp / 'none.png'), session='s6')
        check('없는 그림은 모델에 닿기 전에 막고 세지 않는다', code == 2 and not rows(tmp, 's6'))

        for _ in range(7):  # 앞의 ok, cmdfail, empty 3회와 합쳐 10회
            run(tmp)
        check('s1 은 10회를 썼다', len(rows(tmp, 's1')) == 10)
        code, _, err = run(tmp)
        check('허용 10회를 넘으면 부르지 않는다', code == 3 and 'ALLOWANCE' in err)
        code, _, _ = run(tmp, '--extend', '2', request=False)
        check('--extend 는 사용자 말 없이는 기록하지 않는다', code == 2)
        code, out, _ = run(tmp, '--extend', '2', '--approval', '두 번 더 써도 돼', request=False)
        check('--extend 는 횟수와 사용자 말을 장부에 남긴다', code == 0 and json.loads(out)['allowance'] == 12
              and any(r.get('approval') == '두 번 더 써도 돼' for r in rows(tmp, 's1')))
        code, out, _ = run(tmp)
        check('늘린 허용 안에서는 다시 부른다', code == 0 and json.loads(out)['used'] == 11)
        code, _, err = run(tmp, '--budget', '40')
        check('--budget 으로 한도를 올리는 길은 없다', code == 2 and 'budget' in err)

        code, out, _ = run(tmp, mode='fail', session='s2')
        check('실패한 호출도 한 번 쓴 것으로 센다', code == 1 and '"used": 1' in out)

        code, _, _ = run(tmp, '--effort', 'max', session='s3')
        check('허용하지 않은 추론 단계는 모델에 닿기 전에 막고 세지 않는다', code == 2 and not rows(tmp, 's3'))

        if is_admin():
            code, out, err = run(tmp, session='s7', relaunch=True)
            r = rows(tmp, 's7')
            check('관리자 권한이면 일반 권한으로 다시 띄우고, 같은 세션으로 센다', code == 0 and '"done"' in out and len(r) == 1)
        else:
            print('SKIP 일반 권한 재실행 시험(관리자 권한이 아님)')

    for name, ok in results:
        print(('PASS ' if ok else 'FAIL ') + name)
    failed = [n for n, ok in results if not ok]
    print(f'{len(results) - len(failed)}/{len(results)} passed')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())

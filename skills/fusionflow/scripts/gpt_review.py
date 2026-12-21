"""fusionflow GPT 호출 실행기.

참고서(request.md) 하나를 Codex CLI에 표준입력으로 한 번 넘기고, 마지막 답을 파일로 받는다.
- 다시 시도하지 않는다. 모델에 닿았을 수 있는 실패도 한 번 쓴 것으로 센다.
- 세션마다 호출 수를 장부에 적고, 허용(기본 10회, 사용자 결정 2026-12-21)을 넘으면 부르지 않는다.
  허용을 늘릴 때는 --extend 로 횟수와 사용자 말을 장부에 남긴다. 그 말을 적는 것도 Claude 라서
  사용자의 허락을 기계가 증명하지는 못한다.
- 관리자 권한 부모에서는 Codex 샌드박스가 powershell, git, node 를 0xC0000142 로 죽인다(2026-12-19 실측).
  그래서 관리자 권한이면 스스로 /rl LIMITED 예약 작업으로 다시 띄운다.
- 실행 성공과 증거 열람을 따로 적는다. GPT 가 돌린 명령 수와 실패 수를 이벤트 기록에서 센다.
- 한글이 깨지지 않도록 요청은 UTF-8 바이트 그대로 넘긴다(SH-29).

사용 예:
  python gpt_review.py --request <dir>/request.md --out-dir <dir>
  python gpt_review.py --status
  python gpt_review.py --extend 10 --approval "사용자 말 원문"
"""
import argparse
import ctypes
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

DEFAULT_CODEX = Path.home() / '.codex' / 'packages' / 'standalone' / 'current' / 'bin' / 'codex.exe'
LEDGER = Path(os.environ.get('FUSIONFLOW_LEDGER') or Path.home() / '.claude' / 'fusionflow' / 'ledger.jsonl')
SESSION_ALLOWANCE = 10  # 사용자 결정 2026-12-21
DEFAULT_MODEL, DEFAULT_EFFORT = 'gpt-6.3-astra', 'medium'  # 사용자 결정 2026-12-21
MODELS = {'gpt-6.2-sol', 'gpt-6.3-astra'}
EFFORTS = {'low', 'medium', 'high'}
CHILD_FLAG = 'FUSIONFLOW_CHILD'
RELAUNCH_PAD = 120


def session_id() -> str:
    return os.environ.get('CLAUDE_CODE_SESSION_ID', 'unknown-session')


def ledger_rows(sid: str) -> list:
    if not LEDGER.exists():
        return []
    rows = []
    for line in LEDGER.read_text(encoding='utf-8').splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get('session') == sid:
            rows.append(row)
    return rows


def tally(rows: list) -> tuple:
    """(이 세션 호출 수, 허용 횟수). 늘림 기록은 kind=allowance 줄이고, kind 가 없는 옛 줄은 호출이다."""
    calls = sum(1 for r in rows if r.get('kind', 'call') == 'call')
    allowance = SESSION_ALLOWANCE + sum(int(r.get('extra', 0)) for r in rows if r.get('kind') == 'allowance')
    return calls, allowance


def append_ledger(row: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open('a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def read_events(events_path: Path):
    """이벤트 기록에서 마지막 usage 와, GPT 가 돌린 명령의 수와 실패를 센다. 형식이 바뀌어도 죽지 않게 느슨하게 본다."""
    usage = None
    commands, failed, failed_examples = 0, 0, []

    def walk(node):
        nonlocal usage
        if isinstance(node, dict):
            for k, v in node.items():
                if 'usage' in k.lower() and isinstance(v, dict):
                    usage = v
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    if events_path.exists():
        for line in events_path.read_text(encoding='utf-8', errors='replace').splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            walk(ev)
            item = ev.get('item') if isinstance(ev, dict) else None
            if ev.get('type') == 'item.completed' and isinstance(item, dict) and item.get('type') == 'command_execution':
                commands += 1
                if item.get('status') == 'failed' or str(item.get('exit_code')) not in ('0', 'None'):
                    failed += 1
                    if len(failed_examples) < 3:
                        failed_examples.append(f"{str(item.get('command'))[-80:]} -> {item.get('exit_code')}")
    return usage, {'commands': commands, 'failed': failed, 'failed_examples': failed_examples}


def build_argv(codex: Path, a, out_file: Path) -> list:
    return [
        str(codex), 'exec',
        '--sandbox', 'read-only',
        '--skip-git-repo-check',
        '--ephemeral',
        '--json',
        '--model', a.model,
        '-c', f'model_reasoning_effort={a.effort}',
        '-c', f'features.multi_agent={"true" if a.agents else "false"}',
        # 이 PC 에서 elevated 샌드박스는 실행기 파이프 연결이 15초 넘게 걸려 모든 명령이 실패한다.
        # unelevated 는 읽기는 되고 쓰기는 막힌다(2026-12-18 실측). 전역 config.toml 은 그대로 둔다
        '-c', 'windows.sandbox=unelevated',
        '--cd', str(Path(a.cd).resolve()),
        '--output-last-message', str(out_file),
        *[x for img in a.image for x in ('-i', str(Path(img).resolve()))],
        '-',
    ]


def is_admin() -> bool:
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def relaunch_limited(argv: list, timeout: int) -> int:
    """같은 인자로 이 스크립트를 일반 권한 예약 작업에서 다시 띄우고, 끝날 때까지 기다려 출력을 그대로 돌려준다."""
    def q(s: str) -> str:
        return '"' + s.replace('"', '""') + '"'

    tag = uuid.uuid4().hex[:8]
    work = Path(tempfile.gettempdir()) / f'ffl-{tag}'
    work.mkdir()
    out, done, cmd_file = work / 'out.txt', work / 'done.txt', work / 'run.cmd'
    line = ' '.join([q(sys.executable), q(str(Path(__file__).resolve())), *[q(x) for x in argv]])
    # 세션 id 를 넘기지 않으면 장부가 다른 세션으로 센다
    env_lines = ''.join(f'set {k}={os.environ[k]}\r\n'
                        for k in ('CLAUDE_CODE_SESSION_ID', 'FUSIONFLOW_LEDGER') if os.environ.get(k))
    cmd_file.write_text(
        '@echo off\r\nchcp 65001 >nul\r\n' + env_lines +
        f'set {CHILD_FLAG}=1\r\nset PYTHONIOENCODING=utf-8\r\n'
        f'cd /d {q(os.getcwd())}\r\n'
        f'{line} > {q(str(out))} 2>&1\r\n'
        f'echo %ERRORLEVEL% > {q(str(done))}\r\n',
        encoding='utf-8')
    tn = f'ClaudeGptReview-{tag}'
    subprocess.run(['schtasks', '/create', '/tn', tn, '/tr', f'cmd.exe /c {q(str(cmd_file))}',
                    '/sc', 'once', '/st', '23:59', '/rl', 'LIMITED', '/it', '/f'], check=True, capture_output=True)
    try:
        subprocess.run(['schtasks', '/run', '/tn', tn], check=True, capture_output=True)
        deadline = time.time() + timeout + RELAUNCH_PAD
        while time.time() < deadline and not done.exists():
            time.sleep(3)
    finally:
        subprocess.run(['schtasks', '/delete', '/tn', tn, '/f'], capture_output=True)
    sys.stdout.write(out.read_text(encoding='utf-8', errors='replace') if out.exists() else '')
    if not done.exists():
        print('ERROR 일반 권한 예약 작업이 시간 안에 끝나지 않았습니다', file=sys.stderr)
        return 1
    return int(done.read_text().strip() or 1)


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument('--request')
    p.add_argument('--out-dir')
    p.add_argument('--model', default=DEFAULT_MODEL)
    p.add_argument('--effort', default=DEFAULT_EFFORT)
    p.add_argument('--cd', default='.', help='GPT 가 출발할 작업 폴더')
    p.add_argument('--timeout', type=int, default=1500)
    p.add_argument('--codex', default=str(DEFAULT_CODEX))
    p.add_argument('--image', action='append', default=[], help='GPT 가 볼 그림 파일(여러 번 줄 수 있음)')
    p.add_argument('--agents', action='store_true', help='Codex 하위 에이전트 켜기(기본 꺼짐, 켜면 에이전트 수에 포함)')
    p.add_argument('--extend', type=int, help='사용자가 허락한 추가 횟수를 장부에 남기고 끝낸다')
    p.add_argument('--approval', help='--extend 의 근거가 된 사용자 말 원문')
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--status', action='store_true')
    a = p.parse_args()

    sid = session_id()
    calls, allowance = tally(ledger_rows(sid))

    if a.extend is not None:
        if a.extend <= 0 or not (a.approval or '').strip():
            print('ERROR --extend 는 양수, --approval 에 사용자 말 원문이 필요합니다', file=sys.stderr)
            return 2
        append_ledger({'session': sid, 'kind': 'allowance', 'at': dt.datetime.now().astimezone().isoformat(timespec='seconds'),
                       'extra': a.extend, 'approval': a.approval.strip()})
        print(json.dumps({'session': sid, 'used': calls, 'allowance': allowance + a.extend}, ensure_ascii=False))
        return 0

    if a.status:
        print(json.dumps({'session': sid, 'used': calls, 'allowance': allowance}, ensure_ascii=False))
        return 0

    # 모델에 닿기 전의 실패는 호출로 세지 않는다
    if not a.request or not a.out_dir:
        print('ERROR --request 와 --out-dir 가 필요합니다', file=sys.stderr)
        return 2
    if a.model not in MODELS or a.effort not in EFFORTS:
        print(f'ERROR 허용 모델 {sorted(MODELS)}, 추론 단계 {sorted(EFFORTS)}', file=sys.stderr)
        return 2
    missing = [i for i in a.image if not Path(i).is_file()]
    if missing:
        print(f'ERROR 그림 파일이 없습니다: {missing[:3]}', file=sys.stderr)
        return 2
    req = Path(a.request)
    codex = Path(a.codex)
    if not req.is_file() or req.stat().st_size == 0:
        print(f'ERROR 요청 파일이 없거나 비었습니다: {req}', file=sys.stderr)
        return 2
    if not codex.is_file():
        print(f'ERROR Codex 실행 파일이 없습니다: {codex}', file=sys.stderr)
        return 2
    if calls >= allowance:
        print(f'ALLOWANCE 이 세션은 {calls}/{allowance}회를 썼습니다. 사용자에게 묻고 --extend 로 기록한 뒤 부르세요.', file=sys.stderr)
        return 3

    out_dir = Path(a.out_dir)
    out_file = out_dir / 'gpt-review.md'
    argv = build_argv(codex, a, out_file)
    relaunch = is_admin() and not os.environ.get(CHILD_FLAG) and not os.environ.get('FUSIONFLOW_NO_RELAUNCH')
    if a.dry_run:
        print(json.dumps({'argv': argv, 'request_bytes': req.stat().st_size, 'used': calls, 'allowance': allowance,
                          'relaunch_limited': relaunch}, ensure_ascii=False, indent=1))
        return 0
    if relaunch:
        return relaunch_limited(sys.argv[1:], a.timeout)

    out_dir.mkdir(parents=True, exist_ok=True)
    events = out_dir / 'events.jsonl'
    errlog = out_dir / 'stderr.txt'
    if out_file.exists():
        # 이전 실행의 답을 새 답으로 읽지 않도록 옮겨 둔다
        out_file.rename(out_dir / f'gpt-review.prev-{time.time_ns()}.md')

    started = dt.datetime.now().astimezone()
    t0 = time.time()
    status, exit_code = 'failed', None
    try:
        with events.open('wb') as ev, errlog.open('wb') as er:
            proc = subprocess.run(argv, input=req.read_bytes(), stdout=ev, stderr=er, timeout=a.timeout)
        exit_code = proc.returncode
    except subprocess.TimeoutExpired:
        status = 'timeout'
    except OSError as e:
        errlog.write_text(f'{e}\n', encoding='utf-8')
        status = 'launch-error'

    ok = (exit_code == 0 and out_file.is_file() and out_file.stat().st_size > 0
          and out_file.stat().st_mtime >= t0 - 1)
    if ok:
        status = 'done'
    elif status == 'failed' and exit_code == 0:
        status = 'empty-output'

    usage, evidence = read_events(events)
    row = {
        'session': sid,
        'kind': 'call',
        'at': started.isoformat(timespec='seconds'),
        'model': a.model,
        'effort': a.effort,
        'agents': a.agents,
        'images': len(a.image),
        'request': str(req.resolve()),
        'out_dir': str(out_dir.resolve()),
        'status': status,
        'exit_code': exit_code,
        'seconds': round(time.time() - t0, 1),
        'usage': usage,
        'evidence': evidence,
    }
    # launch-error 는 프로세스가 뜨지 않은 경우라 세지 않는다. 나머지는 모델에 닿았을 수 있으니 센다.
    counted = status != 'launch-error'
    if counted:
        append_ledger(row)
    (out_dir / 'run.json').write_text(json.dumps(row, ensure_ascii=False, indent=1), encoding='utf-8')
    summary = {'status': status, 'review': str(out_file) if ok else None,
               'used': calls + (1 if counted else 0), 'allowance': allowance,
               'commands': evidence['commands'], 'commands_failed': evidence['failed']}
    if evidence['failed']:
        # 실행은 성공해도 GPT 가 원본을 못 열었을 수 있다. 답에서 그 부분을 따로 확인한다
        summary['evidence_warning'] = evidence['failed_examples']
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())

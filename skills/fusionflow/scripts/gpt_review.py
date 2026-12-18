"""fusionflow 외부 검토 실행기.

request.md 하나를 Codex CLI에 표준입력으로 한 번 넘기고, 마지막 답을 파일로 받는다.
- 다시 시도하지 않는다(FF-5). 모델에 닿았을 수 있는 실패도 한 번 쓴 것으로 센다.
- 세션마다 호출 수를 장부에 적고 예산을 넘으면 부르지 않는다(FF-1).
- 한글이 깨지지 않도록 요청은 UTF-8 바이트 그대로 넘긴다(SH-29).

사용 예:
  python gpt_review.py --request <dir>/request.md --out-dir <dir> --model gpt-6.2-sol --effort medium
  python gpt_review.py --status        (이 세션의 사용 횟수만 출력)
"""
import argparse
import datetime as dt
import json
import os
import subprocess
import sys
import time
from pathlib import Path

DEFAULT_CODEX = Path.home() / '.codex' / 'packages' / 'standalone' / 'current' / 'bin' / 'codex.exe'
LEDGER = Path(os.environ.get('FUSIONFLOW_LEDGER') or Path.home() / '.claude' / 'fusionflow' / 'ledger.jsonl')
SESSION_BUDGET = 2  # 사용자 결정 2026-12-18
MODELS = {'gpt-6.2-sol', 'gpt-6.3-astra'}
EFFORTS = {'low', 'medium', 'high'}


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


def append_ledger(row: dict) -> None:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    with LEDGER.open('a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def find_usage(events_path: Path):
    """이벤트 기록에서 마지막 usage 객체를 찾는다. 형식이 바뀌어도 죽지 않게 느슨하게 본다."""
    found = None

    def walk(node):
        nonlocal found
        if isinstance(node, dict):
            for k, v in node.items():
                if 'usage' in k.lower() and isinstance(v, dict):
                    found = v
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    if events_path.exists():
        for line in events_path.read_text(encoding='utf-8', errors='replace').splitlines():
            try:
                walk(json.loads(line))
            except ValueError:
                pass
    return found


def build_argv(codex: Path, a, out_file: Path) -> list:
    return [
        str(codex), 'exec',
        '--sandbox', 'read-only',
        '--skip-git-repo-check',
        '--ephemeral',
        '--json',
        '--model', a.model,
        '-c', f'model_reasoning_effort={a.effort}',
        '-c', 'features.multi_agent=false',
        # 이 PC 에서 elevated 샌드박스는 실행기 파이프 연결이 15초 넘게 걸려 모든 명령이 실패한다.
        # unelevated 는 읽기는 되고 쓰기는 막힌다(2026-12-18 codex sandbox 로 실측). 전역 config.toml 은 그대로 둔다
        '-c', 'windows.sandbox=unelevated',
        '--cd', str(Path(a.cd).resolve()),
        '--output-last-message', str(out_file),
        '-',
    ]


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument('--request')
    p.add_argument('--out-dir')
    p.add_argument('--model', default='gpt-6.2-sol')
    p.add_argument('--effort', default='medium')
    p.add_argument('--cd', default='.', help='GPT가 읽을 수 있는 작업 폴더(허용 원본이 있는 곳)')
    p.add_argument('--timeout', type=int, default=900)
    p.add_argument('--codex', default=str(DEFAULT_CODEX))
    p.add_argument('--budget', type=int, default=SESSION_BUDGET)
    p.add_argument('--user-approved-extra', action='store_true',
                   help='사용자가 예산을 넘는 이번 한 번을 승인했을 때만')
    p.add_argument('--dry-run', action='store_true')
    p.add_argument('--status', action='store_true')
    a = p.parse_args()

    sid = session_id()
    used = ledger_rows(sid)
    if a.status:
        print(json.dumps({'session': sid, 'used': len(used), 'budget': a.budget}, ensure_ascii=False))
        return 0

    # 모델에 닿기 전의 실패는 호출로 세지 않는다
    if not a.request or not a.out_dir:
        print('ERROR --request 와 --out-dir 가 필요합니다', file=sys.stderr)
        return 2
    if a.model not in MODELS or a.effort not in EFFORTS:
        print(f'ERROR 허용 모델 {sorted(MODELS)}, 추론 단계 {sorted(EFFORTS)}', file=sys.stderr)
        return 2
    req = Path(a.request)
    codex = Path(a.codex)
    if not req.is_file() or req.stat().st_size == 0:
        print(f'ERROR 요청 파일이 없거나 비었습니다: {req}', file=sys.stderr)
        return 2
    if not codex.is_file():
        print(f'ERROR Codex 실행 파일이 없습니다: {codex}', file=sys.stderr)
        return 2
    if len(used) >= a.budget and not a.user_approved_extra:
        print(f'BUDGET 이 세션은 이미 {len(used)}/{a.budget}회를 썼습니다. 사용자 승인 없이 부르지 않습니다.', file=sys.stderr)
        return 3

    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / 'gpt-review.md'
    events = out_dir / 'events.jsonl'
    errlog = out_dir / 'stderr.txt'
    if out_file.exists():
        # 이전 실행의 답을 새 답으로 읽지 않도록 옮겨 둔다
        out_file.rename(out_dir / f'gpt-review.prev-{time.time_ns()}.md')
    argv = build_argv(codex, a, out_file)
    if a.dry_run:
        print(json.dumps({'argv': argv, 'request_bytes': req.stat().st_size, 'used': len(used), 'budget': a.budget}, ensure_ascii=False, indent=1))
        return 0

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

    row = {
        'session': sid,
        'at': started.isoformat(timespec='seconds'),
        'model': a.model,
        'effort': a.effort,
        'request': str(req.resolve()),
        'out_dir': str(out_dir.resolve()),
        'status': status,
        'exit_code': exit_code,
        'seconds': round(time.time() - t0, 1),
        'usage': find_usage(events),
        'over_budget_approved': bool(a.user_approved_extra),
    }
    # launch-error는 프로세스가 뜨지 않은 경우라 세지 않는다. 나머지는 모델에 닿았을 수 있으니 센다.
    if status != 'launch-error':
        append_ledger(row)
    (out_dir / 'run.json').write_text(json.dumps(row, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({'status': status, 'review': str(out_file) if ok else None,
                      'used': len(used) + (0 if status == 'launch-error' else 1), 'budget': a.budget},
                     ensure_ascii=False))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())

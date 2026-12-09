"""PostToolUse hook (Write|Edit|MultiEdit|NotebookEdit): link the editing session to the feature it touched.

Finds the nearest ancestor folder of the edited file that holds a features.json (the feature map of a
project, see MyNAS docs/기능맵), maps the file to the most specific feature whose `files` or `docs`
entry covers it, and upserts {id, first, last, edits} into that feature's `sessions`.
Past sessions are never backfilled (user choice 2026-12-09); only edits seen by this hook are recorded.
Silent and exit 0 on every failure: a feature map must never block an edit.
"""
import json
import os
import sys
import time
from datetime import datetime

MAX_TIES = 3  # more equally-specific features than this means the path is too generic; use their common parent
LOCK_WAIT_S = 3.0


def find_map(path):
    d = os.path.dirname(os.path.abspath(path))
    while True:
        cand = os.path.join(d, 'features.json')
        if os.path.isfile(cand):
            return cand
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent


def norm(p):
    return p.replace('\\', '/').strip().lower()


def covers(entry, rel):
    e = norm(entry)
    if not e:
        return 0
    if e.endswith('/'):
        return len(e) if rel.startswith(e) else 0
    if rel == e or rel.startswith(e + '/'):
        return len(e)
    return 0


def ancestors(fid, by_id):
    out = []
    p = by_id.get(fid, {}).get('parent')
    while p:
        out.append(p)
        p = by_id.get(p, {}).get('parent')
    return out


def pick(features, rel):
    by_id = {f['id']: f for f in features}
    best, winners = 0, []
    for f in features:
        score = max([covers(e, rel) for e in (f.get('files') or []) + (f.get('docs') or [])] or [0])
        if score > best:
            best, winners = score, [f['id']]
        elif score and score == best:
            winners.append(f['id'])
    if not winners:
        return []
    # a parent and its child both covering the path: keep the deeper one
    anc = set()
    for w in winners:
        anc.update(ancestors(w, by_id))
    winners = [w for w in winners if w not in anc]
    if len(winners) > MAX_TIES:
        chains = [[w] + ancestors(w, by_id) for w in winners]
        common = [x for x in chains[0] if all(x in c for c in chains[1:])]
        return common[:1]
    return winners


def with_lock(lock_path, fn):
    deadline = time.time() + LOCK_WAIT_S
    while True:
        try:
            fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            # a lock older than 30 s was left by a killed process
            try:
                if time.time() - os.path.getmtime(lock_path) > 30:
                    os.remove(lock_path)
                    continue
            except OSError:
                pass
            if time.time() > deadline:
                return
            time.sleep(0.05)
    try:
        fn()
    finally:
        os.close(fd)
        try:
            os.remove(lock_path)
        except OSError:
            pass


def link(map_path, file_path, session_id, now):
    root = os.path.dirname(map_path)
    rel = norm(os.path.relpath(os.path.abspath(file_path), root))
    if rel == 'features.json' or rel.startswith('../'):
        return

    def update():
        with open(map_path, encoding='utf-8') as fh:
            raw = fh.read()
        data = json.loads(raw)
        features = data.get('features') or []
        ids = pick(features, rel)
        if not ids:
            return
        changed = False
        for f in features:
            if f['id'] not in ids:
                continue
            sessions = f.get('sessions')
            if not isinstance(sessions, list):
                sessions = []
            rec = next((s for s in sessions if isinstance(s, dict) and s.get('id') == session_id), None)
            if rec is None:
                rec = {'id': session_id, 'first': now, 'last': now, 'edits': 0}
                sessions.append(rec)
            rec['last'] = now
            rec['edits'] = int(rec.get('edits') or 0) + 1
            f['sessions'] = sessions
            f['lastWorked'] = now[:10]
            changed = True
        if not changed:
            return
        out = json.dumps(data, ensure_ascii=False, indent=2) + ('\n' if raw.endswith('\n') else '')
        tmp = map_path + '.tmp'
        with open(tmp, 'w', encoding='utf-8', newline='') as fh:
            fh.write(out)
        os.replace(tmp, map_path)

    with_lock(map_path + '.lock', update)


def main():
    try:
        payload = json.loads(sys.stdin.buffer.read().decode('utf-8') or '{}')
    except Exception:
        return
    # 하위 에이전트의 수정도 부모 세션 id로 온다. 맵이 보여 주는 것은 그 세션이다
    sid = payload.get('session_id')
    ti = payload.get('tool_input') or {}
    fp = ti.get('file_path') or ti.get('notebook_path')
    if not sid or not fp:
        return
    map_path = find_map(fp)
    if not map_path:
        return
    try:
        link(map_path, fp, sid, datetime.now().strftime('%Y-%m-%dT%H:%M'))
    except Exception:
        return


if __name__ == '__main__':
    main()

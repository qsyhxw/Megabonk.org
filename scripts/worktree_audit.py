#!/usr/bin/env python3
"""只读 worktree 与全站同步体检（SOP 00 §5.1 / 05 §1，v3.46）。

用法:
  python scripts/worktree_audit.py [--fetch]
  python scripts/worktree_audit.py --all-sites [ROOT_DIR] [--fetch]

- 单仓模式：检查主检出是否 detached 且 HEAD == origin/main、工作区干净，并按 A/B/C/D 分类其余 worktree。
- 全站模式（--all-sites）：只读扫描 ROOT_DIR（默认当前仓库父目录）下全部含 .git 的站点目录，
  汇总非 detached 主检出、落后/领先 origin/main 或存在未提交改动的仓库，供 /kanban 自动化栏巡检。
- 不删除、不修改任何仓库；单仓模式退出码 1 表示主检出不合规，全站模式退出码 1 表示存在漂移站点。
"""
import os
import subprocess
import sys
import time
from pathlib import Path


def git(*args, cwd=None):
    r = subprocess.run(['git', *args], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', cwd=cwd)
    return r.returncode, r.stdout.strip()


def audit_all_sites(root_dir, do_fetch=False):
    root = Path(root_dir).resolve()
    if not root.is_dir():
        print(f'目录不存在: {root}', file=sys.stderr)
        return 1
    checked = 0
    drift_sites = []
    branch_only_sites = []
    for entry in sorted(root.iterdir()):
        if not entry.is_dir() or entry.name.startswith('.') or entry.name in ('worktrees', 'backups', 'outputs', 'prompts'):
            continue
        if not (entry / '.git').exists():
            continue
        rc_rem, rem = git('remote', 'get-url', 'origin', cwd=str(entry))
        if rc_rem != 0 or not rem:
            continue
        checked += 1
        if do_fetch:
            git('fetch', '-q', 'origin', cwd=str(entry))
        _, head = git('rev-parse', 'HEAD', cwd=str(entry))
        rc_org, origin = git('rev-parse', 'origin/main', cwd=str(entry))
        _, branch = git('branch', '--show-current', cwd=str(entry))
        _, dirty = git('status', '--porcelain', cwd=str(entry))
        dirty_lines = [l for l in dirty.splitlines() if l.strip()]
        tracked_dirty = [l for l in dirty_lines if not l.startswith('??')]
        drift_flags = []
        if rc_org == 0 and head != origin:
            _, lr = git('rev-list', '--left-right', '--count', 'HEAD...origin/main', cwd=str(entry))
            parts = lr.split()
            if len(parts) == 2:
                drift_flags.append(f'ahead={parts[0]}/behind={parts[1]}')
            else:
                drift_flags.append('HEAD!=origin/main')
        if tracked_dirty:
            drift_flags.append(f'modified={len(tracked_dirty)}')
        if drift_flags:
            if branch:
                drift_flags.insert(0, f'branch={branch}')
            drift_sites.append((entry.name, ', '.join(drift_flags)))
        elif branch:
            branch_only_sites.append((entry.name, f'branch={branch}'))
    print(f'全站本地仓库只读巡检（{root}）：共扫描 {checked} 个站点，漂移/脏仓 {len(drift_sites)} 个，仅未切 detached {len(branch_only_sites)} 个')
    if drift_sites:
        print('\n## 存在滞后/领先/未提交改动（优先处理）')
        for name, summary in drift_sites:
            print(f'  - {name}: {summary}')
    if branch_only_sites:
        print('\n## 已与 origin/main 一致且干净，但主检出停在分支上')
        for name, summary in branch_only_sites:
            print(f'  - {name}: {summary}')
    return 0 if not drift_sites else 1


def main():
    do_fetch = '--fetch' in sys.argv
    if '--all-sites' in sys.argv:
        idx = sys.argv.index('--all-sites')
        target = None
        if idx + 1 < len(sys.argv) and not sys.argv[idx + 1].startswith('-'):
            target = sys.argv[idx + 1]
        else:
            rc_top, top = git('rev-parse', '--show-toplevel')
            target = str(Path(top).parent) if rc_top == 0 and top else os.getcwd()
        return audit_all_sites(target, do_fetch=do_fetch)

    if do_fetch:
        git('fetch', '-q', 'origin')
    _, top = git('rev-parse', '--show-toplevel')
    here = os.path.normcase(os.path.normpath(top))
    ok = True

    _, head = git('rev-parse', 'HEAD')
    _, origin = git('rev-parse', 'origin/main')
    _, branch = git('branch', '--show-current')
    _, dirty = git('status', '--porcelain')
    problems = []
    if branch:
        problems.append(f'主检出在分支 {branch}（应为 detached origin/main）')
    if head != origin:
        _, lr = git('rev-list', '--left-right', '--count', 'HEAD...origin/main')
        problems.append(f'主检出 HEAD 与 origin/main 不一致（ahead/behind = {lr.replace(chr(9), "/")}）')
    tracked_dirty = [l for l in dirty.splitlines() if not l.startswith('??')]
    if tracked_dirty:
        problems.append(f'主检出有 {len(tracked_dirty)} 个未提交的已跟踪文件改动')
    if problems:
        ok = False
        print('主检出不合规:')
        for p in problems:
            print('  -', p)
    else:
        print('主检出: OK（detached origin/main，已跟踪文件干净）')

    _, out = git('worktree', 'list', '--porcelain')
    groups = {'A': [], 'B': [], 'C': [], 'D': []}
    for blk in out.split('\n\n'):
        d = {}
        for line in blk.splitlines():
            k, _, v = line.partition(' ')
            d[k] = v
        p = d.get('worktree')
        if not p or os.path.normcase(os.path.normpath(p)) == here:
            continue
        h = d.get('HEAD', '')
        br = d.get('branch', '').replace('refs/heads/', '') or 'detached'
        if not os.path.isdir(p):
            groups['A'].append((p, br, '-', 0, 0))
            continue
        merged = bool(h) and git('merge-base', '--is-ancestor', h, 'origin/main')[0] == 0
        n_dirty = len(git('status', '--porcelain', cwd=p)[1].splitlines())
        age = int((time.time() - os.path.getmtime(p)) / 86400)
        ahead = git('rev-list', '--count', f'origin/main..{h}')[1] if h else '?'
        key = 'D' if n_dirty else ('B' if merged else 'C')
        groups[key].append((p, br, ahead, n_dirty, age))

    titles = {
        'A': 'A 目录已不存在（git worktree prune）',
        'B': 'B 已并入 origin/main 且干净（可删；闲置<3天可能仍有会话在用）',
        'C': 'C 有未并入 origin/main 的提交（需确认）',
        'D': 'D 有未提交改动（不要删）',
    }
    for k in 'ABCD':
        if not groups[k]:
            continue
        print(f'\n## {titles[k]}')
        for p, br, ahead, n, age in sorted(groups[k]):
            print(f'  {p} | {br} | 领先main:{ahead} | 未提交:{n} | 闲置{age}天')
    total = sum(len(v) for v in groups.values())
    print(f'\n其余 worktree 合计 {total} 个')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())

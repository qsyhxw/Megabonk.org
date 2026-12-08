#!/usr/bin/env python3
"""只读 worktree 体检（SOP 00 §5.1 收工清理，v3.35）。

用法: python scripts/worktree_audit.py [--fetch]
- 检查主检出是否 detached 且 HEAD == origin/main、工作区干净。
- 把其余 worktree 分为：A 目录已不存在 / B 已并入 origin/main 且干净 / C 有未并入提交 / D 有未提交改动。
- 不删除任何东西；退出码 1 表示主检出不合规。
"""
import os
import subprocess
import sys
import time


def git(*args, cwd=None):
    r = subprocess.run(['git', *args], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', cwd=cwd)
    return r.returncode, r.stdout.strip()


def main():
    if '--fetch' in sys.argv:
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

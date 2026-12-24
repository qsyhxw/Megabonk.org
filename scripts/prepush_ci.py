#!/usr/bin/env python3
"""推送前在临时 worktree 中，按原样复现 validate-integrations 工作流。

由 .githooks/pre-push 调用；也可手动运行：python scripts/prepush_ci.py [--commit SHA]

改动阶段的快速自查（--fast，不替代推送前的全量预跑）：
  python scripts/prepush_ci.py --fast                  只跑共享检查（图片、布局、导航、URL、集成）
  python scripts/prepush_ci.py --fast --game hordes    再加上名称或命令里含 hordes 的 Rebuild 步骤
  --fast 直接在当前工作区运行（含未提交改动，Rebuild 步骤会就地重建生成物），不建临时 worktree，
  不受 paths 过滤影响，通常一两分钟；报错页面若不属于本专区（其他专区未重建而陈旧），以全量为准；用于“改一点、查一次”，避免把问题留到 39 步全量里才发现。

- 只读取被推送的提交，不修改你的工作区（在系统临时目录里建 detached worktree，用完即删）。
- 按工作流顺序逐个执行 run 步骤（bash -e，与 CI 相同）。某步失败后仍继续执行，
  最后汇总全部失败项，避免“修一个、冒一个”。
- 推送的改动没有命中工作流的 paths 过滤时直接跳过，与 GitHub 的触发规则一致。
- 按改动范围选择步骤（2026-11-23 批准，见 scripts/prepush_scope.py）：改动只落在某些专区的专属路径内时，
  只运行这些专区的重建步骤；校验步骤、发现页与任何共享改动始终全量。`--full` 可强制全量。
- 只对推送到 main 的提交生效。
- 步骤日志保存在 .git/prepush-logs/，不会进入 Git。
- 全部步骤通过后会在 .git/prepush-logs/<sha8>/pass-stamp.json 写入带 origin/main 基线哈希与工作流摘要的短时通过印记（默认 10 分钟，可用 PREPUSH_STAMP_TTL 调整）；仅 --from-hook 在同一 <HEAD, base, workflow> 且未超时时直接复用放行，避免手动全量预跑后 git push 重复跑两遍。手动模式或 --no-cache 始终实跑。
- 跳过检查：git push --no-verify
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prepush_scope  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = '.github/workflows/validate-integrations.yml'
ZERO = '0' * 40
STAMP_TTL_SEC = 600
# --fast 默认只跑这些共享检查（按步骤名子串匹配）；专区自己的 Rebuild 步骤用 --game 追加
FAST_SHARED = ('stdlib or declared deps', 'guard rejects', 'game-scoped discovery', 'page-specific game images',
               'shared game-section layout', 'clean URLs', 'integration expectations')
# Windows 上 bash.exe 可能指向 WSL，这里优先使用 Git for Windows 自带的 bash
BASH = r'C:\Program Files\Git\bin\bash.exe' if os.name == 'nt' and Path(r'C:\Program Files\Git\bin\bash.exe').exists() else 'bash'


def git(*args, check=True):
    return subprocess.run(['git', *args], cwd=ROOT, check=check, capture_output=True,
                          encoding='utf-8', errors='replace').stdout.strip()


def glob_to_re(pattern):
    """把 GitHub paths 的 glob 转成正则：** 跨目录，* 不跨 /。"""
    out, i = '', 0
    while i < len(pattern):
        if pattern.startswith('**/', i):
            out, i = out + '(?:.*/)?', i + 3
        elif pattern.startswith('**', i):
            out, i = out + '.*', i + 2
        elif pattern[i] == '*':
            out, i = out + '[^/]*', i + 1
        else:
            out, i = out + re.escape(pattern[i]), i + 1
    return re.compile('^' + out + '$')


def workflow_raw(commit):
    return subprocess.run(
        ['git', 'show', f'{commit}:{WORKFLOW}'],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout


def workflow_digest(commit):
    return hashlib.sha256(workflow_raw(commit)).hexdigest()


def parse_workflow_yaml_stdlib(text):
    """零第三方依赖解析 GitHub Actions workflow 的 push.paths 与 steps(name/run/env)。"""
    lines = text.splitlines()
    paths = []
    # 1. 提取 on.push.paths（支持行内数组 ['a', 'b'] 与多行列表）
    for idx, line in enumerate(lines):
        if re.match(r'^\s*push:\s*$', line):
            push_indent = len(line) - len(line.lstrip(' '))
            j = idx + 1
            while j < len(lines):
                cur = lines[j]
                if cur.strip() and not cur.lstrip().startswith('#'):
                    ind = len(cur) - len(cur.lstrip(' '))
                    if ind <= push_indent:
                        break
                    m_inline = re.match(r'^\s*paths:\s*\[(.*)\]\s*$', cur)
                    if m_inline:
                        for tok in re.findall(r"""'([^']*)'|"([^"]*)"|([^,\s]+)""", m_inline.group(1)):
                            val = tok[0] or tok[1] or tok[2]
                            if val:
                                paths.append(val)
                        break
                    if re.match(r'^\s*paths:\s*$', cur):
                        p_ind = ind
                        k = j + 1
                        while k < len(lines):
                            cl = lines[k]
                            if cl.strip() and not cl.lstrip().startswith('#'):
                                c_ind = len(cl) - len(cl.lstrip(' '))
                                if c_ind <= p_ind:
                                    break
                                m_item = re.match(r"""^\s*-\s*(?:'([^']*)'|"([^"]*)"|(\S+))""", cl)
                                if m_item:
                                    paths.append(m_item.group(1) or m_item.group(2) or m_item.group(3))
                            k += 1
                        break
                j += 1
            break

    # 2. 提取 steps（name / run / env）
    steps = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r'^(\s*)-\s+name:\s*(.+?)\s*$', line)
        if not m:
            i += 1
            continue
        indent = len(m.group(1))
        name = m.group(2).strip().strip('"\'')
        run_cmd = ''
        env_map = {}
        i += 1
        while i < len(lines):
            cur = lines[i]
            if cur.strip() and not cur.lstrip().startswith('#'):
                cur_ind = len(cur) - len(cur.lstrip(' '))
                if cur_ind <= indent and cur.lstrip().startswith('- '):
                    break
                if cur_ind < indent:
                    break
                if re.match(r'^\s*env:\s*$', cur):
                    env_ind = cur_ind
                    i += 1
                    while i < len(lines):
                        el = lines[i]
                        if el.strip() and not el.lstrip().startswith('#'):
                            e_ind = len(el) - len(el.lstrip(' '))
                            if e_ind <= env_ind:
                                break
                            me = re.match(r'^\s*([A-Za-z_][A-Za-z0-9_]*):\s*(.+?)\s*$', el)
                            if me:
                                env_map[me.group(1)] = me.group(2).strip().strip('"\'')
                        i += 1
                    continue
                mr = re.match(r'^(\s*)run:\s*(.*)$', cur)
                if mr:
                    run_ind = len(mr.group(1))
                    rhs = mr.group(2).strip()
                    if rhs in ('|', '|-', '|+', '>', '>-'):
                        block = []
                        i += 1
                        while i < len(lines):
                            bl = lines[i]
                            if not bl.strip():
                                block.append('')
                                i += 1
                                continue
                            b_ind = len(bl) - len(bl.lstrip(' '))
                            if b_ind <= run_ind:
                                break
                            block.append(bl[run_ind + 2:] if len(bl) >= run_ind + 2 else bl.lstrip())
                            i += 1
                        run_cmd = '\n'.join(block).strip()
                        continue
                    run_cmd = rhs.strip('"\'')
            i += 1
        if run_cmd and 'ci_summary.py' not in run_cmd:
            item = {'name': name, 'run': run_cmd}
            if env_map:
                item['env'] = env_map
            steps.append(item)
    return paths, steps


def workflow_spec(commit):
    return parse_workflow_yaml_stdlib(workflow_raw(commit).decode('utf-8', errors='replace'))


def stamp_ttl_seconds():
    raw = os.environ.get('PREPUSH_STAMP_TTL', '').strip()
    if not raw:
        return STAMP_TTL_SEC
    try:
        return max(0, int(raw))
    except ValueError:
        return STAMP_TTL_SEC


def stamp_path(gdir, commit):
    return Path(gdir) / 'prepush-logs' / commit[:8] / 'pass-stamp.json'


def read_valid_stamp(gdir, commit, base, wf_sha, full=False, now=None, ttl_sec=None):
    """校验短时通过印记：必须精确匹配 commit/base/workflow_sha256、scope 覆盖且在有效 TTL 内。"""
    ttl = stamp_ttl_seconds() if ttl_sec is None else max(0, int(ttl_sec))
    if ttl <= 0 or not commit or not base or not wf_sha:
        return None
    p = stamp_path(gdir, commit)
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    if data.get('commit') != commit or data.get('base') != base or data.get('workflow_sha256') != wf_sha:
        return None
    scope = data.get('scope')
    if scope not in ('full', 'scoped'):
        return None
    if full and scope != 'full':
        return None
    passed_at = data.get('passed_at')
    if not isinstance(passed_at, (int, float)):
        return None
    cur = time.time() if now is None else float(now)
    age = cur - float(passed_at)
    if age < 0 or age > ttl:
        return None
    return data


def write_pass_stamp(gdir, commit, base, wf_sha, scope, step_count, now=None):
    """全部步骤 0 失败后落盘通过印记，供紧随其后的 pre-push 钩子在同基线短时内免重复跑。"""
    if not commit or not base or not wf_sha:
        return None
    p = stamp_path(gdir, commit)
    p.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        'commit': commit,
        'base': base,
        'scope': 'full' if scope == 'full' else 'scoped',
        'workflow_sha256': wf_sha,
        'step_count': int(step_count),
        'passed_at': float(time.time() if now is None else now),
    }
    p.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return p


def resolve_manual_base(commit, origin_ref='origin/main', git_fn=None):
    """手动模式基线解析：若 origin/main 是 commit 的严格祖先，则以 origin/main 为 base（与 git push 钩子完全同口径），否则回退 commit^。"""
    g = git if git_fn is None else git_fn
    origin_sha = g('rev-parse', '--verify', origin_ref, check=False)
    if origin_sha and origin_sha != commit:
        mb = g('merge-base', origin_sha, commit, check=False)
        if mb == origin_sha:
            return origin_sha
    return g('rev-parse', commit + '^', check=False)


def execute(steps, cwd, tmp, base, logs, label, games=None):
    """按顺序执行步骤（bash -e，与 CI 相同），失败后继续，返回失败列表。"""
    # 从 pre-push 钩子触发时（尤其在 worktree 里推送）环境带有 GIT_DIR / GIT_INDEX_FILE 等变量；
    # 若传给步骤，测试里 cwd 在临时目录的 git init / add 会误操作真实仓库，必须清掉。
    env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
    env.update(RUNNER_TEMP=str(tmp), PYTHONIOENCODING='utf-8')
    env.pop('PREPUSH_GAMES', None)
    if games:  # 布局/图片/图注检查只查这些专区（scripts/check_scope.py）；CI 不设置，仍全量
        env['PREPUSH_GAMES'] = ','.join(sorted(games))
    failures = []
    print(f'复现 {label}（{len(steps)} 个步骤），日志：{logs}')
    for i, step in enumerate(steps, 1):
        name = step.get('name') or f'步骤 {i}'
        step_env = dict(env)
        for k, v in (step.get('env') or {}).items():
            # 工作流里的 ${{ ... }} 只用于 BASE_SHA，这里替换为推送前的提交
            step_env[k] = base if '${{' in str(v) else str(v)
        print(f'[{i}/{len(steps)}] {name} ...', flush=True)
        t0 = time.time()
        r = subprocess.run([BASH, '-e', '-c', step['run']], cwd=cwd, env=step_env,
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        log = logs / f'{i:02d}.log'
        log.write_text(r.stdout + r.stderr, encoding='utf-8')
        if r.returncode:
            failures.append((name, log, r.stdout + r.stderr))
            print('  失败（退出码 %d，%.0f 秒）' % (r.returncode, time.time() - t0))
        else:
            print('  通过（%.0f 秒）' % (time.time() - t0))
    return failures


def norm(text):
    return re.sub(r'[^a-z0-9]+', '', text.lower())


def fast(game):
    """工作区快速自查：共享检查 + 名称/命令含 game 的 Rebuild 步骤；不建 worktree，含未提交改动。"""
    _, steps = workflow_spec('HEAD')
    key = norm(game) if game else ''
    picked = []
    for s_ in steps:
        name = s_.get('name') or ''
        shared = any(f.lower() in name.lower() for f in FAST_SHARED)
        mine = bool(key) and (key in norm(name) or key in norm(s_['run']))
        if shared or mine:
            picked.append(s_)
    if game and not any(key in norm((x.get('name') or '') + x['run']) for x in picked):
        print(f'没有步骤匹配 --game {game}；只跑共享检查。')
    gdir = Path(git('rev-parse', '--git-common-dir').strip())
    gdir = gdir if gdir.is_absolute() else ROOT / gdir
    logs = gdir / 'prepush-logs' / 'fast'
    shutil.rmtree(logs, ignore_errors=True)
    logs.mkdir(parents=True)
    tmp = Path(tempfile.mkdtemp(prefix='prepush-fast-'))
    base = git('rev-parse', 'origin/main', check=False) or git('rev-parse', 'HEAD')
    try:
        failures = execute(picked, ROOT, tmp, base, logs, '工作区快速自查' + (f'（{game}）' if game else ''))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if not failures:
        print(f'快速自查 {len(picked)} 个步骤全部通过。推送前仍须运行全量：python scripts/prepush_ci.py --commit HEAD')
        return 0
    print(f'\n快速自查 {len(failures)} 个步骤失败：')
    for name, log, _ in failures:
        print(f'  - {name}（{log}）')
    print('\n首个失败的末尾输出：')
    print('\n'.join(failures[0][2].splitlines()[-25:]))
    print('\n提示：--fast 只重建 --game 指定的专区，而 CI 会先重建全部专区再做共享检查；'
          '若报错的页面不属于本专区（已提交页面比其生成器旧），以全量预跑为准。')
    return 1


def _clean_env():
    return {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}


def _git_in(cwd, *args):
    return subprocess.run(['git', *args], cwd=cwd, capture_output=True, env=_clean_env(),
                          encoding='utf-8', errors='replace')


def acquire_tree(commit, gdir, tmp):
    """返回 (工作树路径, 释放函数)。

    优先复用常驻 worktree（<git目录>/prepush-wt/tree）：每次只把变化的文件切到目标提交，
    未变化的文件保持“已读过”的状态，省掉新建 worktree 时全站文件的冷读（约 60–70 秒，Windows 上尤其明显）。
    常驻树被占用（并发推送）、损坏或切换失败时，退回每次新建临时 worktree（旧行为，安全）。
    """
    base_dir = gdir / 'prepush-wt'
    lock = base_dir / 'lock'
    wt = base_dir / 'tree'
    base_dir.mkdir(parents=True, exist_ok=True)
    try:
        if lock.exists() and time.time() - lock.stat().st_mtime > 1800:
            lock.unlink()  # 超过 30 分钟视为上次异常退出遗留
        fd = os.open(str(lock), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.close(fd)
    except OSError:
        fd = None
    if fd is not None:
        def release_lock():
            try:
                lock.unlink()
            except OSError:
                pass
        ok = False
        try:
            if (wt / '.git').exists():
                ok = (_git_in(wt, 'checkout', '-q', '-f', '--detach', commit).returncode == 0
                      and _git_in(wt, 'clean', '-fdq').returncode == 0)
            if not ok:
                shutil.rmtree(wt, ignore_errors=True)
                subprocess.run(['git', 'worktree', 'prune'], cwd=ROOT, capture_output=True, env=_clean_env())
                ok = subprocess.run(['git', 'worktree', 'add', '-q', '--detach', str(wt), commit], cwd=ROOT,
                                    capture_output=True, env=_clean_env()).returncode == 0
        except OSError:
            ok = False
        if ok:
            print(f'使用常驻 worktree：{wt}')
            return wt, release_lock
        release_lock()
    print('常驻 worktree 不可用（被占用或失败），改用临时 worktree。')
    wt = tmp / 'tree'
    subprocess.run(['git', 'worktree', 'add', '--detach', str(wt), commit],
                   cwd=ROOT, check=True, capture_output=True, env=_clean_env())

    def release_tmp():
        subprocess.run(['git', 'worktree', 'remove', '--force', str(wt)],
                       cwd=ROOT, capture_output=True, env=_clean_env())
        shutil.rmtree(wt, ignore_errors=True)
        subprocess.run(['git', 'worktree', 'prune'], cwd=ROOT, capture_output=True, env=_clean_env())
    return wt, release_tmp


def _prune_stale_tmp_worktrees(max_age_sec=86400):
    """清理超过 max_age_sec（默认 24 小时）的残留 prepush-ci-* 临时目录与 worktree 记录。"""
    now = time.time()
    tmp_root = Path(tempfile.gettempdir())
    removed_any = False
    try:
        candidates = list(tmp_root.glob('prepush-ci-*'))
    except OSError:
        return
    for d in candidates:
        if not d.is_dir():
            continue
        try:
            if now - d.stat().st_mtime < max_age_sec:
                continue
        except OSError:
            continue
        wt = d / 'tree'
        if wt.exists():
            subprocess.run(['git', 'worktree', 'remove', '--force', str(wt)],
                           cwd=ROOT, capture_output=True, env=_clean_env())
        shutil.rmtree(d, ignore_errors=True)
        removed_any = True
    if removed_any:
        subprocess.run(['git', 'worktree', 'prune'], cwd=ROOT, capture_output=True, env=_clean_env())


def run_for(commit, base, full=False, from_hook=False, no_cache=False):
    gdir = Path(git('rev-parse', '--git-common-dir').strip())
    gdir = gdir if gdir.is_absolute() else ROOT / gdir
    wf_sha = workflow_digest(commit)
    if from_hook and not no_cache and base:
        cached = read_valid_stamp(gdir, commit, base, wf_sha, full=full)
        if cached is not None:
            age = int(max(0, time.time() - float(cached['passed_at'])))
            print(
                f'命中近期通过印记（{age} 秒前，{cached.get("scope")} {cached.get("step_count")} 步，'
                f'基线 {base[:8]} 未变），跳过钩子重复运行，允许推送。'
            )
            return 0

    paths, steps = workflow_spec(commit)
    changed = git('diff', '--name-only', base, commit, check=False).splitlines() if base else ['*']
    if paths:
        patterns = [glob_to_re(p) for p in paths]
        if not any(p.match(f) for f in changed for p in patterns):
            print('推送的改动未命中 validate-integrations 的触发路径，跳过本地复现。')
            return 0
    games = None
    ran_full = bool(full)
    if not full and git('diff', '--name-only', '--diff-filter=DR', base, commit, check=False).strip():
        changed = ['*']  # 有文件被删除/重命名：其他专区可能仍指向它，不缩范围
    if not full:
        def show(rev, path):
            r = subprocess.run(['git', 'show', f'{rev}:{path}'], cwd=ROOT, capture_output=True,
                               encoding='utf-8', errors='replace', env={k: v for k, v in os.environ.items() if not k.startswith('GIT_')})
            return r.stdout if r.returncode == 0 else None
        games_map = prepush_scope.effective_games(changed, lambda f: show(base, f), lambda f: show(commit, f))
        scoped = prepush_scope.expand_registry(changed, lambda f: show(base, f), lambda f: show(commit, f), games=games_map)
        all_step_count = len(steps)
        steps, note = prepush_scope.select_steps(scoped, steps, games=games_map)
        games = prepush_scope.touched_games(scoped, games=games_map)
        ran_full = (games is None and len(steps) == all_step_count)
        print(note)
    else:
        print('已指定 --full，全量运行。')

    # worktree 里 .git 是文件：日志放到共用 git 目录（git rev-parse --git-common-dir）
    logs = gdir / 'prepush-logs' / commit[:8]
    shutil.rmtree(logs, ignore_errors=True)
    logs.mkdir(parents=True)
    tmp = Path(tempfile.mkdtemp(prefix='prepush-ci-'))
    release = None
    try:
        wt, release = acquire_tree(commit, gdir, tmp)
        failures = execute(steps, wt, tmp, base, logs, commit[:8], games)
    finally:
        if release is not None:
            release()
        shutil.rmtree(tmp, ignore_errors=True)
        _prune_stale_tmp_worktrees()

    if not failures:
        if base:
            write_pass_stamp(gdir, commit, base, wf_sha, 'full' if ran_full else 'scoped', len(steps))
        print(f'全部 {len(steps)} 个步骤通过，允许推送。')
        return 0
    print(f'\n共 {len(failures)} 个步骤失败：')
    for name, log, _ in failures:
        print(f'  - {name}（{log}）')
    print('\n首个失败的末尾输出：')
    print('\n'.join(failures[0][2].splitlines()[-25:]))
    print('\n已阻止推送。修复后再推送；紧急情况可用 git push --no-verify 跳过。')
    return 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--from-hook', action='store_true', help='从 pre-push 钩子调用，读取 stdin 的推送引用')
    ap.add_argument('--commit', default='HEAD', help='手动模式下要复现的提交')
    ap.add_argument('--base', default='', help='手动模式下显式指定对比基线 SHA（默认自动对齐 origin/main 或 commit^）')
    ap.add_argument('--fast', action='store_true', help='在当前工作区只跑共享检查（含未提交改动），见文件头说明')
    ap.add_argument('--game', default='', help='与 --fast 合用：追加名称或命令含该关键词的 Rebuild 步骤')
    ap.add_argument('--full', action='store_true', help='不按改动范围选择步骤，强制运行全部步骤')
    ap.add_argument('--no-cache', action='store_true', help='忽略近期通过印记，强制重新执行')
    a = ap.parse_args()
    if a.fast:
        return fast(a.game)

    pushes = []
    if a.from_hook:
        for line in sys.stdin:
            parts = line.split()
            if len(parts) != 4:
                continue
            local_ref, local_sha, remote_ref, remote_sha = parts
            if local_sha == ZERO or remote_ref != 'refs/heads/main':
                continue  # 删除分支，或推送到非 main：工作流不会在此运行
            base = remote_sha if remote_sha != ZERO else git('rev-parse', local_sha + '^', check=False)
            pushes.append((local_sha, base))
    else:
        commit = git('rev-parse', a.commit)
        base = git('rev-parse', a.base) if a.base else resolve_manual_base(commit)
        pushes.append((commit, base))

    rc = 0
    for commit, base in pushes:
        rc |= run_for(commit, base, full=a.full, from_hook=a.from_hook, no_cache=a.no_cache)
    return rc


if __name__ == '__main__':
    sys.exit(main())

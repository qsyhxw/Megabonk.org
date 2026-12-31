#!/usr/bin/env python3
"""Notify-only site watch (SOP 05 §2.9.1). Stdlib only.

  python scripts/site_watch.py sentinel    --config config/sentinel.json         [--dry-run]
  python scripts/site_watch.py competitors --config config/competitor-watch.json [--dry-run]

Never edits the site. State lives in GitHub Issues (hidden marker block in the
newest issue per source), so the workflow only needs `issues: write`.
First run for a source records a baseline issue and closes it immediately.
Env: GITHUB_TOKEN, GITHUB_REPOSITORY (owner/repo). Without them, dry-run only.
"""
import argparse, base64, gzip, hashlib, html, json, os, re, sys, time
import urllib.error, urllib.parse, urllib.request, urllib.robotparser
import xml.etree.ElementTree as ET

UA = "site-watch/1.0 (+notify-only; fan site content freshness)"
API = "https://api.github.com"
TITLE_LIMIT = 240
BODY_LIMIT = 60000
KEY_RE = re.compile(r"<!-- site-watch-key (\S+) -->")
STATE_RE = re.compile(r"<!-- site-watch-state (\S+) -->")


def _compact_title(text, limit=TITLE_LIMIT):
    """Normalize whitespace and bound GitHub issue titles below GitHub's 256-char API limit."""
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(text) <= limit:
        return text
    return text[: max(1, limit - 1)].rstrip() + "…"


def _sentinel_title_hint(fp, prev, summary, rows, limit=80):
    if rows:
        return _compact_title(rows[0].get("title", ""), 60)
    if "values" in summary:
        ov = prev.get("summary", {}).get("values", {})
        changed = []
        for k, v in summary["values"].items():
            if ov.get(k) != v:
                val_str = _compact_title(
                    v if isinstance(v, str) else json.dumps(v, ensure_ascii=False, sort_keys=True),
                    50,
                )
                changed.append(f"{k}={val_str}")
        if changed:
            return _compact_title(", ".join(changed), limit)
    return _compact_title(fp, limit)


class WatchError(Exception):
    def __init__(self, message, status=None):
        super().__init__(message)
        self.status = status


_FETCH_CACHE = {}


def _cached_get(url, headers=None):
    if not headers and url in _FETCH_CACHE:
        return _FETCH_CACHE[url]
    data = http_get(url, headers=headers)
    if not headers:
        _FETCH_CACHE[url] = data
    return data


def _should_soft_fail(src, err):
    if src.get("soft_fail"):
        return True
    statuses = src.get("soft_fail_statuses") or []
    return bool(statuses and getattr(err, "status", None) in statuses)


def http_get(url, headers=None, tries=3):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=40) as r:
                data = r.read()
            if data[:2] == b"\x1f\x8b":
                data = gzip.decompress(data)
            if not data.strip():
                raise WatchError("empty response " + url)
            return data
        except (urllib.error.URLError, TimeoutError, WatchError) as e:
            last = e
            if isinstance(e, urllib.error.HTTPError) and e.code in (401, 403, 404):
                break
            if i + 1 < tries:
                wait = 5 * (i + 1)
                if isinstance(e, urllib.error.HTTPError) and e.code in (429, 503):
                    ra = (e.headers or {}).get("Retry-After", "").strip()
                    if ra.isdigit():
                        wait = min(max(int(ra), 5), 30)
                time.sleep(wait)
    status = last.code if isinstance(last, urllib.error.HTTPError) else getattr(last, "status", None)
    raise WatchError(f"fetch failed {url}: {last}", status=status)


def http_probe(url, headers=None, tries=3):
    """Fetch status, final URL, headers and body prefix. 2xx and 4xx are recorded as state; 5xx/network errors fail."""
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
            with urllib.request.urlopen(req, timeout=40) as r:
                data = r.read(65536)
                if data[:2] == b"\x1f\x8b":
                    data = gzip.decompress(data)
                return r.status, r.geturl(), dict(r.headers.items()), data
        except urllib.error.HTTPError as e:
            if 400 <= e.code < 500:
                data = e.read(8192)
                return e.code, e.geturl(), dict(e.headers.items()), data
            last = e
            time.sleep(5 * (i + 1))
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
            time.sleep(5 * (i + 1))
    raise WatchError(f"probe failed {url}: {last}")


# ---------- GitHub Issues as state + notification ----------

class Issues:
    def __init__(self, dry_run):
        self.repo = os.environ.get("GITHUB_REPOSITORY", "")
        self.token = os.environ.get("GITHUB_TOKEN", "")
        self.dry = dry_run or not (self.repo and self.token)
        self._cache = {}

    def _call(self, method, path, payload=None):
        req = urllib.request.Request(
            API + path, method=method,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Authorization": "Bearer " + self.token, "User-Agent": UA,
                     "Accept": "application/vnd.github+json",
                     "X-GitHub-Api-Version": "2022-11-28"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read() or b"null")

    def last_state(self, label, key):
        """Newest issue (open or closed) carrying this key's state block."""
        if not (self.repo and self.token):
            return None, None
        if label not in self._cache:
            states = {}
            lbl = urllib.parse.quote(label, safe="")
            for page in range(1, 11):
                items = self._call(
                    "GET",
                    f"/repos/{self.repo}/issues?labels={lbl}&state=all&sort=created&direction=desc&per_page=100&page={page}",
                )
                for it in items:
                    if "pull_request" in it:
                        continue
                    body = it.get("body") or ""
                    km, sm = KEY_RE.search(body), STATE_RE.search(body)
                    if km and sm and km.group(1) not in states:
                        states[km.group(1)] = (json.loads(base64.b64decode(sm.group(1))), it["html_url"])
                if len(items) < 100:
                    break
            self._cache[label] = states
        return self._cache[label].get(key, (None, None))

    def ensure_label(self, label, color):
        if self.dry:
            return
        try:
            self._call("POST", f"/repos/{self.repo}/labels", {"name": label, "color": color})
        except urllib.error.HTTPError as e:
            if e.code != 422:  # 422 = already exists
                raise

    def create(self, title, body, label, key, state, close=False):
        title = _compact_title(title, TITLE_LIMIT)
        blob = base64.b64encode(json.dumps(state, separators=(",", ":")).encode()).decode()
        tail = f"\n\n<!-- site-watch-key {key} -->\n<!-- site-watch-state {blob} -->\n"
        if len(body) + len(tail) > BODY_LIMIT:
            body = body[: BODY_LIMIT - len(tail) - 40] + "\n\n…（已截断）"
        body += tail
        if len(body) > 65000:
            raise WatchError(f"state for {key} too large for an issue body; narrow include/limit")
        if self.dry:
            print(f"--- DRY-RUN issue{' (closed baseline)' if close else ''}: {title}\n{body[:3000]}\n")
            return "(dry-run)"
        it = self._call("POST", f"/repos/{self.repo}/issues", {"title": title, "body": body, "labels": [label]})
        if close:
            self._call("PATCH", f"/repos/{self.repo}/issues/{it['number']}", {"state": "closed", "state_reason": "completed"})
        return it["html_url"]


def handoff(cfg, kind):
    site = cfg.get("site", "{站点}")
    return (f"\n### 处理方式\n把本 Issue 链接交给 `/{kind} {site}{' 事件' if kind == 'weihu' else ''} 材料:<本Issue链接>`；"
            "处理完在此写结果并关闭。本 Issue 只是通知，自动化不会修改页面。\n")


NOTICES = []  # (title, issue url, plain-text summary) of change Issues opened in this run


def note(title, url, lines):
    NOTICES.append((title, url, lines if isinstance(lines, str) else "\n".join(lines)))


def send_digest(cfg, mode, failures, dry, warnings=None):
    """Email one digest per run (SOP 05 §2.9.1: notify by Issue + email). Uses the Gmail secrets
    GMAIL_USERNAME / GMAIL_APP_PASSWORD / PATCH_ALERT_EMAIL; without them it only prints a warning."""
    warnings = warnings or []
    if not NOTICES and not failures:
        return
    site = cfg.get("site", os.environ.get("GITHUB_REPOSITORY", "site"))
    kind = "版本哨兵" if mode == "sentinel" else "同行监控"
    subject = f"[{site}] {kind}：{len(NOTICES)} 条更新" + (f"，{len(failures)} 个来源失败" if failures else "")
    parts = [f"{site} 的{kind}本次发现 {len(NOTICES)} 条更新" + (f"，另有 {len(failures)} 个来源抓取失败。" if failures else "。"), ""]
    for i, (title, url, text) in enumerate(NOTICES, 1):
        parts += [f"{i}. {title}", f"   Issue：{url}", text, ""]
    if failures:
        parts += ["抓取失败的来源（页面未改动，请看运行日志）："] + [f"- {f}" for f in failures] + [""]
    if warnings:
        parts += ["可选辅助源抓取告警（已软降级，未中断任务）："] + [f"- {w}" for w in warnings] + [""]
    run = os.environ.get("GITHUB_RUN_ID")
    if run:
        parts.append(f"运行记录：{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{run}")
    cmd = "/weihu" if mode == "sentinel" else "/buquan"
    parts += ["", f"处理方式：把 Issue 链接交给 `{cmd} {site}{' 事件' if mode == 'sentinel' else ''} 材料:<Issue链接>`。", "此邮件由 GitHub Actions 自动发送。"]
    body = "\n".join(parts) + "\n"
    if dry:
        print(f"--- DRY-RUN email: {subject}\n{body}")
        return
    need = ("GMAIL_USERNAME", "GMAIL_APP_PASSWORD", "PATCH_ALERT_EMAIL")
    if not all(os.environ.get(k, "").strip() for k in need):
        print("::warning::Gmail secrets missing; change Issues were opened but no email was sent")
        return
    import smtplib, ssl
    from email.message import EmailMessage
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, os.environ["GMAIL_USERNAME"].strip(), os.environ["PATCH_ALERT_EMAIL"].strip()
    msg.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=ssl.create_default_context(), timeout=30) as smtp:
        smtp.login(os.environ["GMAIL_USERNAME"].strip(), os.environ["GMAIL_APP_PASSWORD"].replace(" ", ""))
        smtp.send_message(msg)
    print(f"Digest email sent to {msg['To']}.")


# ---------- version sentinel ----------

def get_path(obj, dotted):
    for part in dotted.split("."):
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]
    return obj


def keep_matching(src, rows):
    """Optional `title_match` regex drops sales/soundtrack posts; an empty match set is not a failure."""
    if src.get("title_match"):
        rows = [r for r in rows if re.search(src["title_match"], r["title"], re.I)]
    if not rows:
        return "(none)", {"ids": []}, []
    return rows[0]["id"], {"ids": [r["id"] for r in rows]}, rows


def _page_diag(raw_text):
    """Compact page diagnostic snippet (length + <title> or text preview) for failed extractions."""
    tm = re.search(r"<title[^>]*>(.*?)</title>", raw_text, re.I | re.S)
    if tm:
        title = re.sub(r"\s+", " ", html.unescape(tm.group(1))).strip()[:80]
        if title:
            return f"[len={len(raw_text)} title={title!r}]"
    preview = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw_text[:4000]))).strip()[:80]
    return f"[len={len(raw_text)} preview={preview!r}]"


def _cache_bust_url(url):
    p = urllib.parse.urlsplit(url)
    q = urllib.parse.parse_qsl(p.query, keep_blank_values=True)
    q.append(("_cb", str(int(time.time() * 1000))))
    return urllib.parse.urlunsplit((p.scheme, p.netloc, p.path, urllib.parse.urlencode(q), p.fragment))


_VERSION_RE = re.compile(r"^\d+(?:\.\d+)+$")


def _parse_version_tuple(val):
    if isinstance(val, str) and _VERSION_RE.match(val.strip()):
        return tuple(int(p) for p in val.strip().split("."))
    return None


def _is_monotonic_rollback(src, prev, summary):
    """Return reason if any configured monotonic_fields regressed below the last recorded value."""
    fields = src.get("monotonic_fields") or []
    if not fields or "values" not in summary:
        return None
    ov = prev.get("summary", {}).get("values", {})
    nv = summary["values"]
    for f in fields:
        old_val, new_val = ov.get(f), nv.get(f)
        if old_val is None or new_val is None:
            continue
        if (isinstance(old_val, (int, float)) and isinstance(new_val, (int, float))
                and not isinstance(old_val, bool) and not isinstance(new_val, bool)):
            if new_val < old_val:
                return f"{f} regressed ({old_val} -> {new_val})"
        elif isinstance(old_val, str) and isinstance(new_val, str):
            old_ver, new_ver = _parse_version_tuple(old_val), _parse_version_tuple(new_val)
            if old_ver is not None and new_ver is not None:
                if new_ver < old_ver:
                    return f"{f} regressed ({old_val} -> {new_val})"
            elif new_val < old_val:
                return f"{f} regressed ({old_val} -> {new_val})"
    return None


def _parse_rss_rows(raw, limit):
    root = ET.fromstring(raw)
    rows = []
    for it in root.iter():
        if it.tag.split("}")[-1] not in ("item", "entry"):
            continue
        get = lambda n: next((c for c in it if c.tag.split("}")[-1] == n), None)
        link = get("link")
        href = (link.get("href") or link.text) if link is not None else ""
        gid = get("guid") if get("guid") is not None else get("id")
        title = get("title")
        rows.append({"id": (gid.text if gid is not None else href) or "",
                     "title": (title.text if title is not None else "").strip(), "url": href or ""})
    rows = [r for r in rows if r["id"]][:limit]
    if not rows:
        raise WatchError("rss returned no items")
    return rows


def _parse_html_feed_rows(fb, limit):
    raw_text = _cached_get(fb["url"]).decode("utf-8", "replace")
    scope = raw_text
    if fb.get("section"):
        m = re.search(fb["section"], scope, re.S)
        if not m:
            raise WatchError(f"fallback_html section not found {_page_diag(raw_text)}")
        scope = m.group(1) if m.groups() else m.group(0)
    rows, seen = [], set()
    for href, raw_title in re.findall(fb["link_pattern"], scope, re.S):
        url = urllib.parse.urljoin(fb["url"], html.unescape(href).strip())
        if not url or url in seen:
            continue
        seen.add(url)
        title = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", raw_title))).strip()
        rows.append({"id": url, "title": title, "url": url})
        if len(rows) >= limit:
            break
    if not rows:
        raise WatchError(f"fallback_html returned no items {_page_diag(raw_text)}")
    return rows


def snapshot(src):
    """Return (fingerprint, summary dict, items list) for one source."""
    t = src["type"]
    if t == "steam_news":
        url = ("https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/?appid="
               f"{int(src['appid'])}&count={int(src.get('count', 10))}&maxlength=300"
               f"&feeds={src.get('feeds', 'steam_community_announcements')}")
        items = json.loads(http_get(url))["appnews"]["newsitems"]
        items = [i for i in items if int(i.get("appid", src["appid"])) == int(src["appid"])]
        if not items:
            raise WatchError("steam_news returned no items")
        rows = [{"id": str(i["gid"]), "title": i["title"], "url": i["url"],
                 "date": time.strftime("%Y-%m-%d", time.gmtime(i["date"]))} for i in items]
        return keep_matching(src, rows)
    if t == "steam_achievements":
        appid = int(src["appid"])
        url = ("https://api.steampowered.com/ISteamUserStats/"
               f"GetGlobalAchievementPercentagesForApp/v2/?gameid={appid}")
        data = json.loads(http_get(url))
        items = (data.get("achievementpercentages") or {}).get("achievements")
        if not isinstance(items, list):
            raise WatchError("steam_achievements missing achievements list")
        names = sorted({
            str(i.get("name", "")).strip()
            for i in items
            if isinstance(i, dict) and str(i.get("name", "")).strip()
        })
        min_count = int(src.get("min_count", 1))
        if len(names) < min_count:
            raise WatchError(f"steam_achievements returned too few items ({len(names)} < {min_count})")
        h12 = hashlib.sha256("\n".join(names).encode()).hexdigest()[:12]
        return f"{len(names)}:{h12}", {"count": len(names), "names": names}, []
    if t == "json":
        url = _cache_bust_url(src["url"]) if src.get("cache_bust") else src["url"]
        hdrs = {"Cache-Control": "no-cache", "Pragma": "no-cache"} if src.get("cache_bust") else None
        data = json.loads(http_get(url, headers=hdrs))
        vals = {f: get_path(data, f) for f in src["fields"]}
        if any(v in (None, "") for v in vals.values()):
            raise WatchError(f"json field empty: {vals}")
        return json.dumps(vals, sort_keys=True), {"values": vals}, []
    if t == "rss":
        limit = int(src.get("count", 15))
        try:
            rows = _parse_rss_rows(http_get(src["url"]), limit)
        except (WatchError, ET.ParseError) as rss_err:
            fb = src.get("fallback_html")
            if not fb:
                raise
            print(f"::warning::{src.get('id', src['url'])}: RSS failed ({rss_err}); falling back to {fb['url']}",
                  file=sys.stderr)
            rows = _parse_html_feed_rows(fb, limit)
        return keep_matching(src, rows)
    if t == "page_hash":
        tries = max(1, int(src.get("extract_tries", 3)))
        min_chars = int(src.get("min_chars", 200))
        last_err = None
        for attempt in range(tries):
            if attempt == 0 and not src.get("cache_bust"):
                raw_bytes = _cached_get(src["url"])
            else:
                raw_bytes = http_get(src["url"])
                if not src.get("cache_bust"):
                    _FETCH_CACHE[src["url"]] = raw_bytes
            raw_text = raw_bytes.decode("utf-8", "replace")
            text = raw_text
            if src.get("extract"):
                m = re.search(src["extract"], text, re.S)
                if not m:
                    last_err = f"extract pattern not found (page layout changed?) {_page_diag(raw_text)}"
                    if attempt + 1 < tries:
                        time.sleep(5 * (attempt + 1))
                        continue
                    raise WatchError(last_err)
                text = m.group(1) if m.groups() else m.group(0)
            text = re.sub(r"\s+", " ", text).strip()
            readable = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text))).strip()
            hash_target = readable if src.get("hash_mode") == "text" else text
            if len(hash_target) < min_chars:
                last_err = f"extracted text too short ({len(hash_target)} chars) {_page_diag(raw_text)}"
                if attempt + 1 < tries:
                    time.sleep(5 * (attempt + 1))
                    continue
                raise WatchError(last_err)
            return hashlib.sha256(hash_target.encode()).hexdigest()[:16], {"chars": len(hash_target), "head": readable[:600]}, []
        raise WatchError(last_err or "page_hash failed")
    if t == "host_status":
        status, final_url, hdrs, raw = http_probe(src["url"])
        h = {k.lower(): v.strip() for k, v in hdrs.items()}
        csp = h.get("content-security-policy", "")
        fa = next((p.strip() for p in csp.split(";") if p.strip().lower().startswith("frame-ancestors")), "")
        p = urllib.parse.urlsplit(final_url)
        clean_url = f"{p.scheme}://{p.netloc}{p.path or '/'}"
        title, assets_fp = "", ""
        if status == 200 and "html" in h.get("content-type", "").lower():
            body = raw.decode("utf-8", "replace")
            tm = re.search(r"<title[^>]*>(.*?)</title>", body, re.I | re.S)
            if tm:
                title = re.sub(r"\s+", " ", html.unescape(tm.group(1))).strip()[:120]
            refs = sorted(set(re.findall(r'<script[^>]+src=["\']([^"\']+)["\']', body, re.I)))
            if refs:
                assets_fp = hashlib.sha256("\n".join(refs).encode()).hexdigest()[:12]
        vals = {
            "status": status,
            "final_url": clean_url,
            "platform_error": h.get("x-vercel-error", ""),
            "x_frame_options": h.get("x-frame-options", "").lower(),
            "frame_ancestors": fa,
            "title": title,
            "assets": assets_fp,
        }
        h_fp = hashlib.sha256(json.dumps(vals, sort_keys=True).encode()).hexdigest()[:10]
        fp = f"HTTP {status}" + (f" {vals['platform_error']}" if vals["platform_error"] else "") + f" ({h_fp})"
        return fp, {"values": vals}, []
    raise WatchError("unknown source type " + t)


def run_sentinel(cfg, issues):
    _FETCH_CACHE.clear()
    label = cfg.get("label", "auto-sentinel")
    issues.ensure_label(label, "d93f0b")
    failures, warnings = [], []
    for src in cfg["sources"]:
        key = f"sentinel:{src['id']}"
        try:
            fp, summary, rows = snapshot(src)
            prev, prev_url = issues.last_state(label, key)
            state = {"fp": fp, "summary": summary, "at": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())}
            if prev is None:
                url = issues.create(f"[哨兵基线] {src['id']} 已记录", f"首次记录基线：`{fp}`，之后有变化才会通知。",
                                    label, key, state, close=True)
                print(f"{src['id']}: baseline {url}")
                continue
            if prev.get("fp") == fp:
                print(f"{src['id']}: unchanged")
                continue
            rollback = _is_monotonic_rollback(src, prev, summary)
            if rollback:
                print(f"{src['id']}: stale rollback ignored ({rollback})")
                continue
            body = [f"**来源**：{src.get('name', src['id'])}（{src['type']}）  ", f"**检测时间**：{state['at']}  ",
                    f"**上次记录**：{prev.get('at')} {prev_url or ''}", "", "### 变化"]
            if rows:
                old = set(prev.get("summary", {}).get("ids", []))
                new_rows = [r for r in rows if r["id"] not in old] or rows[:1]
                body += [f"- {r.get('date', '')} [{r['title']}]({r['url']})" for r in new_rows]
            elif "names" in summary:
                old_names = set(prev.get("summary", {}).get("names", []))
                new_names = set(summary["names"])
                added = sorted(new_names - old_names)
                removed = sorted(old_names - new_names)
                old_n = prev.get("summary", {}).get("count", len(old_names))
                new_n = summary.get("count", len(new_names))
                body.append(f"- 成就数量：`{old_n}` → `{new_n}`（指纹 `{prev.get('fp')}` → `{fp}`）")
                if added:
                    tail = f" …（共 {len(added)} 项）" if len(added) > 30 else ""
                    body.append("- 新增成就 API 名：" + ", ".join(f"`{x}`" for x in added[:30]) + tail)
                if removed:
                    tail = f" …（共 {len(removed)} 项）" if len(removed) > 30 else ""
                    body.append("- 移除成就 API 名：" + ", ".join(f"`{x}`" for x in removed[:30]) + tail)
            elif "values" in summary:
                ov = prev.get("summary", {}).get("values", {})
                body += [f"- `{k}`: `{ov.get(k)}` → `{v}`" for k, v in summary["values"].items() if ov.get(k) != v]
            else:
                body.append(f"- 页面内容指纹 `{prev['fp']}` → `{fp}`（{summary['chars']} 字符）。开头：{summary['head'][:600]}")
            if src.get("note"):
                body += ["", f"> {src['note']}"]
            body += ["", "### 可能受影响的页面"]
            body += [f"- {p}" for p in src.get("affected", [])] or ["- （配置未列出，处理时从生成源依赖查找）"]
            body += ["", "### 建议处理分类（处理时勾选）", "- [ ] 数值直接修改（生成源/data 中的字段）",
                     "- [ ] 需要人工判断（推荐、Tier、路线、机制解释）", "- [ ] 可能需要新建页面（进 01 题库评估）",
                     "- [ ] 无需改动（说明原因）", handoff(cfg, "weihu")]
            title_hint = _sentinel_title_hint(fp, prev, summary, rows)
            url = issues.create(f"[哨兵] {src['id']} 有更新：{title_hint}", "\n".join(body), label, key, state)
            changes = body[body.index("### 变化") + 1: body.index("### 可能受影响的页面") - 1]
            note(f"{src.get('name', src['id'])} 有更新", url,
                 "\n".join(f"   {x}" for x in changes if x.strip() and not x.startswith(">")) + "\n   可能受影响：" + ("；".join(src.get("affected", [])) or "见 Issue"))
            print(f"{src['id']}: CHANGED -> {url}")
        except Exception as e:  # one bad source must not hide others
            if _should_soft_fail(src, e):
                warnings.append(f"{src['id']}: {e}")
                print(f"::warning::{src['id']}: SOFT-FAILED {e}", file=sys.stderr)
            else:
                failures.append(f"{src['id']}: {e}")
                print(f"{src['id']}: FAILED {e}", file=sys.stderr)
    return failures, warnings


# ---------- competitor watch ----------

def sitemap_urls(url, limit, depth=0):
    root = ET.fromstring(http_get(url))
    tag = root.tag.split("}")[-1]
    out = {}
    for node in root:
        loc = next((c.text.strip() for c in node if c.tag.split("}")[-1] == "loc" and c.text), None)
        mod = next((c.text.strip() for c in node if c.tag.split("}")[-1] == "lastmod" and c.text), "")
        if not loc:
            continue
        if tag == "sitemapindex":
            if depth < 2:
                out.update(sitemap_urls(loc, limit - len(out), depth + 1))
        else:
            out[loc] = mod
        if len(out) >= limit:
            break
    return out


def allowed(url):
    p = urllib.parse.urlsplit(url)
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.parse(http_get(f"{p.scheme}://{p.netloc}/robots.txt", tries=1).decode("utf-8", "replace").splitlines())
    except WatchError:
        return True  # no robots.txt
    return rp.can_fetch(UA, url) and rp.can_fetch("*", url)


def h4(s):
    return hashlib.sha1(s.encode()).digest()[:4]


def pack(urls):
    return base64.b64encode(b"".join(h4(u) + h4(u + "|" + m) for u, m in sorted(urls.items()))).decode()


def unpack(blob):
    raw = base64.b64decode(blob or "")
    return {raw[i:i + 4]: raw[i + 4:i + 8] for i in range(0, len(raw), 8)}


def slug_tokens(url):
    path = urllib.parse.urlsplit(url).path.strip("/").split("/")
    return {t for t in re.split(r"[-_/.]+", path[-1] if path else "") if len(t) > 2}


def _normalize_exclude_prefixes(cfg, comp):
    raw = list(cfg.get("exclude_prefixes") or []) + list(comp.get("exclude_prefixes") or [])
    out, seen = [], set()
    for p in raw:
        p = str(p or "").strip()
        if not p:
            continue
        if not p.startswith("/"):
            p = "/" + p
        key = p.lower()
        if key not in seen:
            seen.add(key)
            out.append(p)
    return out


def is_excluded_url(url, prefixes=None, exclude_re=None):
    """Return True if url matches any configured directory prefix or exclude regex."""
    path = (urllib.parse.urlsplit(url).path or "/").lower()
    for pref in (prefixes or ()):
        lp = pref.lower()
        if lp.endswith("/"):
            stem = lp.rstrip("/")
            if path == stem or path.startswith(lp):
                return True
        elif path == lp or path.startswith(lp + "/"):
            return True
    if exclude_re and exclude_re.search(url):
        return True
    return False


def _competitor_filter_fp(comp, prefixes):
    spec = {
        "include": comp.get("include") or "",
        "exclude": comp.get("exclude") or "",
        "exclude_prefixes": sorted(p.lower() for p in prefixes),
    }
    if not any(spec.values()):
        return ""
    return hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest()[:8]


def run_competitors(cfg, issues):
    label = cfg.get("label", "competitor-watch")
    issues.ensure_label(label, "5319e7")
    limit = int(cfg.get("max_urls_per_site", 4000))
    own = {}
    if cfg.get("own_sitemap"):
        own = sitemap_urls(cfg["own_sitemap"], 20000)
    failures, warnings = [], []
    for comp in cfg["competitors"]:
        key = f"competitor:{comp['name']}"
        try:
            if not allowed(comp["sitemap"]):
                raise WatchError("robots.txt disallows the sitemap; remove this competitor")
            raw_urls = sitemap_urls(comp["sitemap"], limit)
            raw_total = len(raw_urls)
            urls = dict(raw_urls)
            if comp.get("include"):
                urls = {u: m for u, m in urls.items() if re.search(comp["include"], u)}
            ex_prefixes = _normalize_exclude_prefixes(cfg, comp)
            ex_re = re.compile(comp["exclude"], re.I) if comp.get("exclude") else None
            if ex_prefixes or ex_re:
                urls = {u: m for u, m in urls.items() if not is_excluded_url(u, ex_prefixes, ex_re)}
            if not urls:
                raise WatchError("sitemap yielded 0 URLs after filtering")
            prev, prev_url = issues.last_state(label, key)
            filter_fp = _competitor_filter_fp(comp, ex_prefixes)
            state = {"n": len(urls), "raw_n": raw_total, "packed": pack(urls), "at": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())}
            if filter_fp:
                state["filter_fp"] = filter_fp
            if prev is None:
                url = issues.create(f"[同行基线] {comp['name']} 已记录 {len(urls)} 个 URL",
                                    "首次记录基线，之后每周对比新增/更新 URL。", label, key, state, close=True)
                print(f"{comp['name']}: baseline {url}")
                continue
            old = unpack(prev.get("packed"))
            prev_raw = prev.get("raw_n") or prev.get("n")
            if prev_raw and raw_total < prev_raw * 0.5:
                raise WatchError(f"URL count dropped {prev_raw} -> {raw_total}; treating as fetch problem")
            added = [u for u in urls if h4(u) not in old]
            updated = [u for u in urls if h4(u) in old and old[h4(u)] != h4(u + "|" + urls[u])]
            if not added and not updated:
                if prev.get("filter_fp", "") != filter_fp or prev.get("n") != len(urls):
                    quiet_body = (
                        f"已启用/调整同行路径过滤规则（过滤前 {raw_total} 条，过滤后保留 {len(urls)} 条，本次无核心攻略新增或更新），"
                        f"已静默刷新基线且不发送告警。\n\n上次记录：{prev.get('at')}（{prev_url or ''}）"
                    )
                    url = issues.create(
                        f"[同行基线刷新] {comp['name']}：过滤规则更新后保留 {len(urls)}/{raw_total} 个 URL（已静默更新）",
                        quiet_body, label, key, state, close=True)
                    print(f"{comp['name']}: filter baseline refreshed ({len(urls)}/{raw_total}) -> {url}")
                else:
                    print(f"{comp['name']}: unchanged")
                continue
            own_tok = [(u, slug_tokens(u)) for u in own]

            def cover(u):
                tok = slug_tokens(u)
                best = max(own_tok, key=lambda x: len(tok & x[1]), default=(None, set()))
                return f"相近：{best[0]}" if best[0] and len(tok & best[1]) >= max(1, len(tok) // 2) else "**未找到相近URL**"

            body = [f"**同行**：{comp['name']}  ", f"**对比**：{prev.get('at')} → {state['at']}（{prev_url or ''}）"]
            if ex_prefixes or ex_re:
                filtered_out = raw_total - len(urls)
                body.append(f"**过滤统计**：原始 {raw_total} → 保留 {len(urls)}（已过滤 {filtered_out} 条非核心路径）  ")
            if comp.get("note"):
                body += ["", f"> ⚠️ {comp['note']}"]
            body += ["", f"### 新增 URL（{len(added)}）"]
            body += [f"- {u} — {cover(u)}" for u in sorted(added)[:150]]
            body += ["", f"### lastmod 有变化（{len(updated)}，只列前 50）"]
            body += [f"- {u}" for u in sorted(updated)[:50]]
            body += ["", "> 同行有页面不等于玩家有需求；只作为选题线索，按 01 题库与第 3 步评估，不复制内容。",
                     handoff(cfg, "buquan")]
            url = issues.create(f"[同行] {comp['name']}：新增 {len(added)} / 更新 {len(updated)}",
                                "\n".join(body), label, key, state)
            digest_lines = []
            if comp.get("note"):
                digest_lines.append(f"   ⚠️ {comp['note']}")
            digest_lines += [f"   - {u}" for u in sorted(added)[:10]]
            if len(added) > 10:
                digest_lines.append("   …")
            note(f"同行 {comp['name']}：新增 {len(added)} / 更新 {len(updated)}", url, digest_lines)
            print(f"{comp['name']}: CHANGED -> {url}")
        except Exception as e:
            if _should_soft_fail(comp, e):
                warnings.append(f"{comp['name']}: {e}")
                print(f"::warning::{comp['name']}: SOFT-FAILED {e}", file=sys.stderr)
            else:
                failures.append(f"{comp['name']}: {e}")
                print(f"{comp['name']}: FAILED {e}", file=sys.stderr)
    return failures, warnings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["sentinel", "competitors"])
    ap.add_argument("--config", required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    with open(a.config, encoding="utf-8") as f:
        cfg = json.load(f)
    issues = Issues(a.dry_run)
    failures, warnings = (run_sentinel if a.mode == "sentinel" else run_competitors)(cfg, issues)
    try:
        send_digest(cfg, a.mode, failures, a.dry_run, warnings=warnings)
    except Exception as e:  # email trouble must not hide the Issues already opened
        print(f"::warning::digest email failed: {e}", file=sys.stderr)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            if failures:
                f.write("Failures:\n- " + "\n- ".join(failures) + "\n")
            if warnings:
                f.write("Soft-fail warnings:\n- " + "\n- ".join(warnings) + "\n")
            if not failures and not warnings:
                f.write("All sources checked.\n")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()

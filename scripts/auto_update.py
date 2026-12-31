#!/usr/bin/env python3
"""Fetch new posts, rebuild the reader, and reply on X.

Run from a clone of this repo, on the owner's machine (cron is fine). The
default is a dry run: it prints what would be added and the reply text, and
it does not write the site, commit, or post.

  python3 scripts/auto_update.py
  python3 scripts/auto_update.py --series silver-and-mud
  python3 scripts/auto_update.py --apply
  python3 scripts/auto_update.py --apply --post --yes
  python3 scripts/auto_update.py --apply --include 1234567890 --series harrydraconias-malfoid-comics
  python3 scripts/auto_update.py --series dapacemdomines-malfoid-comics

--apply commits and fast-forwards origin/master. It aborts if that push would
not be a fast-forward. --post sends one reply per new entry. Without --yes it
asks y/N for each reply. Credentials come from the environment or .env.
Article bodies are never stored. Cliff Cosmic's Malfoid Comics is never fetched.
Karla's Malfoid Comics (@KarlaBoban97) is fetched with the other comic series.
The Aurondarklord article "Auron, you monster!" (post 2129999511313645689)
is excluded. A fetch of that post or that exact title is logged as
"skipped: excluded" and is not added.
DaPacemDomine's Malfoid Comics (@da_pacem) is fetched with the other series.
An original post with images qualifies when its text matches
"The Nth #malfoid Deathly Hallows post", including "very 1st". That post is
the next Deathly Hallows part. The reply line for it is "All parts:".
Cliff Cosmic's Malfoid Comics (@CliffC27812) is not fetched.
Karla's Malfoid Comics (@KarlaBoban97) is fetched with the other comic
series. An original post with her own images is the next Comic N. Post
text is not stored. The reply line for it is "All parts:".
StarAI's Draconia/Potter Comics (@StarAIStarAI) is fetched with the other
series. An original post with two or more images qualifies when its text
contains #Malfoid and matches "Draconia/Potter Comic", "Draconia and Potter
Comic", "Issue NNN (Part", or "New Pages". A single image is an illustration
and is skipped. The reply line for it is "All parts:".
"""
import argparse
import hashlib
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import qualify
import update
import xapi

log = logging.getLogger('malfoid.auto_update')

MARK = '_auto_existing'
GIT_PUSH = ['push', 'origin', 'master']
PENDING_NAME = os.path.join('.cache', 'pending-replies.json')


def configure_logging():
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(message)s')


def git_env():
    env = os.environ.copy()
    env['GIT_TERMINAL_PROMPT'] = '0'
    env['GIT_EDITOR'] = 'true'
    env['GIT_SEQUENCE_EDITOR'] = 'true'
    return env


def run_git(args, check=True):
    """Run git in the repo. A push is never forced."""
    if not args or args[0] == 'git':
        raise SystemExit('internal git argv must not include the git binary')
    if args[0] == 'push' and any(flag in args for flag in ('--force', '-f', '--force-with-lease')):
        raise SystemExit('Refusing to force-push.')
    proc = subprocess.run(
        ['git'] + list(args), cwd=update.ROOT, env=git_env(),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if check and proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or '').strip()
        raise SystemExit('git %s failed (%s). %s' % (args[0], proc.returncode, detail))
    return proc


def forbidden_path(path):
    name = os.path.basename(path)
    if name == '.env' or (name.startswith('.env.') and name != '.env.example'):
        return True
    if name.endswith('.resp.json') or name.endswith('.resp.txt'):
        return True
    lowered = path.replace('\\', '/')
    if lowered.startswith('.cache/') or '/.cache/' in lowered:
        return True
    if 'auto-update-responses' in lowered:
        return True
    return False


def unexpected_status():
    """Porcelain lines that are not the gitignored credential file."""
    proc = run_git(['status', '--porcelain'])
    lines = []
    for line in proc.stdout.splitlines():
        path = line[3:].strip() if len(line) > 3 else line
        if path in ('.env', '.env.example') or path.startswith('.env'):
            continue
        lines.append(line)
    return lines


def require_clean():
    lines = unexpected_status()
    if lines:
        raise SystemExit(
            'Working tree is not clean, so --apply will not run.\n' + '\n'.join(lines))


def require_ff_base():
    run_git(['fetch', 'origin', 'master'])
    proc = run_git(['merge', '--ff-only', 'origin/master'], check=False)
    if proc.returncode != 0:
        raise SystemExit(
            'Local master cannot fast-forward to origin/master. '
            'Aborting without merging or force-pushing.')


def restore_worktree():
    """Return tracked and untracked site files to HEAD. Keeps .env and .cache."""
    log.error('Restoring the worktree to HEAD. The update was not committed.')
    run_git(['reset', '--hard', 'HEAD'])
    run_git(['clean', '-fd', '-e', '.env', '-e', '.cache', '-e', '.env.example'])


def push_fast_forward():
    run_git(['fetch', 'origin', 'master'])
    ancestor = run_git(['merge-base', '--is-ancestor', 'origin/master', 'HEAD'], check=False)
    if ancestor.returncode != 0:
        rebase = run_git(['rebase', 'origin/master'], check=False)
        if rebase.returncode != 0:
            run_git(['rebase', '--abort'], check=False)
            raise SystemExit(
                'Rebase onto origin/master failed. Aborting. Not force-pushing.')
    pushed = run_git(GIT_PUSH, check=False)
    if pushed.returncode != 0:
        detail = (pushed.stderr or pushed.stdout or '').strip()
        raise SystemExit(
            'git push origin master was rejected (not a fast-forward). '
            'Not force-pushing. %s' % detail)


def head_sha():
    proc = run_git(['rev-parse', 'HEAD'])
    sha = proc.stdout.strip().lower()
    if not sha:
        raise SystemExit('git rev-parse HEAD returned nothing.')
    return sha


def pending_path():
    return os.path.join(update.ROOT, PENDING_NAME)


def load_pending():
    path = pending_path()
    if not os.path.isfile(path):
        return []
    try:
        with open(path, encoding='utf-8') as handle:
            payload = json.load(handle)
    except ValueError:
        raise SystemExit('Could not read .cache/pending-replies.json')
    replies = payload.get('replies') if isinstance(payload, dict) else None
    if not isinstance(replies, list):
        raise SystemExit('.cache/pending-replies.json has no replies list.')
    return replies


def save_pending(replies):
    path = pending_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not replies:
        if os.path.isfile(path):
            os.remove(path)
        return
    with open(path, 'w', encoding='utf-8') as handle:
        json.dump({'replies': replies}, handle, ensure_ascii=False, indent=1)
        handle.write('\n')


def select_series(data, slugs):
    by_id = {}
    for series in data.get('series') or []:
        if update.removed_series_reason(series):
            raise SystemExit(
                "Refusing to fetch. chapters.json still contains a removed series "
                "(%s)." % series.get('id'))
        by_id[series['id']] = series
    if not slugs:
        return list(data.get('series') or [])
    chosen = []
    for slug in slugs:
        series = by_id.get(slug)
        if series is None:
            raise SystemExit('Unknown series id %s.' % slug)
        chosen.append(series)
    return chosen


def series_view(series, include_ids):
    """Copy whose skipped/excluded lists forget posts named by --include."""
    if not include_ids:
        return series
    view = dict(series)
    view['chapters'] = series.get('chapters') or []
    for bucket in ('skipped', 'excluded'):
        box = dict(series.get(bucket) or {})
        for raw in include_ids:
            if update.is_owner_excluded(post_id=raw):
                continue
            box.pop(str(raw), None)
        view[bucket] = box
    return view


def release_includes(series, include_ids, rows):
    """Drop --include ids from skipped so ingest can add them."""
    ids = {str(raw) for raw in include_ids}
    for decision, post, _media in rows:
        if decision.post_id in ids or decision.raw_id in ids or str(post.get('id')) in ids:
            ids.add(decision.post_id)
            ids.add(decision.raw_id)
            ids.update(update.edit_ids_of(post))
    for bucket in ('skipped', 'excluded'):
        box = series.get(bucket)
        if not isinstance(box, dict):
            continue
        for raw in ids:
            if update.is_owner_excluded(post_id=raw):
                continue
            box.pop(raw, None)


def classify_pages(series, pages, include_ids):
    view = series_view(series, include_ids)
    author_id = str((series.get('author') or {}).get('id') or '')
    rows = []
    for post, media in qualify.iter_posts(pages):
        if update.post_is_removed(post):
            log.warning('Ignoring a post from a removed author. It will not be stored.')
            continue
        got = str(post.get('author_id') or '')
        if got and author_id and got != author_id:
            log.warning('Ignoring post %s from author %s while updating %s.',
                        post.get('id'), got, series.get('id'))
            continue
        decision = qualify.classify_post(view, post, media)
        decision = qualify.force_include(decision, include_ids)
        named = str(post.get('id')) in include_ids or decision.post_id in include_ids
        if named and decision.action == 'skip' and not decision.withhold:
            log.warning(
                '--include %s stays skipped [%s]. That post is not a chapter under the current rules.',
                decision.post_id, decision.reason)
        rows.append((decision, post, media))
    return rows


def keep_ids(rows):
    wanted = set()
    for decision, post, _media in rows:
        if decision.withhold:
            continue
        wanted.add(decision.post_id)
        wanted.add(decision.raw_id)
        wanted.add(str(post.get('id')))
    return wanted


def filter_pages(pages, wanted):
    kept = []
    for page in pages or []:
        if not isinstance(page, dict):
            continue
        data = []
        for post in page.get('data') or []:
            if not isinstance(post, dict) or not post.get('id'):
                continue
            latest = update.latest_edit_id(post)
            if str(post.get('id')) in wanted or latest in wanted:
                update.redact_article_body(post)
                data.append(post)
        if not data:
            continue
        obj = {'data': data}
        includes = page.get('includes')
        if includes:
            obj['includes'] = includes
        qualify.redact_page(obj)
        kept.append(obj)
    return kept


def reply_template(data, series):
    """Same line as reply_text, with <sha8> standing in for the commit."""
    return '%s: %s?v=<sha8>' % (qualify.reply_word(series), qualify.series_index_url(data, series))


def log_rows(data, series, rows):
    adds = updates = skips = uncertain = 0
    for decision, _post, _media in rows:
        if decision.action == 'add':
            adds += 1
            log.info('  add %s %s', decision.post_id, decision.label)
        elif decision.action == 'update':
            updates += 1
            log.info('  update %s (%s)', decision.post_id, decision.reason)
        elif decision.action == 'uncertain':
            uncertain += 1
            log.warning(
                '  uncertain %s [%s] %s — pass --include %s to add it',
                decision.post_id, decision.reason, decision.label, decision.post_id)
        elif decision.action == 'skip':
            skips += 1
            if decision.reason == qualify.STARGATE_REASON:
                log.info('  skipped: %s (%s)', qualify.STARGATE_REASON, decision.post_id)
            elif decision.reason == 'excluded':
                log.info('  skipped: excluded (%s)', decision.post_id)
            else:
                log.info('  skip %s [%s]', decision.post_id, decision.reason)
    log.info('[%s] %d to add, %d edits, %d skipped, %d uncertain.',
             series['id'], adds, updates, skips, uncertain)
    for decision, _post, _media in rows:
        if decision.action == 'add':
            log.info('  reply to %s: %s', decision.post_id, reply_template(data, series))
    return adds, uncertain


def log_outstanding(series, seen_ids):
    for pid, why in (series.get('skipped') or {}).items():
        if why == qualify.UNCERTAIN_REASON and str(pid) not in seen_ids:
            log.warning(
                '[%s] still uncertain %s — pass --include %s to add it',
                series['id'], pid, pid)


def mark_existing(data):
    for series in data.get('series') or []:
        for chapter in series.get('chapters') or []:
            chapter[MARK] = True


def collect_new(data):
    found = []
    for series in data.get('series') or []:
        for chapter in series.get('chapters') or []:
            existed = chapter.pop(MARK, None)
            if chapter.get('needs_review'):
                raise SystemExit(
                    'Refusing to save %s: a chapter was marked needs_review.' % series.get('id'))
            if not existed:
                found.append((series, chapter))
    return found


def assert_no_article_body(data):
    blob = json.dumps(data)
    if '"plain_text"' in blob or '"preview_text"' in blob:
        raise SystemExit('Refusing to save article plain_text or preview_text.')


def meaningful(data):
    copy = json.loads(json.dumps(data))
    copy.pop('updated', None)
    copy.pop(MARK, None)
    for series in copy.get('series') or []:
        series.pop('updated', None)
        for chapter in series.get('chapters') or []:
            chapter.pop(MARK, None)
    return json.dumps(copy, sort_keys=True)


def sidecar_digest(data):
    digest = hashlib.sha256()
    for series in data.get('series') or []:
        path = update.sidecar_path(series)
        digest.update(path.encode('utf-8'))
        if os.path.isfile(path):
            with open(path, 'rb') as handle:
                digest.update(handle.read())
    return digest.hexdigest()


def remember_withheld(series, rows):
    count = 0
    for decision, post, _media in rows:
        if not decision.withhold:
            continue
        # A Stargate crossover is not recorded and does not move newest_post_id.
        # Recording it would change chapters.json and rebuild the site.
        if decision.reason in (qualify.STARGATE_REASON, 'excluded'):
            continue
        seen = update.known_post_ids(series)
        if decision.post_id in seen:
            update.touch_newest(series, post.get('id'), decision.post_id)
            continue
        update.remember_skipped(series, seen, decision.post_id, decision.reason or qualify.UNCERTAIN_REASON)
        for eid in update.edit_ids_of(post):
            if eid != decision.post_id:
                update.remember_skipped(series, seen, eid, 'earlier edit')
        if update.ingest_mode(series) == 'comic':
            update.cache_post(series, decision.post_id, post, {})
        update.touch_newest(series, post.get('id'), decision.post_id)
        count += 1
    return count


def commit_message(new_entries, withheld_count):
    lines = ['Update stories']
    if new_entries:
        for series, chapter in new_entries:
            title = chapter.get('title') or (chapter.get('post_ids') or ['post'])[0]
            lines.append('%s: %s.' % (series.get('title') or series.get('id'), title))
    elif withheld_count:
        lines.append('Record posts that are not new chapters.')
    else:
        lines.append('Note new posts.')
    return '\n'.join(lines) + '\n'


def commit_changes(message):
    run_git(['add', '-A'])
    proc = run_git(['diff', '--cached', '--name-only'])
    names = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    bad = [name for name in names if forbidden_path(name)]
    if bad:
        run_git(['reset', 'HEAD', '--'] + bad, check=False)
        raise SystemExit('Refusing to commit %s.' % ', '.join(bad))
    if not names:
        return False
    run_git(['commit', '-m', message])
    return True


def replies_for(data, new_entries, sha):
    replies = []
    for series, chapter in new_entries:
        post_id = str((chapter.get('post_ids') or [''])[0])
        if not post_id.isdigit():
            raise SystemExit('New entry on %s has no post id.' % series.get('id'))
        replies.append({
            'series_id': series['id'],
            'post_id': post_id,
            'text': qualify.reply_text(data, series, sha),
        })
    return replies


def series_by_id(data):
    return {series['id']: series for series in data.get('series') or []}


def valid_reply(data, item):
    series = series_by_id(data).get(item.get('series_id') or '')
    text = item.get('text') or ''
    post_id = str(item.get('post_id') or '')
    if series is None or not post_id.isdigit():
        return False
    if not text.startswith(qualify.reply_word(series) + ': '):
        return False
    if qualify.series_url_marker(data, series) not in text:
        return False
    if 'plain_text' in text or 'preview_text' in text:
        return False
    return True


def merge_replies(existing, fresh):
    by_post = {}
    for item in existing or []:
        by_post[str(item.get('post_id'))] = item
    for item in fresh or []:
        by_post[str(item.get('post_id'))] = item
    return [by_post[key] for key in by_post if key]


def live_page(data, series, chapter):
    root = qualify.series_index_url(data, series)
    if series.get('kind') in ('extracted', 'comic'):
        pos = update.story_positions(series)
        label = update.entry_label(series, chapter, pos)
        slug = update.entry_slug(series, chapter, label)
        return root + slug + '/'
    return root


def wait_for_pages(targets, timeout, fetch, sleep):
    pending = list(targets)
    deadline = time.time() + timeout
    while pending and time.time() < deadline:
        still = []
        for url, post_id in pending:
            try:
                body, status = fetch(url)
            except Exception as exc:
                log.warning('Pages check failed for %s (%s).', url, exc)
                still.append((url, post_id))
                continue
            if status == 200 and post_id in (body or ''):
                log.info('GitHub Pages is serving %s at %s', post_id, url)
            else:
                still.append((url, post_id))
        pending = still
        if pending and time.time() < deadline:
            sleep(min(10, max(0, deadline - time.time())))
    return pending


def http_get(url):
    import requests
    response = requests.get(
        url, timeout=30,
        headers={'Cache-Control': 'no-cache', 'User-Agent': xapi.USER_AGENT},
        params={'v': str(time.time())})
    return response.text, response.status_code


def default_confirm(post_id, text):
    sys.stderr.write('Post this reply to %s?\n%s\n[y/N] ' % (post_id, text))
    sys.stderr.flush()
    answer = sys.stdin.readline()
    return answer.strip().lower() in ('y', 'yes')


def send_replies(client, data, replies, yes, confirmer):
    unsent = []
    failed = False
    if not replies:
        log.info('No replies to post.')
        return unsent, failed
    if not client.can_post():
        raise SystemExit(
            'Refusing to post. Set OAuth 1.0a user keys or X_USER_ACCESS_TOKEN '
            '(tweet.read, tweet.write, users.read). X_BEARER_TOKEN cannot post.')
    for item in replies:
        post_id = str(item.get('post_id') or '')
        if not valid_reply(data, item):
            log.error('Refusing to post a reply that is not a series index line (%s).', post_id)
            unsent.append(item)
            failed = True
            continue
        series = series_by_id(data)[item['series_id']]
        marker = qualify.series_url_marker(data, series)
        try:
            if client.already_replied(post_id, marker):
                log.info('Skip reply to %s; this series URL was already replied.', post_id)
                continue
        except xapi.XAPIError as exc:
            log.error('Could not check existing replies to %s (%s). Not posting it.', post_id, exc)
            unsent.append(item)
            failed = True
            continue
        if not yes and not confirmer(post_id, item['text']):
            log.info('Not posting a reply to %s.', post_id)
            unsent.append(item)
            continue
        try:
            new_id = client.post_reply(post_id, item['text'])
        except xapi.XAPIError as exc:
            log.error('Reply to %s failed (%s).', post_id, exc)
            unsent.append(item)
            failed = True
            continue
        log.info('Posted https://x.com/i/status/%s in reply to %s', new_id, post_id)
    return unsent, failed


def gather_pages(client, selected, include_ids):
    pages = {}
    by_author = {str((series.get('author') or {}).get('id')): series for series in selected}
    for series in selected:
        author = series.get('author') or {}
        log.info(
            'Fetching @%s posts newer than %s (%s).',
            author.get('username'), series.get('newest_post_id'), series.get('source_query') or series['id'])
        try:
            pages[series['id']] = client.fetch_user_posts(series)
        except xapi.XAPIError as exc:
            raise SystemExit(str(exc))
    if not include_ids:
        return pages
    found = set()
    for series in selected:
        for post, _media in qualify.iter_posts(pages[series['id']]):
            found.add(str(post.get('id')))
            found.add(update.latest_edit_id(post))
    missing = [str(raw) for raw in include_ids if str(raw) not in found]
    if not missing:
        return pages
    try:
        extra = client.fetch_tweets_by_ids(missing)
    except xapi.XAPIError as exc:
        raise SystemExit(str(exc))
    for post, _media in qualify.iter_posts([extra]):
        author = str(post.get('author_id') or '')
        series = by_author.get(author)
        if series is None:
            if update.post_is_removed(post):
                raise SystemExit("Refusing --include %s. That author is not fetched." % post.get('id'))
            raise SystemExit(
                '--include %s is from author %s, which is outside this run.' % (post.get('id'), author or 'unknown'))
        pages[series['id']].append({
            'data': [post],
            'includes': extra.get('includes') or {},
        })
        found.add(str(post.get('id')))
        found.add(update.latest_edit_id(post))
    still = [raw for raw in missing if raw not in found]
    if still:
        raise SystemExit('Could not fetch --include %s.' % ', '.join(still))
    return pages


def apply_plan(data, selected, page_map, plans, updated, include_ids):
    """Ingest, rebuild, commit, and fast-forward push. Returns (new entries, sha or '')."""
    require_clean()
    require_ff_base()
    snapshot = meaningful(data)
    side_before = sidecar_digest(data)
    mark_existing(data)
    kept_pages = []
    media = False
    withheld = 0
    for series in selected:
        rows = plans[series['id']]
        release_includes(series, include_ids, rows)
        wanted = keep_ids(rows)
        kept_pages.extend(filter_pages(page_map[series['id']], wanted))
        if wanted and series.get('kind') in ('extracted', 'comic'):
            media = True
    committed = False
    try:
        if kept_pages:
            tmp = tempfile.mkdtemp(prefix='malfoid-auto-')
            try:
                path = os.path.join(tmp, 'posts.json')
                with open(path, 'w', encoding='utf-8') as handle:
                    for page in kept_pages:
                        json.dump(page, handle, ensure_ascii=False)
                        handle.write('\n')
                blob = open(path, encoding='utf-8').read()
                if '"plain_text"' in blob or '"preview_text"' in blob:
                    raise SystemExit('Refusing to ingest a response that still has an article body.')
                update.ingest(data, [path])
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        for series in selected:
            withheld += remember_withheld(series, plans[series['id']])
        new_entries = collect_new(data)
        assert_no_article_body(data)
        for series, chapter in new_entries:
            if chapter.get('needs_review') or chapter.get('arc') == 'new':
                raise SystemExit(
                    'Refusing to save %s in arc %s.' % (chapter.get('post_ids'), chapter.get('arc')))
        changed = meaningful(data) != snapshot
        if changed:
            data['updated'] = updated
            update.save(data)
        if media:
            update.fetch_media(data)
        side_changed = sidecar_digest(data) != side_before
        if changed or side_changed:
            update.build(data)
        if not unexpected_status():
            log.info('No file changes to commit.')
            return new_entries, ''
        message = commit_message(new_entries, withheld)
        if not commit_changes(message):
            log.info('No file changes to commit.')
            return new_entries, ''
        committed = True
        push_fast_forward()
        return new_entries, head_sha()
    except BaseException:
        if not committed:
            restore_worktree()
        raise


def parse_args(argv):
    parser = argparse.ArgumentParser(
        description='Fetch new Malfoid posts, rebuild the site, and reply on X. '
                    'The default is a dry run.')
    parser.add_argument('--apply', action='store_true',
                        help='ingest, rebuild, commit, and fast-forward push origin/master')
    parser.add_argument('--post', action='store_true',
                        help='post one reply per new entry (and any unsent replies from .cache)')
    parser.add_argument('--yes', action='store_true',
                        help='post every reply without an interactive y/N prompt')
    parser.add_argument('--series', action='append', default=[], metavar='SLUG',
                        help='limit the run to this series id; repeat for more than one')
    parser.add_argument('--include', action='append', default=[], metavar='POST_ID',
                        help='add a withheld post (an uncertain comic, or a BoringBattlecry Stargate crossover)')
    parser.add_argument('--wait', action='store_true',
                        help='after a push, poll GitHub Pages until each new post id is served')
    parser.add_argument('--wait-timeout', type=int, default=180, metavar='SECONDS')
    parser.add_argument('--updated', help='value for chapters.json "updated" (default: today, UTC)')
    args = parser.parse_args(argv)
    bad = [raw for raw in args.include if not str(raw).isdigit()]
    if bad:
        parser.error('--include needs numeric post ids, not %s' % ', '.join(bad))
    if args.wait_timeout < 0:
        parser.error('--wait-timeout must be >= 0')
    args.include = [str(raw) for raw in args.include]
    return args


def run(argv=None, client=None, confirmer=None, isatty=None, page_fetch=None, sleeper=None):
    configure_logging()
    args = parse_args(argv)
    os.chdir(update.ROOT)
    if args.post and not args.yes:
        tty = sys.stdin.isatty() if isatty is None else isatty
        if not tty:
            log.error('Refusing to post without --yes when stdin is not a terminal.')
            return 2
    if confirmer is None:
        confirmer = default_confirm
    if page_fetch is None:
        page_fetch = http_get
    if sleeper is None:
        sleeper = time.sleep
    data = update.load()
    if 'series' not in data:
        log.error('chapters.json has no series list.')
        return 1
    try:
        selected = select_series(data, args.series)
    except SystemExit as exc:
        log.error('%s', exc)
        return 1
    if client is None:
        try:
            client = xapi.XClient.from_env()
        except xapi.XAPIError as exc:
            log.error('%s', exc)
            return 1
    try:
        page_map = gather_pages(client, selected, set(args.include))
    except SystemExit as exc:
        log.error('%s', exc)
        return 1
    plans = {}
    total_add = 0
    for series in selected:
        log.info('[%s] %s', series['id'], series.get('title') or '')
        rows = classify_pages(series, page_map[series['id']], set(args.include))
        plans[series['id']] = rows
        adds, _uncertain = log_rows(data, series, rows)
        total_add += adds
        seen = {decision.post_id for decision, _post, _media in rows}
        seen.update(decision.raw_id for decision, _post, _media in rows)
        log_outstanding(series, seen)
    if args.apply:
        log.info('Applying.')
    else:
        log.info('Dry run. No site files will be written and no commit will be made.')
    new_entries = []
    sha = ''
    if args.apply:
        updated = args.updated or datetime.now(timezone.utc).strftime('%Y-%m-%d')
        try:
            new_entries, sha = apply_plan(data, selected, page_map, plans, updated, set(args.include))
        except SystemExit as exc:
            log.error('%s', exc)
            return 1
        if sha:
            log.info('Pushed origin/master %s', sha)
            for item in replies_for(data, new_entries, sha):
                log.info('reply to %s: %s', item['post_id'], item['text'])
        if args.wait and sha and new_entries:
            targets = []
            for series, chapter in new_entries:
                url = live_page(data, series, chapter)
                targets.append((url, str(chapter['post_ids'][0])))
            pending_pages = wait_for_pages(targets, args.wait_timeout, page_fetch, sleeper)
            if pending_pages:
                log.error(
                    'GitHub Pages did not serve %s within %ss.',
                    ', '.join(post_id for _url, post_id in pending_pages), args.wait_timeout)
                if args.post:
                    queued = merge_replies(load_pending(), replies_for(data, new_entries, sha))
                    save_pending([item for item in queued if valid_reply(data, item)])
                    log.error('Replies were not posted. Re-run with --post --yes when Pages is up.')
                return 1
    else:
        if total_add:
            log.info('Re-run with --apply to commit and push. <sha8> is the last 8 characters of that commit.')
        else:
            log.info('Nothing new to add.')
        if args.post and total_add:
            log.info('Those reply lines are not sent from a dry run. Pass --apply --post.')
    try:
        stored = [item for item in load_pending() if valid_reply(data, item)]
    except SystemExit as exc:
        log.error('%s', exc)
        return 1
    if args.series:
        allowed = {series['id'] for series in selected}
        pending = [item for item in stored if item.get('series_id') in allowed]
        held = [item for item in stored if item.get('series_id') not in allowed]
    else:
        pending = stored
        held = []
    fresh = replies_for(data, new_entries, sha) if sha else []
    queued = merge_replies(pending, fresh)
    if args.apply and not args.post and fresh:
        save_pending(merge_replies(load_pending(), fresh))
        log.info('Saved %d unsent reply line(s) in .cache/pending-replies.json. Post them with --post --yes.',
                 len(fresh))
    if not args.post:
        return 0
    if not queued:
        log.info('No replies waiting to be posted.')
        return 0
    # A dry run that only has a pending file may post. An apply that failed
    # returned above. Posting a brand-new reply still requires the sha from
    # this run; pending lines already contain their sha.
    try:
        unsent, failed = send_replies(client, data, queued, args.yes, confirmer)
    except SystemExit as exc:
        log.error('%s', exc)
        return 1
    except xapi.XAPIError as exc:
        log.error('%s', exc)
        return 1
    save_pending(held + unsent)
    if failed:
        log.error('%d reply(s) were not posted. They stay in .cache/pending-replies.json.', len(unsent))
        return 1
    return 0


def main(argv=None):
    try:
        return run(argv)
    except SystemExit as exc:
        if isinstance(exc.code, int):
            return exc.code
        if exc.code:
            log.error('%s', exc.code)
        return 1
    except xapi.XAPIError as exc:
        log.error('%s', exc)
        return 1


if __name__ == '__main__':
    sys.exit(main())

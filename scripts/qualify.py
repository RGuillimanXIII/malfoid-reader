#!/usr/bin/env python3
"""Decide which posts an unattended update may hand to update.py.

The predicates here call the classifiers in update.py. They do not write
chapters.json, sidecars, or pages. Comic posts that update.py would turn
into the next chapter from "has panels" alone are withheld when that
placement would be a guess: follower-count art, a standalone illustration,
or a single panel whose caption is not a year label.
"""
import os
import re
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import update

# Stored on skipped when a comic post was not placed. --include clears it.
UNCERTAIN_REASON = 'uncertain classification'
FOLLOWER_REASON = 'follower-count art'
ILLUSTRATION_REASON = 'standalone non-story illustration'
# BoringBattlecry only. Logged as "skipped: Stargate crossover".
# --include still adds that one post. The article body is not read.
STARGATE_REASON = 'Stargate crossover'
BORINGBATTLECRY_SERIES_ID = 'boringbattlecrys-malfoid-stories'

# One list. Case-insensitive. Atlantis is not in it: a myth title is not a
# crossover. Atlantis counts only beside one of these names, or as SGA /
# "Stargate Atlantis" (the word Stargate is already in the list).
STARGATE_CROSSOVER_RE = re.compile(
    r'(?i)(?:'
    r'\bstargate\b'
    r'|\bsg[\s\-]?1\b'
    r'|\bsgc\b'
    r'|\bsga\b'
    r"|\bgoa'?uld\b"
    r'|\bjaffa\b'
    r'|\basgard\b'
    r"|\btok'?ra\b"
    r')'
)

# A number or a milestone verb has to sit with the word. "followers of
# Voldemort" in a caption is not follower-count art.
FOLLOWER_ART_RE = re.compile(
    r'(?i)(?:'
    r'\b\d[\d,.]*(?:\s*[km])?\s+followers?\b'
    r'|'
    r'\bfollower\s*(?:count|goal|milestone)s?\b'
    r'|'
    r'\b(?:hit|reached|passed|passing|celebrate|celebrating|thanks|thank\s+you)\b'
    r'.{0,48}\bfollowers?\b'
    r'|'
    r'\bfollowers?\b.{0,48}\b(?:hit|reached|passed|milestone|goal)\b'
    r')'
)
ART_WORD_RE = re.compile(
    r'(?i)\b(?:illustrations?|sketch(?:es)?|doodles?|fan\s*art|fanart|portraits?|'
    r'artworks?|drawings?|speedpaints?|commissions?|wips?)\b'
)

ARTICLE_TWEET_FIELDS = (
    'created_at,author_id,conversation_id,referenced_tweets,note_tweet,'
    'attachments,article,text,entities,edit_history_tweet_ids'
)
ARTICLE_EXPANSIONS = 'attachments.media_keys,article.cover_media'
ARTICLE_MEDIA_FIELDS = 'type,url,preview_image_url,alt_text,width,height,media_key'

LETTER_TWEET_FIELDS = (
    'created_at,author_id,conversation_id,referenced_tweets,note_tweet,'
    'attachments,entities,edit_history_tweet_ids,text'
)
LETTER_EXPANSIONS = 'attachments.media_keys,referenced_tweets.id'
LETTER_MEDIA_FIELDS = (
    'type,url,preview_image_url,alt_text,width,height,variants,duration_ms,media_key'
)

COMIC_TWEET_FIELDS = (
    'created_at,author_id,conversation_id,referenced_tweets,attachments,'
    'entities,edit_history_tweet_ids,text'
)
COMIC_EXPANSIONS = 'attachments.media_keys'
COMIC_MEDIA_FIELDS = 'type,url,alt_text,width,height,media_key'

# One lookup for --include, when the series is not known yet.
UNION_TWEET_FIELDS = (
    'created_at,author_id,conversation_id,referenced_tweets,note_tweet,'
    'attachments,article,text,entities,edit_history_tweet_ids'
)
UNION_EXPANSIONS = 'attachments.media_keys,article.cover_media,referenced_tweets.id'
UNION_MEDIA_FIELDS = LETTER_MEDIA_FIELDS

ARTICLE_MODES = ('article', 'fic', 'story', 'prefix')
PART_MODES = ('letter', 'year', 'comic')
REPLY_PREFIX = {
    'article': 'Story index',
    'fic': 'Story index',
    'story': 'Story index',
    'prefix': 'Story index',
    'letter': 'All parts',
    'year': 'All parts',
    'comic': 'All parts',
}


class Decision(object):
    """How one post should be treated. withhold means update.py must not see it."""

    def __init__(self, action, post_id, reason='', label='', withhold=False, raw_id=None):
        self.action = action
        self.post_id = str(post_id)
        self.reason = reason or ''
        self.label = label or ''
        self.withhold = bool(withhold)
        self.raw_id = str(raw_id or post_id)

    def __repr__(self):
        return 'Decision(%s, %s, %r)' % (self.action, self.post_id, self.reason)


def field_params(series):
    """Query params that match the README field list for this series."""
    mode = update.ingest_mode(series)
    if mode in ('letter', 'year'):
        return {
            'tweet.fields': LETTER_TWEET_FIELDS,
            'expansions': LETTER_EXPANSIONS,
            'media.fields': LETTER_MEDIA_FIELDS,
        }
    if mode == 'comic':
        # Snippet pages can be a short video. The other comics are still photos.
        media_fields = LETTER_MEDIA_FIELDS if update.comic_snippets(series) else COMIC_MEDIA_FIELDS
        return {
            'tweet.fields': COMIC_TWEET_FIELDS,
            'expansions': COMIC_EXPANSIONS,
            'media.fields': media_fields,
        }
    return {
        'tweet.fields': ARTICLE_TWEET_FIELDS,
        'expansions': ARTICLE_EXPANSIONS,
        'media.fields': ARTICLE_MEDIA_FIELDS,
    }


def union_field_params():
    return {
        'tweet.fields': UNION_TWEET_FIELDS,
        'expansions': UNION_EXPANSIONS,
        'media.fields': UNION_MEDIA_FIELDS,
    }


def redact_page(page):
    """Drop article bodies before a response is logged, stored, or ingested.

    A Stargate hint in the title, preview, or cover is kept as a boolean on
    the post. The preview text itself is still removed.
    """
    if not isinstance(page, dict):
        return page
    media = update.media_by_key(page)
    for post in page.get('data') or []:
        if isinstance(post, dict) and is_stargate_crossover(crossover_hint_text(post, media)):
            post['_stargate_crossover'] = True
        update.redact_article_body(post)
    includes = page.get('includes') or {}
    if isinstance(includes, dict):
        for key in ('articles', 'article'):
            arts = includes.get(key)
            if isinstance(arts, dict):
                arts = [arts]
            for art in arts or []:
                if isinstance(art, dict):
                    art.pop('plain_text', None)
                    art.pop('preview_text', None)
    return page


def reply_word(series):
    mode = update.ingest_mode(series)
    word = REPLY_PREFIX.get(mode)
    if not word:
        raise ValueError('no reply label for ingest %s' % mode)
    return word


def series_index_url(data, series):
    return update.site_root(data.get('site')) + update.series_dir(series) + '/'


def reply_text(data, series, sha):
    """Exact reply. sha8 is the last 8 characters of the master SHA."""
    digest = str(sha).strip().lower()
    if not re.fullmatch(r'[0-9a-f]+', digest) or len(digest) < 8:
        raise ValueError('master SHA is required to build a reply')
    url = series_index_url(data, series) + '?v=' + digest[-8:]
    return '%s: %s' % (reply_word(series), url)


def series_url_marker(data, series):
    """Path fragment that identifies this series index inside a reply."""
    root = update.site_root(data.get('site')).rstrip('/')
    path = root.split('://', 1)[-1]
    return path + '/' + update.series_dir(series) + '/'


def art_label_only(caption):
    """True when the caption is empty or only art-credit words and hashtags."""
    if not (caption or '').strip():
        return True
    stripped = ART_WORD_RE.sub(' ', caption)
    stripped = re.sub(r'[#@][A-Za-z0-9_]+', ' ', stripped)
    stripped = re.sub(r'[^A-Za-z0-9]+', '', stripped)
    return stripped == ''


def follower_art(post, caption):
    blob = '%s\n%s' % (caption or '', update.full_text(post) or '')
    return FOLLOWER_ART_RE.search(blob) is not None


def panel_count(series, post, media_map):
    return len(update.comic_media_from_post(series, post, media_map or {}, '0'))


def _ids(post):
    latest = update.latest_edit_id(post)
    raw = str(post.get('id') or latest)
    edits = set(update.edit_ids_of(post))
    edits.add(latest)
    edits.add(raw)
    return raw, latest, edits


def _known_decision(series, post):
    raw, latest, edits = _ids(post)
    chapter_ids = set()
    for ch in series.get('chapters') or []:
        for pid in ch.get('post_ids') or []:
            chapter_ids.add(str(pid))
    skipped = set((series.get('skipped') or {}))
    excluded = set((series.get('excluded') or {}))
    if edits & chapter_ids:
        if latest not in chapter_ids:
            return Decision('update', latest, 'later edit of a listed post', raw_id=raw)
        return Decision('known', latest, 'already listed', raw_id=raw)
    if edits & (skipped | excluded):
        return Decision('known', latest, 'already skipped or excluded', raw_id=raw)
    return None


def _skip(latest, reason, raw, withhold=False):
    return Decision('skip', latest, reason or 'not a chapter', withhold=withhold, raw_id=raw)


def _add(latest, label, raw):
    return Decision('add', latest, '', label or '', raw_id=raw)


def classify_headed_comic(series, post, media_map):
    """A numbered part is 'The Nth #malfoid <name> post', including 'very 1st'.

    Quotes of the previous part are added. Replies, reposts, posts with no
    images, and posts that do not match a heading are skipped. A different
    post that repeats a part number is skipped. One panel is enough. This
    does not guess a next chapter from 'has images' alone.
    """
    raw, latest, edits = _ids(post)
    refs = update.ref_map(post)
    listed = [int(pid) for ch in series.get('chapters') or []
              for pid in ch.get('post_ids') or [] if str(pid).isdigit()]
    floor = min(listed) if listed else 0
    if floor and latest.isdigit() and int(latest) < floor:
        return _skip(latest, 'not part of the listed comics', raw)
    if 'retweeted' in refs:
        return _skip(latest, 'repost', raw)
    if 'replied_to' in refs:
        return _skip(latest, 'reply', raw)
    match = update.match_comic_part_heading(update.full_text(post), series)
    if match is None:
        return _skip(latest, 'not part of the listed comics', raw)
    arc, part, name = match
    if panel_count(series, post, media_map) <= 0:
        return _skip(latest, 'not a comic page', raw)
    existing = update.find_comic_part(series, arc, part)
    if existing:
        old = str((existing.get('post_ids') or [''])[0])
        if old not in edits:
            return _skip(latest, 'duplicate part %s' % part, raw)
    return _add(latest, update.comic_headed_title(name, part), raw)


def classify_snippet_comic(series, post, media_map):
    """An original #malfoid or #maldoid post with an image or a video.

    Replies, reposts, and quotes are skipped. One image is enough. The typo
    #maldoid counts. This does not guess a year or a numbered part.
    """
    raw, latest, _edits = _ids(post)
    refs = update.ref_map(post)
    if 'retweeted' in refs:
        return _skip(latest, 'repost', raw)
    if 'replied_to' in refs:
        return _skip(latest, 'reply', raw)
    if 'quoted' in refs:
        return _skip(latest, 'quote post', raw)
    if not update.snippet_tagged(update.full_text(post)):
        return _skip(latest, 'not a malfoid comic', raw)
    if panel_count(series, post, media_map) <= 0:
        return _skip(latest, 'not a comic page', raw)
    caption = update.comic_caption(update.full_text(post))
    return _add(latest, update.snippet_title(caption) or 'untitled', raw)


def classify_starai_comic(series, post, media_map):
    """An original #Malfoid post with two or more images and an issue label.

    The text has to match Draconia/Potter Comic, Draconia and Potter Comic,
    Issue NNN (Part, New Pages, or Cover Page of Issue. A single image is an
    illustration. Replies and reposts are skipped. A quote is kept only when
    the text still matches. A different post that repeats a part number is
    skipped.
    """
    raw, latest, edits = _ids(post)
    refs = update.ref_map(post)
    if 'retweeted' in refs:
        return _skip(latest, 'repost', raw)
    if 'replied_to' in refs:
        return _skip(latest, 'reply', raw)
    photos = panel_count(series, post, media_map)
    if photos <= 0:
        return _skip(latest, 'not a comic page', raw)
    if photos < 2:
        return _skip(latest, 'single-image illustration', raw)
    match = update.match_comic_part_heading(update.full_text(post), series)
    if match is None:
        return _skip(latest, 'not part of the listed comics', raw)
    arc, part, name = match
    existing = update.find_comic_part(series, arc, part)
    if existing:
        old = str((existing.get('post_ids') or [''])[0])
        if old not in edits:
            return _skip(latest, 'duplicate part %s' % part, raw)
    listed = [int(pid) for ch in series.get('chapters') or []
              for pid in ch.get('post_ids') or [] if str(pid).isdigit()]
    floor = min(listed) if listed else 0
    if floor and latest.isdigit() and int(latest) < floor:
        return _skip(latest, 'not part of the listed comics', raw)
    return _add(latest, update.comic_headed_title(name, part), raw)


def classify_numbered_comic(series, post, media_map):
    """An original post with her own images is the next Comic N.

    Replies, reposts, a leading @, a sorting-quiz screenshot, and posts with
    no images of their own are skipped. A quote is kept when it has images
    of its own. Post text is not used as the page title.
    """
    raw, latest, _edits = _ids(post)
    why = update.karla_skip_reason(post)
    if why:
        return _skip(latest, why, raw)
    if panel_count(series, post, media_map) <= 0:
        return _skip(latest, 'not a comic page', raw)
    n = update.next_numbered_comic(series)
    return _add(latest, 'Comic %d' % n, raw)


def classify_comic(series, post, media_map):
    """Year/part pages and multi-panel originals are added.

    A snippet series uses the #malfoid tag. StarAI uses issue labels.
    A series with part headings uses those headings instead.
    A numbered series is Comic N, oldest first, with no caption stored.
    """
    if update.comic_snippets(series):
        return classify_snippet_comic(series, post, media_map)
    if update.comic_numbered(series):
        return classify_numbered_comic(series, post, media_map)
    if update.starai_series(series):
        return classify_starai_comic(series, post, media_map)
    if update.comic_part_headings(series):
        return classify_headed_comic(series, post, media_map)
    return _classify_year_comic(series, post, media_map)


def _classify_year_comic(series, post, media_map):
    """Year/part pages and multi-panel originals are added.

    A reply, repost, quote, or post with no panels is skipped, matching
    ingest_comics. Follower-count art and a one-panel art credit are skipped
    instead of being filed as the next chapter. Anything else with panels
    is uncertain: listed, not added, until --include names that post.
    """
    raw, latest, _edits = _ids(post)
    refs = update.ref_map(post)
    listed = [int(pid) for ch in series.get('chapters') or []
              for pid in ch.get('post_ids') or [] if str(pid).isdigit()]
    floor = min(listed) if listed else 0
    if floor and latest.isdigit() and int(latest) < floor:
        return _skip(latest, 'not part of the listed comics', raw)
    if 'retweeted' in refs:
        return _skip(latest, 'repost', raw)
    caption = update.comic_caption(update.full_text(post))
    year, part = update.comic_year_part(caption)
    if 'replied_to' in refs and year is None:
        return _skip(latest, 'reply', raw)
    if 'quoted' in refs:
        return _skip(latest, 'quote post', raw)
    photos = panel_count(series, post, media_map)
    if photos <= 0:
        return _skip(latest, 'not a comic page', raw)
    if year is not None:
        return _add(latest, update.comic_part_title(year, part, caption), raw)
    if follower_art(post, caption):
        return Decision(
            'skip', latest, FOLLOWER_REASON, caption[:80],
            withhold=True, raw_id=raw)
    only_art = art_label_only(caption)
    if photos == 1 and only_art:
        return Decision(
            'skip', latest, ILLUSTRATION_REASON, caption[:80],
            withhold=True, raw_id=raw)
    if photos >= 2 and not only_art:
        label = update.comic_title_from_caption(caption) or 'next chapter'
        return _add(latest, label, raw)
    return Decision(
        'uncertain', latest, UNCERTAIN_REASON, (caption or 'untitled panel')[:80],
        withhold=True, raw_id=raw)


def classify_post(series, post, media_map=None):
    """Return a Decision. Does not modify the series."""
    if not isinstance(post, dict) or not post.get('id'):
        return Decision('skip', '0', 'post has no id', withhold=True)
    # Peek before the body fields are dropped. The hint is a boolean, not a copy.
    stargate = bool(post.pop('_stargate_crossover', False))
    if not stargate:
        stargate = is_stargate_crossover(crossover_hint_text(post, media_map))
    update.redact_article_body(post)
    raw, latest, _edits = _ids(post)
    if update.post_is_removed(post) or update.removed_series_reason(series):
        return _skip(latest, 'removed series is not ingested', raw, withhold=True)
    if update.is_owner_excluded(post):
        return _skip(latest, 'excluded', raw, withhold=True)
    known = _known_decision(series, post)
    if known:
        return known
    mode = update.ingest_mode(series)
    if mode == 'short':
        return _skip(latest, 'shorts are not ingested', raw, withhold=True)
    if mode == 'article':
        chapter_ids = {pid for ch in series.get('chapters') or [] for pid in ch.get('post_ids') or []}
        ok, why, n = update.looks_like_chapter(post, chapter_ids)
        if ok and n is not None:
            return _add(latest, 'Chapter %d' % n, raw)
        # A long reply would be filed in arc "new". The reader does not do that.
        return _skip(latest, why or 'not a Love at Second Sight chapter article', raw, withhold=bool(ok))
    if mode == 'letter':
        part, caption, _offset, _sub = update.match_letter_heading(update.full_text(post), series)
        if part:
            return _add(latest, 'Part %s' % part, raw)
        refs = update.ref_map(post)
        if 'retweeted' in refs:
            why = 'repost'
        elif 'replied_to' in refs:
            why = 'reply'
        elif 'quoted' in refs:
            why = ('quote post (not a series part)' if update.series_subsections(series)
                   else 'quote post (not a Letters part)')
        else:
            why = ('not a series part' if update.series_subsections(series)
                   else 'not a Letters to My Cousin part')
        return _skip(latest, why, raw)
    if mode == 'fic':
        kind, info = update.classify_fic(post, series)
        if kind == 'article':
            return _add(latest, info, raw)
        return _skip(latest, info or 'not an X Article', raw)
    if mode in ('story', 'prefix'):
        kind, info = update.classify_story(post, series)
        if kind == 'article' and mode == 'prefix' and boringbattlecry_series(series) and stargate:
            return Decision(
                'skip', latest, STARGATE_REASON, withhold=True, raw_id=raw)
        if kind == 'article':
            return _add(latest, info, raw)
        return _skip(latest, info or 'not an X Article', raw)
    if mode == 'year':
        refs = update.ref_map(post)
        year = chapter = caption = None
        if 'retweeted' not in refs:
            year, chapter, caption = update.year_heading(post)
        if year is None:
            return _skip(latest, update.year_skip_reason(post), raw)
        return _add(latest, caption or ('Year %s, Chapter %s' % (year, chapter)), raw)
    if mode == 'comic':
        return classify_comic(series, post, media_map)
    return _skip(latest, 'unsupported ingest %s' % mode, raw, withhold=True)


def force_include(decision, include_ids):
    """--include adds a withheld post: an uncertain comic, or a Stargate crossover.

    It does not turn a reply, a repost, or a non-article into a chapter.
    """
    wanted = {str(i) for i in include_ids or []}
    if decision.post_id not in wanted and decision.raw_id not in wanted:
        return decision
    if decision.action in ('known', 'update'):
        return decision
    if decision.reason == 'excluded':
        return decision
    if decision.action == 'uncertain' or decision.withhold:
        decision.action = 'add'
        decision.reason = 'included with --include'
        decision.withhold = False
        if not decision.label:
            decision.label = 'included post'
        return decision
    return decision


def iter_posts(pages):
    for page in pages or []:
        if not isinstance(page, dict):
            continue
        redact_page(page)
        media = update.media_by_key(page)
        data = page.get('data')
        if isinstance(data, dict):
            data = [data]
        if not isinstance(data, list):
            continue
        for post in data:
            if isinstance(post, dict) and post.get('id'):
                update.redact_article_body(post)
                yield post, media


def _fold_apostrophes(text):
    return (text or '').replace('\u2019', "'").replace('\u2018', "'").replace('\u02bc', "'")


def is_stargate_crossover(text):
    """True when text names a Stargate crossover.

    The names live in STARGATE_CROSSOVER_RE. Atlantis by itself is not one
    of them. "Stargate Atlantis" matches on Stargate, and Atlantis next to
    any other listed name matches on that name. A bare Atlantis title does not.
    """
    folded = _fold_apostrophes(text)
    if not folded.strip():
        return False
    return STARGATE_CROSSOVER_RE.search(folded) is not None


def _text_bits(value):
    if isinstance(value, str) and value.strip():
        return [value]
    return []


def _cover_bits(cover, media_map):
    bits = []
    key = None
    if isinstance(cover, dict):
        for field in ('alt_text', 'ext_alt_text', 'title', 'description'):
            bits.extend(_text_bits(cover.get(field)))
        info = cover.get('media_info')
        if isinstance(info, dict):
            for field in ('alt_text', 'ext_alt_text', 'title', 'description'):
                bits.extend(_text_bits(info.get(field)))
        raw_key = cover.get('media_key')
        if isinstance(raw_key, str):
            key = raw_key
    elif isinstance(cover, str):
        key = cover
    if key and media_map and key in media_map:
        media = media_map[key]
        if isinstance(media, dict):
            bits.extend(_text_bits(media.get('alt_text')))
            bits.extend(_text_bits(media.get('ext_alt_text')))
    return bits


def crossover_hint_text(post, media_map=None):
    """Title, preview, and cover text. Article plain_text is not included."""
    if not isinstance(post, dict):
        return ''
    parts = _text_bits(update.article_title(post))
    art = post.get('article')
    if isinstance(art, dict):
        parts.extend(_text_bits(art.get('preview_text')))
        parts.extend(_cover_bits(art.get('cover_media'), media_map))
    # A preview copied onto the post itself, never the body.
    parts.extend(_text_bits(post.get('preview_text')))
    return '\n'.join(parts)


def boringbattlecry_series(series):
    if (series or {}).get('id') == BORINGBATTLECRY_SERIES_ID:
        return True
    user = ((series or {}).get('author') or {}).get('username') or ''
    return user.lower() == 'boringbattlecry'


def chapter_post_ids(series):
    ids = set()
    for ch in series.get('chapters') or []:
        for pid in ch.get('post_ids') or []:
            ids.add(str(pid))
    return ids

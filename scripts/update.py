#!/usr/bin/env python3
"""Malfoid story reader: maintain chapters.json and regenerate index.html.

chapters.json holds one entry per series. Love at Second Sight chapters are
X Article cards. Silver and Mud and Flirt are the extracted series.
Letter text and media live in silver-and-mud/letters.json. Flirt chapter
text and any pictures live in flirt/letters.json. Each entry has its own page
(part-N, or year-N/chapter-M) with the text, pictures, and a link to the
original post. Icon buttons above and below the text go to the previous
and next chapter. Arrow keys do the same when focus is not in a field.
The buttons are links, so that works without JavaScript. Each of those pages also includes a hidden official embed of
every source post on the page, so the view is credited to the author. The
series page is the table of contents and does not embed. Article bodies are
never stored.
HarryDraconia's Malfoid Comics (kind "comic") is a table of contents plus one
page per year part or chapter. DaPacemDomine's Malfoid Comics is the same
kind of page, with one Deathly Hallows section of numbered parts, so a later
arc can be another section on that author page. Cliff Cosmic's Malfoid Comics
is the same kind of page, with snippets instead of numbered parts: one page
per post, oldest first, titled from the caption. A video on a snippet page is
vendored the same way as a letter video. Those pages show the author's
panels in order, one at a time, and the short caption that labels the page.
Icon buttons move to the previous or next panel and to the previous or next
chapter. Arrow keys and a horizontal swipe move between panels. The buttons
are links, so chapter changes work without JavaScript. They do not copy
post prose. Each comic page includes the same hidden embed for every post
whose panels it shows. The series page does not.
The panels live under the series media_dir. The sidecar holds captions and
media records, not a story body.
No other series may store a post body.

Karla's Malfoid Shorts (@KarlaBoban97, author id 2009643135618756609) is
removed. Posts from that account are ignored. The script does not recreate
karlas-malfoid-shorts or malfoid-shorts, and --build deletes those paths.

Usage:
  python3 scripts/update.py --build
      Regenerate index.html, each series page, and each extracted entry page
      from chapters.json. Entry pages are part-N/ or year-N/chapter-M/ under
      the series. Comic pages are year-N/part-M/ or year-N/chapter-M/, or
      <arc>/part-N/ for a numbered arc that is not a year. A page
      that shows a post's text or panels includes a hidden official embed of
      each of that page's post ids. The series page lists entries and does
      not embed them. Each built page also gets the ordered chapter catalog
      for reading progress (assets/progress.js?v=<file hash>). A missing
      og/<series-id>.png is drawn with Pillow (scripts/og.py). That draw can
      download a chapter cover. An image already on disk is left alone, so a
      rebuild stays offline. A series may set cover and thumbnail to image
      paths in the repo. The cover is shown on that series page, and the
      thumbnail (or the cover, when no thumbnail is set) on its home card.
      A series with hide_from_home still gets its pages. The home page
      omits its card and omits its chapters from the home reading-progress
      catalog. A series with redirect_url writes an external redirect
      (meta refresh and location.replace) at its series page, and at each
      entry page when the series is extracted or a comic. The link is
      "Continue to <title> on Royal Road" or "on Wattpad", from the URL
      host. Chapter rows stay stored. The redirect page has no preview
      image, reader bar, or reading-progress catalog. hide_from_home still
      keeps that series off the home list. The home og:image and
      twitter:image URLs append ?v= plus
      the last 8 characters of `git rev-parse HEAD` at build time. A commit
      cannot contain its own SHA, so that value is the parent of the commit
      that records the build. The next rebuild refreshes it. See
      home_preview_version.
      Other series are left unchanged.
  python3 scripts/update.py --og
      Redraw every series link-preview image, then rebuild the pages.
  python3 scripts/update.py --fetch-media
      Download missing media for the extracted series into its media directory,
      record bytes and sha256, then rebuild. This is the only network step.
  python3 scripts/update.py --self-test
      Check the no-body safeguard and the Silver and Mud and Flirt rendering. Writes nothing.
  python3 scripts/update.py RESP.json [RESP2.json ...]
      Ingest raw X API v2 responses (search results; the MCP wrapper text
      around the JSON is fine). Posts are routed by author id.
      Newly ingested entries are never marked needs_review.
      @Veydrick posts whose X Article title is "Love at Second Sight Chapter N"
      are added in chapter order. needs_review is not set.
      @jardiniernormie posts whose text starts with "Letters to my cousin - Part N"
      (any case, hyphen or en/em dash or colon, flexible spacing, decimals
      such as 4.5) are added to Silver and Mud in part order without needs_review, using the
      latest edit id. A bare "Part N" is not a part. Quote posts are kept.
      A later edit replaces that part and does not set needs_review.
      A series may list subsections. Each subsection has a heading, and a post
      that starts with that heading and "Part N" (same dash, spacing, and
      decimal rules) is a part of that subsection. "The Muggle at the Wedding
      - Part N" is the subsection after the letters. A heading that drops the
      leading The, or puts extra spaces around the dash, such as
      "Muggle at the Wedding  - Part 4", is the same subsection. A post that
      was skipped as not a part is added when the heading now matches.
      Its pages live under
      the subsection path. Letters URLs stay put. A later part of the same
      heading is inserted in part order inside the subsection and does not
      set needs_review. Reading order runs through the letters, then each
      later subsection.
      For the extracted series, the letter text and media are written to the
      sidecar (note_tweet when present, otherwise text). A later edit replaces
      that part's text and media. The quoted post is not stored as a letter.
      @KarlaBoban97 posts are ignored. A saved response for that account does
      not create a series, a page, or a redirect.
      @Aurondarklord posts are placed by the article title. An original post
      with an X Article whose title is not an exact non_fic_article_titles
      entry becomes an article card with no needs_review flag. Post
      2129999511313645689 and the exact title "Auron, you monster!" are
      excluded and are not listed again. The story name
      is the title text before the first colon, or the whole title when there
      is no colon. The card is inserted at the end of the arc whose articles
      already use that story name. If none do, a new arc titled with the story
      name is added and the card is placed there. It is never put in a "new"
      or not-yet-placed arc. The cover is stored only from article cover media,
      the same way Love at Second Sight stores one. Article plain text is
      never stored. A long-form post, including a long story that quotes
      another post, is skipped with reason "not an X Article" and is not
      embedded. Retweets, list posts, quote-only chronology labels, short
      replies, announcement posts, index replies, and master lists are
      skipped. A reply or other non-article stays skipped unless this command
      also passes --include for that post id. That one post becomes an extract
      page: the full note_tweet, or the post text, is stored in the sidecar, a
      trailing t.co that is media or a quoted status is removed, and any other
      trailing t.co is replaced by its expanded URL. Photos on the post are
      vendored with --fetch-media and shown on the page. The page shows that
      text, a hidden embed of the original post, and the chapter bar, in
      reading order.
      It is not marked needs_review and it is not put in a not-yet-placed arc.
      Move an article with --move when it belongs somewhere else.
      @catholic_comedy posts are story X Articles only. A title matching
      "Sanctuarium, Chapter N" or the typo "Santuarium, Chapter N" is placed
      in the Sanctuarium arc, in chapter order, including a display title
      that adds a colon subtitle. "Malfoid, Book One (Sanctuarium): Chapter
      Fifteen: …" is the same chapter: the chapter may be a digit or an
      English word, and Santuarium in the parentheses is the same typo.
      The display title is "Sanctuarium, Chapter N: subtitle". That match
      does not use the colon-prefix rule. The index article title in
      non_fic_article_titles is skipped. "Malfoid, Book Two (Redi Domum):
      Chapter …" joins the section "Malfoid, Book Two (Redi Domum)". Any
      other new story article is placed in the section for its own story
      name, or a new section named for that story, never a holding section.
      Non-articles are skipped and are not embedded. Article plain text and
      preview text are dropped before a chapter is stored. When the response
      has no article id, the card links to the post.
      @BoringBattlecry posts are story X Articles only. The story name is
      the title's story prefix: text before ", part N", " -- ", or
      " - Part N" / " - Epilogue", or the quoted name in Part N of "Story".
      N may be digits, a roman numeral, or an English word, so
      "Full Circle, Part One" is the Full Circle story.
      "An Ordinary Sunday" is the same story as "An Average Sunday". The
      card joins the arc whose articles already use that prefix, at the end
      of the arc, or starts a section named for the story. A sequel with a
      new title stays its own section. Nothing is placed in a holding arc.
      Non-articles are skipped. The display title is the official article
      title. Article plain text and preview text are dropped before a
      chapter is stored.
      @DodgerWing posts are Flirt chapters only when the note text matches a
      Year/Chapter #Malfoid heading (Year N, then Chapter M, then a rule).
      Chapter 1 is the Year line and a rule with no Chapter line. The word
      Flirt is not required. Chapters are placed in a Year arc by chapter
      number, not by created_at. The id stored is the latest edit id. A quote
      of the previous chapter is kept and is not attached as a continuation.
      Patreon "Chapter N of Flirt is up" posts, Delinquent Harry, other
      #Malfoid posts, and scheduling or apology posts are skipped. A bare
      #Malfoid hashtag is not a chapter. The full note_tweet is stored in
      flirt/letters.json. The page drops the heading at body_offset and strips
      hashtags and author notes. A sidecar record may include translations:
      each fr phrase, copied from the note, and its en text. The page leaves
      the French in place and shows the English in a focusable tooltip (hover
      on a fine pointer, tap or keyboard on a button). A later ingest keeps a
      translation when that phrase is still in the note. needs_review is not
      set. The entry page includes a hidden embed of the source post. The
      contents page does not.
      @HarryDraconia posts with panels are comic pages. A caption that is
      only "Year N" or "Year N, part M" joins that year as its next part,
      including a reply in the Pensieve thread. Those parts are listed before
      that year's chapters. Any other original post with panels is the next
      chapter of the latest year. The sidecar stores the short caption and
      the panels, never the post body. Other replies, reposts, quotes, posts
      with no panels, and posts older than the first listed page are skipped.
      A new page is not marked needs_review and is not put in a holding arc.
      @da_pacem posts are Deathly Hallows parts only when the text matches
      "The Nth #malfoid Deathly Hallows post". "very 1st" is part 1. That
      part is the next page of the Deathly Hallows section. A quote of the
      previous part is how the posts are chained and is not stored. A reply,
      a repost, a post with no images, a standalone illustration, and any
      other post are skipped. A later edit replaces that part. A different
      post that repeats the same part number is skipped. The sidecar stores
      the caption and the panels, never the post body.
      @StarAIStarAI posts are issue sections. An original post with two or
      more images qualifies when the text contains #Malfoid and matches
      "Draconia/Potter Comic", "Draconia and Potter Comic", "Issue NNN (Part",
      or "New Pages". "Draconia and Potter Comic (Part N" with no issue number
      is Issue 001. "Issue NNN (Part M" is part M of that issue. "New Pages"
      is the next part of the New Pages section, which stays last. A #Malfoid
      post with two or more images and no issue label is that next part too.
      "Cover Page of Issue" is the Covers entry at the start of Issue 001. A
      single image is an illustration and is skipped. Replies, reposts, and
      posts that do not match are skipped. The sidecar stores the caption and
      the panels,
      never the post body. A new page is not marked needs_review and is not
      put in a holding arc.
      @CliffC27812 posts are unnumbered snippet pages. An original post with
      an image or a video qualifies when the text contains #malfoid or the
      typo #maldoid, in any case. Replies, reposts, and quotes are skipped.
      Pages are ordered oldest first. The title is the caption with hashtags
      and t.co links removed. The sidecar stores that caption and the media,
      never the post body. A new page is not marked needs_review and is not
      put in a holding arc.
      Anything else new is listed in that series' "skipped".
  python3 scripts/update.py --move ID --after OTHER_ID [--arc ARC]
      Put the entry with post ID right after OTHER_ID (use --after START to put it first in ARC).
  python3 scripts/update.py --set ID [--title T] [--summary S] [--arc ARC] [--reviewed]
  python3 scripts/update.py --attach ID --to CHAPTER_ID
      Add a thread continuation post to an existing entry.
  python3 scripts/update.py --exclude ID
      Remove an entry and add it to that series' excluded.
  python3 scripts/update.py --include ID --after OTHER_ID [--arc ARC] --title T --summary S
      Add a post (e.g. one in excluded/skipped) back; caption comes from posts_cache.
Every mutating command also rebuilds index.html and each series page.
"""
import argparse, hashlib, html, json, os, re, shutil, struct, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'chapters.json')
INDEX = os.path.join(ROOT, 'index.html')
DEFAULT_PAGES = 'https://rguillimanxiii.github.io/malfoid-reader/'
DEFAULT_REPO = 'https://github.com/RGuillimanXIII/malfoid-reader'

ARTICLE_TITLE_RE = re.compile(r'Love\s+at\s+Second\s+Sight\s+Chapter\s+(\d+)\s*$', re.I)
ARTICLE_URL_RE = re.compile(r'https?://(?:www\.)?(?:x|twitter)\.com/i/article/(\d+)', re.I)
# CatholicComedy's novel. The official titles have a comma and no colon.
# Chapters 9 and 13 were published as "Santuarium". Both spellings are one arc.
# A display title may add ": subtitle"; that colon must not split the arc.
# Chapter 15's article title is "Malfoid, Book One (Sanctuarium): Chapter
# Fifteen: …". That is the same arc. The chapter token may be a digit or a word.
SANCTUARIUM_ARC_TITLE = 'Sanctuarium: the Novel'
SANCTUARIUM_CHAPTER_RE = re.compile(
    r'(?:sanctuarium|santuarium),\s*chapter\s+(\d+)\b', re.I)
BOOK_ONE_CHAPTER_RE = re.compile(
    r'book\s+one\s*\(\s*(?:sanctuarium|santuarium)\s*\)\s*:\s*chapter\s+'
    r'(\d+|[a-z]+)\b(?:\s*:\s*(.+))?$',
    re.I)
CHAPTER_WORDS = {
    'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5,
    'six': 6, 'seven': 7, 'eight': 8, 'nine': 9, 'ten': 10,
    'eleven': 11, 'twelve': 12, 'thirteen': 13, 'fourteen': 14,
    'fifteen': 15, 'sixteen': 16, 'seventeen': 17, 'eighteen': 18,
    'nineteen': 19, 'twenty': 20,
}
# "Name, Chapter N" or "Name, Chapter N: subtitle" — the story is Name.
STORY_CHAPTER_RE = re.compile(r'^(.*?),\s*chapter\s+\d+\b', re.I)
# Book Two is its own section. The chapter token may be a digit or a word.
# The section title is the book name, not the first chapter's full title.
BOOK_TWO_SECTION = 'Malfoid, Book Two (Redi Domum)'
BOOK_TWO_CHAPTER_RE = re.compile(
    r'^malfoid,\s*book\s+two\s*\(\s*redi\s+domum\s*\)\s*:\s*chapter\s+'
    r'(?:\d+|[a-z]+)\b',
    re.I)
# BoringBattlecry titles name the story, then a part. "Part 1.5", "Part V",
# and "Part One" all count. A double dash separates a subtitle
# ("Unfinished Story -- …").
PREFIX_PART_WORD = '|'.join(sorted(CHAPTER_WORDS, key=len, reverse=True))
PREFIX_PART_NUM = (
    r'(?:\d+(?:\.\d+)?|[ivxlcdm]+|(?:' + PREFIX_PART_WORD + r'))')
PREFIX_PART_OF_RE = re.compile(
    r'(?i)^part\s+' + PREFIX_PART_NUM + r'\s+of\s+(.+?)\s*$')
PREFIX_COMMA_PART_RE = re.compile(
    r'(?i)^(.+?),\s*part\s+' + PREFIX_PART_NUM + r'\b.*$')
PREFIX_DASH_PART_RE = re.compile(
    r'(?i)^(.+?)\s+-\s+(?:part\s+' + PREFIX_PART_NUM + r'|epilogue)\b.*$')
# The epilogue was titled "An Ordinary Sunday" for the Average Sunday story.
PREFIX_STORY_ALIASES = {
    'an average sunday': 'An Average Sunday',
    'an ordinary sunday': 'An Average Sunday',
    'average sunday': 'An Average Sunday',
    'ordinary sunday': 'An Average Sunday',
}
INDEX_DATE_RE = re.compile(
    r'\s*\((?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{1,2}\)\s*$',
    re.I)
# Heading only. The series title is required, so a bare "Part N" is not a part.
# The match itself is the caption; the rest of the post is the letter and is not stored.
# A subsection heading in chapters.json uses the same shape: the heading words,
# then an optional hyphen, en dash, em dash, or colon, then "Part N".
PART_RE = re.compile(
    r"^\s*letters\s+to\s+my\s+cousin\b\s*[-–—:]*\s*part\s+(\d+(?:\.\d+)?)\b",
    re.I)
PART_SEP_RE = r"\s*[-–—:]*\s*part\s+(\d+(?:\.\d+)?)\b"
# Flirt, and any later Year/Chapter #Malfoid serial. The word "Flirt" is not
# in the public heading. Optional author notes and a rule may sit above Year.
# Chapter 1 is a Year line and a rule, with no Chapter line. A missing blank
# line before the closing rule still matches. The body after that rule is not
# part of the match. An extracted year series stores it in the sidecar.
YEAR_HEADING_RE = re.compile(
    r"(?im)^\s*#Malfoid\b[\s\S]*?(?:^---\s*\n+)?"
    r"^\s*Year\s+(\d+)\s*$"
    r"(?:\n+\s*Chapter\s+(\d+(?:\.\d+)?)\s*$)?"
    r"\n+---\s*$"
)
PATREON_CHAPTER_RE = re.compile(
    r"(?i)\bchapter\s+\d+(?:\.\d+)?\s+of\s+flirt\b"
)
DELINQUENT_RE = re.compile(r"(?i)\bdelinquent\s+harry\b")
SCHEDULING_RE = re.compile(
    r"(?i)\b(?:sorry|apolog(?:y|ise|ize)|no chapter(?:\s+today)?|scheduling)\b"
)
CAPTION_LIMIT = 400
# A standard post is at most 280 characters. Longer than that is a long post.
LONG_FORM_MIN = 280
# A chronology list links out to many posts. A story does not.
LIST_LINK_MIN = 3
LIST_TCO_MIN = 5
FIC_TITLE_LIMIT = 60
STATUS_URL_RE = re.compile(
    r'https?://(?:www\.)?(?:x|twitter)\.com/(?:i/article/\d+|[A-Za-z0-9_]+/status/\d+)',
    re.I)
ANNOUNCEMENT_RE = re.compile(
    r'\b(hiatus|announcement|announcing|new chapter|chapter is up|now up|read it here)\b',
    re.I)


def load():
    with open(DATA, encoding='utf-8') as f:
        return json.load(f)


# These series stay cards. A post body must never land on them, even if a
# future edit flips their kind or adds a sidecar.
PROTECTED_SERIES = (
    'love-at-second-sight',
)
# The only series that copy a post body. The body lives in the sidecar.
# The chapter row stays a caption.
EXTRACTED_BODY_SERIES = (
    'silver-and-mud',
    'flirt',
)
# Comic panels are vendored JPEGs. Long edge stays in the readable range.
# Quality stays high enough that dialogue in the panels does not fall apart.
COMIC_LONG_EDGE = 1800
COMIC_JPEG_QUALITY = 84
COMIC_YEAR_RE = re.compile(
    r'(?i)^\s*year\s+(\d+)\s*(?:,\s*part\s+(\d+(?:\.\d+)?)\s*)?:?\s*$'
)

# Karla's Malfoid Shorts was removed from the reader. Matching a saved X
# response, or putting the series back into chapters.json, must not ingest
# it or rebuild its pages.
REMOVED_SERIES_IDS = frozenset((
    'karlas-malfoid-shorts',
    'malfoid-shorts',
))
REMOVED_AUTHOR_IDS = frozenset((
    '2009643135618756609',
))
REMOVED_USERNAMES = frozenset((
    'karlaboban97',
))
# This sentence matches assets/og-image.png. The picture is the site title
# only: no author handles and no series titles. The home page inlines it.
# A series page uses og/<id>.png and its own alt.
# The home og:image and twitter:image URLs append ?v= plus the last 8
# characters of `git rev-parse HEAD` when --build runs. See
# home_preview_version. A commit cannot contain its own SHA, so the value
# stored in a commit is the parent that was HEAD at build time. The next
# rebuild, once that commit is HEAD, writes a new value.
FROZEN_SERIES_IMAGE_ALT = 'Malfoid story reader.'
# sha256 of assets/og-image.png. The home page keeps this file.
SITE_OG_SHA256 = '7b89957303f2b66a8508c95defbf3ac422d7f917b79eecf54e8a0fc4d8c6535b'


def removed_series_reason(series):
    sid = series.get('id') or ''
    if sid in REMOVED_SERIES_IDS:
        return 'series id %s' % sid
    for old in series.get('former_paths') or []:
        if old in REMOVED_SERIES_IDS:
            return 'former path %s' % old
    author = series.get('author') or {}
    aid = str(author.get('id') or '')
    if aid in REMOVED_AUTHOR_IDS:
        return 'author id %s' % aid
    username = author.get('username') or ''
    if username.lower() in REMOVED_USERNAMES:
        return 'author @%s' % username
    return None


def assert_no_removed_series(d):
    for series in d.get('series') or []:
        why = removed_series_reason(series)
        if why:
            sys.exit("refusing removed series (%s). Karla's Malfoid Shorts is not ingested or rebuilt." % why)


def post_is_removed(p):
    """True for @KarlaBoban97. A saved response must not recreate her series."""
    aid = str(p.get('author_id') or '')
    if aid in REMOVED_AUTHOR_IDS:
        return True
    for key in ('username', 'author_username'):
        user = p.get(key)
        if isinstance(user, str) and user.lower() in REMOVED_USERNAMES:
            return True
    return False


def removed_author_ids(obj):
    """Author ids to drop, including a username match in includes.users."""
    skip = set(REMOVED_AUTHOR_IDS)
    includes = obj.get('includes') or {}
    users = includes.get('users') if isinstance(includes, dict) else None
    for u in users or []:
        if not isinstance(u, dict):
            continue
        username = u.get('username') or ''
        uid = str(u.get('id') or '')
        if uid and (uid in REMOVED_AUTHOR_IDS or username.lower() in REMOVED_USERNAMES):
            skip.add(uid)
    return skip


def save(d):
    assert_series_bodies(d)
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write('\n')


def assert_series_bodies(d):
    assert_no_removed_series(d)
    ids = [s.get('id') for s in d.get('series', [])]
    for sid in PROTECTED_SERIES:
        if sid not in ids:
            sys.exit('missing protected series %s' % sid)
    for series in d.get('series', []):
        assert_no_body(series)
        if series.get('id') in PROTECTED_SERIES:
            if series.get('kind') == 'extracted':
                sys.exit('refusing to extract letter bodies for %s' % series['id'])
            path = os.path.join(ROOT, series_dir(series), 'letters.json')
            if os.path.exists(path):
                sys.exit('refusing a letter sidecar for %s' % series['id'])


def assert_no_body(series):
    """Refuse a copied post body.

    Silver and Mud and Flirt (kind "extracted") may keep the post in
    the sidecar only. The chapter row stays a caption. Every other series is
    caption-sized, and an embed series cannot carry a text field at all.
    """
    sid = series.get('id')
    kind = series.get('kind')
    if kind == 'extracted':
        if sid not in EXTRACTED_BODY_SERIES:
            sys.exit('refusing to extract a post body for %s' % sid)
        for ch in series.get('chapters', []):
            if ch.get('text'):
                sys.exit('refusing to store a letter body on a chapter row of %s; it belongs in the sidecar' % sid)
        limit_captions(series, ('summary', 'title', 'caption'))
        return
    if kind == 'comic':
        # Panels and a short caption only. The story stays in the pictures.
        for ch in series.get('chapters', []):
            if ch.get('text'):
                sys.exit('refusing to store a post body on %s' % sid)
        for c in (series.get('posts_cache') or {}).values():
            if c.get('text'):
                sys.exit('refusing to store a post body on %s' % sid)
        limit_captions(series, ('summary', 'title', 'caption'))
        side_path = sidecar_path(series)
        if os.path.exists(side_path):
            for rec in load_sidecar(series).values():
                if rec.get('text'):
                    sys.exit('refusing to store a post body in the comic sidecar of %s' % sid)
        return
    if ingest_mode(series) in ('fic', 'story', 'prefix') or kind == 'mixed':
        for ch in series.get('chapters', []):
            if ch.get('text'):
                sys.exit('refusing to store a post body on %s' % sid)
            if ch.get('kind') == 'embed' and len(ch.get('title') or '') > FIC_TITLE_LIMIT:
                sys.exit('refusing to store a long embed title on %s' % sid)
        for c in (series.get('posts_cache') or {}).values():
            if c.get('text'):
                sys.exit('refusing to store a post body on %s' % sid)
        limit_captions(series, ('text', 'summary', 'title', 'caption', 'article_title'))
        # An extract chapter may keep its note in the sidecar. An article may not.
        extract_ids = set()
        for ch in series.get('chapters') or []:
            if ch.get('kind') != 'extract':
                continue
            for pid in ch.get('post_ids') or []:
                extract_ids.add(str(pid))
        side_path = sidecar_path(series)
        if os.path.exists(side_path):
            for pid, rec in load_sidecar(series).items():
                if not (rec or {}).get('text'):
                    continue
                hist = {str(pid)}
                hist.update(str(x) for x in (rec.get('edit_history_post_ids') or []))
                if not (hist & extract_ids):
                    sys.exit('refusing to store a post body in the sidecar of %s' % sid)
        return
    if kind == 'embed':
        for ch in series.get('chapters', []):
            if ch.get('text'):
                sys.exit('refusing to store a post body on %s' % sid)
        for c in (series.get('posts_cache') or {}).values():
            if c.get('text'):
                sys.exit('refusing to store a post body on %s' % sid)
    limit_captions(series, ('text', 'summary', 'title', 'caption'))


def limit_captions(series, keys):
    checked = list(series.get('chapters', []))
    for c in (series.get('posts_cache') or {}).values():
        checked.append(c)
    for obj in checked:
        for key in keys:
            val = obj.get(key) or ''
            if not isinstance(val, str):
                continue
            if len(val) > CAPTION_LIMIT:
                sys.exit('refusing to store a post body in %s (%d chars) on %s' % (
                    key, len(val), series.get('id')))


def parse_resp(path):
    s = open(path, encoding='utf-8').read()
    i = s.find('{')
    dec = json.JSONDecoder()
    out = []
    while i != -1 and i < len(s):
        try:
            obj, end = dec.raw_decode(s[i:])
        except ValueError:
            i = s.find('{', i + 1)
            continue
        if isinstance(obj, dict):
            out.append(obj)
        i = s.find('{', i + end)
    return out


def full_text(p):
    return (p.get('note_tweet') or p.get('note_post') or {}).get('text') or p.get('text', '')


def clean(t):
    t = re.sub(r'\s*https://t\.co/\w+\s*$', '', t.strip())
    t = re.sub(r'\s*https://t\.co/\w+\s*$', '', t)
    return t.strip()


def article_title(p):
    art = p.get('article') or {}
    if isinstance(art, dict) and art.get('title'):
        return art['title']
    at = p.get('article_title')
    if isinstance(at, dict) and at.get('title'):
        return at['title']
    if isinstance(at, str):
        return at
    return ''


def article_id_of(p):
    art = p.get('article') or {}
    if isinstance(art, dict):
        for key in ('rest_id', 'id'):
            v = art.get(key)
            if v and str(v).isdigit():
                return str(v)
    ents = (p.get('entities') or {}).get('urls') or []
    for u in ents:
        m = ARTICLE_URL_RE.search(u.get('expanded_url') or u.get('unwound_url') or u.get('url') or '')
        if m:
            return m.group(1)
    m = ARTICLE_URL_RE.search(full_text(p) or '')
    return m.group(1) if m else None


def media_by_key(obj):
    inc = (obj or {}).get('includes') or {}
    out = {}
    for m in inc.get('media') or []:
        k = m.get('media_key')
        if k:
            out[k] = m
    return out


def cover_url_of(p, media_map=None):
    art = p.get('article') or {}
    if not isinstance(art, dict):
        return None
    cover = art.get('cover_media')
    if isinstance(cover, dict):
        info = cover.get('media_info') or {}
        u = info.get('original_img_url') or cover.get('url')
        if u:
            return u
    if isinstance(cover, str) and media_map and cover in media_map:
        return media_map[cover].get('url')
    return None


def chapter_number(p):
    m = ARTICLE_TITLE_RE.search(article_title(p).strip())
    if m:
        return int(m.group(1))
    return None


def ingest_mode(series):
    if series.get('ingest'):
        return series['ingest']
    if series.get('kind') == 'embed':
        return 'letter'
    return 'article'


def default_arc(series, n):
    # Fic articles are placed by story name in place_fic_chapter. They do not
    # use the not-yet-placed arc. Shorts still do.
    if ingest_mode(series) == 'short':
        return 'new'
    if ingest_mode(series) in ('fic', 'story', 'prefix'):
        arcs = [a for a in (series.get('arcs') or []) if a.get('id') and a['id'] != 'new']
        if ingest_mode(series) == 'story':
            for a in arcs:
                if norm_title(a.get('title') or '') == norm_title(SANCTUARIUM_ARC_TITLE):
                    return a['id']
        return arcs[0]['id'] if arcs else 'story'
    if ingest_mode(series) == 'letter':
        arcs = series.get('arcs') or []
        return arcs[0]['id'] if arcs else 'parts'
    if ingest_mode(series) == 'year':
        arcs = [a for a in (series.get('arcs') or []) if year_number_from_arc(a.get('id')) is not None]
        if arcs:
            return arcs[-1]['id']
        return 'year-4'
    if ingest_mode(series) == 'comic':
        headings = comic_part_headings(series)
        if headings:
            return headings[0]['arc']
        arcs = [a for a in (series.get('arcs') or []) if year_number_from_arc(a.get('id')) is not None]
        if arcs:
            return arcs[-1]['id']
        named = [a for a in (series.get('arcs') or []) if a.get('id') and a['id'] != 'new']
        if named:
            return named[-1]['id']
        return 'year-1'
    if n is None:
        return 'new'
    if n <= 7:
        return 'book1'
    return 'book2'


def ref_map(p):
    return {r['type']: r['id'] for r in (p.get('referenced_tweets') or p.get('referenced_posts') or [])}


def edit_ids_of(p):
    ids = []
    for key in ('edit_history_tweet_ids', 'edit_history_post_ids'):
        v = p.get(key) or []
        if isinstance(v, list):
            ids.extend(str(x) for x in v if str(x).isdigit())
    hist = p.get('edit_history') or {}
    if isinstance(hist, dict):
        for key in ('tweet_ids', 'post_ids'):
            v = hist.get(key) or []
            if isinstance(v, list):
                ids.extend(str(x) for x in v if str(x).isdigit())
    if p.get('id') and str(p['id']).isdigit():
        ids.append(str(p['id']))
    out = []
    for i in ids:
        if i not in out:
            out.append(i)
    return out or [str(p['id'])]


def latest_edit_id(p):
    return max(edit_ids_of(p), key=lambda s: int(s))


def series_subsections(series):
    """Declared part headings, in reading order. The first one is the default."""
    if not series:
        return []
    out = []
    for sub in series.get('subsections') or []:
        if not isinstance(sub, dict):
            continue
        sid = str(sub.get('id') or '')
        if re.match(r'^[a-z0-9-]+$', sid):
            out.append(sub)
    return out


def compile_subsection_heading(heading):
    """Same heading shape as Letters: words, a dash or colon, then Part N.

    Extra spaces are already allowed between words and around the dash.
    A heading that starts with The still matches when that word is left off,
    so "Muggle at the Wedding  - Part 4" is "The Muggle at the Wedding".
    """
    words = [w for w in re.split(r'\s+', (heading or '').strip()) if w]
    if not words:
        return None
    optional = ''
    if words[0].lower() == 'the' and len(words) > 1:
        optional = '(?:' + re.escape(words[0]) + r'\s+)?'
        words = words[1:]
    body = r'\s+'.join(re.escape(w) for w in words)
    return re.compile(r'^\s*' + optional + body + r'\b' + PART_SEP_RE, re.I)


def letter_patterns(series):
    found = []
    for sub in series_subsections(series):
        cre = compile_subsection_heading(sub.get('heading') or '')
        if cre:
            found.append((cre, sub))
    if found:
        return found
    return [(PART_RE, None)]


def match_letter_heading(text, series=None):
    """Return (part, caption, end offset, subsection or None).

    caption is the heading only. The offset is the start of the body.
    A series with subsections tries each heading in listed order. With no
    subsections, only the Letters heading matches, so a bare "Part N" is not
    a part.
    """
    raw = text or ''
    for cre, sub in letter_patterns(series):
        m = cre.match(raw)
        base = 0
        if not m:
            stripped = raw.strip()
            m = cre.match(stripped)
            if not m:
                continue
            base = raw.find(stripped)
            if base < 0:
                base = 0
        caption = re.sub(r'\s+', ' ', m.group(0)).strip()
        return m.group(1), caption, base + m.end(), sub
    return None, None, None, None


def letter_heading(p, series=None):
    """Return (part, caption) when the post starts with a known part heading.
    caption is the heading only, never the letter body."""
    part, caption, _offset, _sub = match_letter_heading(full_text(p), series)
    return part, caption


def chapter_subsection(series, ch):
    """The subsection this chapter belongs to. Missing means the first one."""
    subs = series_subsections(series)
    if not subs:
        return None
    sid = ch.get('subsection') or subs[0]['id']
    for sub in subs:
        if sub['id'] == sid:
            return sub
    return subs[0]


def subsection_rank(series, entry):
    subs = series_subsections(series)
    if not subs:
        return 0
    sub = chapter_subsection(series, entry)
    for i, s in enumerate(subs):
        if sub and s['id'] == sub['id']:
            return i
    return len(subs)


def same_part_subsection(series, ch, subsection):
    """Part numbers restart in each subsection. Letters stay the default."""
    subs = series_subsections(series)
    if not subs and not (subsection or (ch or {}).get('subsection')):
        return True
    if isinstance(subsection, dict):
        want = subsection.get('id')
    else:
        want = subsection or (subs[0]['id'] if subs else None)
    got = (ch or {}).get('subsection') or (subs[0]['id'] if subs else None)
    return got == want


def stored_chapter(raw):
    """Missing Chapter line is chapter 1. Whole numbers stay ints so 4.5 can be a string."""
    if raw is None or str(raw).strip() == '':
        return 1
    text = str(raw).strip()
    if re.fullmatch(r'\d+', text):
        return int(text)
    return text


def year_heading(p):
    """Return (year, chapter, caption) for a Year/Chapter #Malfoid heading.

    caption is "Year N, Chapter M" only. Author notes above the rule are not
    the title, and the story after the closing rule is not returned. A Letters
    heading does not match. The truncated text field is not enough when the
    heading sits in note_tweet.
    """
    text = (full_text(p) or '').replace('\r\n', '\n').replace('\r', '\n')
    m = YEAR_HEADING_RE.search(text)
    if not m:
        return None, None, None
    year = int(m.group(1))
    chapter = stored_chapter(m.group(2))
    caption = 'Year %d, Chapter %s' % (year, chapter)
    return year, chapter, caption


def year_number_from_arc(arc_id):
    m = re.fullmatch(r'year-(\d+)', arc_id or '')
    return int(m.group(1)) if m else None


def comic_caption(text):
    """The author's short label for a page. Hashtags and t.co links are not the label.

    This is the caption, not the story. Comic story text lives in the panels.
    """
    text = (text or '').replace('\r\n', '\n').replace('\r', '\n')
    kept = []
    for line in text.split('\n'):
        line = re.sub(r'(?:^|\s)#[A-Za-z0-9_]+\b', '', line)
        line = re.sub(r'https://t\.co/\w+', '', line).strip()
        if line:
            kept.append(line)
    return re.sub(r'\s+', ' ', ' '.join(kept)).strip()


def comic_year_part(caption):
    """(year, part) when the caption is only "Year N" or "Year N, part M"."""
    m = COMIC_YEAR_RE.match(caption or '')
    if not m:
        return None, None
    return int(m.group(1)), (m.group(2) or '1')


def comic_part_headings(series):
    """Numbered arcs whose posts say 'The Nth #malfoid <name> post'."""
    out = []
    for spec in (series or {}).get('part_headings') or []:
        if not isinstance(spec, dict):
            continue
        arc = str(spec.get('arc') or '')
        name = str(spec.get('name') or '').strip()
        if re.match(r'^[a-z0-9-]+$', arc) and name and arc != 'new':
            out.append({'arc': arc, 'name': name})
    return out


def ordinal_suffix(n):
    n = int(n)
    if 10 <= (n % 100) <= 20:
        return 'th'
    return {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')


def comic_heading_ordinal(n):
    """The author's ordinal. Part 1 is 'very 1st'."""
    n = int(n)
    if n == 1:
        return 'very 1st'
    return '%d%s' % (n, ordinal_suffix(n))


# StarAI's issue pages. #Malfoid is required. A single image is not a page.
STARAI_LABEL = 'starai'
STARAI_TAG_RE = re.compile(r'(?i)(?<![A-Za-z0-9_])#Malfoid\b')
STARAI_COMIC_NAME_RE = re.compile(
    r'(?i)\b(?:Draconia\s*/\s*Potter|Draconia\s+and\s+Potter)\s+Comic\b'
)
STARAI_ISSUE_PART_RE = re.compile(
    r'(?i)\bIssue\s+(\d+)\s*\(\s*Part\s+(\d+)\b'
)
STARAI_UNNUMBERED_PART_RE = re.compile(
    r'(?i)\bDraconia\s+and\s+Potter\s+Comic\s*\(\s*Part\s+(\d+)\s*/\s*\d+'
)
STARAI_NEW_PAGES_RE = re.compile(r'(?i)\bNew\s+Pages\b')
STARAI_COVER_RE = re.compile(r'(?i)\bCover\s+Pages?\s+of\s+Issue\b')


def starai_series(series):
    """True when pages are Issue NNN parts, plus a final New Pages section."""
    return (series or {}).get('comic_label') == STARAI_LABEL


def starai_issue_arc(number):
    return 'issue-%03d' % int(number)


def starai_issue_name(number):
    return 'Issue %03d' % int(number)


def next_arc_part(series, arc_id):
    """The next part number in an arc. Part 0, the covers, does not count as 1."""
    nums = []
    for ch in (series or {}).get('chapters') or []:
        if ch.get('arc') != arc_id or ch.get('part') is None:
            continue
        head = str(ch['part']).split('.', 1)[0]
        if head.isdigit():
            nums.append(int(head))
    return (max(nums) + 1) if nums else 1


def latest_starai_issue(series):
    best = 0
    arcs = list((series or {}).get('arcs') or [])
    arcs.extend({'id': ch.get('arc')} for ch in (series or {}).get('chapters') or [])
    for arc in arcs:
        found = re.fullmatch(r'issue-(\d+)', str((arc or {}).get('id') or ''))
        if found:
            best = max(best, int(found.group(1)))
    return best or 1


def match_starai_heading(text, series):
    """(arc, part, name) for a StarAI Draconia/Potter page. None otherwise.

    #Malfoid is required. "Issue NNN (Part M" is that issue's part M.
    "Draconia and Potter Comic (Part N" with no issue number is Issue 001.
    "New Pages" is the next part of that section. "Cover Page of Issue" is
    the Covers entry, part 0, at the start of Issue 001. A comic name with
    no part number is the next part of the latest issue. Any other #Malfoid
    caption is the next New Pages part. The caller still requires two images.
    """
    raw = text or ''
    if not STARAI_TAG_RE.search(raw):
        return None
    found = STARAI_ISSUE_PART_RE.search(raw)
    if found:
        issue = int(found.group(1))
        part = int(found.group(2))
        if issue >= 1 and part >= 1:
            return starai_issue_arc(issue), str(part), starai_issue_name(issue)
    bare = STARAI_UNNUMBERED_PART_RE.search(raw)
    if bare and not found:
        part = int(bare.group(1))
        if part >= 1:
            return 'issue-001', str(part), 'Issue 001'
    if STARAI_NEW_PAGES_RE.search(raw):
        return 'new-pages', str(next_arc_part(series, 'new-pages')), 'New Pages'
    if STARAI_COVER_RE.search(raw):
        return 'issue-001', '0', 'Issue 001'
    if STARAI_COMIC_NAME_RE.search(raw):
        issue = latest_starai_issue(series)
        arc = starai_issue_arc(issue)
        return arc, str(next_arc_part(series, arc)), starai_issue_name(issue)
    return 'new-pages', str(next_arc_part(series, 'new-pages')), 'New Pages'


def sample_starai_heading(chapter):
    """A caption that qualifies this StarAI page again."""
    if not chapter or chapter.get('part') is None:
        return None
    arc = chapter.get('arc') or ''
    part = chapter.get('part')
    if arc == 'new-pages':
        return 'New Pages\n\n#Malfoid'
    if str(part) == '0':
        return 'Cover Page of Issue 1 + 2.\n\n#Malfoid'
    found = re.fullmatch(r'issue-(\d+)', arc)
    if not found:
        return None
    issue = int(found.group(1))
    if issue == 1:
        return 'Draconia and Potter Comic (Part %s/5)\n\n#Malfoid' % part
    return 'Draconia/Potter Comic Issue %03d (Part %s/5)\n\n#Malfoid' % (issue, part)


def sample_comic_heading(series, chapter):
    """A caption that qualifies this numbered part. None for a year comic."""
    if starai_series(series):
        return sample_starai_heading(chapter)
    if not chapter or chapter.get('part') is None:
        return None
    arc = chapter.get('arc')
    for spec in comic_part_headings(series):
        if spec['arc'] == arc:
            return 'The %s #malfoid %s post.' % (comic_heading_ordinal(chapter['part']), spec['name'])
    return None


def match_comic_part_heading(text, series):
    """(arc, part, name) for a numbered comic page.

    DaPacemDomine is "The Nth #malfoid <name> post", including "very 1st".
    StarAI is an issue part, New Pages, or the Issue 001 covers. None when
    this series uses neither form or the text is not one of them.
    """
    if starai_series(series):
        return match_starai_heading(text, series)
    raw = text or ''
    for spec in comic_part_headings(series):
        pattern = (
            r'(?i)\bthe\s+(?:very\s+)?(\d+)(?:st|nd|rd|th)\s+'
            r'#malfoid\s+' + re.escape(spec['name']) + r'\s+post\b'
        )
        found = re.search(pattern, raw)
        if found:
            return spec['arc'], str(int(found.group(1))), spec['name']
    return None


def comic_headed_title(name, part):
    """Page title. Part 0 of an issue is the Covers entry, not "Part 0"."""
    if str(part) == '0' and str(name).startswith('Issue'):
        return 'Covers'
    return '%s Part %s' % (name, part)


def ensure_headed_arc(series, arc_id, title):
    """Return a named comic arc, creating it at the end when it is new.

    StarAI keeps New Pages last. A later issue is inserted before that section.
    """
    if not re.match(r'^[a-z0-9-]+$', arc_id or '') or arc_id == 'new':
        sys.exit('refusing comic arc %s' % arc_id)
    arcs = series.setdefault('arcs', [])
    for arc in arcs:
        if arc.get('id') == arc_id:
            return arc_id
    entry = {'id': arc_id, 'title': title}
    if starai_series(series) and arc_id != 'new-pages':
        for i, arc in enumerate(arcs):
            if arc.get('id') == 'new-pages':
                arcs.insert(i, entry)
                return arc_id
    arcs.append(entry)
    return arc_id


def find_comic_part(series, arc_id, part):
    want = sort_key({'part': part})
    for ch in series.get('chapters') or []:
        if ch.get('arc') != arc_id or ch.get('part') is None:
            continue
        if sort_key(ch) == want:
            return ch
    return None


def comic_part_title(year, part, caption):
    """Display title for a Pensieve page. A bare "Year N" stays "Year N"."""
    if part in (None, '', '1') and not re.search(r'(?i)\bpart\b', caption or ''):
        return 'Year %d' % int(year)
    return 'Year %d, part %s' % (int(year), part)


def comic_title_from_caption(caption):
    """A short chapter title from a caption that is not a Year/part label."""
    caption = (caption or '').strip().strip('"').strip()
    if not caption:
        return ''
    sentence = re.split(r'(?<=[.!?])\s+', caption, maxsplit=1)[0].strip().strip('"')
    if len(sentence) > 80:
        sentence = sentence[:77].rstrip() + '...'
    return sentence


# Cliff Cosmic's pages. #maldoid is the author's typo for #malfoid.
SNIPPET_TAG_RE = re.compile(r'(?i)#mal[fd]oid\b')


def comic_snippets(series):
    """True for unnumbered caption pages, oldest first, one post per page."""
    return bool((series or {}).get('snippets'))


def snippet_tagged(text):
    return SNIPPET_TAG_RE.search(text or '') is not None


def snippet_title(caption):
    """The caption as a page title. A trailing period is not part of the title.

    Numbered comics shorten a long caption to 80 characters. A snippet title
    is the caption itself: the first sentence, with a trailing period dropped.
    An ellipsis the author wrote stays.
    """
    caption = re.sub(r'\s+', ' ', (caption or '')).strip().strip('"').strip()
    if not caption:
        return ''
    sentence = re.split(r'(?<=[.!?])\s+', caption, maxsplit=1)[0].strip().strip('"')
    title = sentence or caption
    if title.endswith('...') or title.endswith('\u2026'):
        return title
    if title.endswith('.'):
        title = title[:-1].rstrip()
    return title


def caption_repeats_title(title, summary):
    """True when the summary is the title plus terminal punctuation."""
    a = (title or '').strip()
    b = (summary or '').strip()
    if not b:
        return True
    if b == a:
        return True
    return b.rstrip('.!?…') == a


def snippet_slug(series, title, post_id):
    """Stable path segment from the title. A repeat gets the post id's tail."""
    base = slug_piece(title) or ('scene-' + str(post_id)[-6:])
    if len(base) > 72:
        base = base[:72].rstrip('-')
    used = set()
    for ch in series.get('chapters') or []:
        if ch.get('slug'):
            used.add(ch['slug'])
    slug = base
    if slug in used:
        slug = (base[:64].rstrip('-') + '-' + str(post_id)[-4:])
    if slug in used or not re.match(r'^[a-z0-9-]+$', slug or ''):
        slug = 'scene-' + str(post_id)
    return slug


def comic_place_key(series, ch):
    """Year arcs stay in year order. Named arcs follow them, in arc-list order.

    Snippet pages are oldest first, by post id, and are not numbered.
    """
    if comic_snippets(series):
        pid = str((ch.get('post_ids') or ['0'])[0])
        n = int(pid) if pid.isdigit() else 10 ** 30
        return ((0, 0), 0, (n,))
    year = year_number_from_arc(ch.get('arc'))
    if year is not None:
        group = (0, year)
    else:
        ids = [a.get('id') for a in series.get('arcs') or []]
        arc = ch.get('arc')
        group = (1, ids.index(arc) if arc in ids else len(ids))
    if ch.get('part') is not None:
        return (group, 0, sort_key(ch))
    if ch.get('chapter') is not None:
        return (group, 1, sort_key(ch))
    return (group, 2, (10 ** 9,))


def insert_comic_entry(series, entry):
    """Insert a comic page in story order. Never a holding arc."""
    entry.pop('needs_review', None)
    entry.pop('text', None)
    if entry.get('arc') == 'new':
        sys.exit('refusing to place a comic page in the holding arc')
    key = comic_place_key(series, entry)
    for i, ch in enumerate(series['chapters']):
        if comic_place_key(series, ch) > key:
            series['chapters'].insert(i, entry)
            return
    series['chapters'].append(entry)


def next_comic_chapter(series, arc_id):
    nums = []
    for ch in series.get('chapters') or []:
        if ch.get('arc') != arc_id or ch.get('chapter') is None:
            continue
        head = str(ch['chapter']).split('.', 1)[0]
        if head.isdigit():
            nums.append(int(head))
    return (max(nums) + 1) if nums else 1


def comic_media_from_post(series, p, media_map, post_id):
    """Photo attachments, in attachment order. Filenames are <post id>-<n>.jpg.

    A snippet series also keeps a video or animated gif, as <post id>-<n>.mp4
    with a poster, the same way an extracted page vendors video. Year comics
    and numbered parts still skip video.
    """
    keys = ((p.get('attachments') or {}).get('media_keys')) or []
    allow_video = comic_snippets(series)
    items = []
    n = 0
    for key in keys:
        src = media_map.get(key) or {}
        kind = src.get('type') or 'photo'
        is_video = kind in ('video', 'animated_gif')
        if is_video and not allow_video:
            continue
        if is_video:
            url = best_video_url(src)
            if not url and not src.get('preview_image_url'):
                continue
            n += 1
            item = {
                'n': n,
                'type': 'video',
                'media_key': key,
                'alt_text': src.get('alt_text') or '',
                'width': src.get('width'),
                'height': src.get('height'),
                'source_url': url,
                'downloaded_from': url,
                'file': 'media/%s-%d.mp4' % (post_id, n),
            }
            item['repo_path'] = series_dir(series) + '/' + item['file']
            if src.get('duration_ms') is not None:
                item['duration_ms'] = src.get('duration_ms')
            variants = []
            for variant in src.get('variants') or []:
                if not isinstance(variant, dict) or not variant.get('url'):
                    continue
                one = {'content_type': variant.get('content_type'), 'url': variant.get('url')}
                if variant.get('bit_rate') is not None:
                    one['bit_rate'] = variant.get('bit_rate')
                variants.append(one)
            if variants:
                item['variants'] = variants
            poster_url = src.get('preview_image_url') or ''
            if poster_url:
                poster_dl = photo_download_url(poster_url)
                poster_file = 'media/%s-%d-poster.jpg' % (post_id, n)
                item['poster'] = {
                    'source_url': poster_dl or poster_url,
                    'downloaded_from': poster_dl or poster_url,
                    'width': src.get('width'),
                    'height': src.get('height'),
                    'file': poster_file,
                    'repo_path': series_dir(series) + '/' + poster_file,
                }
            items.append(item)
            continue
        url = src.get('url') or ''
        if not url and not src:
            continue
        n += 1
        download = photo_download_url(url) if url else ''
        item = {
            'n': n,
            'type': 'photo',
            'media_key': key,
            'alt_text': src.get('alt_text') or '',
            'width': src.get('width'),
            'height': src.get('height'),
            'source_url': download or url,
            'downloaded_from': download or url,
            'file': 'media/%s-%d.jpg' % (post_id, n),
        }
        item['repo_path'] = series_dir(series) + '/' + item['file']
        items.append(item)
    return items


def comic_record(series, p, media_map, year=None, part=None, chapter=None):
    """Sidecar record: caption and panels. No post body."""
    latest = latest_edit_id(p)
    caption = comic_caption(full_text(p))
    rec = {
        'caption': caption[:CAPTION_LIMIT],
        'edit_history_post_ids': edit_ids_of(p),
        'media': comic_media_from_post(series, p, media_map, latest),
    }
    if year is not None:
        rec['year'] = int(year)
    if part is not None:
        rec['part'] = str(part)
    if chapter is not None:
        rec['chapter'] = chapter
    return rec


def ingest_comics(series, rows, include_ids=None):
    """Comic pages only. Captions and panels, never a post body.

    A snippet series is unnumbered and oldest-first. A series with
    part_headings numbers its pages from "The Nth #malfoid <name> post".
    StarAI numbers its pages from issue labels. HarryDraconia has no such
    headings. include_ids are posts named with --include.
    """
    if comic_snippets(series):
        ingest_snippet_comics(series, rows, include_ids)
        return
    if starai_series(series) or comic_part_headings(series):
        ingest_headed_comics(series, rows)
        return
    _ingest_year_comics(series, rows)


def ingest_snippet_comics(series, rows, include_ids=None):
    """Unnumbered caption pages. Oldest first. Caption and media, never prose.

    An original post with #malfoid or the typo #maldoid, and an image or a
    video, is the next page. Replies, reposts, and quotes are skipped. The
    title is that caption with hashtags and t.co links removed. A later edit
    of a listed post replaces it and keeps the page slug. Nothing is marked
    needs_review and nothing is placed in a not-yet-placed arc.

    --include names one original post that qualifies even when the tag is
    absent. It still does not turn a reply, a repost, or a quote into a page,
    and a post with no image or video stays skipped.
    """
    include_ids = {str(x) for x in (include_ids or []) if x}
    seen = known_post_ids(series)
    side = load_sidecar(series)
    side_before = json.dumps(side, sort_keys=True)
    added, skipped = [], []
    arc_id = 'scenes'
    arc_title = 'Scenes'
    for arc in series.get('arcs') or []:
        if arc.get('id') and arc['id'] != 'new':
            arc_id = arc['id']
            arc_title = arc.get('title') or arc_title
            break
    ensure_headed_arc(series, arc_id, arc_title)
    for p, media in rows:
        pid = str(p['id'])
        latest = latest_edit_id(p)
        edits = edit_ids_of(p)
        touch_newest(series, pid, latest)
        if any(eid in seen for eid in edits):
            for ch in series['chapters']:
                if not (set(ch.get('post_ids') or []) & set(edits)):
                    continue
                old = str(ch['post_ids'][0])
                if latest not in seen and old.isdigit() and int(latest) > int(old):
                    ch['post_ids'][0] = latest
                    ch.pop('needs_review', None)
                    ch.pop('text', None)
                    caption = comic_caption(full_text(p))
                    title = snippet_title(caption)
                    if title:
                        ch['title'] = title
                    if caption:
                        ch['summary'] = caption[:CAPTION_LIMIT]
                    series.setdefault('skipped', {})[old] = 'earlier edit'
                    seen.add(latest)
                    prev = side.pop(old, None)
                    rec = comic_record(series, p, media)
                    if prev:
                        carry_media_hashes(series, prev, rec)
                    side[latest] = rec
                    cache_post(series, latest, p, {})
                    added.append((latest, 'latest edit', ch.get('title') or ''))
                break
            _skip_other_edits(series, seen, edits, latest, 'earlier edit')
            continue
        refs = ref_map(p)
        if 'retweeted' in refs:
            remember_skipped(series, seen, latest, 'repost')
            skipped.append((latest, 'repost'))
            continue
        if 'replied_to' in refs:
            remember_skipped(series, seen, latest, 'reply')
            skipped.append((latest, 'reply'))
            continue
        if 'quoted' in refs:
            remember_skipped(series, seen, latest, 'quote post')
            skipped.append((latest, 'quote post'))
            continue
        named = bool(include_ids & set(edits))
        if not named and not snippet_tagged(full_text(p)):
            remember_skipped(series, seen, latest, 'not a malfoid comic')
            _skip_other_edits(series, seen, edits, latest, 'earlier edit')
            skipped.append((latest, 'not a malfoid comic'))
            continue
        items = comic_media_from_post(series, p, media, latest)
        if not items:
            remember_skipped(series, seen, latest, 'not a comic page')
            _skip_other_edits(series, seen, edits, latest, 'earlier edit')
            skipped.append((latest, 'not a comic page'))
            continue
        _skip_other_edits(series, seen, edits, latest, 'earlier edit')
        date = (p.get('created_at') or '')[:10]
        caption = comic_caption(full_text(p))
        title = snippet_title(caption) or 'Untitled'
        entry = {
            'arc': arc_id,
            'post_ids': [latest],
            'title': title,
            'slug': snippet_slug(series, title, latest),
        }
        if caption:
            entry['summary'] = caption[:CAPTION_LIMIT]
        if date:
            entry['date'] = date
        entry.pop('text', None)
        entry.pop('needs_review', None)
        cache_post(series, latest, p, {})
        insert_comic_entry(series, entry)
        side[latest] = comic_record(series, p, media)
        seen.add(latest)
        ADDED_THIS_RUN.add(latest)
        added.append((latest, entry['arc'], entry['title']))
    if json.dumps(side, sort_keys=True) != side_before:
        save_sidecar(series, side)
    print('[%s] Added %d new page(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s]' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def _ingest_year_comics(series, rows):
    """HarryDraconia: comic pages only. Captions and panels, never a post body.

    A "Year N" or "Year N, part M" caption joins that year as its next part,
    including a reply in the Pensieve thread. Those parts are listed before
    that year's chapters. Any other original post with panels is the next
    chapter of the latest year. Other replies, reposts, quotes, and posts
    with no panels are skipped. A post older than the first listed page is
    not a page: the earlier scattershot posts were gathered into the Pensieve
    and are not separate entries. Nothing is marked needs_review and nothing
    is placed in a not-yet-placed arc.
    """
    seen = known_post_ids(series)
    side = load_sidecar(series)
    side_before = json.dumps(side, sort_keys=True)
    added, skipped = [], []
    listed = [int(pid) for ch in series.get('chapters') or []
              for pid in ch.get('post_ids') or [] if str(pid).isdigit()]
    floor = min(listed) if listed else 0
    for p, media in rows:
        pid = str(p['id'])
        latest = latest_edit_id(p)
        edits = edit_ids_of(p)
        touch_newest(series, pid, latest)
        if any(eid in seen for eid in edits):
            for ch in series['chapters']:
                if not (set(ch.get('post_ids') or []) & set(edits)):
                    continue
                old = str(ch['post_ids'][0])
                if latest not in seen and old.isdigit() and int(latest) > int(old):
                    ch['post_ids'][0] = latest
                    ch.pop('needs_review', None)
                    ch.pop('text', None)
                    series.setdefault('skipped', {})[old] = 'earlier edit'
                    seen.add(latest)
                    prev = side.pop(old, None)
                    rec = comic_record(
                        series, p, media,
                        year_number_from_arc(ch.get('arc')),
                        ch.get('part'), ch.get('chapter'))
                    if prev:
                        carry_media_hashes(series, prev, rec)
                    side[latest] = rec
                    added.append((latest, 'latest edit', ch.get('title') or ''))
                break
            for eid in edits:
                if eid == latest:
                    continue
                if eid not in seen and eid not in series.get('excluded', {}):
                    remember_skipped(series, seen, eid, 'earlier edit')
            continue
        if floor and latest.isdigit() and int(latest) < floor:
            remember_skipped(series, seen, latest, 'not part of the listed comics')
            skipped.append((latest, 'not part of the listed comics'))
            continue
        refs = ref_map(p)
        if 'retweeted' in refs:
            remember_skipped(series, seen, latest, 'repost')
            skipped.append((latest, 'repost'))
            continue
        caption = comic_caption(full_text(p))
        year, part = comic_year_part(caption)
        # A Pensieve reply whose whole caption is "Year N" or "Year N, part M"
        # is that year's next part. Any other reply is not a page.
        if 'replied_to' in refs and year is None:
            remember_skipped(series, seen, latest, 'reply')
            skipped.append((latest, 'reply'))
            continue
        if 'quoted' in refs:
            remember_skipped(series, seen, latest, 'quote post')
            skipped.append((latest, 'quote post'))
            continue
        items = comic_media_from_post(series, p, media, latest)
        if not items:
            remember_skipped(series, seen, latest, 'not a comic page')
            skipped.append((latest, 'not a comic page'))
            continue
        date = (p.get('created_at') or '')[:10]
        entry = {'post_ids': [latest]}
        if date:
            entry['date'] = date
        if year is not None:
            entry['arc'] = ensure_year_arc(series, year)
            entry['part'] = str(part)
            entry['title'] = comic_part_title(year, part, caption)
            entry['summary'] = ('Posted %s.' % date) if date else entry['title']
            # A caption longer than the year label is the author's note for the page.
            if caption and len(caption) > len(entry['title']) + 2:
                entry['summary'] = caption[:CAPTION_LIMIT]
            rec = comic_record(series, p, media, year, part, None)
        else:
            arc_id = default_arc(series, None)
            if year_number_from_arc(arc_id) is None:
                arc_id = ensure_year_arc(series, 1)
            entry['arc'] = arc_id
            entry['chapter'] = next_comic_chapter(series, arc_id)
            entry['title'] = comic_title_from_caption(caption) or ('Chapter %s' % entry['chapter'])
            entry['summary'] = caption[:CAPTION_LIMIT] if caption else (
                ('Posted %s.' % date) if date else '')
            rec = comic_record(series, p, media, year_number_from_arc(arc_id), None, entry['chapter'])
        entry.pop('text', None)
        entry.pop('needs_review', None)
        cache_post(series, latest, p, {})
        insert_comic_entry(series, entry)
        side[latest] = rec
        seen.add(latest)
        added.append((latest, entry['arc'], entry['title']))
    if json.dumps(side, sort_keys=True) != side_before:
        save_sidecar(series, side)
    print('[%s] Added %d new page(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s]' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def _skip_other_edits(series, seen, edits, latest, why):
    for eid in edits:
        if eid == latest or eid in seen:
            continue
        remember_skipped(series, seen, eid, why)


def ingest_headed_comics(series, rows):
    """Numbered parts for one author. Captions and panels, never a post body.

    A post whose text matches "The Nth #malfoid <name> post" is part N of
    that heading's arc. "very 1st" is part 1. The page title is
    "<name> Part N". The summary is the post caption, with hashtags and
    t.co links removed, not a retelling. A quote of the previous part is
    kept and is not stored. Replies, reposts, posts with no images, and
    posts that do not match a heading are skipped. A later edit of the
    same post replaces that part. A different post that repeats the part
    number is skipped. Nothing is marked needs_review and nothing is
    placed in a not-yet-placed arc.
    """
    seen = known_post_ids(series)
    side = load_sidecar(series)
    side_before = json.dumps(side, sort_keys=True)
    added, skipped = [], []
    listed = [int(pid) for ch in series.get('chapters') or []
              for pid in ch.get('post_ids') or [] if str(pid).isdigit()]
    floor = min(listed) if listed else 0
    for p, media in rows:
        pid = str(p['id'])
        latest = latest_edit_id(p)
        edits = edit_ids_of(p)
        touch_newest(series, pid, latest)
        if any(eid in seen for eid in edits):
            for ch in series['chapters']:
                if not (set(ch.get('post_ids') or []) & set(edits)):
                    continue
                old = str(ch['post_ids'][0])
                if latest not in seen and old.isdigit() and int(latest) > int(old):
                    ch['post_ids'][0] = latest
                    ch.pop('needs_review', None)
                    ch.pop('text', None)
                    match = match_comic_part_heading(full_text(p), series)
                    if match:
                        _arc, part, name = match
                        ch['part'] = str(part)
                        ch['title'] = comic_headed_title(name, part)
                    caption = comic_caption(full_text(p))
                    if caption:
                        ch['summary'] = caption[:CAPTION_LIMIT]
                    series.setdefault('skipped', {})[old] = 'earlier edit'
                    seen.add(latest)
                    prev = side.pop(old, None)
                    rec = comic_record(
                        series, p, media, None, ch.get('part'), ch.get('chapter'))
                    if prev:
                        carry_media_hashes(series, prev, rec)
                    side[latest] = rec
                    added.append((latest, 'latest edit', ch.get('title') or ''))
                break
            _skip_other_edits(series, seen, edits, latest, 'earlier edit')
            continue
        if floor and latest.isdigit() and int(latest) < floor:
            remember_skipped(series, seen, latest, 'not part of the listed comics')
            _skip_other_edits(series, seen, edits, latest, 'earlier edit')
            skipped.append((latest, 'not part of the listed comics'))
            continue
        refs = ref_map(p)
        if 'retweeted' in refs:
            remember_skipped(series, seen, latest, 'repost')
            skipped.append((latest, 'repost'))
            continue
        if 'replied_to' in refs:
            remember_skipped(series, seen, latest, 'reply')
            skipped.append((latest, 'reply'))
            continue
        if starai_series(series):
            early = comic_media_from_post(series, p, media, latest)
            if not early:
                remember_skipped(series, seen, latest, 'not a comic page')
                skipped.append((latest, 'not a comic page'))
                continue
            if len(early) < 2:
                remember_skipped(series, seen, latest, 'single-image illustration')
                skipped.append((latest, 'single-image illustration'))
                continue
        match = match_comic_part_heading(full_text(p), series)
        if match is None:
            remember_skipped(series, seen, latest, 'not part of the listed comics')
            _skip_other_edits(series, seen, edits, latest, 'earlier edit')
            skipped.append((latest, 'not part of the listed comics'))
            continue
        arc_id, part, name = match
        items = comic_media_from_post(series, p, media, latest)
        if not items:
            remember_skipped(series, seen, latest, 'not a comic page')
            skipped.append((latest, 'not a comic page'))
            continue
        if starai_series(series) and len(items) < 2:
            remember_skipped(series, seen, latest, 'single-image illustration')
            skipped.append((latest, 'single-image illustration'))
            continue
        _skip_other_edits(series, seen, edits, latest, 'earlier edit of part %s' % part)
        existing = find_comic_part(series, arc_id, part)
        date = (p.get('created_at') or '')[:10]
        caption = comic_caption(full_text(p))
        title = comic_headed_title(name, part)
        if existing:
            old = str((existing.get('post_ids') or [''])[0])
            same_post = old in set(edits)
            if same_post and latest != old and old.isdigit() and int(latest) > int(old):
                existing['post_ids'] = [latest]
                existing.pop('needs_review', None)
                existing.pop('text', None)
                existing['title'] = title
                if caption:
                    existing['summary'] = caption[:CAPTION_LIMIT]
                if date:
                    existing['date'] = date
                series.setdefault('skipped', {})[old] = 'earlier edit of part %s' % part
                seen.add(old)
                seen.add(latest)
                prev = side.pop(old, None)
                rec = comic_record(series, p, media, None, part, None)
                if prev:
                    carry_media_hashes(series, prev, rec)
                side[latest] = rec
                cache_post(series, latest, p, {})
                added.append((latest, 'latest edit', title))
            else:
                why = ('earlier edit of part %s' % part) if same_post else ('duplicate part %s' % part)
                remember_skipped(series, seen, latest, why)
                skipped.append((latest, why))
            continue
        ensure_headed_arc(series, arc_id, name)
        entry = {
            'arc': arc_id,
            'part': str(part),
            'post_ids': [latest],
            'title': title,
            'summary': caption[:CAPTION_LIMIT] if caption else (
                ('Posted %s.' % date) if date else title),
        }
        if date:
            entry['date'] = date
        entry.pop('text', None)
        entry.pop('needs_review', None)
        cache_post(series, latest, p, {})
        insert_comic_entry(series, entry)
        side[latest] = comic_record(series, p, media, None, part, None)
        seen.add(latest)
        added.append((latest, entry['arc'], entry['title']))
    if json.dumps(side, sort_keys=True) != side_before:
        save_sidecar(series, side)
    print('[%s] Added %d new page(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s]' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def year_skip_reason(p):
    """Why a post is not a Year/Chapter. A bare #Malfoid is not enough."""
    refs = ref_map(p)
    if 'retweeted' in refs:
        return 'repost'
    text = full_text(p) or ''
    if PATREON_CHAPTER_RE.search(text):
        return 'Patreon announcement, not a chapter'
    if DELINQUENT_RE.search(text):
        return 'not a Flirt chapter'
    if SCHEDULING_RE.search(text):
        return 'scheduling or apology post, not a chapter'
    if 'replied_to' in refs:
        return 'reply'
    if 'quoted' in refs:
        return 'quote post (not a Year/Chapter)'
    return 'not a Year/Chapter'


STATUS_RE = re.compile(r'/(?:status|statuses)/\d+')
TCO_TAIL_RE = re.compile(r'\s*(https://t\.co/\w+)\s*$')
LETTER_CSS_MARK = '/* extracted letters */\n'
COMIC_READER_MARK = '/* comic reader */\n'
GLOSS_MARK = '/* translation gloss */\n'
# Tap toggles the tooltip. Hover is CSS, and only for a fine pointer, so a
# phone tap does not leave a sticky hover. Keyboard focus uses :focus-visible.
# ES5 so an older phone can still open the translation.
GLOSS_SCRIPT = '''<script>
(function () {
  var terms = document.querySelectorAll('.gloss-term');
  function tipOf(btn) {
    var id = btn.getAttribute('aria-describedby');
    return id ? document.getElementById(id) : null;
  }
  function place(btn) {
    var tip = tipOf(btn);
    if (!tip) return;
    tip.style.left = '0px';
    tip.style.top = '';
    tip.style.bottom = '';
    var pad = 8;
    var r = tip.getBoundingClientRect();
    if (r.right > window.innerWidth - pad)
      tip.style.left = Math.round(window.innerWidth - pad - r.right) + 'px';
    r = tip.getBoundingClientRect();
    if (r.left < pad) {
      var left = parseFloat(tip.style.left || '0');
      tip.style.left = Math.round(left + (pad - r.left)) + 'px';
    }
    r = tip.getBoundingClientRect();
    if (r.top < pad) {
      tip.style.bottom = 'auto';
      tip.style.top = 'calc(100% + .4rem)';
    }
  }
  function closeAll() {
    for (var i = 0; i < terms.length; i++)
      terms[i].setAttribute('aria-expanded', 'false');
  }
  for (var i = 0; i < terms.length; i++) {
    (function (btn) {
      btn.addEventListener('click', function (e) {
        e.preventDefault();
        var open = btn.getAttribute('aria-expanded') === 'true';
        closeAll();
        if (open) {
          if (e.detail !== 0) btn.blur();
          return;
        }
        btn.setAttribute('aria-expanded', 'true');
        place(btn);
      });
      btn.addEventListener('mouseenter', function () { place(btn); });
      btn.addEventListener('focus', function () { place(btn); });
    })(terms[i]);
  }
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' && e.key !== 'Esc' && e.keyCode !== 27) return;
    closeAll();
    var active = document.activeElement;
    if (active && active.classList && active.classList.contains('gloss-term'))
      active.blur();
  });
  document.addEventListener('click', function (e) {
    var node = e.target;
    while (node && node !== document) {
      if (node.classList && node.classList.contains('gloss')) return;
      node = node.parentNode;
    }
    closeAll();
  });
})();
</script>
'''


def entities_of(p):
    ents = (p.get('entities') or {}).get('urls') or []
    return [u for u in ents if isinstance(u, dict)]


def collected_entities(p):
    """Union of post and note_tweet URLs. The note carries links the truncated text omits."""
    found = []
    seen = set()
    sources = []
    ent = p.get('entities')
    if isinstance(ent, dict):
        sources.append(ent)
    note = p.get('note_tweet') or p.get('note_post') or {}
    if isinstance(note, dict) and isinstance(note.get('entities'), dict):
        sources.append(note['entities'])
    for src in sources:
        for u in src.get('urls') or []:
            if not isinstance(u, dict):
                continue
            key = u.get('url') or u.get('expanded_url') or u.get('unwound_url')
            if not key or key in seen:
                continue
            seen.add(key)
            found.append(u)
    return found


def strip_trailing_pointer(text, p):
    """Drop a trailing t.co that points at this post's media or a quoted status.

    Used only when the body came from the plain text field. note_tweet text is
    kept verbatim. Nothing earlier in the letter is removed.
    """
    ents = entities_of(p)
    stripped = []
    while text:
        m = TCO_TAIL_RE.search(text)
        if not m:
            break
        url = m.group(1)
        ent = None
        for u in ents:
            if u.get('url') == url:
                ent = u
                break
        if not ent:
            break
        expanded = ent.get('expanded_url') or ent.get('unwound_url') or ''
        if ent.get('media_key') or STATUS_RE.search(expanded):
            text = text[:m.start()].rstrip()
            stripped.append({
                'url': url,
                'expanded_url': expanded,
                'why': 'media link' if ent.get('media_key') else 'quote-of-previous-part link'})
            continue
        break
    return text, stripped


def letter_source_text(p):
    note = (p.get('note_tweet') or p.get('note_post') or {}).get('text')
    if note:
        return note, 'note_tweet', []
    text, stripped = strip_trailing_pointer(p.get('text') or '', p)
    return text, 'text', stripped


def extract_source_text(p):
    """Text for one extract page in a mixed series.

    The full note_tweet wins. Otherwise the post text. A trailing t.co that
    points at this post's media or a quoted status is removed, because the
    page shows the media itself and does not repeat the quote. Any other
    trailing t.co is replaced by its expanded URL.
    """
    note = (p.get('note_tweet') or p.get('note_post') or {}).get('text')
    if note:
        text, source = note, 'note_tweet'
    else:
        text, source = p.get('text') or '', 'text'
    ents = collected_entities(p)
    stripped = []
    while text:
        m = TCO_TAIL_RE.search(text)
        if not m:
            break
        url = m.group(1)
        ent = None
        for u in ents:
            if u.get('url') == url:
                ent = u
                break
        if not ent:
            break
        expanded = ent.get('expanded_url') or ent.get('unwound_url') or ''
        if ent.get('media_key') or STATUS_RE.search(expanded):
            text = text[:m.start()].rstrip()
            stripped.append({
                'url': url,
                'expanded_url': expanded,
                'why': 'media link' if ent.get('media_key') else 'quote link'})
            continue
        if expanded and expanded != url:
            text = text[:m.start(1)] + expanded + text[m.end(1):]
            stripped.append({
                'url': url,
                'expanded_url': expanded,
                'why': 'expanded link'})
        break
    return text, source, stripped


def part_from_text(text, series=None):
    # match_letter_heading strips first. NBSP is stripped there and is not \\s.
    part, caption, offset, _sub = match_letter_heading(text, series)
    return part, caption, offset


def media_part_label(part, subsection):
    """File label for one part. A later subsection must not reuse part-1-1.jpg."""
    label = str(part).replace('.', '-') if part else ''
    path = ''
    if isinstance(subsection, dict):
        path = subsection.get('path') or ''
    if path and not re.match(r'^[a-z0-9-]+$', path):
        sys.exit('unsafe subsection path: %s' % path)
    if path and label:
        return '%s-%s' % (path, label)
    return label or None


def photo_download_url(url):
    if not url:
        return ''
    base = re.sub(r'\.(?:jpg|jpeg|png|webp)(?:\?.*)?$', '', url, flags=re.I)
    return base + '?format=jpg&name=orig'


def best_video_url(media):
    variants = media.get('variants') or []
    mp4s = [v for v in variants if v.get('content_type') == 'video/mp4' and v.get('url')]
    if not mp4s:
        return media.get('url') or ''
    best = max(mp4s, key=lambda v: v.get('bit_rate') or 0)
    return best['url']


def media_filename(part, n, kind, post_id=None):
    label = str(part).replace('.', '-') if part else ('post-%s' % post_id)
    if kind == 'video':
        return 'media/part-%s-%d.mp4' % (label, n)
    if kind == 'poster':
        return 'media/part-%s-%d-poster.jpg' % (label, n)
    return 'media/part-%s-%d.jpg' % (label, n)


def media_items_from_post(series, p, media_map, part, post_id):
    keys = ((p.get('attachments') or {}).get('media_keys')) or []
    handle = series['author']['username']
    items = []
    n = 0
    for key in keys:
        src = media_map.get(key) or {}
        n += 1
        is_video = (src.get('type') or 'photo') in ('video', 'animated_gif')
        kind = 'video' if is_video else 'photo'
        item = {
            'n': n,
            'type': kind,
            'media_key': key,
            'alt_text': src.get('alt_text') or '',
            'width': src.get('width'),
            'height': src.get('height')}
        if is_video:
            variants = []
            for v in src.get('variants') or []:
                if not isinstance(v, dict) or not v.get('url'):
                    continue
                one = {'content_type': v.get('content_type'), 'url': v.get('url')}
                if v.get('bit_rate') is not None:
                    one['bit_rate'] = v.get('bit_rate')
                variants.append(one)
            url = best_video_url(src)
            item['source_url'] = url
            item['downloaded_from'] = url
            item['file'] = media_filename(part, n, 'video', post_id)
            item['repo_path'] = series_dir(series) + '/' + item['file']
            if src.get('duration_ms') is not None:
                item['duration_ms'] = src.get('duration_ms')
            if variants:
                item['variants'] = variants
            poster_url = src.get('preview_image_url') or ''
            if poster_url:
                poster_file = media_filename(part, n, 'poster', post_id)
                item['poster'] = {
                    'source_url': poster_url,
                    'width': src.get('width'),
                    'height': src.get('height'),
                    'file': poster_file,
                    'repo_path': series_dir(series) + '/' + poster_file}
            item['x_media_permalink'] = 'https://x.com/%s/status/%s/video/%d' % (handle, post_id, n)
        else:
            url = src.get('url') or ''
            item['source_url'] = url
            item['downloaded_from'] = photo_download_url(url)
            item['file'] = media_filename(part, n, 'photo', post_id)
            item['repo_path'] = series_dir(series) + '/' + item['file']
            item['x_media_permalink'] = 'https://x.com/%s/status/%s/photo/%d' % (handle, post_id, n)
        items.append(item)
    return items


def order_letter_record(rec):
    keys = ('year', 'chapter', 'part', 'subsection', 'text_source', 'heading', 'body_offset', 'text',
            'translations', 'quoted_post_id', 'edit_history_post_ids', 'entities_urls',
            'stripped_trailing_links', 'media')
    out = {}
    for key in keys:
        if key not in rec:
            continue
        if rec[key] is None and key not in ('quoted_post_id', 'heading'):
            continue
        out[key] = rec[key]
    for key, val in rec.items():
        if key not in out:
            out[key] = val
    return out


def build_letter_record(series, p, media_map, part=None):
    text, source, stripped = letter_source_text(p)
    found, _caption, offset, sub = match_letter_heading(text, series)
    if part is None:
        part = found
    latest = latest_edit_id(p)
    label = media_part_label(part, sub)
    rec = {
        'text_source': source,
        'heading': _caption,
        'body_offset': offset if offset is not None else 0,
        'text': text,
        'quoted_post_id': ref_map(p).get('quoted'),
        'edit_history_post_ids': edit_ids_of(p),
        'entities_urls': entities_of(p),
        'media': media_items_from_post(series, p, media_map, label, latest)}
    if part:
        rec['part'] = str(part)
    if sub and sub.get('path'):
        rec['subsection'] = sub['id']
    if stripped:
        rec['stripped_trailing_links'] = stripped
    return order_letter_record(rec)


def build_extract_record(series, p, media_map):
    """Sidecar text for one extract chapter. The chapter row stays a caption."""
    text, source, stripped = extract_source_text(p)
    latest = latest_edit_id(p)
    rec = {
        'text_source': source,
        'heading': '',
        'body_offset': 0,
        'text': text,
        'quoted_post_id': ref_map(p).get('quoted'),
        'edit_history_post_ids': edit_ids_of(p),
        'entities_urls': collected_entities(p),
        'media': media_items_from_post(series, p, media_map, None, latest)}
    if stripped:
        rec['stripped_trailing_links'] = stripped
    return order_letter_record(rec)


def build_year_record(series, p, media_map, year, chapter):
    """Full note_tweet for one Year chapter. The heading stays in the text.

    body_offset is the end of the Year/Chapter heading, the same cut Letters
    uses. Hashtags and the author note above that rule sit inside the heading.
    Media filenames include the year so a later Year 5 Chapter 1 does not
    collide with Year 4 Chapter 1.
    """
    text, source, _stripped = letter_source_text(p)
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    m = YEAR_HEADING_RE.search(text)
    latest = latest_edit_id(p)
    label = '%s-%s' % (year, chapter)
    rec = {
        'year': int(year),
        'chapter': chapter,
        'text_source': source,
        'heading': 'Year %d, Chapter %s' % (int(year), chapter),
        'body_offset': m.end() if m else 0,
        'text': text,
        'quoted_post_id': ref_map(p).get('quoted'),
        'edit_history_post_ids': edit_ids_of(p),
        'entities_urls': collected_entities(p),
        'media': media_items_from_post(series, p, media_map, label, latest)}
    return order_letter_record(rec)


def sidecar_path(series):
    return os.path.join(ROOT, series_dir(series), 'letters.json')


def sidecar_sort_key(item):
    pid, rec = item
    rec = rec or {}
    if rec.get('year') is not None and rec.get('chapter') is not None:
        return (0, 0, '', (int(rec['year']),) + sort_key({'chapter': rec['chapter']}), pid)
    part = rec.get('part')
    if part:
        sub = rec.get('subsection') or ''
        rank = 1 if sub else 0
        return (0, rank, sub, tuple(int(x) for x in str(part).split('.')), pid)
    return (1, 0, '', (10 ** 9,), pid)


def load_sidecar(series):
    path = sidecar_path(series)
    if not os.path.exists(path):
        return {}
    with open(path, encoding='utf-8') as f:
        data = json.load(f)
    if not isinstance(data, dict):
        sys.exit('letter sidecar is not an object: %s' % path)
    return data


def save_sidecar(series, side):
    path = sidecar_path(series)
    folder = os.path.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    ordered = dict(sorted(side.items(), key=sidecar_sort_key))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(ordered, f, ensure_ascii=False, indent=1)
        f.write('\n')


def safe_media_path(series, rel):
    rel = (rel or '').replace('\\', '/').lstrip('/')
    parts = rel.split('/')
    if not rel or any(part in ('', '..') for part in parts):
        sys.exit('unsafe media path: %s' % rel)
    root = os.path.realpath(os.path.join(ROOT, series_dir(series)))
    dest = os.path.realpath(os.path.join(root, rel))
    if dest != root and not dest.startswith(root + os.sep):
        sys.exit('unsafe media path: %s' % rel)
    return dest


def hash_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 16), b''):
            h.update(chunk)
    return h.hexdigest()


def remove_media_file(series, rel):
    if not rel:
        return
    dest = safe_media_path(series, rel)
    if os.path.isfile(dest):
        os.remove(dest)


def remove_media_files(series, item):
    remove_media_file(series, item.get('file'))
    poster = item.get('poster') or {}
    remove_media_file(series, poster.get('file'))


def carry_media_hashes(series, old, new):
    """Keep bytes and sha256 when the same media file is still the one on disk.
    A replaced picture is deleted so --fetch-media downloads the new one."""
    if not old:
        return new
    old_items = old.get('media') or []
    by_key = {m.get('media_key'): m for m in old_items}
    for item in new.get('media') or []:
        prev = by_key.get(item.get('media_key'))
        if prev and prev.get('sha256') and prev.get('file') == item.get('file'):
            item['sha256'] = prev['sha256']
            if prev.get('bytes') is not None:
                item['bytes'] = prev['bytes']
            prev_poster = prev.get('poster') or {}
            poster = item.get('poster') or {}
            if poster and prev_poster.get('sha256') and prev_poster.get('file') == poster.get('file'):
                poster['sha256'] = prev_poster['sha256']
                if prev_poster.get('bytes') is not None:
                    poster['bytes'] = prev_poster['bytes']
        else:
            remove_media_files(series, item)
    new_keys = {m.get('media_key') for m in (new.get('media') or [])}
    for item in old_items:
        if item.get('media_key') not in new_keys:
            remove_media_files(series, item)
    return new


def part_post_ids(series, side):
    ids = {pid for ch in series['chapters'] for pid in ch['post_ids']}
    for rec in (side or {}).values():
        if rec.get('part'):
            for eid in rec.get('edit_history_post_ids') or []:
                ids.add(str(eid))
    return ids


def lookup_letter(side, pid):
    if pid in side:
        return side[pid]
    for rec in side.values():
        hist = [str(x) for x in (rec.get('edit_history_post_ids') or [])]
        if pid in hist:
            return rec
    return None


def posted_summary(date, media):
    if not date:
        return ''
    if any((m.get('type') == 'video') for m in media or []):
        return 'Posted %s. Includes a video.' % date
    return 'Posted %s.' % date


def normalize_letter_breaks(text):
    return (text or '').replace('\u2028', '\n').replace('\u2029', '\n')


def letter_body(text, body_offset):
    """Drop the heading line. Keep every later line, including NBSP-only lines."""
    text = normalize_letter_breaks(text)
    body = text[int(body_offset or 0):]
    nl = body.find('\n')
    if nl != -1 and body[:nl].strip(' \t') == '':
        body = body[nl + 1:]
    return body.lstrip('\n')


HASHTAG_LINE_RE = re.compile(r'^(?:\s*#[A-Za-z0-9_]+)+\s*$')
TRAILING_TCO_RE = re.compile(r'[ \t]*https://t\.co/[A-Za-z0-9]+[ \t]*$')
# "A/N", "AN:", "A.N.", or "Author's note". A sentence that starts with "An" is prose.
AUTHOR_NOTE_RE = re.compile(
    r"(?i)^\s*(?:a/n\b|an:\s|a\.n\.(?:\s|$)|author'?s note\b)"
)
PATREON_WORD_RE = re.compile(r'(?i)\bpatreon\b')
# Short end notes only. The broader scheduling skip (which matches "sorry")
# is for whole posts that are not chapters, and must not run on story prose.
SCHED_NOTE_RE = re.compile(
    r'(?i)\b(?:twice a week|no chapter today|updates may be|updates will be|'
    r'i hope you enjoy it|more is on my patreon|check it out on my patreon)\b'
)


def _tco_is_end_note(url, urls):
    """A trailing t.co is an end note when it points at Patreon, a status, or media.

    With no entity list, a trailing t.co is treated as that note. A link whose
    expansion is something else stays in the prose.
    """
    if not urls:
        return True
    ent = None
    for u in urls:
        if u.get('url') == url:
            ent = u
            break
    if ent is None:
        return True
    expanded = (ent.get('expanded_url') or ent.get('unwound_url') or '')
    if 'patreon.com' in expanded.lower():
        return True
    if STATUS_RE.search(expanded):
        return True
    if ent.get('media_key'):
        return True
    return False


def _strip_trailing_note_links(para, urls):
    text = para.rstrip()
    while True:
        m = TRAILING_TCO_RE.search(text)
        if not m:
            break
        found = re.search(r'https://t\.co/[A-Za-z0-9]+', m.group(0))
        if not found or not _tco_is_end_note(found.group(0), urls):
            break
        text = text[:m.start()].rstrip()
    return text


def _paragraph_bounds(lines, at_end):
    if at_end:
        end = len(lines)
        while end > 0 and not lines[end - 1].strip():
            end -= 1
        start = end
        while start > 0 and lines[start - 1].strip():
            start -= 1
        return start, end
    start = 0
    while start < len(lines) and not lines[start].strip():
        start += 1
    end = start
    while end < len(lines) and lines[end].strip():
        end += 1
    return start, end


def _is_author_note(para, allow_rule):
    s = para.strip()
    if not s:
        return True
    if allow_rule and s == '---':
        return True
    if HASHTAG_LINE_RE.match(s):
        return True
    if PATREON_WORD_RE.search(s):
        return True
    if AUTHOR_NOTE_RE.match(s):
        return True
    if len(s) <= 400 and SCHED_NOTE_RE.search(s):
        return True
    return False


def clean_flirt_extract(text, urls=None):
    """Strip hashtags and author notes from a Year chapter body.

    The heading, including the opening hashtags and any note above Year, is
    already removed by body_offset. What remains to remove is a leading note
    of the same kind, a trailing A/N, a Patreon plug, a short scheduling note,
    trailing t.co links that point at a status or a Patreon post, a hashtag-only
    line, and a leftover trailing rule that only separated that note. A scene
    break that still has prose after it stays. The chapter prose stays intact.
    """
    urls = urls or []
    text = normalize_letter_breaks(text or '').strip('\n')
    if not text:
        return ''
    lines = text.split('\n')
    while lines:
        start, end = _paragraph_bounds(lines, at_end=False)
        if start >= len(lines):
            lines = []
            break
        para = '\n'.join(lines[start:end])
        if not _is_author_note(para, allow_rule=False):
            if start:
                del lines[:start]
            break
        del lines[:end]
    while lines:
        start, end = _paragraph_bounds(lines, at_end=True)
        if start >= end:
            break
        para = '\n'.join(lines[start:end])
        trimmed = _strip_trailing_note_links(para, urls)
        if trimmed != para.rstrip():
            if not trimmed.strip() or _is_author_note(trimmed, allow_rule=True):
                del lines[start:end]
                continue
            lines[start:end] = trimmed.split('\n')
            continue
        if _is_author_note(para, allow_rule=True):
            del lines[start:end]
            continue
        break
    return '\n'.join(lines).strip('\n')


def letter_plain(ch, side):
    chunks = []
    media = []
    ids = [str(x) for x in (ch.get('post_ids') or [])]
    if not ids:
        sys.exit('letter part %s has no post id' % ch.get('part'))
    for i, pid in enumerate(ids):
        rec = lookup_letter(side, pid)
        if rec is None:
            sys.exit('no extracted letter for %s (part %s)' % (pid, ch.get('part')))
        if i == 0:
            chunks.append(letter_body(rec.get('text'), rec.get('body_offset') or 0))
        else:
            extra = normalize_letter_breaks(rec.get('text')).strip('\n')
            if extra:
                chunks.append(extra)
        media.extend(rec.get('media') or [])
    return '\n\n'.join(chunks), media


def sort_key(entry):
    raw = entry.get('part', entry.get('chapter'))
    if raw is None:
        return (10 ** 9,)
    return tuple(int(x) for x in str(raw).split('.'))


def label_of(entry):
    raw = entry.get('part', entry.get('chapter'))
    if isinstance(raw, float) and raw == int(raw):
        return str(int(raw))
    return str(raw)


def known_post_ids(series):
    ids = {pid for ch in series['chapters'] for pid in ch['post_ids']}
    ids |= set(series.get('excluded', {}))
    ids |= set(series.get('skipped', {}))
    return ids


def remember_skipped(series, seen, pid, why):
    if pid in seen:
        return
    series.setdefault('skipped', {})[pid] = why
    seen.add(pid)


def looks_like_short(p, known_ids):
    """A Malfoid short is an original post (not a reply, not a quote) that
    mentions Malfoid and has an image. A long reply to a known short is kept
    as a possible thread continuation. It is not marked needs_review."""
    refs = ref_map(p)
    if 'retweeted' in refs:
        return False, 'repost'
    if 'quoted' in refs:
        return False, "quote post (commentary on someone else's work)"
    if 'replied_to' in refs:
        if refs['replied_to'] in known_ids and len(clean(full_text(p))) > 200:
            return True, 'possible thread continuation of %s (consider --attach)' % refs['replied_to']
        return False, 'reply'
    if 'malfoid' not in full_text(p).lower():
        return False, 'no Malfoid mention'
    if not (p.get('attachments') or {}).get('media_keys'):
        return False, 'no image'
    return True, ''


def looks_like_chapter(p, known_ids):
    """A Love at Second Sight chapter is an original post whose X Article is titled
    'Love at Second Sight Chapter N'."""
    refs = ref_map(p)
    if 'retweeted' in refs:
        return False, 'repost', None
    if 'quoted' in refs:
        return False, 'quote post (not a chapter post)', None
    if 'replied_to' in refs:
        if refs['replied_to'] in known_ids and len(clean(full_text(p))) > 200:
            return True, 'possible thread continuation of %s (consider --attach)' % refs['replied_to'], None
        return False, 'reply', None
    n = chapter_number(p)
    if n is not None:
        return True, '', n
    title = article_title(p)
    if title:
        return False, 'other article: ' + title[:80], None
    return False, 'not a Love at Second Sight chapter article', None


def norm_title(title):
    """Full-title key. A shorter title is not a match."""
    t = title or ''
    t = t.replace('\u201c', '"').replace('\u201d', '"').replace('\u2018', "'").replace('\u2019', "'")
    return re.sub(r'\s+', ' ', t).strip().casefold()


def fic_first_line(p):
    raw = clean(full_text(p)).split('\n')[0].strip()
    return raw[:FIC_TITLE_LIMIT]


def attached_article(p):
    """True when the post itself is an X Article, not merely a link in prose."""
    art = p.get('article')
    if isinstance(art, dict) and any(art.get(k) for k in ('rest_id', 'id', 'title')):
        return True
    if isinstance(art, str) and art.strip().isdigit():
        return True
    at = p.get('article_title')
    if isinstance(at, dict) and at.get('title'):
        return True
    if isinstance(at, str) and at.strip():
        return True
    return False


def fic_article_id(p):
    """Article id for a fic ingest. A long story that only mentions an article URL stays a story."""
    if attached_article(p):
        aid = article_id_of(p)
        if aid:
            return aid
        art = p.get('article')
        if isinstance(art, str) and art.strip().isdigit():
            return art.strip()
        return None
    if is_long_form(p):
        return None
    return article_id_of(p)


def story_plain(p):
    note = (p.get('note_tweet') or p.get('note_post') or {}).get('text') or ''
    raw = note or p.get('text') or ''
    body = re.sub(r'https?://\S+', ' ', raw)
    body = re.sub(r'\s+', ' ', body).strip()
    return body


def is_long_form(p):
    return len(story_plain(p)) > LONG_FORM_MIN


def status_link_count(p):
    found = set(STATUS_URL_RE.findall(full_text(p) or ''))
    for u in ((p.get('entities') or {}).get('urls') or []):
        for key in ('expanded_url', 'unwound_url', 'url'):
            found.update(STATUS_URL_RE.findall(u.get(key) or ''))
    return len(found)


def is_list_post(p):
    if attached_article(p):
        return False
    if status_link_count(p) >= LIST_LINK_MIN:
        return True
    return len(re.findall(r'https://t\.co/\w+', full_text(p) or '')) >= LIST_TCO_MIN


# Owner removed this article. It is not a Malfoid fic. Match the announcement
# post, the article id, and the exact title. chapters.json records the same
# exclusion in excluded and non_fic_article_titles. --include cannot put it back.
OWNER_EXCLUDED_IDS = frozenset({
    '2129999511313645689',
    '2129961575586869248',
})
OWNER_EXCLUDED_TITLE = 'Auron, you monster!'


def non_fic_titles(series):
    return {norm_title(t) for t in (series.get('non_fic_article_titles') or []) if norm_title(t)}


def owner_excluded_title(title):
    return bool(title) and norm_title(title) == norm_title(OWNER_EXCLUDED_TITLE)


def is_owner_excluded(post=None, title=None, post_id=None, article_id=None):
    """True for the removed article "Auron, you monster!"."""
    ids = []
    if isinstance(post_id, (list, tuple, set)):
        ids.extend(str(x) for x in post_id if x)
    elif post_id:
        ids.append(str(post_id))
    if article_id:
        ids.append(str(article_id))
    if isinstance(post, dict):
        ids.extend(edit_ids_of(post))
        if attached_article(post):
            aid = article_id_of(post)
            if aid:
                ids.append(str(aid))
        if title is None:
            title = article_title(post)
    if any(str(i) in OWNER_EXCLUDED_IDS for i in ids):
        return True
    return owner_excluded_title(title)


def fic_article_block(series, aid, title):
    """Why this article must not become a chapter, or None when it should.

    The title has to equal a known meta title. A shorter title is kept.
    """
    if owner_excluded_title(title) or (aid and str(aid) in OWNER_EXCLUDED_IDS):
        return 'excluded'
    if title and norm_title(title) in non_fic_titles(series):
        return 'meta or non-fic article: ' + title[:80]
    if not aid:
        return None
    for ch in series.get('chapters') or []:
        if str(ch.get('article_id') or '') == str(aid):
            return 'article already on the list'
    for bucket in ('excluded', 'skipped'):
        why = (series.get(bucket) or {}).get(str(aid))
        if why:
            return why
    return None


def classify_fic(p, series):
    """Return ('article'|'skip', reason or title).

    Articles win. This series lists X Articles only. A long-form post,
    including a long story that quotes another post, is skipped as not an
    X Article and is not embedded. Nothing is placed into an arc here; the
    caller puts the article in the arc for its story name, with no
    needs_review flag and no not-yet-placed arc. Story text is not returned,
    and article plain_text is never read.
    """
    refs = ref_map(p)
    if 'retweeted' in refs:
        return 'skip', 'repost'
    if is_owner_excluded(p):
        return 'skip', 'excluded'
    if is_list_post(p):
        return 'skip', 'list post'
    aid = fic_article_id(p)
    title = article_title(p).strip()
    if attached_article(p) or aid:
        blocked = fic_article_block(series, aid, title)
        if blocked:
            return 'skip', blocked
        return 'article', title or 'Untitled article'
    if 'quoted' in refs and not is_long_form(p):
        return 'skip', 'quote-only chronology label'
    if 'replied_to' in refs and not is_long_form(p):
        return 'skip', 'reply'
    if is_long_form(p):
        # Would have been an embed. Long-form posts, including a long story
        # that quotes another post, stay off this series.
        return 'skip', 'not an X Article'
    own = clean(full_text(p))
    if ANNOUNCEMENT_RE.search(own):
        return 'skip', 'announcement-only post'
    return 'skip', 'not a long-form story'


def series_by_author(d):
    return {s['author']['id']: s for s in d['series']}


def guess_series(d, p):
    """When a payload has no author id, match it by the same rules as ingest."""
    if chapter_number(p) is not None:
        for s in d['series']:
            if ingest_mode(s) == 'article':
                return s
    for s in d['series']:
        if ingest_mode(s) == 'letter' and letter_heading(p, s)[0]:
            return s
    if year_heading(p)[0] is not None:
        for s in d['series']:
            if ingest_mode(s) == 'year':
                return s
    ok, _why = looks_like_short(p, set())
    if ok:
        for s in d['series']:
            if ingest_mode(s) == 'short':
                return s
    return None


def cache_post(series, pid, p, extra):
    """Cache a short record. Embed series store a heading or a 140-character caption, never the post body."""
    rec = {'created_at': p.get('created_at')}
    mode = ingest_mode(series)
    if mode == 'letter':
        part, caption = letter_heading(p, series)
        if part:
            rec['part'] = part
        if caption:
            rec['caption'] = caption[:CAPTION_LIMIT]
    elif mode == 'short':
        caption = clean(full_text(p)).replace('\n', ' ')
        if caption:
            rec['caption'] = caption[:140]
    elif mode == 'story':
        # Display title or article id only. Never the announcement or the article body.
        redact_article_body(p)
        title = article_title(p).strip()
        display = sanctuarium_display_title(series, title) or title
        aid = fic_article_id(p) if attached_article(p) else None
        if display or aid:
            if display:
                rec['article_title'] = display[:CAPTION_LIMIT]
            if aid:
                rec['article_id'] = aid
            cover = (extra or {}).get('cover_url')
            if cover:
                rec['cover_url'] = cover
    elif mode == 'prefix':
        # Official title or article id only. Never the announcement or the article body.
        redact_article_body(p)
        title = article_title(p).strip()
        aid = fic_article_id(p) if attached_article(p) else None
        if title or aid:
            if title:
                rec['article_title'] = title[:CAPTION_LIMIT]
            if aid:
                rec['article_id'] = aid
            cover = (extra or {}).get('cover_url')
            if cover:
                rec['cover_url'] = cover
    elif mode == 'fic':
        # Title or article id only. Never the announcement, the story, or article plain_text.
        title = article_title(p).strip()
        aid = fic_article_id(p)
        if title or aid:
            if title:
                rec['article_title'] = title[:CAPTION_LIMIT]
            if aid:
                rec['article_id'] = aid
            cover = (extra or {}).get('cover_url')
            if cover:
                rec['cover_url'] = cover
        else:
            first = fic_first_line(p)
            if first:
                rec['title'] = first
    elif mode == 'year':
        # Heading caption only. The note body lives in the sidecar, never in the cache.
        redact_article_body(p)
        year, chapter, caption = year_heading(p)
        if year is not None:
            rec['year'] = year
            rec['chapter'] = chapter
            if caption:
                rec['caption'] = caption[:CAPTION_LIMIT]
    elif mode == 'comic':
        # Caption only. The panels live in the sidecar. The post body is not cached.
        caption = comic_caption(full_text(p))
        if caption:
            rec['caption'] = caption[:CAPTION_LIMIT]
        if comic_snippets(series):
            title = snippet_title(caption)
            if title:
                rec['title'] = title[:CAPTION_LIMIT]
        year, part = comic_year_part(caption)
        if year is not None:
            rec['year'] = year
            rec['part'] = part
            rec['title'] = comic_part_title(year, part, caption)
        headed = match_comic_part_heading(full_text(p), series)
        if headed:
            arc, part, name = headed
            rec['arc'] = arc
            rec['part'] = part
            rec['title'] = comic_headed_title(name, part)
    else:
        rec['text'] = clean(full_text(p))
        rec['article_title'] = article_title(p) or None
        rec['article_id'] = article_id_of(p)
        rec.update(extra or {})
    series.setdefault('posts_cache', {})[pid] = rec


# Text for an --include extract, held until the chapter row exists.
# Not written into chapters.json.
PENDING_EXTRACTS = {}
# Post ids inserted by the ingest in this process. A following --include
# for one of them is the same add, not a second chapter.
ADDED_THIS_RUN = set()


def ingest(d, files, keep_text_ids=None):
    assert_no_removed_series(d)
    PENDING_EXTRACTS.clear()
    ADDED_THIS_RUN.clear()
    keep_text_ids = {str(x) for x in (keep_text_ids or []) if x}
    grouped = {s['author']['id']: [] for s in d['series']}
    ignored = 0
    removed = 0
    for f in files:
        for obj in parse_resp(f):
            media = media_by_key(obj)
            skip_ids = removed_author_ids(obj)
            data = obj.get('data')
            if not isinstance(data, list):
                continue
            for p in data:
                if not p.get('id'):
                    continue
                redact_article_body(p)
                aid = p.get('author_id')
                aid_s = str(aid or '')
                if post_is_removed(p) or (aid_s and aid_s in skip_ids):
                    removed += 1
                    continue
                series = series_by_author(d).get(aid) if aid else guess_series(d, p)
                if series is None:
                    ignored += 1
                    continue
                if removed_series_reason(series):
                    removed += 1
                    continue
                grouped[series['author']['id']].append((p, media))
    for series in d['series']:
        rows = grouped.get(series['author']['id']) or []
        rows.sort(key=lambda row: int(latest_edit_id(row[0])))
        mode = ingest_mode(series)
        if mode == 'letter':
            ingest_letters(series, rows)
        elif mode == 'short':
            ingest_shorts(series, rows)
        elif mode == 'fic':
            ingest_fics(series, rows, keep_text_ids)
        elif mode == 'story':
            ingest_stories(series, rows)
        elif mode == 'prefix':
            ingest_prefix(series, rows)
        elif mode == 'year':
            ingest_years(series, rows)
        elif mode == 'comic':
            ingest_comics(series, rows, keep_text_ids)
        else:
            ingest_articles(series, rows)
    if removed:
        print("Ignored %d post(s) from removed authors. Karla's Malfoid Shorts is not ingested or recreated." % removed)
    if ignored:
        print('Ignored %d post(s) from other authors or with no series match.' % ignored)


def touch_newest(series, *ids):
    newest = int(series.get('newest_post_id') or 0)
    for i in ids:
        if i and str(i).isdigit():
            newest = max(newest, int(i))
    series['newest_post_id'] = str(newest)


def ingest_articles(series, rows):
    known = {pid for ch in series['chapters'] for pid in ch['post_ids']}
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, media in rows:
        pid = str(p['id'])
        touch_newest(series, pid, latest_edit_id(p))
        if pid in seen:
            continue
        seen.add(pid)
        cache_post(series, pid, p, {})
        ok, why, n = looks_like_chapter(p, known)
        if ok and n is not None:
            t = clean(full_text(p))
            aid = article_id_of(p)
            cover = cover_url_of(p, media)
            entry = {
                'arc': default_arc(series, n), 'chapter': n, 'post_ids': [pid],
                'date': (p.get('created_at') or '')[:10],
                'title': 'Chapter %d' % n,
                'summary': t.replace('\n', ' ')[:140],
                'text': t, 'article_title': article_title(p)}
            if aid:
                entry['article_id'] = aid
                entry['article_url'] = 'https://x.com/i/article/%s' % aid
            if cover:
                entry['cover_url'] = cover
            insert_entry(series, entry)
            known.add(pid)
            added.append((pid, 'Chapter %d' % n, t[:90].replace('\n', ' ')))
        elif ok:
            t = clean(full_text(p))
            series['chapters'].append({
                'arc': 'new', 'post_ids': [pid],
                'date': (p.get('created_at') or '')[:10],
                'title': t.split('\n')[0][:60], 'summary': t.replace('\n', ' ')[:140],
                'text': t})
            added.append((pid, why, t[:90].replace('\n', ' ')))
        else:
            series.setdefault('skipped', {})[pid] = why
            skipped.append((pid, why, clean(full_text(p))[:90].replace('\n', ' ')))
    print('[%s] Added %d new chapter(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s] | %s' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def ingest_shorts(series, rows):
    """An original Malfoid post with an image lands in the new arc.

    The post body is not stored. @KarlaBoban97 never reaches this function:
    those posts are ignored, and her series is refused before ingest.
    """
    known = {pid for ch in series['chapters'] for pid in ch['post_ids']}
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, _media in rows:
        pid = str(p['id'])
        touch_newest(series, pid)
        if pid in seen:
            continue
        seen.add(pid)
        cache_post(series, pid, p, {})
        ok, why = looks_like_short(p, known)
        raw = clean(full_text(p))
        preview = raw.replace('\n', ' ')
        if ok:
            series['chapters'].append({
                'arc': 'new', 'post_ids': [pid],
                'date': (p.get('created_at') or '')[:10],
                'title': (raw.split('\n')[0][:60] if raw else 'Untitled'),
                'summary': preview[:140]})
            known.add(pid)
            added.append((pid, why or 'short', preview[:90]))
        else:
            series.setdefault('skipped', {})[pid] = why
            skipped.append((pid, why, preview[:90]))
    print('[%s] Added %d new short(s) to arc "new":' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s] | %s' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def story_prefix(title):
    """Story name: the title text before the first colon, or the whole title."""
    title = re.sub(r'\s+', ' ', (title or '')).strip()
    if ':' in title:
        return title.split(':', 1)[0].strip()
    return title


def arc_matching_story(series, prefix):
    """Arc that already holds articles with this story name, ignoring arc "new"."""
    key = norm_title(prefix)
    if not key:
        return None
    found = None
    for ch in series.get('chapters') or []:
        arc = ch.get('arc')
        if not arc or arc == 'new':
            continue
        ch_title = ch.get('article_title') or ch.get('title') or ''
        if norm_title(story_prefix(ch_title)) == key:
            found = arc
    return found


def add_story_arc(series, name):
    """Append an arc titled with the story name. Reuse an id only when it already is that title."""
    name = re.sub(r'\s+', ' ', (name or '')).strip() or 'Untitled'
    base = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'story'
    arcs = series.setdefault('arcs', [])
    ids = {a.get('id') for a in arcs}
    if base in ids:
        for a in arcs:
            if a.get('id') == base and norm_title(a.get('title') or '') == norm_title(name) and base != 'new':
                return base
        n = 2
        arc_id = '%s-%d' % (base, n)
        while arc_id in ids or arc_id == 'new':
            n += 1
            arc_id = '%s-%d' % (base, n)
    else:
        arc_id = 'story' if base == 'new' else base
        if arc_id in ids:
            n = 2
            arc_id = '%s-%d' % (base, n)
            while arc_id in ids or arc_id == 'new':
                n += 1
                arc_id = '%s-%d' % (base, n)
    arcs.append({'id': arc_id, 'title': name})
    return arc_id


def insert_at_arc_end(series, entry, arc_id):
    """Insert entry after the last chapter of arc_id, or where that arc sits in arcs."""
    entry['arc'] = arc_id
    chapters = series.setdefault('chapters', [])
    last = None
    for i, ch in enumerate(chapters):
        if ch.get('arc') == arc_id:
            last = i
    if last is not None:
        chapters.insert(last + 1, entry)
        return
    order = [a.get('id') for a in series.get('arcs') or []]
    if arc_id in order:
        later = set(order[order.index(arc_id) + 1:])
        for i, ch in enumerate(chapters):
            if ch.get('arc') in later:
                chapters.insert(i, entry)
                return
    chapters.append(entry)


def place_fic_chapter(series, entry):
    """Place an Auron article by story name. Never uses the not-yet-placed arc.

    The story name is the title text before the first colon. The chapter goes
    at the end of the arc whose articles already share that name. Otherwise a
    new arc titled with the story name is created. needs_review is not set.
    """
    if is_owner_excluded(
            title=entry.get('article_title') or entry.get('title'),
            post_id=entry.get('post_ids'),
            article_id=entry.get('article_id')):
        sys.exit('refusing to place excluded article %s' % (
            entry.get('post_ids') or entry.get('title')))
    title = entry.get('article_title') or entry.get('title') or ''
    prefix = story_prefix(title)
    arc_id = arc_matching_story(series, prefix)
    if not arc_id:
        arc_id = add_story_arc(series, prefix or title or 'Untitled')
    entry.pop('needs_review', None)
    insert_at_arc_end(series, entry, arc_id)
    return arc_id


def redact_article_body(p):
    """Drop article body fields before any chapter or cache record is built."""
    if not isinstance(p, dict):
        return
    art = p.get('article')
    if isinstance(art, dict):
        art.pop('plain_text', None)
        art.pop('preview_text', None)
    p.pop('plain_text', None)
    p.pop('preview_text', None)


def chapter_token_number(token):
    token = (token or '').strip().lower()
    if token.isdigit():
        return int(token)
    return CHAPTER_WORDS.get(token)


def sanctuarium_chapter_number(title):
    """Chapter number for a Sanctuarium title, including the Book One form.

    "Sanctuarium, Chapter 14" and "Santuarium, Chapter 9" use a digit.
    "Malfoid, Book One (Sanctuarium): Chapter Fifteen: Lord Malfoy" uses a
    word. Both belong to the one Sanctuarium arc.
    """
    title = (title or '').strip()
    m = SANCTUARIUM_CHAPTER_RE.search(title)
    if m:
        return int(m.group(1))
    m = BOOK_ONE_CHAPTER_RE.search(title)
    if m:
        return chapter_token_number(m.group(1))
    return None


def sanctuarium_title_subtitle(official):
    """Subtitle already published on the article, without a trailing date."""
    found = re.search(
        r'(?:sanctuarium|santuarium),\s*chapter\s+\d+\s*:\s*(.+)$',
        official or '', re.I)
    if found:
        return INDEX_DATE_RE.sub('', found.group(1)).strip()
    book = BOOK_ONE_CHAPTER_RE.search((official or '').strip())
    if book and book.group(2):
        return INDEX_DATE_RE.sub('', book.group(2)).strip()
    return ''


def index_subtitle(series, n):
    """Subtitle from the series map, without a trailing '(Mon D)' date."""
    subs = series.get('index_subtitles') or {}
    raw = subs.get(str(n))
    if raw is None:
        raw = subs.get(n)
    if not raw:
        return ''
    text = str(raw).strip()
    text = INDEX_DATE_RE.sub('', text).strip()
    text = re.sub(r'^chapter\s+\d+\s*:\s*', '', text, flags=re.I).strip()
    return text


def sanctuarium_display_title(series, official):
    """Correct Santuarium → Sanctuarium and append the index subtitle.

    Returns None when the title is not a Sanctuarium chapter.
    """
    n = sanctuarium_chapter_number(official)
    if n is None:
        return None
    base = 'Sanctuarium, Chapter %d' % n
    sub = index_subtitle(series, n)
    if not sub:
        # Keep a subtitle already published on the article, and still fix Santuarium.
        sub = sanctuarium_title_subtitle(official)
    if sub:
        return '%s: %s' % (base, sub)
    return base


def post_link(p):
    """The announcement post, when an article id was not in the response."""
    url = (p.get('url') or '').strip()
    if url.startswith('https://'):
        return url
    pid = str(p.get('id') or '')
    if pid.isdigit():
        return 'https://x.com/i/status/%s' % pid
    return ''


def story_section_name(title):
    """Section for one CatholicComedy story article.

    Sanctuarium and Santuarium chapters share one arc. A colon in
    "Sanctuarium, Chapter N: subtitle" does not split that arc, and this
    series does not use the Aurondarklord colon-prefix rule. Book Two
    chapters share "Malfoid, Book Two (Redi Domum)". Another
    "Name, Chapter N" title shares the section Name. Any other title is
    its own section.
    """
    title = re.sub(r'\s+', ' ', (title or '')).strip()
    if BOOK_TWO_CHAPTER_RE.match(title):
        return BOOK_TWO_SECTION
    if sanctuarium_chapter_number(title) is not None:
        return SANCTUARIUM_ARC_TITLE
    m = STORY_CHAPTER_RE.match(title)
    if m and m.group(1).strip():
        name = m.group(1).strip()
        if norm_title(name) in ('sanctuarium', 'santuarium'):
            return SANCTUARIUM_ARC_TITLE
        return name
    return title or 'Untitled'


def arc_by_title(series, name):
    key = norm_title(name)
    if not key:
        return None
    for a in series.get('arcs') or []:
        if a.get('id') == 'new':
            continue
        if norm_title(a.get('title') or '') == key:
            return a.get('id')
    return None


def insert_sanctuarium_chapter(series, entry, arc_id):
    """Insert in chapter-number order inside the Sanctuarium arc."""
    entry['arc'] = arc_id
    n = entry.get('chapter')
    if n is None:
        n = sanctuarium_chapter_number(entry.get('article_title') or entry.get('title'))
    chapters = series.setdefault('chapters', [])
    if n is None:
        insert_at_arc_end(series, entry, arc_id)
        return
    for i, ch in enumerate(chapters):
        if ch.get('arc') != arc_id:
            continue
        other = ch.get('chapter')
        if other is None:
            other = sanctuarium_chapter_number(ch.get('article_title') or ch.get('title'))
        if other is not None and int(other) > int(n):
            chapters.insert(i, entry)
            return
    insert_at_arc_end(series, entry, arc_id)


def place_story_chapter(series, entry, official_title=None):
    """Place a CatholicComedy article in its story section. Never a holding arc.

    Sanctuarium grouping uses the chapter regex, not the text before a colon.
    needs_review is not set.
    """
    official = official_title or entry.get('article_title') or entry.get('title') or ''
    display = sanctuarium_display_title(series, official)
    if display:
        entry['title'] = display
        entry['article_title'] = display
        n = sanctuarium_chapter_number(official)
        if n is not None:
            entry['chapter'] = n
    name = story_section_name(official)
    arc_id = arc_by_title(series, name)
    if not arc_id or arc_id == 'new':
        arc_id = add_story_arc(series, name)
    entry.pop('needs_review', None)
    if sanctuarium_chapter_number(official) is not None or entry.get('chapter'):
        # A non-Sanctuarium ", Chapter N" title also has no sanctuarium number.
        # Only the Sanctuarium arc is ordered by chapter number.
        if norm_title(name) == norm_title(SANCTUARIUM_ARC_TITLE):
            insert_sanctuarium_chapter(series, entry, arc_id)
        else:
            insert_at_arc_end(series, entry, arc_id)
    else:
        insert_at_arc_end(series, entry, arc_id)
    if entry.get('arc') == 'new':
        sys.exit('refusing to place a story article in the holding arc')
    return arc_id


def classify_story(p, series):
    """Story X Articles only. Comics, threads, videos, and the index are skipped.

    Article plain_text is not read. A title equal to non_fic_article_titles
    (the Mega-Thread index) is not a chapter.
    """
    refs = ref_map(p)
    if 'retweeted' in refs:
        return 'skip', 'repost'
    title = article_title(p).strip()
    if attached_article(p):
        aid = fic_article_id(p)
        blocked = fic_article_block(series, aid, title)
        if blocked:
            return 'skip', blocked
        return 'article', title or 'Untitled article'
    return 'skip', 'not an X Article'


def ingest_fics(series, rows, keep_text_ids=None):
    """Aurondarklord: X Articles only. New articles join their story arc.

    An X Article that is not a known meta/non-fic title becomes an article card.
    The story name is the title text before the first colon. The card is placed
    at the end of the arc that already has that story, or in a new arc named for
    the story. It is not marked needs_review and it is not put in a not-yet-placed
    arc. A long-form post, including a long story that quotes another post, is
    skipped as not an X Article and is not embedded. The announcement text and
    the story body are not stored. Cover URLs come only from cover media, the
    same way as Love at Second Sight. Retweets, list posts, quote-only labels,
    short replies, announcement posts, index replies, and master lists are
    skipped. --move still relocates an article inside the chronology.
    keep_text_ids names a post this command will --include as an extract page.
    The note is held aside for that chapter. Other replies stay skipped.
    """
    keep_text_ids = {str(x) for x in (keep_text_ids or []) if x}
    seen = known_post_ids(series)
    added, skipped = [], []

    def remember_extract(p, media, latest):
        if latest not in keep_text_ids and str(p.get('id')) not in keep_text_ids:
            return
        PENDING_EXTRACTS[(series['id'], latest)] = build_extract_record(series, p, media)

    for p, media in rows:
        pid = str(p['id'])
        latest = latest_edit_id(p)
        edits = edit_ids_of(p)
        touch_newest(series, pid, latest)
        if any(eid in seen for eid in edits):
            if keep_text_ids and (keep_text_ids & set(edits)):
                remember_extract(p, media, latest)
            replaced = False
            for ch in series['chapters']:
                if not (set(ch.get('post_ids') or []) & set(edits)):
                    continue
                old = str(ch['post_ids'][0])
                if latest not in seen and old.isdigit() and int(latest) > int(old):
                    ch['post_ids'][0] = latest
                    series.setdefault('skipped', {})[old] = 'earlier edit'
                    seen.add(latest)
                    added.append((latest, 'latest edit', ch.get('title') or ''))
                    replaced = True
                break
            for eid in edits:
                if replaced and eid == latest:
                    continue
                if eid in seen:
                    still_listed = any(eid in (c.get('post_ids') or []) for c in series['chapters'])
                    if not still_listed and eid not in series.get('excluded', {}):
                        series.setdefault('skipped', {})[eid] = 'earlier edit'
                    continue
                remember_skipped(series, seen, eid, 'earlier edit')
            continue
        for eid in edits:
            if eid != latest and eid not in seen:
                remember_skipped(series, seen, eid, 'earlier edit')
        seen.add(latest)
        cover = cover_url_of(p, media)
        cache_post(series, latest, p, {'cover_url': cover} if cover else {})
        remember_extract(p, media, latest)
        kind, info = classify_fic(p, series)
        label = fic_first_line(p)
        if kind == 'article':
            aid = fic_article_id(p)
            entry = {
                'kind': 'article', 'post_ids': [latest],
                'date': (p.get('created_at') or '')[:10],
                'title': info,
                'article_title': info}
            if not entry['date']:
                entry.pop('date')
            if aid:
                entry['article_id'] = aid
                entry['article_url'] = 'https://x.com/i/article/%s' % aid
                if aid not in seen:
                    seen.add(aid)
            if cover:
                entry['cover_url'] = cover
            arc_id = place_fic_chapter(series, entry)
            added.append((latest, arc_id, info[:60]))
        elif kind == 'embed':
            # This series is article cards only. A non-article is not listed.
            why = 'not an X Article'
            series.setdefault('skipped', {})[latest] = why
            skipped.append((latest, why, label))
        else:
            why = info or 'not a chapter'
            aid = fic_article_id(p)
            if why == 'excluded' or is_owner_excluded(p):
                why = 'excluded'
                series.setdefault('excluded', {})[latest] = 'excluded'
                if aid and str(aid) != latest:
                    series.setdefault('excluded', {})[str(aid)] = 'excluded'
                    seen.add(str(aid))
            else:
                series.setdefault('skipped', {})[latest] = why
                if aid and aid not in seen and aid != latest:
                    series.setdefault('skipped', {})[aid] = why
                    seen.add(aid)
            skipped.append((latest, why, label))
    print('[%s] Added %d new chapter(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s] | %s' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def prefix_story_name(title):
    """Story name for a BoringBattlecry article.

    The prefix is the title before a part or epilogue marker. "Part N of
    Story" uses the quoted or trailing name. "An Ordinary Sunday" is the
    An Average Sunday story. A sequel whose title does not share that
    prefix stays a different story.
    """
    title = re.sub(r'\s+', ' ', (title or '')).strip()
    title = title.replace('\u2014', ' -- ').replace('\u2013', ' -- ')
    title = re.sub(r'\s+', ' ', title).strip()
    name = title
    of_part = PREFIX_PART_OF_RE.match(title)
    comma_part = PREFIX_COMMA_PART_RE.match(title)
    if of_part:
        name = of_part.group(1).strip().strip('"\u201c\u201d').strip()
    elif comma_part and comma_part.group(1).strip():
        name = comma_part.group(1).strip()
    elif ' -- ' in title:
        name = title.split(' -- ', 1)[0].strip() or title
    else:
        dash_part = PREFIX_DASH_PART_RE.match(title)
        if dash_part and dash_part.group(1).strip():
            name = dash_part.group(1).strip()
    mapped = PREFIX_STORY_ALIASES.get(norm_title(name))
    return mapped or name or 'Untitled'


def arc_matching_prefix(series, name):
    """Arc whose articles already use this story prefix. Arc "new" is ignored."""
    key = norm_title(name)
    if not key:
        return None
    found = None
    for ch in series.get('chapters') or []:
        arc = ch.get('arc')
        if not arc or arc == 'new':
            continue
        ch_title = ch.get('article_title') or ch.get('title') or ''
        if norm_title(prefix_story_name(ch_title)) == key:
            found = arc
    return found


def place_prefix_chapter(series, entry):
    """Place a BoringBattlecry article by story prefix. Never a holding arc.

    The card goes at the end of the arc whose articles share that prefix.
    Otherwise a new arc titled with the story name is created. needs_review
    is not set. The official title is left as the display title.
    """
    title = entry.get('article_title') or entry.get('title') or ''
    name = prefix_story_name(title)
    arc_id = arc_matching_prefix(series, name)
    if not arc_id:
        arc_id = arc_by_title(series, name)
    if not arc_id or arc_id == 'new':
        arc_id = add_story_arc(series, name)
    entry.pop('needs_review', None)
    insert_at_arc_end(series, entry, arc_id)
    if entry.get('arc') == 'new':
        sys.exit('refusing to place a story article in the holding arc')
    return arc_id


def prefix_row_key(row):
    p = row[0]
    created = p.get('created_at') or ''
    pid = latest_edit_id(p)
    return (created, int(pid) if str(pid).isdigit() else 0)


def ingest_prefix(series, rows):
    """BoringBattlecry: story X Articles only, placed by story prefix.

    Sections follow the first chapter's date. A later part is inserted at
    the end of the arc whose articles share its prefix, so "Part 1.5 of
    Properly" stays under Properly and "An Ordinary Sunday - Epilogue"
    stays under An Average Sunday. A title that shares no prefix starts a
    section named for that story. Sequels with a new title stay separate.
    Nothing is marked needs_review or put in a holding arc. Non-articles
    are skipped. The announcement and article plain_text / preview_text
    are not stored. The display title is the official article title.
    """
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, media in sorted(rows, key=prefix_row_key):
        redact_article_body(p)
        pid = str(p['id'])
        latest = latest_edit_id(p)
        edits = edit_ids_of(p)
        touch_newest(series, pid, latest)
        if any(eid in seen for eid in edits):
            for eid in edits:
                if eid in seen:
                    continue
                remember_skipped(series, seen, eid, 'earlier edit')
            continue
        for eid in edits:
            if eid != latest and eid not in seen:
                remember_skipped(series, seen, eid, 'earlier edit')
        seen.add(latest)
        cover = cover_url_of(p, media)
        kind, info = classify_story(p, series)
        if kind == 'article':
            aid = fic_article_id(p)
            official = info
            entry = {
                'kind': 'article', 'post_ids': [latest],
                'date': (p.get('created_at') or '')[:10],
                'title': official,
                'article_title': official}
            if not entry['date']:
                entry.pop('date')
            if aid:
                entry['article_id'] = aid
                entry['article_url'] = 'https://x.com/i/article/%s' % aid
                if aid not in seen:
                    seen.add(aid)
            if cover:
                entry['cover_url'] = cover
            arc_id = place_prefix_chapter(series, entry)
            cache_post(series, latest, p, {'cover_url': cover} if cover else {})
            added.append((latest, arc_id, entry.get('title') or official))
        else:
            why = info or 'not an X Article'
            series.setdefault('skipped', {})[latest] = why
            aid = fic_article_id(p) if attached_article(p) else None
            if aid and aid not in seen and aid != latest:
                series.setdefault('skipped', {})[aid] = why
                seen.add(aid)
            skipped.append((latest, why))
    print('[%s] Added %d new chapter(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s]' % (s[0], s[1]))
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def story_row_key(row):
    p = row[0]
    created = p.get('created_at') or ''
    n = sanctuarium_chapter_number(article_title(p)) or 10 ** 9
    pid = latest_edit_id(p)
    return (created, n, int(pid) if str(pid).isdigit() else 0)


def ingest_stories(series, rows):
    """CatholicComedy: story X Articles only, each in its own story section.

    Sanctuarium and Santuarium chapters go in the Sanctuarium arc, in chapter
    order. The colon-prefix rule is not used for those titles. A display title
    prefers the index subtitle and corrects Santuarium to Sanctuarium. The
    index article, matched in full via non_fic_article_titles, is skipped.
    Another new story article joins the section for its story name, or starts
    that section. It is not marked needs_review and it is not put in a holding
    arc. Non-articles are skipped and are not embedded. Announcement text and
    article plain_text / preview_text are not stored.
    """
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, media in sorted(rows, key=story_row_key):
        redact_article_body(p)
        pid = str(p['id'])
        latest = latest_edit_id(p)
        edits = edit_ids_of(p)
        touch_newest(series, pid, latest)
        if any(eid in seen for eid in edits):
            for eid in edits:
                if eid in seen:
                    continue
                remember_skipped(series, seen, eid, 'earlier edit')
            continue
        for eid in edits:
            if eid != latest and eid not in seen:
                remember_skipped(series, seen, eid, 'earlier edit')
        seen.add(latest)
        cover = cover_url_of(p, media)
        kind, info = classify_story(p, series)
        if kind == 'article':
            aid = fic_article_id(p)
            official = info
            entry = {
                'kind': 'article', 'post_ids': [latest],
                'date': (p.get('created_at') or '')[:10],
                'title': official,
                'article_title': official}
            if not entry['date']:
                entry.pop('date')
            if aid:
                entry['article_id'] = aid
                entry['article_url'] = 'https://x.com/i/article/%s' % aid
                if aid not in seen:
                    seen.add(aid)
            else:
                link = post_link(p)
                if link:
                    entry['article_url'] = link
            if cover:
                entry['cover_url'] = cover
            arc_id = place_story_chapter(series, entry, official)
            cache_post(series, latest, p, {'cover_url': cover} if cover else {})
            added.append((latest, arc_id, entry.get('title') or official))
        else:
            why = info or 'not an X Article'
            series.setdefault('skipped', {})[latest] = why
            aid = fic_article_id(p) if attached_article(p) else None
            if aid and aid not in seen and aid != latest:
                series.setdefault('skipped', {})[aid] = why
                seen.add(aid)
            skipped.append((latest, why, ''))
    print('[%s] Added %d new chapter(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s]' % (s[0], s[1]))
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def ensure_year_arc(series, year):
    """Return the arc id for Year N, creating it in year order when it is new."""
    year = int(year)
    arc_id = 'year-%d' % year
    arcs = series.setdefault('arcs', [])
    for a in arcs:
        if a.get('id') == arc_id:
            return arc_id
    arc = {'id': arc_id, 'title': 'Year %d' % year, 'blurb': 'In chapter order.'}
    for i, a in enumerate(list(arcs)):
        n = year_number_from_arc(a.get('id'))
        if n is not None and n > year:
            arcs.insert(i, arc)
            return arc_id
    arcs.append(arc)
    return arc_id


def year_place_key(ch):
    y = year_number_from_arc(ch.get('arc'))
    if y is None:
        y = 10 ** 9
    return (y, sort_key(ch))


def find_year_chapter(series, year, chapter):
    arc = 'year-%d' % int(year)
    want = sort_key({'chapter': chapter})
    for ch in series.get('chapters') or []:
        if ch.get('arc') != arc:
            continue
        if sort_key(ch) == want:
            return ch
    return None


def insert_year_chapter(series, entry):
    """Place by year, then chapter number. created_at is not the order."""
    target = year_place_key(entry)
    for i, ch in enumerate(series['chapters']):
        if year_place_key(ch) > target:
            series['chapters'].insert(i, entry)
            return
    series['chapters'].append(entry)


def upsert_year_extract(series, side, p, media, year, chapter):
    """Store the latest edit's note. Superseded edits leave the sidecar."""
    if side is None or year is None:
        return
    latest = latest_edit_id(p)
    rec = build_year_record(series, p, media, year, chapter)
    previous = side.get(latest)
    for eid in edit_ids_of(p):
        if eid == latest:
            continue
        if previous is None and eid in side:
            previous = side.get(eid)
        side.pop(eid, None)
    kept = kept_translations(previous, rec.get('text'))
    if kept:
        rec['translations'] = kept
    side[latest] = carry_media_hashes(series, previous, rec)


def ingest_years(series, rows):
    """Ingest Year/Chapter #Malfoid posts of the latest edit.

    The quote of the previous chapter is not a reason to drop the post, and
    the quoted text is not attached. The chapter row stores the heading
    caption. An extracted series also stores the full note in the sidecar,
    including when the chapter is already known, so a later ingest refreshes
    the extract.
    """
    extracted = series.get('kind') == 'extracted'
    side = load_sidecar(series) if extracted else None
    side_before = json.dumps(side, sort_keys=True) if extracted else None
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, media in rows:
        redact_article_body(p)
        pid = str(p['id'])
        latest = latest_edit_id(p)
        touch_newest(series, pid, latest)
        refs = ref_map(p)
        year = chapter = caption = None
        if 'retweeted' not in refs:
            year, chapter, caption = year_heading(p)
        if latest in seen:
            if extracted and year is not None and pid == latest:
                upsert_year_extract(series, side, p, media, year, chapter)
            if pid not in seen:
                why = ('earlier edit of year %s chapter %s' % (year, chapter)
                       if year is not None else 'earlier edit')
                remember_skipped(series, seen, pid, why)
                skipped.append((pid, why))
            for eid in edit_ids_of(p):
                if eid != latest and eid not in seen:
                    why = ('earlier edit of year %s chapter %s' % (year, chapter)
                           if year is not None else 'earlier edit')
                    remember_skipped(series, seen, eid, why)
            continue
        for eid in edit_ids_of(p):
            if eid != latest and eid not in seen:
                why = ('earlier edit of year %s chapter %s' % (year, chapter)
                       if year is not None else 'earlier edit')
                remember_skipped(series, seen, eid, why)
        seen.add(latest)
        cache_post(series, latest, p, {})
        if year is None:
            why = year_skip_reason(p)
            series.setdefault('skipped', {})[latest] = why
            skipped.append((latest, why))
            continue
        existing = find_year_chapter(series, year, chapter)
        date = (p.get('created_at') or '')[:10]
        if existing:
            old = str(existing['post_ids'][0])
            if int(latest) > int(old):
                existing['post_ids'] = [latest]
                existing['title'] = caption
                if date:
                    existing['date'] = date
                    existing['summary'] = posted_summary(date, None)
                series.setdefault('skipped', {})[old] = (
                    'superseded edit of year %s chapter %s' % (year, chapter))
                seen.add(old)
                if extracted:
                    upsert_year_extract(series, side, p, media, year, chapter)
                    if old != latest:
                        side.pop(old, None)
                    existing['summary'] = posted_summary(date, (side.get(latest) or {}).get('media'))
                added.append((latest, caption, 'latest edit, replaces %s' % old))
            else:
                why = 'earlier edit of year %s chapter %s' % (year, chapter)
                series.setdefault('skipped', {})[latest] = why
                skipped.append((latest, why))
            continue
        entry = {
            'arc': ensure_year_arc(series, year),
            'chapter': chapter,
            'post_ids': [latest],
            'date': date,
            'title': caption,
            'summary': posted_summary(date, None),
        }
        if extracted:
            upsert_year_extract(series, side, p, media, year, chapter)
            entry['summary'] = posted_summary(date, (side.get(latest) or {}).get('media'))
        insert_year_chapter(series, entry)
        added.append((latest, caption, ''))
    if extracted and json.dumps(side, sort_keys=True) != side_before:
        save_sidecar(series, side)
    print('[%s] Added %d new chapter(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s]' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def find_part(series, part, subsection=None):
    want = tuple(int(x) for x in str(part).split('.'))
    for ch in series['chapters']:
        raw = ch.get('part', ch.get('chapter'))
        if raw is None:
            continue
        if tuple(int(x) for x in str(raw).split('.')) != want:
            continue
        if not same_part_subsection(series, ch, subsection):
            continue
        return ch
    return None


def ingest_letters(series, rows):
    extracted = series.get('kind') == 'extracted'
    side = load_sidecar(series) if extracted else None
    side_before = json.dumps(side, sort_keys=True) if extracted else None
    seen = known_post_ids(series)
    added, skipped = [], []
    for p, media in rows:
        pid = str(p['id'])
        latest = latest_edit_id(p)
        touch_newest(series, pid, latest)
        part, caption, _offset, sub = match_letter_heading(full_text(p), series)
        if latest in seen:
            reason = (series.get('skipped') or {}).get(latest)
            listed = {x for ch in series['chapters'] for x in ch.get('post_ids') or []}
            # A wider heading can recognize a post that was skipped as not a part.
            if (part and reason in ('not a series part', 'not a Letters to My Cousin part')
                    and latest not in listed and latest not in (series.get('excluded') or {})):
                series.get('skipped', {}).pop(latest, None)
                seen.discard(latest)
            else:
                if (not part and extracted and side is not None
                        and lookup_letter(side, latest) is None
                        and ref_map(p).get('replied_to') in part_post_ids(series, side)):
                    # A reply to a part that was not a part yet never reached the sidecar.
                    side[latest] = build_letter_record(series, p, media, part=None)
                if pid not in seen:
                    why = 'earlier edit of part %s' % part if part else 'earlier edit'
                    remember_skipped(series, seen, pid, why)
                    skipped.append((pid, why, caption or ''))
                for eid in edit_ids_of(p):
                    if eid != latest and eid not in seen:
                        why = 'earlier edit of part %s' % part if part else 'earlier edit'
                        remember_skipped(series, seen, eid, why)
                continue
        for eid in edit_ids_of(p):
            if eid != latest and eid not in seen:
                why = 'earlier edit of part %s' % part if part else 'earlier edit'
                remember_skipped(series, seen, eid, why)
        seen.add(latest)
        cache_post(series, latest, p, {})
        if not part:
            refs = ref_map(p)
            if extracted and refs.get('replied_to') in part_post_ids(series, side):
                # A self-reply is not letter text unless someone attaches it.
                # Keep it in the sidecar so --attach can append it later.
                side[latest] = build_letter_record(series, p, media, part=None)
            if 'retweeted' in refs:
                why = 'repost'
            elif 'replied_to' in refs:
                why = 'reply'
            elif 'quoted' in refs:
                why = ('quote post (not a series part)' if series_subsections(series)
                       else 'quote post (not a Letters part)')
            else:
                why = ('not a series part' if series_subsections(series)
                       else 'not a Letters to My Cousin part')
            series.setdefault('skipped', {})[latest] = why
            skipped.append((latest, why, ''))
            continue
        existing = find_part(series, part, sub)
        date = (p.get('created_at') or '')[:10]
        if existing:
            old = existing['post_ids'][0]
            if int(latest) > int(old):
                existing['post_ids'][0] = latest
                if date:
                    existing['date'] = date
                series.setdefault('skipped', {})[old] = 'superseded edit of part %s' % part
                seen.add(old)
                if extracted:
                    rec = build_letter_record(series, p, media, part=part)
                    side[latest] = carry_media_hashes(series, side.get(old), rec)
                    if old != latest:
                        side.pop(old, None)
                added.append((latest, 'Part %s (latest edit, replaces %s)' % (part, old), caption))
            else:
                series.setdefault('skipped', {})[latest] = 'earlier edit of part %s' % part
                skipped.append((latest, 'earlier edit of part %s' % part, caption))
            continue
        entry = {
            'arc': default_arc(series, part),
            'part': part,
            'post_ids': [latest],
            'date': date,
            'title': 'Part %s' % part}
        if sub and sub.get('path'):
            entry['subsection'] = sub['id']
        entry.pop('needs_review', None)
        if extracted:
            rec = build_letter_record(series, p, media, part=part)
            side[latest] = rec
            entry['summary'] = posted_summary(date, rec.get('media')) or (caption or '')[:140]
        else:
            entry['summary'] = (caption or '')[:140]
        insert_entry(series, entry)
        added.append((latest, 'Part %s' % part, caption))
    if extracted and json.dumps(side, sort_keys=True) != side_before:
        save_sidecar(series, side)
    print('[%s] Added %d new part(s):' % (series['id'], len(added)))
    for a in added:
        print('  + %s %s | %s' % a)
    print('[%s] Skipped %d post(s):' % (series['id'], len(skipped)))
    for s in skipped:
        print('  - %s [%s] | %s' % s)
    print('[%s] newest_post_id = %s' % (series['id'], series.get('newest_post_id')))


def entry_order_key(series, entry):
    """Letters stay ahead of a later subsection that reuses part numbers."""
    return (subsection_rank(series, entry), sort_key(entry))


def insert_entry(series, entry):
    n = entry_order_key(series, entry)
    if entry.get('part') is None and entry.get('chapter') is None:
        series['chapters'].append(entry)
        return
    for i, ch in enumerate(series['chapters']):
        if entry_order_key(series, ch) > n:
            series['chapters'].insert(i, entry)
            return
    series['chapters'].append(entry)


def find(d, pid):
    for series in d['series']:
        for i, ch in enumerate(series['chapters']):
            if pid in ch['post_ids']:
                return series, i
    sys.exit('post %s is not on the site' % pid)


def move(d, pid, after, arc=None):
    series, idx = find(d, pid)
    ch = series['chapters'].pop(idx)
    if arc:
        ch['arc'] = arc
    if after == 'START':
        arc = arc or ch['arc']
        i = next((i for i, x in enumerate(series['chapters']) if x['arc'] == arc), len(series['chapters']))
    else:
        other, j = find(d, after)
        if other is not series:
            sys.exit('cannot move a post from %s into %s' % (series['id'], other['id']))
        i = j + 1
        if not arc:
            ch['arc'] = series['chapters'][j]['arc']
    series['chapters'].insert(i, ch)


def esc(t):
    return html.escape(t or '', quote=True)


def anchor_id(series_id, label):
    safe = re.sub(r'[^a-z0-9]+', '-', str(label).lower()).strip('-')
    return '%s-c-%s' % (series_id, safe)


def chapter_anchor_label(series, ch, label):
    """Year chapters include the year so a later Year 5 Chapter 1 stays distinct.

    Comic pages do the same, and mark a part apart from a chapter so Year 4
    part 1 and a later chapter 1 do not share an anchor.
    """
    yn = year_number_from_arc(ch.get('arc'))
    if series.get('kind') == 'comic' and comic_snippets(series):
        return ch.get('slug') or label
    if series.get('kind') == 'comic':
        kind = 'p' if ch.get('part') is not None else 'c'
        if yn is None:
            arc = slug_piece(ch.get('arc') or '')
            if arc:
                return '%s-%s-%s' % (arc, kind, label)
            return label
        return '%s-%s-%s' % (yn, kind, label)
    if ingest_mode(series) == 'letter':
        sub = chapter_subsection(series, ch)
        if sub and sub.get('path'):
            return '%s-%s' % (sub['id'], label)
        return label
    if ingest_mode(series) != 'year':
        return label
    if yn is None:
        return label
    return '%s-%s' % (yn, label)


def arc_dom_id(series_id, arc_id):
    return '%s-%s' % (series_id, arc_id)


def site_root(site):
    pages = (site or {}).get('pages_url') or DEFAULT_PAGES
    if not pages.endswith('/'):
        pages += '/'
    return pages


def series_dir(series):
    sid = series['id']
    if not re.match(r'^[a-z0-9-]+$', sid):
        sys.exit('series id is not a safe page path: %s' % sid)
    return sid


def chapter_kind(series, ch):
    """Per-chapter kind for a mixed series. Older series keep one kind."""
    k = ch.get('kind')
    if k in ('article', 'embed', 'extract'):
        return k
    if series.get('kind') == 'embed':
        return 'embed'
    return 'article'


def series_uses_embed(series):
    if series.get('kind') == 'embed':
        return True
    if series.get('kind') != 'mixed' and ingest_mode(series) not in ('fic', 'story', 'prefix'):
        return False
    return any(chapter_kind(series, ch) == 'embed' for ch in series.get('chapters') or [])


def count_label(series):
    n = len(series.get('chapters') or [])
    if ingest_mode(series) == 'fic':
        articles = sum(1 for ch in series.get('chapters') or [] if chapter_kind(series, ch) == 'article')
        posts = n - articles
        if posts:
            return '%d stories (%d articles, %d posts)' % (n, articles, posts)
        return '%d articles' % articles
    if ingest_mode(series) == 'story':
        return '%d chapters' % n
    if ingest_mode(series) == 'prefix':
        return '%d articles' % n
    if ingest_mode(series) == 'short':
        return '%d shorts' % n
    labels = [label_of(ch) for ch in series.get('chapters') or []]
    if ingest_mode(series) == 'letter':
        if len(series_subsections(series)) > 1:
            return '%d parts' % n
        if len(labels) > 1:
            dotted = [x for x in labels if '.' in x]
            extra = (', including %s' % ', '.join(dotted)) if dotted else ''
            return '%d parts (%s–%s%s)' % (n, labels[0], labels[-1], extra)
        return '%d parts' % n
    if ingest_mode(series) == 'comic':
        years = []
        for arc in series.get('arcs') or []:
            yn = year_number_from_arc(arc.get('id'))
            if yn is None:
                continue
            if any(ch.get('arc') == arc.get('id') for ch in series.get('chapters') or []):
                years.append(yn)
        if years:
            return '%d pages (Years %d–%d)' % (n, years[0], years[-1])
        return '%d pages' % n
    return '%d chapters' % n


def story_positions(series):
    """1-based place in in-universe order, across arcs. Used for the shorts."""
    pos = {}
    n = 0
    for a in series_arcs(series):
        for ch in series['chapters']:
            if ch['arc'] == a['id']:
                n += 1
                pos[id(ch)] = n
    return pos


def entry_label(series, ch, pos):
    if series.get('kind') == 'comic' and comic_snippets(series):
        return ch.get('slug') or slug_piece(ch.get('title') or 'page')
    if ingest_mode(series) == 'story' and ch.get('chapter') is not None:
        return label_of(ch)
    if ingest_mode(series) in ('short', 'fic', 'story', 'prefix'):
        return str(pos[id(ch)])
    return label_of(ch)


def format_note(series):
    """Story description for cards, series pages, and link previews.

    Premise, characters, and tone only. The series blurb is that text.
    A newline in the blurb is a line break on the page and in the preview.
    A blank line is its own paragraph on the page.
    A series with no blurb gets a plain fallback, so a new series or a later
    update does not grow a note about format, ingest, or where the text was found.
    """
    text = (series.get('blurb') or '').strip()
    if text:
        return text
    return 'A Malfoid story.'


_DESC_URL_RE = re.compile(r'https?://[^\s<]+')
_DESC_URL_TRAIL = '.,;:!?)]\'"'


def _linkify_http_urls(escaped):
    """Turn http(s) URLs in already-escaped text into links that open in a new tab."""
    def repl(match):
        url = match.group(0)
        trail = ''
        while url and url[-1] in _DESC_URL_TRAIL:
            trail = url[-1] + trail
            url = url[:-1]
        if not url:
            return match.group(0)
        return '<a href="%s" target="_blank" rel="noopener">%s</a>%s' % (url, url, trail)
    return _DESC_URL_RE.sub(repl, escaped)


def description_html(text):
    """Inner HTML of one description paragraph.

    A newline is a line break. http(s) URLs open in a new tab.
    """
    return '<br>\n'.join(_linkify_http_urls(esc(line)) for line in (text or '').split('\n'))


def description_paragraphs(text, css_class):
    """One <p> per blank-line paragraph. A single newline stays a <br>.

    A blurb with no blank line keeps the previous single-paragraph markup,
    and a blurb with no URL is unchanged.
    """
    raw = text or ''
    chunks = [chunk.strip() for chunk in re.split(r'\n[ \t]*\n', raw)] if raw else ['']
    chunks = [chunk for chunk in chunks if chunk] or ['']
    return ''.join(
        '<p class="%s">%s</p>' % (css_class, description_html(chunk))
        for chunk in chunks)


def series_arcs(series):
    arcs = list(series.get('arcs') or [])
    arc_ids = [a['id'] for a in arcs]
    if any(ch['arc'] == 'new' for ch in series['chapters']) and 'new' not in arc_ids:
        arcs.append({'id': 'new', 'title': 'Newest (not yet placed)',
                     'blurb': 'Recently posted entries that have not been placed yet.'})
    return arcs


def slug_piece(text):
    return re.sub(r'[^a-z0-9]+', '-', str(text).lower()).strip('-')


def entry_slug(series, ch, label):
    """Stable path under the series directory. Dots in 4.5 become hyphens."""
    piece = slug_piece(label)
    if not piece:
        sys.exit('entry has no page slug')
    mode = ingest_mode(series)
    if mode == 'comic' and comic_snippets(series):
        piece = slug_piece(ch.get('slug') or label)
        if not piece:
            sys.exit('snippet page has no slug')
        return piece
    if mode == 'comic':
        yn = year_number_from_arc(ch.get('arc'))
        if yn is None:
            arc = slug_piece(ch.get('arc') or 'page')
            if ch.get('part') is not None:
                return '%s/part-%s' % (arc, piece)
            if ch.get('chapter') is not None:
                return '%s/chapter-%s' % (arc, piece)
            return arc
        if ch.get('part') is not None:
            return 'year-%d/part-%s' % (yn, piece)
        if ch.get('chapter') is not None:
            return 'year-%d/chapter-%s' % (yn, piece)
        return 'year-%d' % yn
    if mode == 'year':
        yn = year_number_from_arc(ch.get('arc'))
        if yn is None:
            return 'chapter-%s' % piece
        return 'year-%d/chapter-%s' % (yn, piece)
    if mode == 'letter':
        sub = chapter_subsection(series, ch)
        path = (sub or {}).get('path') or ''
        slug = 'part-%s' % piece
        if path:
            if not re.match(r'^[a-z0-9-]+$', path):
                sys.exit('unsafe subsection path: %s' % path)
            return path + '/' + slug
        return slug
    if chapter_kind(series, ch) == 'extract':
        piece = slug_piece(ch.get('slug') or ch.get('title') or label)
        if not piece:
            sys.exit('extract page has no slug')
        return 'entry-%s' % piece
    if ch.get('part') is not None:
        return 'part-%s' % piece
    return 'entry-%s' % piece


def assert_entry_slug(slug):
    parts = (slug or '').split('/')
    if not parts or any(not re.match(r'^[a-z0-9-]+$', part) for part in parts):
        sys.exit('unsafe entry slug: %s' % slug)


def entry_depth(slug):
    assert_entry_slug(slug)
    return slug.count('/') + 1


def entry_neighbor_name(series, other, current=None):
    lab = label_of(other)
    if series.get('kind') == 'comic':
        return other.get('title') or lab
    if ingest_mode(series) == 'year':
        return 'Chapter %s' % lab
    name = 'Part %s' % lab
    if current is not None and ingest_mode(series) == 'letter':
        cur = chapter_subsection(series, current)
        oth = chapter_subsection(series, other)
        cur_id = (cur or {}).get('id')
        oth_id = (oth or {}).get('id')
        if cur_id and oth_id and cur_id != oth_id and oth.get('title'):
            name = '%s, Part %s' % (oth['title'], lab)
    return name


def ordered_entries(series):
    """Chapters in story order, with the label and the entry-page slug."""
    pos = story_positions(series)
    ordered = []
    for arc in series_arcs(series):
        for ch in series['chapters']:
            if ch['arc'] != arc['id']:
                continue
            label = entry_label(series, ch, pos)
            ordered.append((ch, label, entry_slug(series, ch, label)))
    return ordered


def entry_redirect_script(series, kinds=None):
    """Send an old in-page chapter hash on the series page to that entry page.

    Arc hashes stay on the contents page. The map keys are the existing
    anchor ids, such as silver-and-mud-c-4-5 and flirt-c-4-32.
    kinds limits the map to those chapter kinds. A mixed series redirects
    only its extract pages, so an article anchor stays on the contents page.
    """
    mapping = {}
    for ch, label, slug in ordered_entries(series):
        if kinds is not None and chapter_kind(series, ch) not in kinds:
            continue
        aid = anchor_id(series['id'], chapter_anchor_label(series, ch, label))
        mapping[aid] = slug + '/'
    if not mapping:
        return ''
    return (
        '<script>\n(function () {\n  var map = %s;\n'
        '  var h = (location.hash || "").replace(/^#/, "");\n'
        '  if (Object.prototype.hasOwnProperty.call(map, h)) location.replace(map[h]);\n'
        '}());\n</script>\n'
        % json.dumps(mapping, sort_keys=True, ensure_ascii=True))


def media_src(path, prefix):
    if not path or '://' in path or path.startswith('/'):
        return path or ''
    return (prefix or '') + path


def letter_media_html(item, prefix='', figure_class='letter-media', loading='lazy'):
    alt = item.get('alt_text') or ''
    width = item.get('width')
    height = item.get('height')
    if item.get('type') == 'video':
        poster = (item.get('poster') or {}).get('file') or ''
        tag = '<video controls preload="none" playsinline'
        if poster:
            tag += ' poster="%s"' % esc(media_src(poster, prefix))
        if width:
            tag += ' width="%s"' % esc(str(width))
        if height:
            tag += ' height="%s"' % esc(str(height))
        tag += '><source src="%s" type="video/mp4"></video>' % esc(media_src(item.get('file') or '', prefix))
        return '<figure class="%s">%s</figure>' % (figure_class, tag)
    img = '<img src="%s" alt="%s"' % (esc(media_src(item.get('file') or '', prefix)), esc(alt))
    if width:
        img += ' width="%s"' % esc(str(width))
    if height:
        img += ' height="%s"' % esc(str(height))
    if loading not in ('lazy', 'eager'):
        loading = 'lazy'
    img += ' loading="%s" decoding="async">' % loading
    link = item.get('x_media_permalink')
    if link:
        inner = '<a href="%s" target="_blank" rel="noopener">%s</a>' % (esc(link), img)
    else:
        inner = img
    return '<figure class="%s">%s</figure>' % (figure_class, inner)


def comic_alt(series, ch, item):
    """Credit the panel to the author when X did not supply alt text."""
    alt = item.get('alt_text') or ''
    if alt:
        return alt
    name = (series.get('author') or {}).get('name') or series['author']['username']
    handle = series['author']['username']
    title = ch.get('title') or 'Comic'
    n = item.get('n') or ''
    return '%s, panel %s. Art by %s (@%s).' % (title, n, name, handle)


READER_LABELS = {
    'chapter-prev': 'Previous chapter',
    'image-prev': 'Previous image',
    'image-next': 'Next image',
    'chapter-next': 'Next chapter',
}
READER_GLYPHS = {
    'image-prev': '<path d="M14.5 6.5 8.5 12l6 5.5" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
    'image-next': '<path d="M9.5 6.5 15.5 12l-6 5.5" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>',
    'chapter-prev': '<path d="M7 6.5v11" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/><path d="M17.5 6.8 9.5 12l8 5.2z" fill="currentColor"/>',
    'chapter-next': '<path d="M17 6.5v11" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/><path d="M6.5 6.8 14.5 12l-8 5.2z" fill="currentColor"/>',
}


def reader_glyph(kind):
    return ('<svg class="reader-glyph" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true" focusable="false">%s</svg>'
            % READER_GLYPHS[kind])


def reader_control(kind, href, tab):
    """A round icon button. A real link when there is somewhere to go."""
    label = READER_LABELS[kind]
    icon = reader_glyph(kind)
    extra = ' tabindex="-1"' if tab else ''
    if href:
        return ('<a class="reader-btn" data-nav="%s" href="%s" aria-label="%s" title="%s"%s>%s</a>'
                % (kind, esc(href), esc(label), esc(label), extra, icon))
    return ('<button type="button" class="reader-btn" data-nav="%s" aria-label="%s" title="%s" disabled%s>%s</button>'
            % (kind, esc(label), esc(label), extra, icon))


def reader_bar(index, total, links, bottom):
    cls = 'reader-bar reader-bar-bottom' if bottom else 'reader-bar'
    hidden = ' aria-hidden="true"' if bottom else ''
    count = '<span class="reader-count" aria-label="Image %d of %d">%d / %d</span>' % (
        index, total, index, total)
    parts = [
        reader_control('chapter-prev', links['chapter-prev'], bottom),
        reader_control('image-prev', links['image-prev'], bottom),
        count,
        reader_control('image-next', links['image-next'], bottom),
        reader_control('chapter-next', links['chapter-next'], bottom),
    ]
    return '<nav class="%s" aria-label="Reader controls"%s>%s</nav>' % (cls, hidden, ''.join(parts))


def chapter_nav_bar(prev_href, next_href, index, total, bottom):
    """Previous and next chapter, with the position between them."""
    cls = 'reader-bar reader-bar-bottom' if bottom else 'reader-bar'
    hidden = ' aria-hidden="true"' if bottom else ''
    count = '<span class="reader-count" aria-label="Chapter %d of %d">%d / %d</span>' % (
        index, total, index, total)
    parts = [
        reader_control('chapter-prev', prev_href, bottom),
        count,
        reader_control('chapter-next', next_href, bottom),
    ]
    return '<nav class="%s" aria-label="Chapter controls"%s>%s</nav>' % (cls, hidden, ''.join(parts))


def comic_page_media(ch, side):
    """Panels for one comic page, in reading order. No post body."""
    ids = [str(x) for x in (ch.get('post_ids') or [])]
    if not ids:
        sys.exit('comic page %s has no post id' % ch.get('title'))
    media = []
    for pid in ids:
        rec = lookup_letter(side, pid)
        if rec is None:
            sys.exit('no comic panels for %s' % pid)
        if rec.get('text'):
            sys.exit('comic sidecar for %s stores a post body' % pid)
        media.extend(rec.get('media') or [])
    if not media:
        sys.exit('comic page %s has no panels' % ids[0])
    return ids, media


def comic_entry_lines(series, ch, slug, prev, nxt, side):
    """One comic page: one panel at a time, then the original post.

    Chapter buttons are links to the neighboring pages. Image buttons are
    links too: another panel on this page, or the last or first panel of the
    neighboring chapter. A missing neighbor is a disabled button.
    """
    ids, media = comic_page_media(ch, side)
    prefix = '../' * entry_depth(slug)
    total = len(media)
    chapter_prev = ''
    chapter_next = ''
    prev_last = ''
    next_first = ''
    if prev is not None:
        _ch, _label, prev_slug = prev
        chapter_prev = prefix + prev_slug + '/'
        _prev_ids, prev_media = comic_page_media(_ch, side)
        prev_last = '%s%s/#panel-%d' % (prefix, prev_slug, len(prev_media))
    if nxt is not None:
        _ch, _label, nxt_slug = nxt
        chapter_next = prefix + nxt_slug + '/'
        next_first = chapter_next + '#panel-1'
    lines = ['<div class="comic">']
    for index, item in enumerate(media, start=1):
        shown = dict(item)
        shown['alt_text'] = comic_alt(series, ch, item)
        figure = 'comic-panel letter-media'
        width = item.get('width') or 0
        height = item.get('height') or 0
        if height and width and height > width:
            figure += ' portrait'
        if index == 1:
            image_prev = prev_last
        else:
            image_prev = '#panel-%d' % (index - 1)
        if index == total:
            image_next = next_first
        else:
            image_next = '#panel-%d' % (index + 1)
        links = {
            'chapter-prev': chapter_prev,
            'image-prev': image_prev,
            'image-next': image_next,
            'chapter-next': chapter_next,
        }
        lines.append(
            '<section class="comic-frame" id="panel-%d" tabindex="-1" aria-label="Image %d of %d">'
            % (index, index, total))
        lines.append(reader_bar(index, total, links, False))
        lines.append(letter_media_html(shown, prefix, figure, 'eager' if index == 1 else 'lazy'))
        lines.append(reader_bar(index, total, links, True))
        lines.append('</section>')
    lines.append('</div>')
    handle = credit_username(series, ch)
    lost = bool(ch.get('lost_post'))
    source = status_source(media) if lost else None
    foot = []
    if not lost:
        foot = ['<a href="https://x.com/%s/status/%s" target="_blank" rel="noopener">Original post on X</a>'
                % (esc(handle), esc(pid)) for pid in ids]
    elif source:
        user, pid = source
        foot.append(
            '<a href="https://x.com/%s/status/%s" target="_blank" rel="noopener">Source post on X</a>'
            % (esc(user), esc(pid)))
    foot.append('<a href="%s">%s</a>' % (esc(prefix), esc(series['title'])))
    lines.append('<p class="orig">%s</p>' % ' · '.join(foot))
    note = archive_note_html(ch, chapter_arc(series, ch), source)
    if note:
        lines.append(note)
    return '\n'.join(lines)


def chapter_arc(series, ch):
    arc_id = ch.get('arc')
    for arc in series.get('arcs') or []:
        if arc.get('id') == arc_id:
            return arc
    return {}


def credit_username(series, ch):
    """Handle for the original post. An archived page can name the old account."""
    arc = chapter_arc(series, ch)
    handle = ch.get('credit_username') or arc.get('credit_username') or series['author']['username']
    if not re.match(r'^[A-Za-z0-9_]{1,15}$', handle or ''):
        sys.exit('credit embed handle is not a username: %s' % handle)
    return handle


STATUS_SOURCE_RE = re.compile(
    r'^https://(?:www\.)?(?:x|twitter)\.com/([A-Za-z0-9_]{1,15})/status/(\d+)/?$'
)


def status_source(media):
    """X post named as the image source when the original status id was not recovered.

    Every panel on the page has to name the same post. A download URL from the
    artwork archive is not a status, so those pages stay unchanged.
    """
    found = None
    for item in media or []:
        match = STATUS_SOURCE_RE.match((item.get('source_url') or '').strip())
        if not match:
            continue
        pair = (match.group(1), match.group(2))
        if found and found != pair:
            sys.exit('comic page names two source posts')
        found = pair
    return found


def archive_note_html(ch, arc, source=None):
    """Small line on a page whose source account is gone and whose art was archived.

    source is (username, post id) when a later post re-shared the image and
    the original status id was not recovered. That post is the source credit.
    """
    url = (arc or {}).get('archive_url') or ''
    if not url:
        return ''
    if not url.startswith('https://') or any(c in url for c in ' "<>'):
        sys.exit('unsafe archive url')
    label = (arc or {}).get('archive_name') or 'The Malfoid Artwork Archive'
    who = (arc or {}).get('credit_username') or ''
    if not who:
        sys.exit('archive note has no account')
    link = '<a href="%s" target="_blank" rel="noopener">%s</a>' % (esc(url), esc(label))
    if ch.get('lost_post') and source:
        user, pid = source
        post = ('<a href="https://x.com/%s/status/%s" target="_blank" rel="noopener">@%s</a>'
                % (esc(user), esc(pid), esc(user)))
        text = ('The @%s account was suspended, and this post\'s id was not recovered. '
                'This image was re-shared by %s.' % (esc(who), post))
    elif ch.get('lost_post'):
        text = ('The @%s account was suspended, and this post\'s id was not recovered. '
                'This image is from %s.' % (esc(who), link))
    else:
        text = ('The @%s account was suspended. These images are from %s.'
                % (esc(who), link))
    return '<p class="orig">%s</p>' % text


def kept_translations(previous, text):
    """Translations whose French phrase is still in the note.

    A later ingest copies these onto the new record. needs_review is not
    copied. A phrase that the edit removed is dropped.
    """
    if not previous:
        return None
    items = previous.get('translations')
    if not items or not isinstance(items, list):
        return None
    kept = []
    for item in items:
        if not isinstance(item, dict):
            continue
        fr = item.get('fr')
        en = item.get('en')
        if not isinstance(fr, str) or not isinstance(en, str):
            continue
        if fr and en.strip() and fr in (text or ''):
            kept.append({'fr': fr, 'en': en})
    return kept or None


def translations_of(rec):
    """(french, english) pairs from a sidecar record. Empty when unset."""
    raw = (rec or {}).get('translations') or []
    if not raw:
        return []
    if not isinstance(raw, list):
        sys.exit('translations must be a list')
    out = []
    for item in raw:
        if not isinstance(item, dict):
            sys.exit('translation entry must be an object')
        if 'needs_review' in item:
            sys.exit('translation must not set needs_review')
        fr = item.get('fr')
        en = item.get('en')
        if not isinstance(fr, str) or not fr:
            sys.exit('translation is missing French')
        if not isinstance(en, str) or not en.strip():
            sys.exit('translation is missing English')
        out.append((fr, en))
    return out


def entry_translations(side, ch):
    pairs = []
    for pid in ch.get('post_ids') or []:
        rec = lookup_letter(side, str(pid)) if side else None
        pairs.extend(translations_of(rec))
    return pairs


def gloss_html(text, translations):
    """Escape text and wrap each French phrase in a focusable translation control.

    The French stays where it was. The English is a tooltip. Longer phrases
    are claimed first so a shorter phrase cannot cut one. Each phrase has to
    occur in the text.
    """
    text = text or ''
    if not translations:
        return esc(text)
    occupied = []
    spans = []
    ordered = sorted(translations, key=lambda pair: len(pair[0]), reverse=True)
    for fr, en in ordered:
        start = 0
        found = False
        while True:
            i = text.find(fr, start)
            if i < 0:
                break
            end = i + len(fr)
            if any(not (end <= a or i >= b) for a, b in occupied):
                start = i + 1
                continue
            occupied.append((i, end))
            spans.append((i, end, en))
            found = True
            start = end
        if not found:
            sys.exit('translation phrase is not in the chapter: %s' % fr)
    spans.sort(key=lambda span: span[0])
    parts = []
    cursor = 0
    for n, (start, end, en) in enumerate(spans, 1):
        parts.append(esc(text[cursor:start]))
        gid = 'gloss-%d' % n
        parts.append(
            '<span class="gloss">'
            '<button type="button" class="gloss-term" lang="fr" '
            'aria-expanded="false" aria-describedby="%s">%s</button>'
            '<span id="%s" lang="en" role="tooltip" class="gloss-tip">%s</span>'
            '</span>' % (gid, esc(text[start:end]), gid, esc(en)))
        cursor = end
    parts.append(esc(text[cursor:]))
    return ''.join(parts)


def letter_visible_text(fragment):
    """Plain letter text. Translation tooltips are not part of the prose."""
    fragment = re.sub(
        r'<span\b[^>]*\brole="tooltip"[^>]*>.*?</span>',
        '',
        fragment or '',
        flags=re.S)
    fragment = re.sub(r'<[^>]+>', '', fragment)
    return html.unescape(fragment)


def neighbor_page_href(series, other, prefix):
    """Link to the neighboring chapter in reading order.

    An extract or a fully paged series links to that chapter's page. An article
    in a mixed series has no page here, so the link returns to its contents anchor.
    """
    if other is None:
        return ''
    ch, label, slug = other
    if series.get('kind') in ('extracted', 'comic') or chapter_kind(series, ch) == 'extract':
        return prefix + slug + '/'
    aid = anchor_id(series['id'], chapter_anchor_label(series, ch, label))
    return prefix + '#' + aid


def extracted_entry_lines(series, ch, slug, prev, nxt, side, index, total):
    """One entry page: chapter buttons, the extract, its pictures, and the original post."""
    body, media = letter_plain(ch, side)
    if ingest_mode(series) == 'year':
        rec = lookup_letter(side, str(ch['post_ids'][0])) if ch.get('post_ids') else None
        body = clean_flirt_extract(body, (rec or {}).get('entities_urls') or [])
    prefix = '../' * entry_depth(slug)
    prev_href = neighbor_page_href(series, prev, prefix)
    next_href = neighbor_page_href(series, nxt, prefix)
    lines = [chapter_nav_bar(prev_href, next_href, index, total, False)]
    lines.append('<div class="letter">%s</div>' % gloss_html(body, entry_translations(side, ch)))
    for item in media:
        lines.append(letter_media_html(item, prefix))
    lines.append(chapter_nav_bar(prev_href, next_href, index, total, True))
    handle = series['author']['username']
    links = ['<a href="https://x.com/%s/status/%s" target="_blank" rel="noopener">Original post on X</a>'
             % (esc(handle), esc(str(ch['post_ids'][0])))]
    links.append('<a href="%s">%s</a>' % (esc(prefix), esc(series['title'])))
    lines.append('<p class="orig">%s</p>' % ' · '.join(links))
    return '\n'.join(lines)


def reader_footer(series, prof, handle, takedown, depth):
    """depth 0 is the series page. An entry page is nested that many directories deeper."""
    all_href = '../' * (depth + 1)
    if series.get('permission_url'):
        return ('This is an unofficial fan reading list of %s by '
                '<a href="%s" target="_blank" rel="noopener">@%s</a>. '
                'The letters are <a href="%s" target="_blank" rel="noopener">shown with the author\'s permission</a>. '
                'The words and images belong to the author. Please read, like, and repost them on X. '
                '<a href="%s">All series</a>. %s'
                % (esc(series['title']), esc(prof), esc(handle),
                   esc(series['permission_url']), esc(all_href), takedown))
    return ('This is an unofficial fan reading list of %s by '
            '<a href="%s" target="_blank" rel="noopener">@%s</a>. '
            'The words and images belong to the author. Please read, like, and repost them on X. '
            '<a href="%s">All series</a>. %s'
            % (esc(series['title']), esc(prof), esc(handle), esc(all_href), takedown))


ENTRY_DIR_RE = re.compile(r'^(?:part|year|chapter|entry)-[a-z0-9-]+$')


def prune_entry_pages(series, slugs):
    """Remove generated entry directories that this build did not write.

    letters.json and media/ stay. Only part-, year-, chapter-, and entry-
    directories are eligible.
    """
    root = os.path.join(ROOT, series_dir(series))
    if not os.path.isdir(root):
        return
    wanted = set(slugs)
    parents = set()
    for slug in slugs:
        assert_entry_slug(slug)
        if '/' in slug:
            parents.add(slug.split('/')[0])
    sub_paths = set()
    for sub in series_subsections(series):
        path_name = sub.get('path') or ''
        if path_name and re.match(r'^[a-z0-9-]+$', path_name):
            sub_paths.add(path_name)
    for name in os.listdir(root):
        path = os.path.join(root, name)
        if not os.path.isdir(path) or name == 'media':
            continue
        if comic_snippets(series) and re.match(r'^[a-z0-9-]+$', name) and name not in wanted:
            shutil.rmtree(path)
            print('Removed %s/%s/' % (series_dir(series), name))
            continue
        if name in sub_paths or (name in parents and ENTRY_DIR_RE.match(name)):
            for child in os.listdir(path):
                rel = name + '/' + child
                cpath = os.path.join(path, child)
                if os.path.isdir(cpath) and ENTRY_DIR_RE.match(child) and rel not in wanted:
                    shutil.rmtree(cpath)
                    print('Removed %s/%s/' % (series_dir(series), rel))
            if not os.listdir(path):
                os.rmdir(path)
                print('Removed %s/%s/' % (series_dir(series), name))
            continue
        if not ENTRY_DIR_RE.match(name):
            continue
        if name not in wanted:
            shutil.rmtree(path)
            print('Removed %s/%s/' % (series_dir(series), name))


def letter_subsection_groups(series, items):
    """Groups of (subsection, chapters) when a letter series has more than one in use.

    One group keeps the arc heading, so Letters alone still reads as Parts.
    """
    if ingest_mode(series) != 'letter' or len(series_subsections(series)) < 2:
        return None
    groups = []
    for ch in items:
        sub = chapter_subsection(series, ch)
        key = sub['id'] if sub else ''
        if not groups or groups[-1][0] != key:
            groups.append((key, sub, []))
        groups[-1][2].append(ch)
    if len(groups) < 2:
        return None
    return groups


def append_listed_chapter(block, series, ch, pos, sid, handle, shorts, paged):
    label = entry_label(series, ch, pos)
    aid = anchor_id(sid, chapter_anchor_label(series, ch, label))
    linked = paged or chapter_kind(series, ch) == 'extract'
    # #s1 … on the old Karla page, in this same in-universe order.
    if shorts:
        block.append('<span id="s%s"></span>' % esc(label))
    block.append('<article class="short" id="%s">' % esc(aid))
    if linked:
        slug = entry_slug(series, ch, label)
        if comic_snippets(series):
            block.append('<h4><a href="%s">%s</a></h4>' % (
                esc(slug + '/'), esc(ch['title'])))
        elif str(ch.get('part')) == '0':
            block.append('<h4><a href="%s">%s</a></h4>' % (
                esc(slug + '/'), esc(ch['title'])))
        else:
            block.append('<h4><a href="%s"><span class="n">%s</span> %s</a></h4>' % (
                esc(slug + '/'), esc(label), esc(ch['title'])))
    else:
        block.append('<h4><span class="n">%s</span> %s</h4>' % (esc(label), esc(ch['title'])))
    if ch.get('summary') and not (comic_snippets(series) and caption_repeats_title(ch.get('title'), ch.get('summary'))):
        block.append('<p class="sum">%s</p>' % esc(ch['summary']))
    if linked:
        pass
    elif chapter_kind(series, ch) == 'embed':
        for pid in ch['post_ids']:
            block.append(embed_html(series, ch, pid))
        links = [
            '<a href="https://x.com/%s/status/%s" target="_blank" rel="noopener">Open on X</a>'
            % (esc(handle), ch['post_ids'][0]),
            '<a href="#%s">#%s</a>' % (esc(aid), esc(label)),
            '<a href="#top">top</a>']
        if shorts:
            links.insert(-1, '<a href="#s%s">#s%s</a>' % (esc(label), esc(label)))
        block.append('<p class="orig">%s</p>' % ' · '.join(links))
    else:
        read_id = progress_key(series, ch)
        block.append(article_card_html(ch, label, read_id))
        links = []
        article_url = ch.get('article_url') or (
            ('https://x.com/i/article/%s' % ch['article_id']) if ch.get('article_id') else None)
        read_attr = (' data-read="%s"' % esc(read_id)) if article_url else ''
        if article_url:
            links.append('<a href="%s" target="_blank" rel="noopener"%s>Open article on X</a>'
                         % (esc(article_url), read_attr))
        links.append('<a href="https://x.com/%s/status/%s" target="_blank" rel="noopener">Announcement post</a>'
                     % (esc(handle), ch['post_ids'][0]))
        links.append('<a href="#%s">#%s</a>' % (esc(aid), esc(label)))
        links.append('<a href="#top">top</a>')
        block.append('<p class="orig">%s</p>' % ' · '.join(links))
    block.append('</article>')


def listing_html(series):
    """The chapter or part list for one series. Anchor ids stay stable."""
    handle = series['author']['username']
    sid = series['id']
    arcs = series_arcs(series)
    pos = story_positions(series)
    shorts = ingest_mode(series) == 'short'
    paged = series.get('kind') in ('extracted', 'comic')
    inner = []
    blocks = []
    shown = 0
    for a in arcs:
        items = [ch for ch in series['chapters'] if ch['arc'] == a['id']]
        if not items:
            continue
        shown += len(items)
        dom = arc_dom_id(sid, a['id'])
        block = ['<section class="arc" id="%s">' % esc(dom)]
        groups = letter_subsection_groups(series, items)
        if groups:
            # The arc id stays so an old #silver-and-mud-parts hash still lands.
            # The visible headings are the story subsections.
            for i, (_key, sub, chs) in enumerate(groups):
                title = (sub or {}).get('title') or a['title']
                sub_id = (sub or {}).get('id') or a['id']
                sub_dom = arc_dom_id(sid, sub_id)
                style = '' if i == 0 else ' style="margin-top:2.2rem"'
                block.append('<h3 class="arc-title" id="%s"%s>%s</h3>' % (
                    esc(sub_dom), style, esc(title)))
                first_label = entry_label(series, chs[0], pos)
                last_label = entry_label(series, chs[-1], pos)
                span = first_label if first_label == last_label else '%s–%s' % (first_label, last_label)
                inner.append('<a class="btn" href="#%s">%s <span class="c">%s</span></a>' % (
                    esc(sub_dom), esc(title), esc(span)))
                for ch in chs:
                    append_listed_chapter(block, series, ch, pos, sid, handle, shorts, paged)
        else:
            # The old Karla page used the bare arc id (#prologue, #summer, ...).
            if shorts:
                block.append('<span id="%s"></span>' % esc(a['id']))
            block.append('<h3 class="arc-title">%s</h3>' % esc(a['title']))
            if a.get('blurb'):
                block.append('<p class="sub">%s</p>' % esc(a['blurb']))
            first_label = entry_label(series, items[0], pos)
            last_label = entry_label(series, items[-1], pos)
            inner.append('<a class="btn" href="#%s">%s <span class="c">%s–%s</span></a>' % (
                esc(dom), esc(a['title']), esc(first_label), esc(last_label)))
            for ch in items:
                append_listed_chapter(block, series, ch, pos, sid, handle, shorts, paged)
        block.append('</section>')
        blocks.append('\n'.join(block))
    nav = ''
    if len(inner) > 1:
        nav = '<nav class="jump" aria-label="%s">\n  %s\n  </nav>' % (esc(series['title']), '\n  '.join(inner))
    return nav, '\n'.join(blocks), shown


def write_html(path, text):
    folder = os.path.dirname(path)
    if folder and not os.path.isdir(folder):
        os.makedirs(folder)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def redirect_site_name(url):
    """The reading site named on an external redirect link."""
    host = (url or '').split('://', 1)[-1].split('/', 1)[0].lower()
    if host.startswith('www.'):
        host = host[4:]
    if host == 'royalroad.com':
        return 'Royal Road'
    if host == 'wattpad.com':
        return 'Wattpad'
    sys.exit('redirect url is not a known reading site: %s' % url)


def redirect_link_text(series):
    """Same sentence Silver and Mud uses. The site name comes from the URL."""
    url = (series.get('redirect_url') or '').strip()
    return 'Continue to %s on %s' % (series['title'], redirect_site_name(url))


def external_redirect(url, link_text):
    """A page that leaves the reader.

    Silver and Mud uses this for Royal Road. BoringBattlecry uses it for
    Wattpad. The link text names that site.
    """
    if not url.startswith('https://') or any(ch in url for ch in '"<>'):
        sys.exit('unsafe redirect url')
    if any(ch in link_text for ch in '"<>'):
        sys.exit('unsafe redirect label')
    return (
        '<!doctype html>\n'
        '<html lang="en">\n'
        '<head>\n'
        '<meta charset="utf-8">\n'
        '<meta http-equiv="refresh" content="0; url=%s">\n'
        '<title>Redirecting</title>\n'
        '<script>location.replace("%s");</script>\n'
        '</head>\n'
        '<body>\n'
        '<p><a href="%s">%s</a></p>\n'
        '</body>\n'
        '</html>\n' % (url, url, url, link_text))


def alias_redirect(series, old_id, root):
    """A tiny page at a previous path. It keeps the hash and rewrites the old id prefix."""
    if not re.match(r'^[a-z0-9-]+$', old_id):
        sys.exit('former path is not a safe page path: %s' % old_id)
    new_id = series_dir(series)
    target = '../%s/' % new_id
    return '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<link rel="canonical" href="%s%s/">
<meta http-equiv="refresh" content="0; url=%s">
<script>
(function () {
  var h = location.hash || '';
  var oldId = %s;
  var newId = %s;
  if (h === '#' + oldId) h = '#' + newId;
  else if (h.indexOf('#' + oldId + '-') === 0) h = '#' + newId + '-' + h.substring(oldId.length + 2);
  location.replace('%s' + h);
}());
</script>
</head>
<body>
<p><a href="%s">%s</a></p>
</body>
</html>
''' % (esc(series['title']), esc(root), esc(new_id), esc(target),
       json.dumps(old_id), json.dumps(new_id), target, esc(target), esc(series['title']))


def alias_entry_redirect(series, old_id, slug, root):
    """A tiny page at a previous entry path. The hash is kept and the part moves with the series."""
    if not re.match(r'^[a-z0-9-]+$', old_id):
        sys.exit('former path is not a safe page path: %s' % old_id)
    assert_entry_slug(slug)
    new_id = series_dir(series)
    target = ('../' * (entry_depth(slug) + 1)) + '%s/%s/' % (new_id, slug)
    return '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<link rel="canonical" href="%s%s/%s/">
<meta http-equiv="refresh" content="0; url=%s">
<script>
(function () {
  location.replace(%s + (location.hash || ''));
}());
</script>
</head>
<body>
<p><a href="%s">%s</a></p>
</body>
</html>
''' % (esc(series['title']), esc(root), esc(new_id), esc(slug), esc(target),
       json.dumps(target), esc(target), esc(series['title']))


def render_page(css, title, desc, canonical, image, image_alt, kicker, heading, intro, nav, body, footer, script, meta):
    return TEMPLATE.format(
        title=esc(title), desc=esc(desc), canonical=esc(canonical), image=esc(image),
        image_alt=esc(image_alt), css=css, kicker=kicker, heading=esc(heading),
        intro=intro, nav=nav, body=body, footer=footer, script=script, meta=meta)


def preview_alt(site_title, series_list):
    """Home preview alt. The home image is the site title only.

    series_list stays in the signature so callers do not change.
    include_in_preview_alt no longer adds handles: assets/og-image.png
    does not name an author or a series.
    """
    if series_list is None:
        series_list = []
    return (site_title or 'Malfoid story reader') + '.'


def shown_on_home(series):
    """False when hide_from_home is set. The series pages are still built."""
    return not series.get('hide_from_home')


def home_preview_version():
    """Last 8 hex characters for ?v= on the home og:image and twitter:image.

    Reply links use the same shape: ?v= plus the last 8 characters of a
    commit SHA. A commit cannot contain its own SHA, so this reads
    `git rev-parse HEAD` at build time. The HTML recorded by the following
    commit therefore names that parent. The next rebuild, after the new
    commit is HEAD, writes a new value, so every rebuild refreshes it.

    If git cannot be read, the last 8 characters of the sha256 of
    assets/og-image.png are used, so the query still changes when the
    image file changes.
    """
    sha = ''
    try:
        proc = subprocess.run(
            ['git', 'rev-parse', 'HEAD'],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True)
    except OSError:
        proc = None
    if proc is not None and proc.returncode == 0:
        sha = (proc.stdout or '').strip().lower()
    if re.fullmatch(r'[0-9a-f]{8,}', sha or ''):
        return sha[-8:]
    path = os.path.join(ROOT, 'assets', 'og-image.png')
    if not os.path.isfile(path):
        sys.exit('missing assets/og-image.png')
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()[-8:]


def prune_removed_pages():
    """Delete generated Karla paths so Pages stops serving them."""
    for sid in sorted(REMOVED_SERIES_IDS):
        if not re.match(r'^[a-z0-9-]+$', sid):
            sys.exit('removed series id is not a safe page path: %s' % sid)
        path = os.path.join(ROOT, sid)
        if os.path.isdir(path):
            shutil.rmtree(path)
            print('Removed %s/' % sid)
        elif os.path.lexists(path):
            os.remove(path)
            print('Removed %s' % sid)


def load_og():
    """scripts/og.py, loaded by path so --build can draw a missing card."""
    name = 'malfoid_series_og'
    if name in sys.modules:
        return sys.modules[name]
    import importlib.util
    path = os.path.join(ROOT, 'scripts', 'og.py')
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def ensure_series_og(d, force=False):
    return load_og().ensure(d, force=force)


def series_preview(site, series):
    """Absolute lowercase og:image URL and the per-series alt."""
    og = load_og()
    url = (site_root(site) + og.rel_path(series)).lower()
    alt = og.alt_text(series, (site or {}).get('title') or 'Malfoid story reader')
    return url, alt


COOKIE_NAME = 'malfoid-read'
COOKIE_MAX_AGE = 63072000  # two years


def pages_path(site):
    """Cookie path for the Pages site, with a trailing slash."""
    root = site_root(site)
    rest = root.split('://', 1)[-1]
    slash = rest.find('/')
    path = '/' if slash < 0 else rest[slash:]
    if not path.endswith('/'):
        path += '/'
    if not path.startswith('/') or '//' in path or '\\' in path:
        sys.exit('unsafe cookie path: %s' % path)
    return path


def progress_where(series, ch):
    """How this chapter is read. page, anchor, and external use different cues."""
    if series.get('kind') in ('extracted', 'comic') or chapter_kind(series, ch) == 'extract':
        return 'page'
    if chapter_kind(series, ch) == 'embed':
        return 'anchor'
    return 'external'


def progress_key(series, ch):
    """Stable within the series. Inserting a chapter does not renumber older ones."""
    if ch.get('article_id'):
        key = 'a' + str(ch['article_id'])
    else:
        mode = ingest_mode(series)
        year = year_number_from_arc(ch.get('arc'))
        if mode == 'comic' and comic_snippets(series):
            pids = ch.get('post_ids') or []
            key = ('s' + str(pids[0])) if pids else ''
        elif mode == 'comic':
            if year is not None:
                prefix = 'y%d' % year
            else:
                prefix = slug_piece(ch.get('arc') or 'c')
            if ch.get('chapter') is not None:
                key = '%sc%s' % (prefix, ch['chapter'])
            elif ch.get('part') is not None:
                key = '%sp%s' % (prefix, ch['part'])
            else:
                key = ''
        elif mode == 'year' and ch.get('chapter') is not None:
            y = year if year is not None else 0
            key = 'y%dc%s' % (y, ch['chapter'])
        elif ch.get('part') is not None:
            sub = chapter_subsection(series, ch) if ingest_mode(series) == 'letter' else None
            if sub and sub.get('path'):
                key = '%s-p%s' % (sub['id'], ch['part'])
            else:
                key = 'p' + str(ch['part'])
        elif ch.get('chapter') is not None:
            key = 'c' + str(ch['chapter'])
        else:
            pids = ch.get('post_ids') or []
            key = ('t' + str(pids[0])) if pids else ''
    if not re.match(r'^[A-Za-z0-9._~-]+$', key or ''):
        sys.exit('unsafe progress id %r on %s' % (key, series.get('id')))
    return key


def progress_item(series, ch, label, root_path):
    where = progress_where(series, ch)
    anchor = anchor_id(series['id'], chapter_anchor_label(series, ch, label))
    title = ch.get('title') or ('Chapter %s' % label)
    sub = chapter_subsection(series, ch) if ingest_mode(series) == 'letter' else None
    if sub and sub.get('path') and sub.get('title'):
        if not title.lower().startswith(sub['title'].lower()):
            title = '%s, %s' % (sub['title'], title)
    if where == 'page':
        slug = entry_slug(series, ch, label)
        url = root_path + series_dir(series) + '/' + slug + '/'
    elif where == 'anchor':
        url = root_path + series_dir(series) + '/#' + anchor
    else:
        url = ch.get('article_url') or ''
        if not url and ch.get('article_id'):
            url = 'https://x.com/i/article/%s' % ch['article_id']
        if not url:
            pid = (ch.get('post_ids') or [''])[0]
            handle = (series.get('author') or {}).get('username') or ''
            url = ('https://x.com/%s/status/%s' % (handle, pid)) if pid else ('#' + anchor)
    return {
        'id': progress_key(series, ch),
        'title': title,
        'url': url,
        'where': where,
        'anchor': anchor,
    }


def progress_chapters(series, root_path):
    """Story order. The same order the pages list, including a part such as 4.5."""
    pos = story_positions(series)
    items = []
    seen = set()
    for arc in series_arcs(series):
        for ch in series['chapters']:
            if ch['arc'] != arc['id']:
                continue
            item = progress_item(series, ch, entry_label(series, ch, pos), root_path)
            if item['id'] in seen:
                sys.exit('duplicate progress id %s in %s' % (item['id'], series.get('id')))
            seen.add(item['id'])
            items.append(item)
    return items


def progress_state(page, series_id, chapters, root_path, current=None):
    state = {
        'page': page,
        'cookie': COOKIE_NAME,
        'path': root_path,
        'maxAge': COOKIE_MAX_AGE,
        'series': series_id,
        'chapters': chapters,
    }
    if page == 'chapter':
        if not current:
            sys.exit('chapter page has no progress id')
        state['current'] = current
    return state


def progress_js_version():
    path = os.path.join(ROOT, 'assets', 'progress.js')
    if not os.path.isfile(path):
        sys.exit('missing assets/progress.js')
    return hashlib.sha1(open(path, 'rb').read()).hexdigest()[:10]


def comic_reader_version():
    path = os.path.join(ROOT, 'assets', 'comic-reader.js')
    if not os.path.isfile(path):
        sys.exit('missing assets/comic-reader.js')
    return hashlib.sha1(open(path, 'rb').read()).hexdigest()[:10]


def comic_reader_tag(asset_depth):
    """Page-relative script. asset_depth is how many directories up the repo root is."""
    src = ('../' * asset_depth) + 'assets/comic-reader.js?v=' + comic_reader_version()
    return '<script src="%s"></script>\n' % esc(src)


def progress_tags(payload, depth):
    raw = json.dumps(payload, ensure_ascii=True, separators=(',', ':'))
    raw = raw.replace('<', '\\u003c')
    src = ('../' * depth) + 'assets/progress.js?v=' + progress_js_version()
    return (
        '<script type="application/json" id="malfoid-progress">%s</script>\n'
        '<script src="%s"></script>\n' % (raw, esc(src)))


def attach_progress(html, payload, depth):
    tags = progress_tags(payload, depth)
    if '</body>' not in html:
        sys.exit('page has no body for reading progress')
    return html.replace('</body>', tags + '</body>', 1)


ART_PATH_RE = re.compile(r'^[A-Za-z0-9._-]+(?:/[A-Za-z0-9._-]+)*$')
SERIES_COVER_CSS = (
    '.series-cover{display:block;width:min(100%,420px);height:auto;margin:.8rem auto 1.1rem;'
    'border-radius:12px;background:#1a1216}'
)
SERIES_THUMB_CSS = (
    '.series-thumb{display:block;width:min(100%,220px);height:auto;margin:0 auto .85rem;'
    'border-radius:10px;background:#1a1216}'
)


def with_art_css(css, extra):
    if not extra:
        return css
    if css and not css.endswith('\n'):
        css += '\n'
    return css + extra + '\n'


def series_art_rel(series, key):
    """Repo-relative cover or thumbnail. A thumbnail falls back to the cover.

    Article series show each chapter cover_url on that chapter's card. A
    series cover is the image on the series page, and the thumbnail is the
    image on the home card. Paths stay inside the repo.
    """
    rel = series.get(key) or ''
    if key == 'thumbnail' and not str(rel).strip():
        rel = series.get('cover') or ''
    rel = str(rel).strip()
    if not rel:
        return ''
    if not ART_PATH_RE.match(rel):
        sys.exit('unsafe %s path on %s' % (key, series.get('id')))
    path = os.path.realpath(os.path.join(ROOT, *rel.split('/')))
    root = os.path.realpath(ROOT)
    if path != root and not path.startswith(root + os.sep):
        sys.exit('unsafe %s path on %s' % (key, series.get('id')))
    if not os.path.isfile(path):
        sys.exit('missing %s for %s: %s' % (key, series.get('id'), rel))
    return rel


def series_art_src(series, rel, depth):
    """Page-relative URL. The home page is depth 0, a series page is depth 1."""
    prefix = series_dir(series) + '/'
    if rel.startswith(prefix):
        rest = rel[len(prefix):]
        if depth:
            return ('../' * (depth - 1)) + rest
        return rel
    return ('../' * depth) + rel


def image_pixel_size(path):
    """Width and height of a PNG or JPEG, or (None, None)."""
    with open(path, 'rb') as f:
        data = f.read()
    if data.startswith(b'\x89PNG\r\n\x1a\n') and data[12:16] == b'IHDR' and len(data) >= 24:
        return struct.unpack('>II', data[16:24])
    if not data.startswith(b'\xff\xd8'):
        return None, None
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        marker = data[i + 1]
        if marker in (0xC0, 0xC1, 0xC2):
            height, width = struct.unpack('>HH', data[i + 5:i + 9])
            return width, height
        if marker in (0x01, 0xD8) or 0xD0 <= marker <= 0xD9:
            i += 2
            continue
        if i + 4 > len(data):
            break
        seglen = struct.unpack('>H', data[i + 2:i + 4])[0]
        if seglen < 2:
            break
        i += 2 + seglen
    return None, None


def series_art_img(series, rel, depth, css_class, alt):
    src = series_art_src(series, rel, depth)
    width, height = image_pixel_size(os.path.join(ROOT, *rel.split('/')))
    tag = '<img class="%s" src="%s" alt="%s"' % (css_class, esc(src), esc(alt))
    if width and height:
        tag += ' width="%d" height="%d"' % (width, height)
    return tag + '>'


def build(d):
    assert_no_removed_series(d)
    ensure_series_og(d, force=False)
    site = d.get('site') or {}
    root = site_root(site)
    root_path = pages_path(site)
    progress_blocks = []
    site_title = site.get('title', 'Malfoid story reader')
    # ?v= is the last 8 characters of HEAD at build time. See home_preview_version.
    image = root + 'assets/og-image.png?v=' + home_preview_version()
    # The home page keeps assets/og-image.png and the frozen alt.
    # Each series page, and each extracted entry page, uses og/<id>.png.
    home_image_alt = preview_alt(site_title, d['series'])
    css_all = open(os.path.join(ROOT, 'assets', 'style.css'), encoding='utf-8').read()
    # Gloss rules sit at the end of the stylesheet. They are inlined only on
    # a page that has a translation, so every other page keeps its CSS.
    gloss_at = css_all.find(GLOSS_MARK)
    if gloss_at == -1:
        gloss_css = ''
    else:
        gloss_css = css_all[gloss_at:]
        css_all = css_all[:gloss_at]
        if gloss_css and not gloss_css.endswith('\n'):
            gloss_css += '\n'
    # Letter rules are appended after this marker. Other pages keep the CSS
    # that was already inlined, so a rebuild does not touch them.
    # Comic reader rules sit after that, and only comic pages inline them.
    reader_at = css_all.find(COMIC_READER_MARK)
    if reader_at == -1:
        css_pages = css_all
        css_reader = ''
    else:
        css_pages = css_all[:reader_at]
        css_reader = css_all[reader_at:]
    cut = css_pages.find(LETTER_CSS_MARK)
    css_base = css_pages if cut == -1 else css_pages[:cut]
    updated = d.get('updated', '')
    takedown = ('If you wrote one of these and want this page changed or taken down, ask '
                '<a href="https://x.com/RGuillimanXIII" target="_blank" rel="noopener">@RGuillimanXIII</a> '
                'and it will be done.')
    cards = []
    article_total = 0
    embed_total = 0
    extracted_total = 0
    home_art = False
    for series in d['series']:
        handle = series['author']['username']
        name = series['author'].get('name') or handle
        prof = 'https://x.com/' + handle
        href = series_dir(series) + '/'
        catalog = progress_chapters(series, root_path)
        # hide_from_home keeps the series page and that page's own catalog.
        # The home page drops the card and this series' chapters.
        if shown_on_home(series):
            progress_blocks.append({'id': series['id'], 'chapters': catalog})
        redirect_url = (series.get('redirect_url') or '').strip()
        if redirect_url:
            moved = external_redirect(redirect_url, redirect_link_text(series))
            write_html(os.path.join(ROOT, series_dir(series), 'index.html'), moved)
            written = []
            if series.get('kind') in ('extracted', 'comic'):
                for _ch, _label, slug in ordered_entries(series):
                    dest = os.path.join(ROOT, series_dir(series), slug, 'index.html')
                    series_root = os.path.realpath(os.path.join(ROOT, series_dir(series)))
                    if not os.path.realpath(os.path.dirname(dest)).startswith(series_root + os.sep):
                        sys.exit('unsafe entry path: %s' % slug)
                    write_html(dest, moved)
                    written.append(slug)
                prune_entry_pages(series, written)
            current_dirs = set(series_dir(s) for s in d['series'])
            for old_id in series.get('former_paths') or []:
                if old_id in REMOVED_SERIES_IDS:
                    sys.exit('refusing to rebuild removed path %s' % old_id)
                if old_id in current_dirs:
                    sys.exit('former path collides with a series page: %s' % old_id)
                write_html(os.path.join(ROOT, old_id, 'index.html'), moved)
                if written:
                    old_root = os.path.realpath(os.path.join(ROOT, old_id))
                    for slug in written:
                        dest = os.path.join(ROOT, old_id, slug, 'index.html')
                        if not os.path.realpath(os.path.dirname(dest)).startswith(old_root + os.sep):
                            sys.exit('unsafe former entry path: %s/%s' % (old_id, slug))
                        write_html(dest, moved)
            print('Built %s redirect to %s' % (series_dir(series), redirect_url))
            continue
        label = count_label(series)
        nav, listing, shown = listing_html(series)
        uses_embed = series_uses_embed(series)
        extracted = series.get('kind') == 'extracted'
        comic = series.get('kind') == 'comic'
        paged = extracted or comic
        has_extract = any(chapter_kind(series, ch) == 'extract' for ch in series.get('chapters') or [])
        wants_pages = paged or has_extract
        blurb_count = format_note(series)
        if paged:
            if extracted:
                extracted_total += shown
            verify_vendored_media(series, load_sidecar(series))
        elif ingest_mode(series) in ('fic', 'story', 'prefix'):
            for ch in series['chapters']:
                kind_ch = chapter_kind(series, ch)
                if kind_ch == 'embed':
                    embed_total += 1
                elif kind_ch == 'extract':
                    extracted_total += 1
                else:
                    article_total += 1
            if has_extract and os.path.exists(sidecar_path(series)):
                verify_vendored_media(series, load_sidecar(series))
        elif uses_embed:
            embed_total += shown
        else:
            article_total += shown
        thumb_rel = series_art_rel(series, 'thumbnail')
        thumb_html = ''
        if shown_on_home(series) and thumb_rel:
            home_art = True
            thumb_html = '<a href="%s">%s</a>' % (
                esc(href), series_art_img(series, thumb_rel, 0, 'series-thumb', series['title']))
        if shown_on_home(series):
            cards.append((series,
                '<li>%s<h2><a href="%s">%s</a></h2>'
                '<p class="byline">by <a href="%s" target="_blank" rel="noopener"><b>%s (@%s)</b></a></p>'
                '%s'
                '<p class="read-continue" data-for="%s" hidden></p>'
                '<p class="orig"><a class="btn go" href="%s">Open the series</a></p></li>'
                % (thumb_html, esc(href), esc(series['title']), esc(prof), esc(name), esc(handle),
                   description_paragraphs(blurb_count, 'sum'), esc(series['id']), esc(href))))
        bits = []
        # The on-page text is the story blurb, the same text as the cards
        # and the link preview. A newline is a line break. A blank line is
        # its own paragraph. http(s) URLs in that text open in a new tab.
        # page_credit is only a fallback.
        cover_rel = series_art_rel(series, 'cover')
        if cover_rel:
            bits.append(series_art_img(series, cover_rel, 1, 'series-cover', series['title']))
        credit = (series.get('blurb') or '').strip() or series.get('page_credit')
        if credit:
            bits.append(description_paragraphs(credit, 'credit'))
        if series.get('master_list_url'):
            bits.append('<p class="sub"><a href="%s" target="_blank" rel="noopener">Master chapter list on X</a></p>'
                        % esc(series['master_list_url']))
        page_desc = '%s by @%s. %s' % (series['title'], handle, blurb_count)
        page_footer = reader_footer(series, prof, handle, takedown, 0)
        series_image, series_alt = series_preview(site, series)
        # The contents page has no extract, so it keeps the CSS the article
        # pages already inline. Entry pages get the letter rules.
        page = render_page(
            css=with_art_css(css_base, SERIES_COVER_CSS if cover_rel else ''),
            title='%s by @%s' % (series['title'], handle), desc=page_desc,
            canonical=root + href, image=series_image, image_alt=series_alt,
            kicker='<a href="../">%s</a>' % esc(site_title), heading=series['title'],
            intro='<p class="byline">by <a href="%s" target="_blank" rel="noopener"><b>%s (@%s)</b></a></p>%s'
                  '<p class="read-continue" data-for="%s" hidden></p>%s'
                  % (esc(prof), esc(name), esc(handle), ''.join(bits), esc(series['id']), nav),
            nav='', body=listing, footer=page_footer,
            script=EMBED_SCRIPT if uses_embed else '',
            meta=('In in-universe order, not posting order. Last checked %s.'
                  if ingest_mode(series) in ('short', 'fic') else
                  'In story order. Last checked %s.') % esc(series.get('updated') or updated))
        # The series id stays on the header so the old in-page hash still lands on the title.
        page = page.replace('<header class="hero">', '<header class="hero" id="%s">' % esc(series['id']), 1)
        if wants_pages:
            redirect = entry_redirect_script(series, None if paged else ('extract',))
            if redirect:
                page = page.replace('</head>', redirect + '</head>', 1)
        page = attach_progress(page, progress_state('series', series['id'], catalog, root_path), 1)
        if (paged or has_extract) and (
                'platform.twitter.com/widgets.js' in page or '<blockquote' in page or 'tw-pending' in page
                or '<div class="letter">' in page or '<div class="comic">' in page):
            sys.exit('series page must not embed an X post or carry the page body')
        if ingest_mode(series) in ('story', 'prefix') and (
                'platform.twitter.com/widgets.js' in page or '<blockquote' in page or 'tw-pending' in page):
            sys.exit('story series page must not embed an X post')
        write_html(os.path.join(ROOT, series_dir(series), 'index.html'), page)
        print('Built %s/index.html: %s' % (series_dir(series), label))
        written = []
        if wants_pages:
            ordered = ordered_entries(series)
            side = load_sidecar(series)
            for i, (ch, entry_label_text, slug) in enumerate(ordered):
                if not paged and chapter_kind(series, ch) != 'extract':
                    continue
                text_page = extracted or chapter_kind(series, ch) == 'extract'
                prev = ordered[i - 1] if i else None
                nxt = ordered[i + 1] if i + 1 < len(ordered) else None
                depth = entry_depth(slug)
                up = '../' * depth
                if (comic or text_page) and not css_reader:
                    sys.exit('reader styles are missing from assets/style.css')
                if comic:
                    entry_body = comic_entry_lines(series, ch, slug, prev, nxt, side)
                else:
                    entry_body = extracted_entry_lines(
                        series, ch, slug, prev, nxt, side, i + 1, len(ordered))
                entry_footer = reader_footer(series, prof, handle, takedown, depth)
                entry_title = '%s · %s by @%s' % (series['title'], ch['title'], handle)
                entry_desc = '%s. %s' % (entry_title, blurb_count)
                intro = ('<p class="byline">by <a href="%s" target="_blank" rel="noopener"><b>%s (@%s)</b></a></p>'
                         % (esc(prof), esc(name), esc(handle)))
                if ch.get('summary') and not (
                        comic and comic_snippets(series)
                        and caption_repeats_title(ch.get('title'), ch.get('summary'))):
                    intro += '<p class="sum">%s</p>' % esc(ch['summary'])
                kicker = '<a href="%s">%s</a>' % (esc(up), esc(series['title']))
                if ingest_mode(series) == 'letter':
                    sub = chapter_subsection(series, ch)
                    if sub and sub.get('path') and sub.get('title'):
                        kicker += ' · ' + esc(sub['title'])
                # Every post id whose text or panels this page shows. A later
                # part, chapter, or comic page picked up by ingest goes through
                # here, so the embed is not a one-time edit of the HTML.
                if comic and ch.get('lost_post'):
                    # No status id survived, so there is no post to embed.
                    credit = ''
                else:
                    credit = credit_embed_html(
                        series, ch.get('post_ids') or [],
                        credit_username(series, ch) if comic else None)
                entry_script = credit + (comic_reader_tag(depth + 1) if (comic or text_page) else '')
                entry_css = css_pages + (css_reader if (comic or text_page) else '')
                if 'class="gloss"' in entry_body:
                    if not gloss_css:
                        sys.exit('translation styles are missing from assets/style.css')
                    entry_css += gloss_css
                    entry_script += GLOSS_SCRIPT
                entry = render_page(
                    css=entry_css,
                    title=entry_title, desc=entry_desc,
                    canonical=root + href + slug + '/', image=series_image, image_alt=series_alt,
                    kicker=kicker,
                    heading=ch['title'], intro=intro, nav='', body=entry_body,
                    footer=entry_footer, script=entry_script,
                    meta='Last checked %s.' % esc(series.get('updated') or updated))
                if comic and ch.get('lost_post'):
                    if ('class="twitter-tweet"' in entry or 'platform.twitter.com/widgets.js' in entry
                            or 'Original post on X' in entry):
                        sys.exit('lost archive page %s must not embed or link a missing post' % slug)
                else:
                    assert_credit_embed(
                        entry, series, ch.get('post_ids') or [],
                        '%s/%s' % (series_dir(series), slug),
                        credit_username(series, ch) if comic else None)
                if comic:
                    if '<div class="letter">' in entry:
                        sys.exit('comic page must not copy a post body')
                    if '<div class="comic">' not in entry or (
                            not ch.get('lost_post') and 'Original post on X' not in entry):
                        sys.exit('comic page is missing its panels or the original post')
                    for label in READER_LABELS.values():
                        if 'aria-label="%s"' % label not in entry or 'title="%s"' % label not in entry:
                            sys.exit('comic page %s is missing the %s button' % (slug, label))
                elif '<div class="letter">' not in entry:
                    sys.exit('extracted entry page has no text')
                else:
                    for label in ('Previous chapter', 'Next chapter'):
                        if 'aria-label="%s"' % label not in entry or 'title="%s"' % label not in entry:
                            sys.exit('extracted page %s is missing the %s button' % (slug, label))
                    if 'Previous image' in entry or 'Next image' in entry:
                        sys.exit('extracted page %s has image buttons' % slug)
                entry = attach_progress(
                    entry,
                    progress_state('chapter', series['id'], catalog, root_path, progress_key(series, ch)),
                    depth + 1)
                dest = os.path.join(ROOT, series_dir(series), slug, 'index.html')
                series_root = os.path.realpath(os.path.join(ROOT, series_dir(series)))
                if not os.path.realpath(os.path.dirname(dest)).startswith(series_root + os.sep):
                    sys.exit('unsafe entry path: %s' % slug)
                write_html(dest, entry)
                written.append(slug)
            prune_entry_pages(series, written)
            print('Built %d entry page(s) under %s/' % (len(written), series_dir(series)))
        current_dirs = set(series_dir(s) for s in d['series'])
        for old_id in series.get('former_paths') or []:
            if old_id in REMOVED_SERIES_IDS:
                sys.exit('refusing to rebuild removed path %s' % old_id)
            if old_id in current_dirs:
                sys.exit('former path collides with a series page: %s' % old_id)
            write_html(os.path.join(ROOT, old_id, 'index.html'), alias_redirect(series, old_id, root))
            print('Built %s/index.html redirect to %s/' % (old_id, series_dir(series)))
            if written:
                old_root = os.path.realpath(os.path.join(ROOT, old_id))
                n_alias = 0
                for slug in written:
                    dest = os.path.join(ROOT, old_id, slug, 'index.html')
                    if not os.path.realpath(os.path.dirname(dest)).startswith(old_root + os.sep):
                        sys.exit('unsafe former entry path: %s/%s' % (old_id, slug))
                    write_html(dest, alias_entry_redirect(series, old_id, slug, root))
                    n_alias += 1
                print('Built %d entry redirect(s) under %s/' % (n_alias, old_id))
    home_desc = 'Unofficial Malfoid story reader.'
    home_footer = ('This is an unofficial fan reading list. '
                   'The words and images belong to their authors. Please read, like, and repost them on X. ' + takedown)
    section_names = {'stories': 'Stories', 'comics': 'Comics'}
    grouped = []
    buckets = {}
    # Pair each card with its own series. A redirect or a hidden series
    # has no card, and must not shift the section of the series after it.
    for series, card in cards:
        key = series.get('section') or 'stories'
        if key not in buckets:
            grouped.append(key)
            buckets[key] = []
        buckets[key].append(card)
    home_sections = []
    for key in grouped:
        title = section_names.get(key) or key[:1].upper() + key[1:]
        home_sections.append(
            '<section class="home-group" id="%s">\n<h2 class="home-section">%s</h2>\n<ul class="series-index">\n%s\n</ul>\n</section>'
            % (esc(key), esc(title), '\n'.join(buckets[key])))
    home = render_page(
        css=with_art_css(css_base, SERIES_THUMB_CSS if home_art else ''),
        title=site_title, desc=home_desc, canonical=root, image=image, image_alt=home_image_alt,
        kicker='Unofficial reader', heading=site_title, intro='',
        nav='', body='\n'.join(home_sections),
        footer=home_footer, script='',
        meta='Each series is in story order. Last checked %s.' % esc(updated))
    home = home.replace('</head>', home_hash_script(d['series']) + '\n</head>', 1)
    home = attach_progress(home, {
        'page': 'home',
        'cookie': COOKIE_NAME,
        'path': root_path,
        'maxAge': COOKIE_MAX_AGE,
        'series': progress_blocks,
    }, 0)
    write_html(INDEX, home)
    prune_removed_pages()
    version = hashlib.sha1(json.dumps(d, sort_keys=True).encode()).hexdigest()[:10]
    print('Built index.html: %d series, %d article chapters, %d embedded parts, %d extracted parts, v=%s' % (
        len(d['series']), article_total, embed_total, extracted_total, version))


def article_card_html(ch, label, read_id=None):
    aid = ch.get('article_id')
    article_url = ch.get('article_url') or (('https://x.com/i/article/%s' % aid) if aid else None)
    if not article_url:
        return '<p class="sum">No article id stored for this chapter yet.</p>'
    cover = ch.get('cover_url')
    atitle = ch.get('article_title') or ('Love at Second Sight Chapter %s' % label)
    read_attr = (' data-read="%s"' % esc(read_id)) if read_id else ''
    card = ['<a class="article-card" href="%s" target="_blank" rel="noopener"%s>' % (esc(article_url), read_attr)]
    if cover:
        card.append('<img src="%s" alt="" width="1672" height="669">' % esc(cover))
    card.append('<span class="atitle">%s</span>' % esc(atitle))
    card.append('<span class="read">Read the article on X</span></a>')
    return ''.join(card)


CREDIT_WIDGET_SCRIPT = (
    '<script async src="https://platform.twitter.com/widgets.js" charset="utf-8"></script>'
)
CREDIT_TWEET_RE = re.compile(
    r'<blockquote class="twitter-tweet" data-dnt="true">'
    r'<a href="https://twitter.com/([^"/]+)/status/(\d+)"></a></blockquote>')
CREDIT_BLOCK_RE = re.compile(
    r'<div class="x-credit" aria-hidden="true">\n(.*?)\n</div>\n' + re.escape(CREDIT_WIDGET_SCRIPT),
    re.S)


def credit_embed_html(series, post_ids, handle=None):
    """Invisible official embeds for every post this page reproduces.

    One blockquote per id, in that order, and widgets.js once. The box is
    off-screen. It is not display:none, visibility:hidden, or loading=lazy,
    because widgets.js skips those. A contents page does not call this.
    handle overrides the series author when the post belongs to an old account.
    """
    handle = handle or (series.get('author') or {}).get('username') or ''
    if not re.match(r'^[A-Za-z0-9_]{1,15}$', handle):
        sys.exit('credit embed handle is not a username: %s' % handle)
    ids = []
    for pid in post_ids or []:
        pid = str(pid)
        if not pid.isdigit():
            sys.exit('credit embed post id is not numeric: %s' % pid)
        ids.append(pid)
    if not ids:
        sys.exit('credit embed has no post id')
    quotes = []
    for pid in ids:
        url = 'https://twitter.com/%s/status/%s' % (handle, pid)
        quotes.append(
            '<blockquote class="twitter-tweet" data-dnt="true"><a href="%s"></a></blockquote>'
            % esc(url))
    return (
        '<div class="x-credit" aria-hidden="true">\n%s\n</div>\n%s\n'
        % ('\n'.join(quotes), CREDIT_WIDGET_SCRIPT))


def assert_credit_embed(page, series, post_ids, where, handle=None):
    """The page credits exactly these status ids, hidden, with widgets.js once."""
    handle = handle or series['author']['username']
    want = [str(pid) for pid in (post_ids or [])]
    block = CREDIT_BLOCK_RE.search(page or '')
    if not block:
        sys.exit('%s is missing the hidden credit embed; run --build' % where)
    if page.count(CREDIT_WIDGET_SCRIPT) != 1 or page.count('platform.twitter.com/widgets.js') != 1:
        sys.exit('%s must load widgets.js once' % where)
    inner = block.group(1)
    if 'display:none' in inner or 'visibility:hidden' in inner or 'loading=' in inner or 'tw-pending' in inner:
        sys.exit('%s credit embed would be skipped by widgets.js' % where)
    found = CREDIT_TWEET_RE.findall(inner)
    got = [(h, pid) for h, pid in found]
    if [pid for _h, pid in got] != want or any(h != handle for h, _pid in got):
        sys.exit('%s credit embed is %s, expected %s from @%s' % (where, got, want, handle))
    if page.count('class="twitter-tweet"') != len(want):
        sys.exit('%s has the wrong number of tweet embeds' % where)
    rule = re.search(r'\.x-credit\{([^}]*)\}', page)
    if not rule:
        sys.exit('%s is missing the credit embed style' % where)
    css = rule.group(1).replace(' ', '')
    for bit in (
            'position:absolute', 'left:-10000px', 'top:0', 'width:550px', 'height:1px',
            'overflow:hidden', 'opacity:0', 'pointer-events:none'):
        if bit not in css:
            sys.exit('%s credit style is missing %s' % (where, bit))
    if 'display:none' in css or 'visibility:hidden' in css:
        sys.exit('%s credit style hides the widget' % where)


def embed_html(series, ch, pid=None):
    """Official post embed. The blockquote holds the title and a status link, not the post body."""
    handle = series['author']['username']
    name = series['author'].get('name') or handle
    pid = pid or ch['post_ids'][0]
    url = 'https://twitter.com/%s/status/%s' % (handle, pid)
    label = label_of(ch)
    fallback = ch.get('title') or ('Part %s' % label)
    when = ch.get('date') or ''
    return ('<div class="embed"><blockquote class="tw-pending" data-theme="dark" data-conversation="none">'
            '<p lang="en" dir="ltr">%s</p>&mdash; %s (@%s)<br><a href="%s">%s</a></blockquote></div>'
            % (esc(fallback), esc(name), esc(handle), esc(url), esc(when if when else 'View on X')))


TEMPLATE = u'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Malfoid story reader">
<meta property="og:url" content="{canonical}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:image" content="{image}">
<meta property="og:image:type" content="image/png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{image_alt}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{desc}">
<meta name="twitter:image" content="{image}">
<meta name="twitter:image:alt" content="{image_alt}">
<meta name="twitter:widgets:theme" content="dark">
<style>
{css}
</style>
</head>
<body id="top">
<header class="hero">
  <p class="kicker">{kicker}</p>
  <h1>{heading}</h1>
  {intro}
  {nav}
  <p class="meta">{meta}</p>
</header>
<main>
{body}
</main>
<footer class="foot">
  {footer}
</footer>
{script}
</body>
</html>
'''

# On the home page, old in-page hashes move to the series page that still has those anchors.
# Runs from the head, and stays ES5 for iOS Safari.
# Love at Second Sight stays in this string because #book1, #book2, and #cN
# are rewritten before the series id. A renamed series, including Silver and
# Mud (former path letters-to-my-cousin), is appended from former_paths.
HOME_SCRIPT = r'''<script>
(function () {
  var h = location.hash;
  if (!h) return;
  var m = /^#c(\d+)$/.exec(h);
  if (h === '#book1' || h === '#book2' || m || h === '#love-at-second-sight' || h.indexOf('#love-at-second-sight-') === 0) {
    if (h === '#book1') h = '#love-at-second-sight-book1';
    else if (h === '#book2') h = '#love-at-second-sight-book2';
    else if (m) h = '#love-at-second-sight-c-' + m[1];
    location.replace('love-at-second-sight/' + h);
  }
}());
</script>
'''

# Hash routes already written into HOME_SCRIPT. A new series, and a former path
# that is not one of these, are appended so a rename does not need a hand edit.
# Karla's ids are not routed. Those URLs are deleted and must not be targets.
HOME_HASH_HANDLED = {
    'love-at-second-sight',
}


def home_hash_script(series_list):
    """Home-page hash router. The Love at Second Sight branch stays byte-for-byte."""
    extra = []
    for s in series_list:
        new_id = series_dir(s)
        for old_id in s.get('former_paths') or []:
            if old_id in REMOVED_SERIES_IDS:
                continue
            if old_id in HOME_HASH_HANDLED or old_id == new_id:
                continue
            extra.append(
                "  } else if (h === '#%s' || h.indexOf('#%s-') === 0) {\n"
                "    if (h === '#%s') h = '#%s';\n"
                "    else if (h.indexOf('#%s-') === 0) h = '#%s-' + h.substring(%d);\n"
                "    location.replace('%s/' + h);"
                % (old_id, old_id, old_id, new_id, old_id, new_id, len(old_id) + 2, new_id))
        if new_id in REMOVED_SERIES_IDS:
            continue
        if new_id not in HOME_HASH_HANDLED:
            extra.append(
                "  } else if (h === '#%s' || h.indexOf('#%s-') === 0) {\n"
                "    location.replace('%s/' + h);"
                % (new_id, new_id, new_id))
    if not extra:
        return HOME_SCRIPT
    needle = "    location.replace('love-at-second-sight/' + h);\n  }\n}());"
    if needle not in HOME_SCRIPT:
        sys.exit('home hash script anchor missing')
    insert = "    location.replace('love-at-second-sight/' + h);\n" + '\n'.join(extra) + "\n  }\n}());"
    return HOME_SCRIPT.replace(needle, insert, 1)


# ES5 only, so iOS Safari and the X in-app browser can run it.
# Blockquotes start as tw-pending and become twitter-tweet near the viewport,
# so a phone does not load every long post at once. widgets.js then replaces
# each blockquote with the official post. The letter text is not in the page.
EMBED_SCRIPT = r'''<script>
(function () {
  var pending = [];
  function all() { return document.querySelectorAll('blockquote.tw-pending'); }
  function activate(bq) {
    if (!bq || bq.className.indexOf('tw-pending') === -1) return;
    bq.className = 'twitter-tweet';
    if (window.twttr && window.twttr.widgets && window.twttr.widgets.load) {
      window.twttr.widgets.load(bq.parentNode);
    } else {
      pending.push(bq);
    }
  }
  function flush() {
    if (!(window.twttr && window.twttr.widgets && window.twttr.widgets.load)) return;
    for (var i = 0; i < pending.length; i++) window.twttr.widgets.load(pending[i].parentNode);
    pending = [];
  }
  window.twttr = (function (d, s, id) {
    var js, fjs = d.getElementsByTagName(s)[0], t = window.twttr || {};
    if (d.getElementById(id)) return t;
    js = d.createElement(s); js.id = id; js.async = true; js.charset = 'utf-8';
    js.src = 'https://platform.twitter.com/widgets.js';
    fjs.parentNode.insertBefore(js, fjs);
    t._e = []; t.ready = function (f) { t._e.push(f); };
    return t;
  }(document, 'script', 'twitter-wjs'));
  if (window.twttr.ready) window.twttr.ready(function () { flush(); });
  var list = all();
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      for (var i = 0; i < entries.length; i++) {
        if (entries[i].isIntersecting) { io.unobserve(entries[i].target); activate(entries[i].target); }
      }
    }, { rootMargin: '600px 0px' });
    for (var i = 0; i < list.length; i++) io.observe(list[i]);
  } else {
    for (var j = 0; j < list.length; j++) activate(list[j]);
  }
  window.addEventListener('pageshow', function (e) {
    if (!e.persisted) return;
    var rest = all();
    for (var k = 0; k < rest.length; k++) activate(rest[k]);
    flush();
  });
}());
</script>
'''


def record_download(dest, record):
    record['bytes'] = os.path.getsize(dest)
    record['sha256'] = hash_file(dest)


def download_if_missing(dest, url, record):
    """Return True when the sidecar record gained bytes or a sha256."""
    if os.path.isfile(dest) and record.get('sha256'):
        return False
    if os.path.isfile(dest):
        record_download(dest, record)
        return True
    if not url:
        print('No source URL for %s' % dest)
        return False
    if not url.startswith('https://'):
        sys.exit('refusing non-https media URL: %s' % url)
    import urllib.request
    print('Fetching %s' % url)
    req = urllib.request.Request(url, headers={'User-Agent': 'malfoid-reader fetch-media'})
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(req, timeout=120) as resp:
        data = resp.read()
    with open(dest, 'wb') as f:
        f.write(data)
    record['bytes'] = len(data)
    record['sha256'] = hashlib.sha256(data).hexdigest()
    return True


def ensure_media_record(series, record, file_key='file'):
    rel = record.get(file_key)
    if not rel:
        return False
    url = record.get('downloaded_from') or record.get('source_url')
    return download_if_missing(safe_media_path(series, rel), url, record)


def optimize_comic_jpeg(data):
    """Shrink a panel for the web without throwing away dialogue.

    Images already at or under the long-edge cap keep their pixels. A
    recompress that grows the file is discarded in favor of the original JPEG.
    """
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(data))
    im.load()
    im = im.convert('RGB')
    w, h = im.size
    resized = max(w, h) > COMIC_LONG_EDGE
    if resized:
        scale = COMIC_LONG_EDGE / float(max(w, h))
        im = im.resize(
            (max(1, int(round(w * scale))), max(1, int(round(h * scale)))),
            Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=COMIC_JPEG_QUALITY, optimize=True, progressive=True, subsampling=2)
    out = buf.getvalue()
    if not resized and len(out) >= len(data) and data[:2] == b'\xff\xd8':
        return data, (w, h)
    return out, im.size


def ensure_comic_media(series, record):
    """Download one comic panel if it is missing, then record bytes and sha256.

    A video is stored as the mp4 plus its poster, not as a recompressed JPEG.
    """
    if record.get('type') == 'video':
        changed = ensure_media_record(series, record)
        poster = record.get('poster')
        if isinstance(poster, dict) and ensure_media_record(series, poster):
            changed = True
        return changed
    rel = record.get('file')
    if not rel:
        return False
    dest = safe_media_path(series, rel)
    if os.path.isfile(dest) and record.get('sha256'):
        return False
    if os.path.isfile(dest):
        record_download(dest, record)
        return True
    url = record.get('downloaded_from') or record.get('source_url')
    if not url:
        print('No source URL for %s' % dest)
        return False
    if not url.startswith('https://'):
        sys.exit('refusing non-https media URL: %s' % url)
    import urllib.request
    print('Fetching %s' % url)
    req = urllib.request.Request(url, headers={'User-Agent': 'malfoid-reader fetch-media'})
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(req, timeout=120) as resp:
        raw = resp.read()
    data, (width, height) = optimize_comic_jpeg(raw)
    with open(dest, 'wb') as f:
        f.write(data)
    record['bytes'] = len(data)
    record['sha256'] = hashlib.sha256(data).hexdigest()
    record['width'] = width
    record['height'] = height
    return True


def fetch_media(d):
    """Download extracted and comic media that is not on disk yet. --build never calls this.

    An extract page in a mixed series vendors its pictures the same way.
    """
    got = 0
    for series in d['series']:
        kind = series.get('kind')
        has_extract = any(ch.get('kind') == 'extract' for ch in series.get('chapters') or [])
        if kind not in ('extracted', 'comic') and not has_extract:
            continue
        side = load_sidecar(series)
        changed = False
        for rec in side.values():
            for item in rec.get('media') or []:
                if kind == 'comic':
                    hit = ensure_comic_media(series, item)
                else:
                    hit = ensure_media_record(series, item)
                if hit:
                    changed = True
                    got += 1
                poster = item.get('poster')
                if poster and kind != 'comic' and ensure_media_record(series, poster):
                    changed = True
                    got += 1
        if changed:
            save_sidecar(series, side)
    print('Fetched %d media file(s).' % got)


def verify_vendored_media(series, side):
    for pid, rec in (side or {}).items():
        for item in rec.get('media') or []:
            check_vendored(series, item.get('file'), item.get('sha256'), pid)
            poster = item.get('poster') or {}
            if poster:
                check_vendored(series, poster.get('file'), poster.get('sha256'), pid)


def check_vendored(series, rel, expect, pid):
    if not rel or not expect:
        if rel and not expect:
            print('warning: %s has no sha256 yet (part post %s)' % (rel, pid))
        return
    dest = safe_media_path(series, rel)
    if not os.path.isfile(dest):
        print('warning: missing %s' % rel)
        return
    got = hash_file(dest)
    if got != expect:
        sys.exit('sha256 mismatch for %s (part post %s)' % (rel, pid))


def png_size(path):
    with open(path, 'rb') as f:
        sig = f.read(8)
        if sig != b'\x89PNG\r\n\x1a\n':
            sys.exit('self-test: %s is not a png' % path)
        length = int.from_bytes(f.read(4), 'big')
        if f.read(4) != b'IHDR':
            sys.exit('self-test: %s has no IHDR' % path)
        data = f.read(length)
    return int.from_bytes(data[0:4], 'big'), int.from_bytes(data[4:8], 'big')


def check_series_previews(d):
    """Each series page has its own og:image, and that file exists."""
    site = d.get('site') or {}
    root_url = site_root(site)
    home_file = root_url + 'assets/og-image.png'
    # --build writes the last 8 characters of HEAD. The commit that records
    # that build becomes the new HEAD, so the file then names the parent.
    # Accept either, and require og:image and twitter:image to use the same one.
    accepted = set()
    for rev in ('HEAD', 'HEAD^'):
        try:
            proc = subprocess.run(
                ['git', 'rev-parse', rev],
                cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        except OSError:
            proc = None
        sha = ''
        if proc is not None and proc.returncode == 0:
            sha = (proc.stdout or '').strip().lower()
        if re.fullmatch(r'[0-9a-f]{8,}', sha or ''):
            accepted.add(sha[-8:])
    fallback = home_preview_version()
    if re.fullmatch(r'[0-9a-f]{8}', fallback or ''):
        accepted.add(fallback)
    if not accepted:
        sys.exit('self-test: home preview version is not 8 hex characters')
    home_path = os.path.join(ROOT, 'assets', 'og-image.png')
    digest = hashlib.sha256(open(home_path, 'rb').read()).hexdigest()
    if digest != SITE_OG_SHA256:
        sys.exit('self-test: site og-image changed (%s)' % digest)
    home_html = open(INDEX, encoding='utf-8').read()
    og_match = re.search(
        r'property="og:image" content="%s\?v=([0-9a-f]{8})"' % re.escape(home_file),
        home_html)
    tw_match = re.search(
        r'name="twitter:image" content="%s\?v=([0-9a-f]{8})"' % re.escape(home_file),
        home_html)
    if not og_match or og_match.group(1) not in accepted:
        sys.exit('self-test: home page og:image is not cache-busted from HEAD')
    if not tw_match or tw_match.group(1) != og_match.group(1):
        sys.exit('self-test: home page twitter:image is not the cache-busted site image')
    home_url = home_file + '?v=' + og_match.group(1)
    if 'assets/og-image.png"' in home_html:
        sys.exit('self-test: home preview image is missing ?v=')
    home_desc = 'Unofficial Malfoid story reader.'
    if 'property="og:description" content="%s"' % home_desc not in home_html:
        sys.exit('self-test: home og:description changed')
    if 'name="twitter:description" content="%s"' % home_desc not in home_html:
        sys.exit('self-test: home twitter:description changed')
    if FROZEN_SERIES_IMAGE_ALT not in home_html:
        sys.exit('self-test: home preview alt changed')
    if '@' in FROZEN_SERIES_IMAGE_ALT:
        sys.exit('self-test: home preview alt names an author')
    og = load_og()
    try:
        og.rel_path({'id': 'karlas-malfoid-shorts', 'author': {'username': 'KarlaBoban97'}})
    except SystemExit:
        pass
    else:
        sys.exit('self-test: an og path was allowed for Karla')
    sample = {'id': 'example-series', 'title': 'Example Series', 'author': {'username': 'Someone'}}
    if og.rel_path(sample) != 'og/example-series.png':
        sys.exit('self-test: a new series would not get og/<id>.png')
    sample_alt = 'Example Series by @Someone — Malfoid story reader'
    if og.alt_text(sample, 'Malfoid story reader') != sample_alt:
        sys.exit('self-test: series alt is not "<title> by @<author> — Malfoid story reader"')
    seen = {}
    hashes = {}
    alts = {}
    for series in d['series']:
        sid = series['id']
        url, alt = series_preview(site, series)
        if url == home_file or url == home_url or url in seen:
            sys.exit('self-test: %s og:image is not distinct' % sid)
        if not url.startswith('https://') or url != url.lower():
            sys.exit('self-test: %s og:image is not an absolute lowercase URL' % sid)
        if alt in alts:
            sys.exit('self-test: %s og:image:alt matches %s' % (sid, alts[alt]))
        seen[url] = sid
        alts[alt] = sid
        rel = url[len(root_url):] if url.startswith(root_url) else ''
        path = os.path.join(ROOT, rel) if rel else ''
        if not rel or not os.path.isfile(path):
            sys.exit('self-test: missing og image for %s; run --build' % sid)
        width, height = png_size(path)
        if (width, height) != (1200, 630):
            sys.exit('self-test: %s og image is %dx%d, not 1200x630' % (sid, width, height))
        file_hash = hashlib.sha256(open(path, 'rb').read()).hexdigest()
        if file_hash in hashes:
            sys.exit('self-test: %s og image bytes match %s' % (sid, hashes[file_hash]))
        hashes[file_hash] = sid
        page_path = os.path.join(ROOT, sid, 'index.html')
        if not os.path.isfile(page_path):
            sys.exit('self-test: missing series page %s; run --build' % sid)
        page = open(page_path, encoding='utf-8').read()
        if series.get('redirect_url'):
            if 'og:image' in page or 'twitter:image' in page or '<div class="letter">' in page:
                sys.exit('self-test: %s redirect page carries a preview image or the letter' % sid)
            continue
        expect_alt = esc(alt)
        needles = (
            ('property="og:image" content="%s"' % url, 'og:image'),
            ('property="og:image:width" content="1200"', 'og:image:width'),
            ('property="og:image:height" content="630"', 'og:image:height'),
            ('property="og:image:alt" content="%s"' % expect_alt, 'og:image:alt'),
            ('name="twitter:card" content="summary_large_image"', 'twitter:card'),
            ('name="twitter:image" content="%s"' % url, 'twitter:image'),
        )
        for needle, label in needles:
            if needle not in page:
                sys.exit('self-test: %s page is missing %s' % (sid, label))
        if home_file in page or home_url in page:
            sys.exit('self-test: %s page still references the site og-image' % sid)
        if series.get('kind') in ('extracted', 'comic'):
            for _ch, _label, slug in ordered_entries(series):
                entry_path = os.path.join(ROOT, sid, slug, 'index.html')
                if not os.path.isfile(entry_path):
                    sys.exit('self-test: missing entry page %s/%s; run --build' % (sid, slug))
                text = open(entry_path, encoding='utf-8').read()
                if 'property="og:image" content="%s"' % url not in text:
                    sys.exit('self-test: %s/%s does not use the series og:image' % (sid, slug))
                if 'name="twitter:image" content="%s"' % url not in text:
                    sys.exit('self-test: %s/%s twitter:image is not the series image' % (sid, slug))
                if 'name="twitter:card" content="summary_large_image"' not in text:
                    sys.exit('self-test: %s/%s twitter:card is missing' % (sid, slug))
                if home_file in text or home_url in text:
                    sys.exit('self-test: %s/%s still uses the site og-image' % (sid, slug))
    if len(seen) != len(d['series']):
        sys.exit('self-test: series og:image urls are not all distinct')


def embedded_progress(path):
    text = open(path, encoding='utf-8').read()
    m = re.search(r'<script type="application/json" id="malfoid-progress">(.*?)</script>', text)
    if not m:
        sys.exit('self-test: %s has no reading progress catalog' % path)
    return text, json.loads(m.group(1))


def check_reading_progress(d):
    """The built pages carry the ordered catalog, and anchor chapters stay anchors."""
    js_path = os.path.join(ROOT, 'assets', 'progress.js')
    js = open(js_path, encoding='utf-8').read()
    for banned in ('widgets.js', 'twitter-tweet', 'blockquote', 'tw-pending', 'display:none', 'visibility:hidden'):
        if banned in js:
            sys.exit('self-test: progress script contains %s' % banned)
    if re.search(r'=>|\bconst\b|\blet\b|`', js):
        sys.exit('self-test: progress script is not ES5')
    ver = progress_js_version()
    root_path = pages_path(d.get('site') or {})
    if root_path != '/malfoid-reader/':
        sys.exit('self-test: cookie path is %s' % root_path)
    fake = {
        'id': 'example-embed',
        'kind': 'embed',
        'ingest': 'short',
        'author': {'username': 'Ada'},
        'arcs': [{'id': 'a', 'title': 'A'}],
        'chapters': [
            {'arc': 'a', 'title': 'One', 'post_ids': ['1'], 'chapter': 1},
            {'arc': 'a', 'title': 'Two', 'post_ids': ['2'], 'chapter': 2},
        ],
    }
    anchors = progress_chapters(fake, root_path)
    if [c['where'] for c in anchors] != ['anchor', 'anchor']:
        sys.exit('self-test: an embed series is not tracked by anchor')
    if anchors[0]['id'] != 'c1' or anchors[0]['anchor'] != 'example-embed-c-1':
        sys.exit('self-test: anchor progress id drifted (%s)' % anchors[0])
    if anchors[0]['url'] != '/malfoid-reader/example-embed/#example-embed-c-1':
        sys.exit('self-test: anchor url is %s' % anchors[0]['url'])
    home_text, home = embedded_progress(INDEX)
    if home.get('page') != 'home' or home.get('cookie') != COOKIE_NAME:
        sys.exit('self-test: home progress catalog is wrong')
    if home.get('path') != '/malfoid-reader/' or home.get('maxAge') != COOKIE_MAX_AGE:
        sys.exit('self-test: home cookie settings are wrong')
    if 'assets/progress.js?v=%s' % ver not in home_text or '../assets/progress.js' in home_text:
        sys.exit('self-test: home progress script is not cache-busted')
    blocks = {b['id']: b['chapters'] for b in home.get('series') or []}
    hidden_ids = set(s['id'] for s in d['series'] if not shown_on_home(s))
    shown_ids = set(s['id'] for s in d['series'] if s['id'] not in hidden_ids)
    if set(blocks) != shown_ids:
        sys.exit('self-test: home progress catalog does not match the series shown on the home page')
    if 'boringbattlecrys-malfoid-stories' not in hidden_ids:
        sys.exit('self-test: BoringBattlecry is not hidden from the home catalog')
    for series in d['series']:
        if not shown_on_home(series):
            if series['id'] in blocks:
                sys.exit('self-test: %s is hidden from home but still in the progress catalog' % series['id'])
            if 'data-for="%s"' % series['id'] in home_text:
                sys.exit('self-test: %s still has a home continue slot' % series['id'])
            if '<a href="%s/">' % series_dir(series) in home_text:
                sys.exit('self-test: %s still has a home card' % series['id'])
            page_path = os.path.join(ROOT, series_dir(series), 'index.html')
            if not os.path.isfile(page_path):
                sys.exit('self-test: %s is hidden from home but its series page is missing' % series['id'])
            continue
        fresh = progress_chapters(series, root_path)
        if blocks[series['id']] != fresh:
            sys.exit('self-test: %s progress catalog does not match chapters.json' % series['id'])
        if series.get('redirect_url'):
            if 'data-for="%s"' % series['id'] in home_text:
                sys.exit('self-test: %s still has a home continue slot' % series['id'])
            continue
        if 'data-for="%s"' % series['id'] not in home_text:
            sys.exit('self-test: home has no continue slot for %s' % series['id'])
    love = next(s for s in d['series'] if s['id'] == 'love-at-second-sight')
    love_text, love_state = embedded_progress(os.path.join(ROOT, 'love-at-second-sight', 'index.html'))
    if love_state.get('page') != 'series' or love_state.get('current'):
        sys.exit('self-test: Love at Second Sight progress page kind is wrong')
    if any(c['where'] != 'external' or not c['url'].startswith('https://x.com/i/article/') for c in love_state['chapters']):
        sys.exit('self-test: Love at Second Sight chapters are not external articles')
    if love_state['chapters'][0]['id'] != 'a' + str(love['chapters'][0]['article_id']):
        sys.exit('self-test: article progress id is not the article id')
    if love_text.count('data-read=') != 2 * len(love['chapters']):
        sys.exit('self-test: each Love at Second Sight chapter needs the card and the article link')
    if re.search(r'data-read="[^"]*"[^>]*>Announcement post', love_text):
        sys.exit('self-test: an announcement post is tracked as reading')
    if 'data-for="love-at-second-sight"' not in love_text:
        sys.exit('self-test: Love at Second Sight has no continue slot')
    silver_rows = blocks['silver-and-mud']
    ids = [c['id'] for c in silver_rows]
    i = ids.index('p4')
    if ids[i:i + 3] != ['p4', 'p4.5', 'p5']:
        sys.exit('self-test: Part 4.5 is not between Part 4 and Part 5 in the catalog')
    if ids[-7:] != ['p23', 'muggle-at-the-wedding-p1', 'muggle-at-the-wedding-p2', 'muggle-at-the-wedding-p3', 'muggle-at-the-wedding-p4', 'muggle-at-the-wedding-p5', 'muggle-at-the-wedding-p6']:
        sys.exit('self-test: reading progress does not continue from Part 23 into the wedding parts')
    if silver_rows[-1]['url'] != '/malfoid-reader/silver-and-mud/muggle-at-the-wedding/part-6/':
        sys.exit('self-test: wedding progress url is %s' % silver_rows[-1]['url'])
    if silver_rows[-1]['title'] != 'The Muggle at the Wedding, Part 6':
        sys.exit('self-test: wedding progress title is %s' % silver_rows[-1]['title'])
    if silver_rows[i]['url'] != '/malfoid-reader/silver-and-mud/part-4/' or silver_rows[i]['where'] != 'page':
        sys.exit('self-test: Silver and Mud progress urls are wrong')
    silver_redirect = open(os.path.join(ROOT, 'silver-and-mud', 'part-4-5', 'index.html'), encoding='utf-8').read()
    if 'malfoid-progress' in silver_redirect or 'progress.js' in silver_redirect or '<div class="letter">' in silver_redirect:
        sys.exit('self-test: Silver and Mud part page still carries the letter or reading progress')
    if 'https://www.royalroad.com/fiction/210206/silver-and-mud' not in silver_redirect:
        sys.exit('self-test: Silver and Mud part page does not redirect to Royal Road')
    flirt_text, flirt = embedded_progress(os.path.join(ROOT, 'flirt', 'year-4', 'chapter-1', 'index.html'))
    if flirt.get('current') != 'y4c1' or flirt['chapters'][-1]['id'] != 'y4c36':
        sys.exit('self-test: Flirt progress ids are wrong')
    if '../../../assets/progress.js?v=%s' % ver not in flirt_text:
        sys.exit('self-test: a nested chapter page has the wrong script path')
    _comic_text, comic = embedded_progress(os.path.join(
        ROOT, 'harrydraconias-malfoid-comics', 'year-1', 'part-1', 'index.html'))
    comic_ids = [c['id'] for c in comic['chapters']]
    if (comic.get('current') != 'y1p1' or comic['chapters'][-1]['id'] != 'y7c22'
            or 'y7p1' not in comic_ids or 'y7p2' not in comic_ids
            or comic_ids.index('y7p2') > comic_ids.index('y7c1')):
        sys.exit('self-test: comic progress ids are wrong')
    if any(c['where'] != 'page' for c in comic['chapters']):
        sys.exit('self-test: a comic page is not a chapter page')
    for old in ('letters-to-my-cousin/index.html', 'letters-to-my-cousin/part-1/index.html',
                'catholiccomedys-malfoid-stories/index.html'):
        redir = open(os.path.join(ROOT, old), encoding='utf-8').read()
        if 'malfoid-progress' in redir or 'progress.js' in redir:
            sys.exit('self-test: redirect %s carries reading progress' % old)
    for sid in ('aurondarklords-malfoid-fics', 'sanctuarium'):
        text, state = embedded_progress(os.path.join(ROOT, sid, 'index.html'))
        if state.get('page') != 'series' or not state.get('chapters'):
            sys.exit('self-test: %s has no series progress catalog' % sid)
        if sid == 'aurondarklords-malfoid-fics':
            pages = [c for c in state['chapters'] if c['where'] == 'page']
            if (len(pages) != 1 or pages[0]['id'] != 't2133321046434656674'
                    or pages[0]['url'] != '/malfoid-reader/aurondarklords-malfoid-fics/entry-christopher-and-amelia/'
                    or any(c['where'] != 'external' for c in state['chapters'] if c is not pages[0])):
                sys.exit('self-test: Aurondarklord progress is not the articles plus one extract page')
        elif any(c['where'] != 'external' for c in state['chapters']):
            sys.exit('self-test: %s is not tracked from its article links' % sid)
        if 'platform.twitter.com/widgets.js' in text:
            sys.exit('self-test: %s progress page loaded widgets.js' % sid)
    wattpad = 'https://www.wattpad.com/story/421474145-potters-weasleys-in-the-malfoidverse'
    battle_series = next(s for s in d['series'] if s['id'] == 'boringbattlecrys-malfoid-stories')
    battle_page = open(
        os.path.join(ROOT, 'boringbattlecrys-malfoid-stories', 'index.html'), encoding='utf-8').read()
    battle_label = 'Continue to %s on Wattpad' % battle_series['title']
    if battle_page != external_redirect(wattpad, battle_label):
        sys.exit('self-test: BoringBattlecry page does not redirect to Wattpad')
    if ('malfoid-progress' in battle_page or 'progress.js' in battle_page
            or 'og:image' in battle_page or 'reader-btn' in battle_page
            or '<div class="letter">' in battle_page or 'Read the article' in battle_page):
        sys.exit('self-test: BoringBattlecry redirect carries the reader, progress, or a preview image')


def assert_comic_reader_pages(d):
    """Every comic page renders the four icon buttons, above and below the panel."""
    js_path = os.path.join(ROOT, 'assets', 'comic-reader.js')
    js = open(js_path, encoding='utf-8').read()
    if re.search(r'=>|\bconst\b|\blet\b|`', js):
        sys.exit('self-test: comic reader script is not ES5')
    for needle in ('ArrowLeft', 'ArrowRight', 'touchend'):
        if needle not in js:
            sys.exit('self-test: comic reader script is missing %s' % needle)
    ver = comic_reader_version()
    labels = ('Previous image', 'Next image', 'Previous chapter', 'Next chapter')
    disabled = {}
    for nav in ('chapter-prev', 'image-prev', 'chapter-next', 'image-next'):
        disabled[nav] = re.compile(
            r'<button type="button" class="reader-btn" data-nav="%s" '
            r'aria-label="[^"]*" title="[^"]*" disabled>' % nav)
    seen = 0
    for series in d['series']:
        if series.get('kind') != 'comic':
            continue
        ordered = ordered_entries(series)
        if not ordered:
            sys.exit('self-test: %s has no comic pages' % series.get('id'))
        for i, (_ch, _label, slug) in enumerate(ordered):
            path = os.path.join(ROOT, series_dir(series), slug, 'index.html')
            if not os.path.isfile(path):
                sys.exit('self-test: missing comic page %s/%s; run --build' % (series['id'], slug))
            page = open(path, encoding='utf-8').read()
            where = '%s/%s' % (series['id'], slug)
            for label in labels:
                if ('aria-label="%s"' % label) not in page or ('title="%s"' % label) not in page:
                    sys.exit('self-test: %s is missing the %s button' % (where, label))
            if page.count('class="reader-btn"') < 8 or page.count('class="reader-glyph"') < 8:
                sys.exit('self-test: %s does not render four icon buttons above and below the panel' % where)
            n = page.count('class="comic-frame"')
            if n < 1 or ('1 / %d' % n) not in page or ('%d / %d' % (n, n)) not in page:
                sys.exit('self-test: %s image counter is wrong' % where)
            if n > 1 and 'href="#panel-2"' not in page:
                sys.exit('self-test: %s image buttons do not move within the page' % where)
            if 'comic-reader.js?v=%s' % ver not in page:
                sys.exit('self-test: %s does not load the comic reader script' % where)
            if 'min-height:44px' not in page or '.reader-bar{' not in page:
                sys.exit('self-test: %s is missing comic reader styles' % where)
            if '<h1>' not in page:
                sys.exit('self-test: %s lost its title' % where)
            if i == 0:
                if not disabled['chapter-prev'].search(page) or not disabled['image-prev'].search(page):
                    sys.exit('self-test: %s does not disable the previous controls' % where)
            elif 'data-nav="chapter-prev" href="' not in page:
                sys.exit('self-test: %s previous chapter button is not a link' % where)
            if i + 1 == len(ordered):
                if not disabled['chapter-next'].search(page) or not disabled['image-next'].search(page):
                    sys.exit('self-test: %s does not disable the next controls' % where)
            elif 'data-nav="chapter-next" href="' not in page:
                sys.exit('self-test: %s next chapter button is not a link' % where)
            seen += 1
    if seen < 5:
        sys.exit('self-test: comic reader was checked on %d pages' % seen)
    letter = open(os.path.join(ROOT, 'flirt', 'year-4', 'chapter-1', 'index.html'), encoding='utf-8').read()
    if 'Previous image' in letter or 'Next image' in letter or 'class="comic"' in letter:
        sys.exit('self-test: a letter page picked up comic image controls')
    toc = open(os.path.join(ROOT, 'harrydraconias-malfoid-comics', 'index.html'), encoding='utf-8').read()
    if 'reader-btn' in toc or 'comic-reader.js' in toc:
        sys.exit('self-test: the comics contents page gained reader buttons')
    multi = open(os.path.join(
        ROOT, 'harrydraconias-malfoid-comics', 'year-1', 'part-1', 'index.html'), encoding='utf-8').read()
    if multi.count('class="comic-frame"') < 2 or 'href="#panel-2"' not in multi or '1 / 4' not in multi:
        sys.exit('self-test: Year 1 part 1 does not page between images')
    single = open(os.path.join(
        ROOT, 'dapacemdomines-malfoid-comics', 'deathly-hallows', 'part-28', 'index.html'), encoding='utf-8').read()
    if single.count('class="comic-frame"') != 1 or '1 / 1' not in single:
        sys.exit('self-test: Deathly Hallows part 28 is not a single image')
    if ('href="../../deathly-hallows/part-29/#panel-1"' not in single
            or 'data-nav="chapter-next" href="../../deathly-hallows/part-29/"' not in single):
        sys.exit('self-test: a single-image page does not point at the next chapter')
    if not re.search(r'href="\.\./\.\./deathly-hallows/part-27/#panel-\d+"', single):
        sys.exit('self-test: a single-image page does not point Previous image at the previous chapter')
    if 'data-nav="chapter-prev" href="../../deathly-hallows/part-27/"' not in single:
        sys.exit('self-test: a single-image page lost the previous chapter link')


def assert_text_reader_pages(d):
    """Extracted chapter pages use the chapter bar above and below the text."""
    ver = comic_reader_version()
    disabled_prev = re.compile(
        r'<button type="button" class="reader-btn" data-nav="chapter-prev" '
        r'aria-label="Previous chapter" title="Previous chapter" disabled>')
    disabled_next = re.compile(
        r'<button type="button" class="reader-btn" data-nav="chapter-next" '
        r'aria-label="Next chapter" title="Next chapter" disabled>')
    text_link = re.compile(r'← [^<]*</a>|>[^<]* →</a>')
    seen = 0
    for series in d['series']:
        if series.get('kind') != 'extracted':
            continue
        if (series.get('redirect_url') or '').strip():
            path = os.path.join(ROOT, series_dir(series), 'index.html')
            page = open(path, encoding='utf-8').read()
            if 'reader-btn' in page or '<div class="letter">' in page:
                sys.exit('self-test: %s redirect gained a reader bar' % series.get('id'))
            continue
        ordered = ordered_entries(series)
        total = len(ordered)
        if total < 1:
            sys.exit('self-test: %s has no extracted pages' % series.get('id'))
        for i, (_ch, _label, slug) in enumerate(ordered):
            path = os.path.join(ROOT, series_dir(series), slug, 'index.html')
            if not os.path.isfile(path):
                sys.exit('self-test: missing text page %s/%s; run --build' % (series['id'], slug))
            page = open(path, encoding='utf-8').read()
            where = '%s/%s' % (series['id'], slug)
            for label in ('Previous chapter', 'Next chapter'):
                if ('aria-label="%s"' % label) not in page or ('title="%s"' % label) not in page:
                    sys.exit('self-test: %s is missing the %s button' % (where, label))
            if 'Previous image' in page or 'Next image' in page:
                sys.exit('self-test: %s text page has image buttons' % where)
            if page.count('<nav class="reader-bar') < 2:
                sys.exit('self-test: %s does not put a chapter bar above and below the text' % where)
            if page.count('data-nav="chapter-prev"') < 2 or page.count('data-nav="chapter-next"') < 2:
                sys.exit('self-test: %s is missing a chapter button' % where)
            counter = '%d / %d' % (i + 1, total)
            if counter not in page or ('Chapter %d of %d' % (i + 1, total)) not in page:
                sys.exit('self-test: %s chapter counter is not %s' % (where, counter))
            if text_link.search(page):
                sys.exit('self-test: %s still has a text neighbor link' % where)
            if 'comic-reader.js?v=%s' % ver not in page or 'min-height:44px' not in page:
                sys.exit('self-test: %s is missing chapter navigation script or styles' % where)
            if '<div class="letter">' not in page or '<h1>' not in page:
                sys.exit('self-test: %s lost its text or title' % where)
            if page.find('<nav class="reader-bar"') > page.find('<div class="letter">'):
                sys.exit('self-test: %s chapter bar is not above the text' % where)
            letter_at = page.find('<div class="letter">')
            if page.rfind('<nav class="reader-bar') < letter_at:
                sys.exit('self-test: %s chapter bar is not below the text' % where)
            if i == 0:
                if not disabled_prev.search(page) or 'data-nav="chapter-next" href="' not in page:
                    sys.exit('self-test: %s does not open the series' % where)
            elif i + 1 == total:
                if not disabled_next.search(page) or 'data-nav="chapter-prev" href="' not in page:
                    sys.exit('self-test: %s does not end the series' % where)
            elif ('data-nav="chapter-prev" href="' not in page
                    or 'data-nav="chapter-next" href="' not in page):
                sys.exit('self-test: %s chapter buttons are not links' % where)
            seen += 1
    if seen < 1:
        sys.exit('self-test: no text chapter pages were checked')
    auron = open(os.path.join(ROOT, 'aurondarklords-malfoid-fics', 'index.html'), encoding='utf-8').read()
    if 'reader-btn' in auron or 'comic-reader.js' in auron:
        sys.exit('self-test: an article series page gained reader buttons')


def self_test(d):
    import copy
    assert_series_bodies(d)
    letters = next(s for s in d['series'] if s['id'] == 'silver-and-mud')
    if letters.get('kind') != 'extracted':
        sys.exit('self-test: Silver and Mud is not extracted')
    if letters.get('title') != 'Silver and Mud':
        sys.exit('self-test: Silver and Mud display title is wrong')
    if letters.get('former_paths') != ['letters-to-my-cousin']:
        sys.exit('self-test: old Silver and Mud path is missing from former_paths')
    love = next(s for s in d['series'] if s['id'] == 'love-at-second-sight')
    love_chapters = json.dumps(love.get('chapters'), sort_keys=True)
    letters_chapters = json.dumps(letters.get('chapters'), sort_keys=True)
    auron_saved = next(s for s in d['series'] if s['id'] == 'aurondarklords-malfoid-fics')
    auron_chapters = json.dumps(auron_saved.get('chapters'), sort_keys=True)
    comedy_saved = next(s for s in d['series'] if s['id'] == 'sanctuarium')
    comedy_chapters_snap = json.dumps(comedy_saved.get('chapters'), sort_keys=True)
    flirt_saved = next((s for s in d['series'] if s['id'] == 'flirt'), None)
    if flirt_saved is None:
        sys.exit('self-test: Flirt series is missing')
    flirt_chapters_snap = json.dumps(flirt_saved.get('chapters'), sort_keys=True)
    battle_saved = next((s for s in d['series'] if s['id'] == 'boringbattlecrys-malfoid-stories'), None)
    if battle_saved is None:
        sys.exit('self-test: BoringBattlecry series is missing')
    battle_chapters_snap = json.dumps(battle_saved.get('chapters'), sort_keys=True)
    if any(s.get('id') in REMOVED_SERIES_IDS for s in d['series']):
        sys.exit('self-test: Karla series is still registered')
    if love.get('kind') == 'extracted':
        sys.exit('self-test: a protected series is extracted')

    def expect_refuse(series, mutate, label):
        trial = copy.deepcopy(series)
        mutate(trial)
        try:
            assert_no_body(trial)
        except SystemExit:
            return
        sys.exit('self-test: accepted a body on %s (%s)' % (series['id'], label))

    expect_refuse(love, lambda s: s['chapters'][0].__setitem__('text', 'x' * 500), 'long text')
    embed = {
        'id': 'example-embed', 'kind': 'embed', 'ingest': 'short',
        'chapters': [{'title': 't', 'summary': 's', 'post_ids': ['1']}],
        'posts_cache': {},
    }
    expect_refuse(embed, lambda s: s['chapters'][0].__setitem__('text', 'a short body'), 'embed text')
    expect_refuse(embed, lambda s: s['chapters'][0].__setitem__('summary', 'y' * 500), 'long summary')
    expect_refuse(letters, lambda s: s['chapters'][0].__setitem__('text', 'Dear Dudley'), 'chapter row text')
    flipped = copy.deepcopy(love)
    flipped['kind'] = 'extracted'
    try:
        assert_no_body(flipped)
    except SystemExit:
        pass
    else:
        sys.exit('self-test: Love at Second Sight was allowed to become extracted')
    # The real letter series passes, sidecar text included.
    assert_no_body(letters)
    side = load_sidecar(letters)
    if not any(len(rec.get('text') or '') > CAPTION_LIMIT for rec in side.values()):
        sys.exit('self-test: sidecar has no letter body')
    _nav, letters_html, shown = listing_html(letters)
    if shown != len(letters['chapters']):
        sys.exit('self-test: rendered part count mismatch')
    for banned in ('blockquote', 'widgets.js', 'twitter-tweet', 'tw-pending', '<div class="letter">', 'Dear Mr Dursley'):
        if banned in letters_html:
            sys.exit('self-test: Letters contents page contains %s' % banned)
    if 'href="part-4-5/"' not in letters_html or 'href="part-14/"' not in letters_html or 'href="part-16/"' not in letters_html or 'href="part-18/"' not in letters_html or 'href="part-19/"' not in letters_html or 'href="part-20/"' not in letters_html or 'href="part-21/"' not in letters_html:
        sys.exit('self-test: Letters contents links are missing')
    if 'silver-and-mud-c-4-5' not in letters_html or 'silver-and-mud-c-14' not in letters_html:
        sys.exit('self-test: missing part anchors')
    if 'letters-to-my-cousin' in letters_html:
        sys.exit('self-test: Silver and Mud listing still uses the old series id')
    letters_script = entry_redirect_script(letters)
    if '"silver-and-mud-c-4-5": "part-4-5/"' not in letters_script:
        sys.exit('self-test: part 4.5 anchor does not redirect')
    if '"silver-and-mud-c-14": "part-14/"' not in letters_script:
        sys.exit('self-test: part 14 anchor does not redirect')
    letters_ordered = ordered_entries(letters)
    letter_slugs = [slug for _ch, _label, slug in letters_ordered]
    if (len(letters_ordered) != shown or letter_slugs[0] != 'part-1'
            or 'part-23' not in letter_slugs
            or 'muggle-at-the-wedding/part-1' not in letter_slugs
            or 'muggle-at-the-wedding/part-3' not in letter_slugs
            or 'muggle-at-the-wedding/part-5' not in letter_slugs
            or letter_slugs[-1] != 'muggle-at-the-wedding/part-6'):
        sys.exit('self-test: Silver and Mud slugs do not run from part-1 through the wedding part (%s)' % letter_slugs[-1])
    if 'part-4-5' not in [slug for _ch, _label, slug in letters_ordered]:
        sys.exit('self-test: Part 4.5 slug is missing')
    if letters.get('redirect_url') != 'https://www.royalroad.com/fiction/210206/silver-and-mud':
        sys.exit('self-test: Silver and Mud does not redirect to Royal Road')
    if redirect_link_text(letters) != 'Continue to Silver and Mud on Royal Road':
        sys.exit('self-test: Silver and Mud redirect label changed')
    silver_blurb = letters.get('blurb') or ''
    if 'Meanwhile, Pansy Parkinson is dealing with forces she can hardly understand' not in silver_blurb:
        sys.exit('self-test: Silver and Mud description is missing the new sentence')
    if 'their lives are never the same afterwards.' not in silver_blurb:
        sys.exit('self-test: Silver and Mud description is missing the second new sentence')
    if 'https://www.royalroad.com/profile/1131755/fictions' not in silver_blurb:
        sys.exit('self-test: Silver and Mud description is missing the Royal Road paragraph')
    if 'share a table. Meanwhile, Pansy' in silver_blurb:
        sys.exit('self-test: Silver and Mud description is still the old order')
    moved = external_redirect(letters['redirect_url'], 'Continue to Silver and Mud on Royal Road')
    silver_paths = [os.path.join(ROOT, 'silver-and-mud', 'index.html')]
    cousin_paths = [os.path.join(ROOT, 'letters-to-my-cousin', 'index.html')]
    for _ch, _label, slug in letters_ordered:
        silver_paths.append(os.path.join(ROOT, 'silver-and-mud', slug, 'index.html'))
        cousin_paths.append(os.path.join(ROOT, 'letters-to-my-cousin', slug, 'index.html'))
    for path in silver_paths + cousin_paths:
        if not os.path.isfile(path):
            sys.exit('self-test: missing Silver and Mud redirect %s; run --build' % path)
        page = open(path, encoding='utf-8').read()
        if page != moved:
            sys.exit('self-test: Silver and Mud redirect is stale: %s' % path)
        if '<div class="letter">' in page or 'Dear Mr Dursley' in page or 'widgets.js' in page:
            sys.exit('self-test: Silver and Mud redirect still carries the letter: %s' % path)
    side_blob = json.dumps(load_sidecar(letters))
    if side_blob.count('Dear Mr Dursley') != 1:
        sys.exit('self-test: letter text was not in exactly one sidecar record')
    for needle in ('The Daily Prophet', 'Pansy Parkinson', 'Mistress!', 'The church courtyard'):
        if needle not in side_blob:
            sys.exit('self-test: Silver and Mud sidecar is missing %s' % needle)
    pages_root = site_root(d.get('site') or {})
    home_script = home_hash_script(d['series'])
    if "h === '#letters-to-my-cousin'" not in home_script:
        sys.exit('self-test: home hash script dropped the old Silver and Mud path')
    if "h = '#silver-and-mud-' + h.substring(22);" not in home_script:
        sys.exit('self-test: home hash script does not map old part anchors')
    if "location.replace('silver-and-mud/' + h);" not in home_script:
        sys.exit('self-test: home hash script lost Silver and Mud')
    series_redirect = alias_redirect(letters, 'letters-to-my-cousin', pages_root)
    for needle in (
        'rel="canonical" href="https://rguillimanxiii.github.io/malfoid-reader/silver-and-mud/"',
        'http-equiv="refresh" content="0; url=../silver-and-mud/"',
        'var oldId = "letters-to-my-cousin";',
        'var newId = "silver-and-mud";',
        "h = '#' + newId + '-' + h.substring(oldId.length + 2);",
        "location.replace('../silver-and-mud/' + h);",
        '<title>Silver and Mud</title>',
    ):
        if needle not in series_redirect:
            sys.exit('self-test: Silver and Mud redirect generator is missing %s' % needle)
    home_html = open(INDEX, encoding='utf-8').read()
    if 'Letters to My Cousin' in home_html:
        sys.exit('self-test: home page still uses the old display title')
    if 'href="silver-and-mud/"' in home_html or 'class="series-thumb"' in home_html:
        sys.exit('self-test: home page still lists Silver and Mud')
    auron = next(s for s in d['series'] if s['id'] == 'aurondarklords-malfoid-fics')
    exact = 'Unforgivable Curses: What it means to "mean it".'
    if exact not in (auron.get('non_fic_article_titles') or []):
        sys.exit('self-test: non_fic_article_titles lost the exact Unforgivable Curses title')
    if any(ch.get('kind') == 'embed' for ch in auron.get('chapters') or []):
        sys.exit('self-test: Auron still lists an embed')
    if series_uses_embed(auron):
        sys.exit('self-test: Auron still embeds')
    long_form = {'id': '1', 'text': 'x' * (LONG_FORM_MIN + 1)}
    quoted = {
        'id': '2', 'text': 'y' * (LONG_FORM_MIN + 1),
        'referenced_tweets': [{'type': 'quoted', 'id': '9'}]}
    long_reply = {
        'id': '3', 'text': 'z' * (LONG_FORM_MIN + 1),
        'referenced_tweets': [{'type': 'replied_to', 'id': '8'}]}
    for post in (long_form, quoted, long_reply):
        kind, why = classify_fic(post, auron)
        if (kind, why) != ('skip', 'not an X Article'):
            sys.exit('self-test: long-form Auron post was not skipped (%s)' % kind)
    article = {'id': '4', 'text': 'posted', 'article': {'rest_id': '42', 'title': 'A Real Story'}}
    kind, info = classify_fic(article, auron)
    if kind != 'article' or info != 'A Real Story':
        sys.exit('self-test: an Auron X Article was not kept')
    meta = {'id': '5', 'text': 'meta', 'article': {'rest_id': '43', 'title': exact}}
    if classify_fic(meta, auron)[0] != 'skip':
        sys.exit('self-test: a non-fic article title was not skipped')
    announcement = {'id': '6', 'text': 'Hiatus announcement: the new chapter is up.'}
    if classify_fic(announcement, auron)[0] == 'embed':
        sys.exit('self-test: an announcement post was embedded')
    index_reply = {'id': '7', 'text': 'part 9', 'referenced_tweets': [{'type': 'replied_to', 'id': '1'}]}
    if classify_fic(index_reply, auron)[0] == 'embed':
        sys.exit('self-test: an index reply was embedded')
    master = {'id': '8', 'text': ' '.join('https://x.com/Aurondarklord/status/%d' % i for i in range(1, 4))}
    if classify_fic(master, auron)[0] == 'embed':
        sys.exit('self-test: a master list was embedded')
    script = home_hash_script(d['series'])
    for banned in ('karlas-malfoid-shorts', 'malfoid-shorts', 'Karla'):
        if banned in script:
            sys.exit('self-test: home hash script still points at Karla (%s)' % banned)
    if "location.replace('aurondarklords-malfoid-fics/' + h);" not in script:
        sys.exit('self-test: home hash script lost Aurondarklord')
    if 'karla' in FROZEN_SERIES_IMAGE_ALT.lower():
        sys.exit('self-test: preview alt still names Karla')
    if FROZEN_SERIES_IMAGE_ALT != 'Malfoid story reader.':
        sys.exit('self-test: home preview alt is not the site title')
    for banned in (
            '@Veydrick', '@jardiniernormie', '@Aurondarklord', '@catholic_comedy',
            '@DodgerWing', '@BoringBattlecry', 'Love at Second Sight',
            'Silver and Mud', 'Sanctuarium', 'Flirt'):
        if banned in FROZEN_SERIES_IMAGE_ALT:
            sys.exit('self-test: home preview alt names %s' % banned)
    if preview_alt('Malfoid story reader', d['series']) != FROZEN_SERIES_IMAGE_ALT:
        sys.exit('self-test: home preview alt does not match the frozen series alt')
    if shown_on_home({'id': 'hidden-example', 'hide_from_home': True}):
        sys.exit('self-test: hide_from_home did not hide a series')
    if not shown_on_home({'id': 'listed-example'}):
        sys.exit('self-test: a series without hide_from_home was hidden')

    def expect_removed(series_obj, label):
        trial = copy.deepcopy(d)
        trial['series'].append(series_obj)
        try:
            assert_no_removed_series(trial)
        except SystemExit:
            return
        sys.exit('self-test: accepted a removed series (%s)' % label)

    expect_removed({
        'id': 'karlas-malfoid-shorts',
        'former_paths': ['malfoid-shorts'],
        'kind': 'embed', 'ingest': 'short',
        'author': {'username': 'KarlaBoban97', 'id': '2009643135618756609', 'name': 'Karla'},
        'chapters': [],
    }, 'series id')
    expect_removed({
        'id': 'other-shorts',
        'kind': 'embed', 'ingest': 'short',
        'author': {'username': 'KarlaBoban97', 'id': '999'},
        'chapters': [],
    }, 'username')
    expect_removed({
        'id': 'redirect-only',
        'former_paths': ['malfoid-shorts'],
        'kind': 'article',
        'author': {'username': 'Veydrick', 'id': '1'},
        'chapters': [],
    }, 'former path')

    sample = {
        'data': [
            {
                'id': '2107406574935322845',
                'author_id': '2009643135618756609',
                'text': 'Poland, 1987\nMalfoid',
                'attachments': {'media_keys': ['m1']},
                'created_at': '2026-10-06T00:00:00.000Z',
            },
            {
                'id': '2107406574935322846',
                'author_id': '555',
                'username': 'KarlaBoban97',
                'text': 'Malfoid again',
                'attachments': {'media_keys': ['m2']},
                'created_at': '2026-10-06T00:00:01.000Z',
            },
            {
                'id': '2107406574935322847',
                'author_id': '777',
                'text': 'Malfoid via includes',
                'attachments': {'media_keys': ['m3']},
                'created_at': '2026-10-06T00:00:02.000Z',
            },
        ],
        'includes': {'users': [{'id': '777', 'username': 'KarlaBoban97'}]},
    }
    trial = copy.deepcopy(d)
    trial['series'].append({
        'id': 'other-shorts',
        'kind': 'embed', 'ingest': 'short',
        'author': {'username': 'SomeoneElse', 'id': '42', 'name': 'Someone'},
        'chapters': [],
        'arcs': [{'id': 'new', 'title': 'New'}],
    })
    before = {s['id']: len(s.get('chapters') or []) for s in trial['series']}
    import io, tempfile
    from contextlib import redirect_stdout
    fd, path = tempfile.mkstemp(prefix='resp_karla_', suffix='.json')
    buf = io.StringIO()
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(sample, f)
        with redirect_stdout(buf):
            ingest(trial, [path])
    finally:
        os.remove(path)
    if 'not ingested or recreated' not in buf.getvalue():
        sys.exit('self-test: Karla posts were not reported as ignored')
    after = {s['id']: len(s.get('chapters') or []) for s in trial['series']}
    if after != before:
        sys.exit('self-test: a Karla response changed a series')
    stored = {pid for s in trial['series'] for ch in s.get('chapters') or [] for pid in ch.get('post_ids') or []}
    leaked = stored & {'2107406574935322845', '2107406574935322846', '2107406574935322847'}
    if leaked:
        sys.exit('self-test: a Karla post was stored')
    if any(s.get('id') in REMOVED_SERIES_IDS for s in trial['series']):
        sys.exit('self-test: a Karla response recreated the series')

    if json.dumps(love.get('chapters'), sort_keys=True) != love_chapters:
        sys.exit('self-test: Love at Second Sight chapters changed')
    if json.dumps(letters.get('chapters'), sort_keys=True) != letters_chapters:
        sys.exit('self-test: Letters to My Cousin chapters changed')
    if json.dumps(auron_saved.get('chapters'), sort_keys=True) != auron_chapters:
        sys.exit('self-test: Aurondarklord chapters changed')

    placed = copy.deepcopy(auron)
    boh_before = [ch['title'] for ch in placed['chapters'] if ch.get('arc') == 'battle-of-hogwarts']
    late_before = [ch['title'] for ch in placed['chapters'] if ch.get('arc') == 'late-7']
    arc_ids_before = {a['id'] for a in placed.get('arcs') or []}
    secret_body = 'SECRET BODY MUST NOT BE STORED'
    secret_preview = 'SECRET PREVIEW MUST NOT BE STORED'

    def fic_row(pid, aid, title):
        return ({
            'id': pid,
            'author_id': '1349059326346932224',
            'created_at': '2026-12-03T00:00:00.000Z',
            'text': 'New chapter is up.',
            'article': {
                'rest_id': aid,
                'title': title,
                'plain_text': secret_body,
                'preview_text': secret_preview,
                'cover_media': {'url': 'https://pbs.twimg.com/media/example.jpg'},
            },
        }, {})

    meta_title = 'Unforgivable Curses: What it means to "mean it".'
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_fics(placed, [
            fic_row('9001', '9101', meta_title),
            fic_row('9002', '9102', 'The Battle of Hogwarts: Placed By Prefix'),
            fic_row('9003', '9103', "The Serpents' Rebellion: Part 5"),
            fic_row('9004', '9104', 'A Brand New Story: The Opening'),
            fic_row('9005', '9105', 'A Standalone Tale'),
            fic_row('9006', '9106', 'The Battle of Hogwarts: Hellfire and Warpflame, Part 3'),
            fic_row('9007', '9107', 'THE BATTLE OF HOGWARTS: Shouted'),
        ])
    if 'needs_review' in buf.getvalue() or 'arc "new"' in buf.getvalue():
        sys.exit('self-test: fic placement still reports a not-yet-placed review arc')

    def chapter_by_post(series, pid):
        for ch in series['chapters']:
            if pid in (ch.get('post_ids') or []):
                return ch
        return None

    if chapter_by_post(placed, '9001') is not None:
        sys.exit('self-test: a non-fic article title was placed')
    if any(norm_title(a.get('title') or '') == norm_title('Unforgivable Curses') for a in placed.get('arcs') or []):
        sys.exit('self-test: a non-fic title started an arc')

    boh = [ch for ch in placed['chapters'] if ch.get('arc') == 'battle-of-hogwarts']
    if [ch['title'] for ch in boh[:len(boh_before)]] != boh_before:
        sys.exit('self-test: existing Battle of Hogwarts order changed')
    if [ch['post_ids'][0] for ch in boh[-3:]] != ['9002', '9006', '9007']:
        sys.exit('self-test: a Battle of Hogwarts article was not placed at the end of that arc')
    part1 = next(i for i, ch in enumerate(boh) if ch['title'].endswith('Hellfire and Warpflame, Part 1'))
    part2 = next(i for i, ch in enumerate(boh) if ch['title'].endswith('Hellfire and Warpflame, Part 2'))
    part3 = next(i for i, ch in enumerate(boh) if ch['post_ids'] == ['9006'])
    if not (part1 < part2 < part3 and part3 == len(boh) - 2):
        sys.exit('self-test: a numbered part was inserted by part number instead of at the end of the arc')

    late = [ch for ch in placed['chapters'] if ch.get('arc') == 'late-7']
    if [ch['title'] for ch in late[:-1]] != late_before or late[-1]['post_ids'] != ['9003']:
        sys.exit('self-test: a Serpents\' Rebellion article was not placed at the end of its arc')
    serpents_i = placed['chapters'].index(late[-1])
    if 'Calm Before the Storm' not in placed['chapters'][serpents_i + 1]['title']:
        sys.exit('self-test: the new part was not kept inside Late 7th year')

    opened = chapter_by_post(placed, '9004')
    standalone = chapter_by_post(placed, '9005')
    if not opened or opened.get('arc') != 'a-brand-new-story':
        sys.exit('self-test: an unmatched story did not start an arc named for the prefix')
    if not standalone or standalone.get('arc') != 'a-standalone-tale':
        sys.exit('self-test: a title with no colon did not start an arc named for the whole title')
    opened_arc = next(a for a in placed['arcs'] if a['id'] == 'a-brand-new-story')
    solo_arc = next(a for a in placed['arcs'] if a['id'] == 'a-standalone-tale')
    if opened_arc.get('title') != 'A Brand New Story' or solo_arc.get('title') != 'A Standalone Tale':
        sys.exit('self-test: a new story arc has the wrong title')
    if placed['arcs'][-2]['id'] != 'a-brand-new-story' or placed['arcs'][-1]['id'] != 'a-standalone-tale':
        sys.exit('self-test: new story arcs were not added at the end')
    if 'a-brand-new-story' in arc_ids_before or 'a-standalone-tale' in arc_ids_before:
        sys.exit('self-test: story arc ids were already present')

    for pid in ('9002', '9003', '9004', '9005', '9006', '9007'):
        ch = chapter_by_post(placed, pid)
        if ch.get('arc') == 'new' or ch.get('needs_review'):
            sys.exit('self-test: a new Auron article was segregated for review')
        blob = json.dumps(ch)
        cache = json.dumps((placed.get('posts_cache') or {}).get(pid) or {})
        if secret_body in blob or secret_preview in blob or secret_body in cache or secret_preview in cache:
            sys.exit('self-test: an article body was stored')
        if ch.get('text') or 'plain_text' in ch or 'preview_text' in ch:
            sys.exit('self-test: an article body field was stored')
        if ch.get('cover_url') != 'https://pbs.twimg.com/media/example.jpg':
            sys.exit('self-test: cover_url was not stored from cover media')
        if not str(ch.get('article_id') or '').startswith('91'):
            sys.exit('self-test: article_id was not stored')

    king = next((ch for ch in auron['chapters'] if str(ch.get('article_id') or '') == '2127986984643670016'), None)
    if not king:
        sys.exit('self-test: article 28 is missing')
    if king.get('arc') != 'battle-of-hogwarts' or king.get('needs_review'):
        sys.exit('self-test: article 28 is not in The Battle of Hogwarts without needs_review')
    king_i = auron['chapters'].index(king)
    prev_title = auron['chapters'][king_i - 1].get('title') or ''
    if king_i == 0 or 'The Boy Who Lived, Come To Die' not in prev_title:
        sys.exit('self-test: article 28 is not after The Boy Who Lived, Come To Die')
    nxt = auron['chapters'][king_i + 1] if king_i + 1 < len(auron['chapters']) else None
    if (not nxt or nxt.get('arc') != 'battle-of-hogwarts'
            or nxt.get('title') != 'The Battle of Hogwarts: Defense Against the Dark Arts'
            or nxt.get('needs_review')):
        sys.exit('self-test: Defense Against the Dark Arts is not the Battle of Hogwarts article after article 28')
    note = auron['chapters'][-1]
    horrors = auron['chapters'][-2]
    potter_wed = auron['chapters'][-3]
    malfoy_wed = auron['chapters'][-4]
    aftermath = auron['chapters'][-5]
    hearts = auron['chapters'][-6]
    master = auron['chapters'][-7]
    mother = auron['chapters'][-8]
    choice = auron['chapters'][-9]
    bound = auron['chapters'][-10]
    offense = auron['chapters'][-11]
    if (offense.get('arc') != 'battle-of-hogwarts'
            or offense.get('title') != 'The Battle of Hogwarts: Offense Against the Dark Arts'
            or offense.get('needs_review')):
        sys.exit('self-test: Offense Against the Dark Arts is not the Battle of Hogwarts article before Voldemort, Bound')
    if (bound.get('arc') != 'battle-of-hogwarts'
            or bound.get('title') != 'The Battle of Hogwarts: Voldemort, Bound'
            or bound.get('post_ids') != ['2129562602405593579']
            or bound.get('needs_review')):
        sys.exit('self-test: Voldemort, Bound is not the Battle of Hogwarts article before The Choice')
    if (choice.get('arc') != 'battle-of-hogwarts'
            or choice.get('title') != 'The Battle of Hogwarts: The Choice'
            or choice.get('post_ids') != ['2129934257833316401']
            or choice.get('article_id') != '2129431583174119424'
            or not choice.get('cover_url')
            or choice.get('needs_review')
            or choice.get('text') or choice.get('summary')):
        sys.exit('self-test: The Choice is not the Battle of Hogwarts article before A Mother\'s Love')
    if (mother.get('arc') != 'battle-of-hogwarts'
            or mother.get('title') != "The Battle of Hogwarts: A Mother's Love"
            or mother.get('post_ids') != ['2130336913911357585']
            or mother.get('article_id') != '2130003326054047744'
            or not mother.get('cover_url')
            or mother.get('needs_review')
            or mother.get('text') or mother.get('summary')):
        sys.exit('self-test: A Mother\'s Love is not the Battle of Hogwarts article before The Master of Death')
    if (master.get('arc') != 'battle-of-hogwarts'
            or master.get('title') != 'The Battle of Hogwarts: The Master of Death'
            or master.get('post_ids') != ['2130711015495008389']
            or master.get('article_id') != '2130375866060283904'
            or master.get('cover_url') != 'https://pbs.twimg.com/media/HZCduNcXoAAH1iU.jpg'
            or master.get('needs_review')
            or master.get('text') or master.get('summary')
            or master.get('plain_text') or master.get('preview_text')):
        sys.exit('self-test: The Master of Death is not the Battle of Hogwarts article before Two Hearts')
    if (hearts.get('arc') != 'battle-of-hogwarts'
            or hearts.get('title') != 'The Battle of Hogwarts: Two Hearts, One Wand'
            or hearts.get('post_ids') != ['2131028456863346915']
            or hearts.get('needs_review')):
        sys.exit('self-test: Two Hearts, One Wand is not the Battle of Hogwarts article before The Aftermath')
    if (aftermath.get('arc') != 'battle-of-hogwarts'
            or aftermath.get('title') != 'The Battle of Hogwarts: The Aftermath'
            or aftermath.get('post_ids') != ['2131389347005907080']
            or aftermath.get('article_id') != '2131276993563881472'
            or aftermath.get('article_url') != 'https://x.com/i/article/2131276993563881472'
            or aftermath.get('cover_url') != 'https://pbs.twimg.com/media/HZPRMwZWkAA5pg9.jpg'
            or aftermath.get('needs_review')
            or aftermath.get('text') or aftermath.get('summary')
            or aftermath.get('plain_text') or aftermath.get('preview_text')):
        sys.exit('self-test: The Aftermath is not the last Battle of Hogwarts article')
    if (malfoy_wed.get('arc') != 'the-wizarding-wedding-of-draconia-malfoy'
            or malfoy_wed.get('title') != 'The Wizarding Wedding of Draconia Malfoy'
            or malfoy_wed.get('post_ids') != ['2131750734643298773']
            or malfoy_wed.get('article_id') != '2131640580014739456'
            or malfoy_wed.get('needs_review')
            or malfoy_wed.get('text') or malfoy_wed.get('summary')):
        sys.exit('self-test: The Wizarding Wedding of Draconia Malfoy was not placed in its own arc')
    if (potter_wed.get('arc') != 'the-wizarding-wedding-of-draconia-potter'
            or potter_wed.get('title') != 'The Wizarding Wedding of Draconia Potter'
            or potter_wed.get('post_ids') != ['2132112723991224543']
            or potter_wed.get('article_id') != '2131898685055291392'
            or potter_wed.get('cover_url') != 'https://pbs.twimg.com/media/HZZO1DKXUAArI-0.jpg'
            or potter_wed.get('needs_review')
            or potter_wed.get('text') or potter_wed.get('summary')):
        sys.exit('self-test: The Wizarding Wedding of Draconia Potter is not the article before The Half-Blood Horrors')
    if (horrors.get('arc') != 'the-half-blood-horrors'
            or horrors.get('title') != 'The Half-Blood Horrors: Lily Potter and her core friend group'
            or horrors.get('article_title') != horrors.get('title')
            or horrors.get('post_ids') != ['2132992323591999665']
            or horrors.get('article_id') != '2132910207709671424'
            or horrors.get('article_url') != 'https://x.com/i/article/2132910207709671424'
            or horrors.get('cover_url') != 'https://pbs.twimg.com/media/HZmepRaXQAAiyjC.jpg'
            or horrors.get('needs_review')
            or horrors.get('text') or horrors.get('summary')
            or horrors.get('plain_text') or horrors.get('preview_text')):
        sys.exit('self-test: The Half-Blood Horrors is not the article before Christopher and Amelia')
    horrors_cache = (auron.get('posts_cache') or {}).get('2132992323591999665') or {}
    if (horrors_cache.get('article_title') != horrors.get('title')
            or horrors_cache.get('article_id') != '2132910207709671424'
            or horrors_cache.get('text') or horrors_cache.get('plain_text')
            or horrors_cache.get('preview_text')):
        sys.exit('self-test: The Half-Blood Horrors cache stored an announcement or an article body')
    note_summary = 'Amelia is caught with Christopher levitating, and Draconia explains that he is a wizard.'
    if (note.get('kind') != 'extract'
            or note.get('title') != 'Christopher and Amelia'
            or note.get('arc') != 'the-half-blood-horrors'
            or note.get('date') != '2026-12-16'
            or note.get('post_ids') != ['2133321046434656674']
            or note.get('needs_review')
            or note.get('text') or note.get('summary') != note_summary):
        sys.exit('self-test: Christopher and Amelia is not the extract after The Half-Blood Horrors')
    if any('2133329463236776253' in (ch.get('post_ids') or []) for ch in auron['chapters']):
        sys.exit('self-test: the Christopher and Amelia reply is still a chapter')
    note_side = lookup_letter(load_sidecar(auron), '2133321046434656674') or {}
    note_body = note_side.get('text') or ''
    note_media = note_side.get('media') or []
    if (note_side.get('text_source') != 'note_tweet'
            or not note_body.startswith('"This is...not what it looks like!"')
            or 'Little Christopher was levitating objects' not in note_body
            or 'Hogwarts School of Witchcraft and Wizardry' not in note_body
            or 't.co/' in note_body
            or 'a year younger than Lily' in note_body
            or lookup_letter(load_sidecar(auron), '2133329463236776253')):
        sys.exit('self-test: Christopher and Amelia sidecar text is wrong')
    media_names = [os.path.basename(item.get('source_url') or '') for item in note_media]
    if (media_names != ['HZsE3eMX0AA4kLq.jpg', 'HZsH-QQW4AAnuQa.jpg']
            or any(not item.get('sha256') or not item.get('file') for item in note_media)):
        sys.exit('self-test: Christopher and Amelia is missing its two photos')
    if classify_fic({
            'id': '2133329463236776253',
            'text': 'a reply about the larger story',
            'referenced_tweets': [{'type': 'replied_to', 'id': '2133327588026191939'}],
    }, auron) != ('skip', 'reply'):
        sys.exit('self-test: an Aurondarklord reply is no longer skipped by ingest')
    if classify_fic({
            'id': '2133321046434656674',
            'text': 'short preview',
            'note_tweet': {'text': 'y' * (LONG_FORM_MIN + 1)},
    }, auron) != ('skip', 'not an X Article'):
        sys.exit('self-test: a long Aurondarklord note is no longer skipped by ingest')
    note_page = os.path.join(
        ROOT, 'aurondarklords-malfoid-fics', 'entry-christopher-and-amelia', 'index.html')
    if not os.path.isfile(note_page):
        sys.exit('self-test: missing Christopher and Amelia page; run --build')
    note_html = open(note_page, encoding='utf-8').read()
    for needle in (
            'This is...not what it looks like!',
            'Hogwarts School of Witchcraft and Wizardry',
            'media/part-post-2133321046434656674-1.jpg',
            'media/part-post-2133321046434656674-2.jpg',
            'status/2133321046434656674',
            'class="x-credit"',
            'platform.twitter.com/widgets.js',
            'class="letter"',
            'class="letter-media"',
            'data-nav="chapter-prev" href="../#aurondarklords-malfoid-fics-c-39"',
            'aria-label="Chapter 40 of 40"',
            '40 / 40',
            'comic-reader.js'):
        if needle not in note_html:
            sys.exit('self-test: Christopher and Amelia page is missing %s' % needle)
    if note_html.count('platform.twitter.com/widgets.js') != 1:
        sys.exit('self-test: Christopher and Amelia page does not load widgets.js once')
    if note_html.count('class="letter-media"') != 2:
        sys.exit('self-test: Christopher and Amelia page does not show both photos')
    if ('t.co/' in note_html or '2133329463236776253' in note_html
            or 'Previous image' in note_html or 'Next image' in note_html):
        sys.exit('self-test: Christopher and Amelia page shows a bare t.co, the reply, or image buttons')
    if note_html.find('class="reader-bar"') > note_html.find('class="letter"'):
        sys.exit('self-test: Christopher and Amelia page has no chapter bar above the text')
    if note_html.find('class="letter"') > note_html.rfind('class="reader-bar'):
        sys.exit('self-test: Christopher and Amelia page has no chapter bar below the text')
    monster_title = 'Auron, you monster!'
    if king_i + 13 != len(auron['chapters']):
        sys.exit('self-test: Christopher and Amelia is not the last Aurondarklord chapter')
    if monster_title not in (auron.get('non_fic_article_titles') or []):
        sys.exit('self-test: Auron, you monster! is missing from non_fic_article_titles')
    if (auron.get('excluded') or {}).get('2129999511313645689') != 'excluded':
        sys.exit('self-test: post 2129999511313645689 is not excluded')
    if (auron.get('excluded') or {}).get('2129961575586869248') != 'excluded':
        sys.exit('self-test: article 2129961575586869248 is not excluded')
    if any(a.get('id') == 'auron-you-monster' or a.get('title') == monster_title
           for a in auron.get('arcs') or []):
        sys.exit('self-test: the Auron, you monster! section is still listed')
    if any(monster_title in ((ch.get('title') or ''), (ch.get('article_title') or ''))
           or '2129999511313645689' in (ch.get('post_ids') or [])
           or str(ch.get('article_id') or '') == '2129961575586869248'
           for ch in auron['chapters']):
        sys.exit('self-test: Auron, you monster! is still a chapter')
    if '2129999511313645689' in (auron.get('posts_cache') or {}):
        sys.exit('self-test: Auron, you monster! is still cached')
    monster_post = {
        'id': '2129999511313645689',
        'text': 'new chapter',
        'article': {'rest_id': '2129961575586869248', 'title': monster_title,
                    'plain_text': 'SECRET BODY MUST NOT BE STORED'},
    }
    renamed_post = {
        'id': '2129999511313645689',
        'text': 'new chapter',
        'article': {'rest_id': '2129961575586869248', 'title': 'Some Other Title'},
    }
    other_title = {
        'id': '9008',
        'text': 'new chapter',
        'article': {'rest_id': '9108', 'title': monster_title},
    }
    if classify_fic(monster_post, auron) != ('skip', 'excluded'):
        sys.exit('self-test: Auron, you monster! was not excluded')
    if classify_fic(renamed_post, auron) != ('skip', 'excluded'):
        sys.exit('self-test: the excluded post id was accepted under another title')
    if classify_fic(other_title, auron) != ('skip', 'excluded'):
        sys.exit('self-test: the exact title Auron, you monster! was not excluded')
    trial_monster = copy.deepcopy(auron)
    trial_monster['excluded'] = {k: v for k, v in (trial_monster.get('excluded') or {}).items()
                                 if k not in ('2129999511313645689', '2129961575586869248')}
    trial_monster['non_fic_article_titles'] = [
        t for t in (trial_monster.get('non_fic_article_titles') or []) if t != monster_title]
    arcs_before = [a.get('id') for a in trial_monster.get('arcs') or []]
    n_before = len(trial_monster['chapters'])
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_fics(trial_monster, [(monster_post, {}), (other_title, {})])
    if len(trial_monster['chapters']) != n_before:
        sys.exit('self-test: an excluded article was added')
    if [a.get('id') for a in trial_monster.get('arcs') or []] != arcs_before:
        sys.exit('self-test: an excluded article opened a section')
    if trial_monster.get('excluded', {}).get('2129999511313645689') != 'excluded':
        sys.exit('self-test: ingest did not keep the excluded post id')
    if trial_monster.get('excluded', {}).get('9008') != 'excluded':
        sys.exit('self-test: ingest did not exclude the exact title')
    if 'SECRET BODY MUST NOT BE STORED' in json.dumps(trial_monster):
        sys.exit('self-test: an excluded article body was stored')
    if any(ch.get('arc') == 'new' for ch in auron['chapters']):
        sys.exit('self-test: an Auron chapter is still not yet placed')
    rendered_arcs = series_arcs(auron)
    if any(a.get('id') == 'new' or 'not yet placed' in (a.get('title') or '').lower() for a in rendered_arcs):
        sys.exit('self-test: the not-yet-placed arc is still listed')
    _nav, auron_html, _auron_shown = listing_html(auron)
    if 'not yet placed' in auron_html.lower() or 'aurondarklords-malfoid-fics-new' in auron_html:
        sys.exit('self-test: the not-yet-placed section is still rendered')
    boy_at = auron_html.find('The Boy Who Lived, Come To Die')
    king_at = auron_html.find('The King, the Maiden, and the Monster')
    if boy_at < 0 or king_at < boy_at:
        sys.exit('self-test: the page does not list The King after The Boy Who Lived')
    bound_at = auron_html.find('Voldemort, Bound')
    choice_at = auron_html.find('The Battle of Hogwarts: The Choice')
    mother_at = auron_html.find('2130336913911357585')
    master_at = auron_html.find('2130711015495008389')
    if bound_at < 0 or choice_at < bound_at:
        sys.exit('self-test: the page does not list The Choice after Voldemort, Bound')
    if choice_at < 0 or mother_at < choice_at:
        sys.exit('self-test: the page does not list A Mother\'s Love after The Choice')
    if mother_at < 0 or master_at < mother_at:
        sys.exit('self-test: the page does not list The Master of Death after A Mother\'s Love')
    hearts_at = auron_html.find('2131028456863346915')
    aftermath_at = auron_html.find('2131389347005907080')
    malfoy_at = auron_html.find('2131750734643298773')
    potter_at = auron_html.find('2132112723991224543')
    horrors_at = auron_html.find('2132992323591999665')
    if master_at < 0 or hearts_at < master_at:
        sys.exit('self-test: the page does not list Two Hearts after The Master of Death')
    if hearts_at < 0 or aftermath_at < hearts_at:
        sys.exit('self-test: the page does not list The Aftermath after Two Hearts')
    if aftermath_at < 0 or malfoy_at < aftermath_at or potter_at < malfoy_at or horrors_at < potter_at:
        sys.exit('self-test: the weddings and The Half-Blood Horrors are not listed after The Aftermath')
    if ('Auron, you monster!' in auron_html or '2129999511313645689' in auron_html
            or '2129961575586869248' in auron_html
            or 'aurondarklords-malfoid-fics-auron-you-monster' in auron_html):
        sys.exit('self-test: the page still lists Auron, you monster!')
    if 'aurondarklords-malfoid-fics-c-32' not in auron_html:
        sys.exit('self-test: the page dropped The Choice at #32')
    if 'aurondarklords-malfoid-fics-c-33' not in auron_html:
        sys.exit('self-test: the page dropped A Mother\'s Love at #33')
    if 'aurondarklords-malfoid-fics-c-34' not in auron_html:
        sys.exit('self-test: the page dropped The Master of Death at #34')
    if 'aurondarklords-malfoid-fics-c-36' not in auron_html:
        sys.exit('self-test: the page dropped The Aftermath at #36')
    if 'aurondarklords-malfoid-fics-c-38' not in auron_html:
        sys.exit('self-test: the page dropped The Wizarding Wedding of Draconia Potter at #38')
    if 'aurondarklords-malfoid-fics-c-39' not in auron_html:
        sys.exit('self-test: the page dropped The Half-Blood Horrors at #39')
    if 'aurondarklords-malfoid-fics-c-40' not in auron_html:
        sys.exit('self-test: the page dropped Christopher and Amelia at #40')
    if 'href="entry-christopher-and-amelia/"' not in auron_html:
        sys.exit('self-test: Christopher and Amelia is not linked from the contents')
    if ('Hogwarts School of Witchcraft and Wizardry' in auron_html
            or '2133329463236776253' in auron_html
            or 'a year younger than Lily' in auron_html
            or 'platform.twitter.com/widgets.js' in auron_html):
        sys.exit('self-test: the Aurondarklord contents page carries the extract or an embed')
    if note_summary not in auron_html:
        sys.exit('self-test: Christopher and Amelia has no story description on the contents')
    if 'aurondarklords-malfoid-fics-the-half-blood-horrors' not in auron_html:
        sys.exit('self-test: the page dropped The Half-Blood Horrors section')

    comedy = next((s for s in d['series'] if s['id'] == 'sanctuarium'), None)
    if not comedy:
        sys.exit('self-test: Sanctuarium series is missing')
    if comedy.get('title') != 'Sanctuarium':
        sys.exit('self-test: Sanctuarium display title is wrong')
    if comedy.get('former_paths') != ['catholiccomedys-malfoid-stories']:
        sys.exit('self-test: old Sanctuarium path is missing from former_paths')
    if comedy.get('ingest') != 'story':
        sys.exit('self-test: CatholicComedy series is not ingest story')
    if str((comedy.get('author') or {}).get('id')) != '1392155728375259143':
        sys.exit('self-test: CatholicComedy author id mismatch')
    index_title = 'The Malfoid Story Index: every story, in one place'
    if index_title not in (comedy.get('non_fic_article_titles') or []):
        sys.exit('self-test: the Malfoid Story Index title is not excluded')
    comedy_chapters = comedy.get('chapters') or []
    peacock_title = 'Malfoid, Book Two (Redi Domum): Chapter One: A Peacock, Naturally'
    peacock_arc = 'malfoid-book-two-redi-domum'
    book_two_section = 'Malfoid, Book Two (Redi Domum)'
    if len(comedy_chapters) != 26:
        sys.exit('self-test: expected 26 Sanctuarium chapters, got %d' % len(comedy_chapters))
    if [a.get('id') for a in comedy.get('arcs') or []] != ['sanctuarium', peacock_arc]:
        sys.exit('self-test: CatholicComedy sections are not the novel and Book Two')
    if (comedy.get('arcs') or [])[1].get('title') != book_two_section:
        sys.exit('self-test: Book Two section title is not the book title')
    novel = [ch for ch in comedy_chapters if ch.get('arc') == 'sanctuarium']
    others = [ch for ch in comedy_chapters if ch.get('arc') != 'sanctuarium']
    if len(novel) != 20 or len(others) != 6:
        sys.exit('self-test: a Sanctuarium chapter left the novel or Book Two was not its own section')
    if any(ch.get('needs_review') or ch.get('arc') == 'new' for ch in comedy_chapters):
        sys.exit('self-test: a Sanctuarium chapter was left for review')
    if [ch.get('chapter') for ch in novel] != list(range(1, 21)):
        sys.exit('self-test: Sanctuarium chapters are not in chapter order')
    peacock = others[0]
    if (peacock.get('title') != peacock_title or peacock.get('article_title') != peacock_title
            or peacock.get('arc') != peacock_arc or peacock.get('needs_review') or peacock.get('chapter')
            or peacock.get('text') or peacock.get('summary') or peacock.get('plain_text')
            or peacock.get('preview_text')):
        sys.exit('self-test: Book Two was not stored as its own article card')
    if peacock.get('post_ids') != ['2130684404335083688']:
        sys.exit('self-test: Book Two announcement post is wrong')
    if (peacock.get('article_id') != '2130304000478060544'
            or peacock.get('article_url') != 'https://x.com/i/article/2130304000478060544'
            or peacock.get('cover_url') != 'https://pbs.twimg.com/media/HZBcKu8XcAAu7oV.jpg'):
        sys.exit('self-test: Book Two article card is missing its id, url, or cover')
    peacock_cache = (comedy.get('posts_cache') or {}).get('2130684404335083688') or {}
    if (peacock_cache.get('article_title') != peacock_title or peacock_cache.get('text')
            or peacock_cache.get('plain_text') or peacock_cache.get('preview_text')
            or 'Book 2' in json.dumps(peacock_cache)):
        sys.exit('self-test: Book Two cache stored an announcement or an article body')
    for ch in comedy_chapters:
        blob = json.dumps(ch)
        if 'Santuarium' in blob or 'plain_text' in blob or 'preview_text' in blob or ch.get('text'):
            sys.exit('self-test: a Sanctuarium chapter kept a typo or an article body')
        if not ch.get('cover_url') or not ch.get('article_url'):
            sys.exit('self-test: a Sanctuarium chapter is missing its article card fields')
        if ch.get('article_id'):
            if ch.get('article_url') != 'https://x.com/i/article/%s' % ch['article_id']:
                sys.exit('self-test: a Sanctuarium article url does not match its id')
        elif '/status/' not in (ch.get('article_url') or ''):
            sys.exit('self-test: a Sanctuarium chapter with no article id does not link to the post')
        if 'blockquote' in blob or ch.get('kind') == 'embed':
            sys.exit('self-test: a Sanctuarium chapter embeds the announcement')
    if comedy_chapters[0].get('title') != 'Sanctuarium, Chapter 1: Unless Someone Else':
        sys.exit('self-test: chapter 1 display title dropped the index subtitle')
    if comedy_chapters[8].get('title') != "Sanctuarium, Chapter 9: The Girl I'm Seeing":
        sys.exit('self-test: chapter 9 typo was not corrected with its subtitle')
    if comedy_chapters[12].get('title') != 'Sanctuarium, Chapter 13: The Ruin':
        sys.exit('self-test: chapter 13 typo was not corrected with its subtitle')
    ch15 = next(ch for ch in comedy_chapters if ch.get('chapter') == 15)
    if ch15.get('title') != 'Sanctuarium, Chapter 15: Lord Malfoy' or ch15.get('article_title') != ch15.get('title'):
        sys.exit('self-test: chapter 15 display title was not normalized')
    if ch15.get('arc') != 'sanctuarium' or ch15.get('post_ids') != ['2128508874801967245']:
        sys.exit('self-test: chapter 15 is not the Lord Malfoy announcement in Sanctuarium')
    if ch15.get('article_id') != '2128173200517259264' or not ch15.get('cover_url'):
        sys.exit('self-test: chapter 15 is missing its article card')
    cache15 = (comedy.get('posts_cache') or {}).get('2128508874801967245') or {}
    if cache15.get('article_title') != 'Sanctuarium, Chapter 15: Lord Malfoy' or cache15.get('text'):
        sys.exit('self-test: chapter 15 cache kept the raw title or an announcement')
    ch16 = next(ch for ch in comedy_chapters if ch.get('chapter') == 16)
    if ch16.get('title') != 'Sanctuarium, Chapter 16: Hush-Hush' or ch16.get('article_title') != ch16.get('title'):
        sys.exit('self-test: chapter 16 display title was not normalized')
    if ch16.get('arc') != 'sanctuarium' or ch16.get('post_ids') != ['2128862867638157333'] or ch16.get('needs_review'):
        sys.exit('self-test: chapter 16 is not the Hush-Hush announcement in Sanctuarium')
    if ch16.get('article_id') != '2128490481973706752' or ch16.get('cover_url') != 'https://pbs.twimg.com/media/HYnqg8UXwAA6SGW.jpg':
        sys.exit('self-test: chapter 16 is missing its article card')
    cache16 = (comedy.get('posts_cache') or {}).get('2128862867638157333') or {}
    if (cache16.get('article_title') != 'Sanctuarium, Chapter 16: Hush-Hush'
            or cache16.get('text') or cache16.get('plain_text') or cache16.get('preview_text')):
        sys.exit('self-test: chapter 16 cache kept the raw title or an announcement')
    ch17 = next(ch for ch in comedy_chapters if ch.get('chapter') == 17)
    if ch17.get('title') != 'Sanctuarium, Chapter 17: Round Two' or ch17.get('article_title') != ch17.get('title'):
        sys.exit('self-test: chapter 17 display title was not normalized')
    if ch17.get('arc') != 'sanctuarium' or ch17.get('post_ids') != ['2129246852453163433'] or ch17.get('needs_review'):
        sys.exit('self-test: chapter 17 is not the Round Two announcement in Sanctuarium')
    if ch17.get('article_id') != '2128960499781865472' or ch17.get('cover_url') != 'https://pbs.twimg.com/media/HYuWGgzWAAABb18.jpg':
        sys.exit('self-test: chapter 17 is missing its article card')
    cache17 = (comedy.get('posts_cache') or {}).get('2129246852453163433') or {}
    if (cache17.get('article_title') != 'Sanctuarium, Chapter 17: Round Two'
            or cache17.get('text') or cache17.get('plain_text') or cache17.get('preview_text')):
        sys.exit('self-test: chapter 17 cache kept the raw title or an announcement')
    ch18 = next(ch for ch in comedy_chapters if ch.get('chapter') == 18)
    if ch18.get('title') != 'Sanctuarium, Chapter 18: Trouble in Paradise' or ch18.get('article_title') != ch18.get('title'):
        sys.exit('self-test: chapter 18 display title was not normalized')
    if ch18.get('arc') != 'sanctuarium' or ch18.get('post_ids') != ['2129603843507761254'] or ch18.get('needs_review'):
        sys.exit('self-test: chapter 18 is not the Trouble in Paradise announcement in Sanctuarium')
    if ch18.get('article_id') != '2129195931912355841' or ch18.get('cover_url') != 'https://pbs.twimg.com/media/HYxsZy9W8AEIm3T.jpg':
        sys.exit('self-test: chapter 18 is missing its article card')
    cache18 = (comedy.get('posts_cache') or {}).get('2129603843507761254') or {}
    if (cache18.get('article_title') != 'Sanctuarium, Chapter 18: Trouble in Paradise'
            or cache18.get('text') or cache18.get('plain_text') or cache18.get('preview_text')):
        sys.exit('self-test: chapter 18 cache kept the raw title or an announcement')
    ch19 = next(ch for ch in comedy_chapters if ch.get('chapter') == 19)
    if ch19.get('title') != 'Sanctuarium, Chapter 19: On the Porch' or ch19.get('article_title') != ch19.get('title'):
        sys.exit('self-test: chapter 19 display title was not normalized')
    if ch19.get('arc') != 'sanctuarium' or ch19.get('post_ids') != ['2129961182987534342'] or ch19.get('needs_review'):
        sys.exit('self-test: chapter 19 is not the On the Porch announcement in Sanctuarium')
    if ch19.get('article_id') != '2129582385343746048' or ch19.get('cover_url') != 'https://pbs.twimg.com/media/HY3L5MXXMAAJkSe.jpg':
        sys.exit('self-test: chapter 19 is missing its article card')
    cache19 = (comedy.get('posts_cache') or {}).get('2129961182987534342') or {}
    if (cache19.get('article_title') != 'Sanctuarium, Chapter 19: On the Porch'
            or cache19.get('text') or cache19.get('plain_text') or cache19.get('preview_text')):
        sys.exit('self-test: chapter 19 cache kept the raw title or an announcement')
    ch20 = next(ch for ch in comedy_chapters if ch.get('chapter') == 20)
    if ch20.get('title') != 'Sanctuarium, Chapter 20: He Chose' or ch20.get('article_title') != ch20.get('title'):
        sys.exit('self-test: chapter 20 display title was not normalized')
    if ch20.get('arc') != 'sanctuarium' or ch20.get('post_ids') != ['2130313156811497574'] or ch20.get('needs_review'):
        sys.exit('self-test: chapter 20 is not the He Chose announcement in Sanctuarium')
    if ch20.get('article_id') != '2129959185735413760' or ch20.get('cover_url') != 'https://pbs.twimg.com/media/HY8iaizXwAAZlUF.jpg':
        sys.exit('self-test: chapter 20 is missing its article card')
    if ch20.get('text') or ch20.get('plain_text') or ch20.get('preview_text') or ch20.get('summary'):
        sys.exit('self-test: chapter 20 stored an article body or an announcement')
    cache20 = (comedy.get('posts_cache') or {}).get('2130313156811497574') or {}
    if (cache20.get('article_title') != 'Sanctuarium, Chapter 20: He Chose'
            or cache20.get('text') or cache20.get('plain_text') or cache20.get('preview_text')):
        sys.exit('self-test: chapter 20 cache kept the raw title or an announcement')
    rendered_comedy = series_arcs(comedy)
    if any(a.get('id') == 'new' or 'not yet placed' in (a.get('title') or '').lower() for a in rendered_comedy):
        sys.exit('self-test: CatholicComedy still has a holding arc')
    _nav, comedy_html, comedy_shown = listing_html(comedy)
    if [ch.get('title') for ch in others] != [
            'Malfoid, Book Two (Redi Domum): Chapter One: A Peacock, Naturally',
            'Malfoid, Book Two (Redi Domum): Chapter Two: Minimal Delay',
            "Malfoid, Book Two (Redi Domum): Chapter Three: There's a Questionnaire",
            "Malfoid, Book Two (Redi Domum): Chapter Four: St. Michael's",
            'Malfoid, Book Two (Redi Domum): Chapter Five: Since the Norman Conquest',
            'Malfoid, Book Two (Redi Domum): Chapter Six: The Window']:
        sys.exit('self-test: Book Two chapters are out of order')
    if [ch['post_ids'][0] for ch in others[1:5]] != [
            '2131052259152974010', '2131419326460706972',
            '2131766230386155899', '2132117973317869582']:
        sys.exit('self-test: Book Two chapters two through five have the wrong posts')
    if any(ch.get('article_id') or not str(ch.get('article_url') or '').startswith('https://x.com/i/status/')
           for ch in others[1:5]):
        sys.exit('self-test: Book Two chapters two through five did not fall back to the post link')
    window = others[5]
    if (window.get('article_id') != '2130729474949861376'
            or window.get('article_url') != 'https://x.com/i/article/2130729474949861376'
            or window.get('post_ids') != ['2132498149616878066']):
        sys.exit('self-test: Book Two chapter six is missing its article card')
    if comedy_shown != 26:
        sys.exit('self-test: CatholicComedy page did not render 26 chapters')
    for banned in ('blockquote', 'widgets.js', 'twitter-tweet', 'tw-pending', 'Santuarium', 'not yet placed'):
        if banned.lower() in comedy_html.lower() and banned != 'Santuarium':
            sys.exit('self-test: CatholicComedy page contains %s' % banned)
        if banned == 'Santuarium' and banned in comedy_html:
            sys.exit('self-test: CatholicComedy page still shows the Santuarium typo')
    if comedy_html.count('Read the article on X') != 26 or comedy_html.count('Announcement post') != 26:
        sys.exit('self-test: CatholicComedy cards are missing article or announcement links')
    if 'Sanctuarium, Chapter 15: Lord Malfoy' not in comedy_html:
        sys.exit('self-test: CatholicComedy page is missing chapter 15')
    if 'sanctuarium-c-15' not in comedy_html:
        sys.exit('self-test: chapter 15 anchor is missing')
    if 'Sanctuarium, Chapter 16: Hush-Hush' not in comedy_html:
        sys.exit('self-test: CatholicComedy page is missing chapter 16')
    if 'sanctuarium-c-16' not in comedy_html:
        sys.exit('self-test: chapter 16 anchor is missing')
    if 'Sanctuarium, Chapter 17: Round Two' not in comedy_html:
        sys.exit('self-test: CatholicComedy page is missing chapter 17')
    if 'sanctuarium-c-17' not in comedy_html:
        sys.exit('self-test: chapter 17 anchor is missing')
    if 'Sanctuarium, Chapter 18: Trouble in Paradise' not in comedy_html:
        sys.exit('self-test: CatholicComedy page is missing chapter 18')
    if 'sanctuarium-c-18' not in comedy_html:
        sys.exit('self-test: chapter 18 anchor is missing')
    if 'Sanctuarium, Chapter 19: On the Porch' not in comedy_html:
        sys.exit('self-test: CatholicComedy page is missing chapter 19')
    if 'sanctuarium-c-19' not in comedy_html:
        sys.exit('self-test: chapter 19 anchor is missing')
    porch_at = comedy_html.find('Sanctuarium, Chapter 19: On the Porch')
    trouble_at = comedy_html.find('Sanctuarium, Chapter 18: Trouble in Paradise')
    if trouble_at < 0 or porch_at < trouble_at:
        sys.exit('self-test: chapter 19 is not listed after chapter 18')
    if 'Sanctuarium, Chapter 20: He Chose' not in comedy_html:
        sys.exit('self-test: CatholicComedy page is missing chapter 20')
    if 'sanctuarium-c-20' not in comedy_html:
        sys.exit('self-test: chapter 20 anchor is missing')
    chose_at = comedy_html.find('Sanctuarium, Chapter 20: He Chose')
    if porch_at < 0 or chose_at < porch_at:
        sys.exit('self-test: chapter 20 is not listed after chapter 19')
    peacock_at = comedy_html.find('id="sanctuarium-%s"' % peacock_arc)
    if chose_at < 0 or peacock_at < chose_at or peacock_title not in comedy_html:
        sys.exit('self-test: Book Two is not listed after the novel')
    if 'sanctuarium-c-21' not in comedy_html or 'HZBcKu8XcAAu7oV.jpg' not in comedy_html:
        sys.exit('self-test: Book Two card is missing its anchor or cover')
    if 'Book 2, Chapter 1' in comedy_html:
        sys.exit('self-test: the Book Two announcement text was stored on the page')
    if 'catholiccomedys-malfoid-stories' in comedy_html:
        sys.exit('self-test: Sanctuarium listing still uses the old series id')
    if 'Chapter Fifteen' in comedy_html or 'Book One (Sanctuarium)' in comedy_html:
        sys.exit('self-test: the Book One title was not normalized on the page')
    home_script = home_hash_script(d['series'])
    if "location.replace('sanctuarium/' + h);" not in home_script:
        sys.exit('self-test: home hash script lost Sanctuarium')
    if "h === '#catholiccomedys-malfoid-stories'" not in home_script:
        sys.exit('self-test: home hash script dropped the old Sanctuarium path')
    if "h = '#sanctuarium-' + h.substring(33);" not in home_script:
        sys.exit('self-test: home hash script does not map old chapter anchors')
    redirect = alias_redirect(comedy, 'catholiccomedys-malfoid-stories', site_root(d.get('site') or {}))
    for needle in (
        'rel="canonical" href="https://rguillimanxiii.github.io/malfoid-reader/sanctuarium/"',
        'http-equiv="refresh" content="0; url=../sanctuarium/"',
        'var oldId = "catholiccomedys-malfoid-stories";',
        'var newId = "sanctuarium";',
        "h = '#' + newId + '-' + h.substring(oldId.length + 2);",
        "location.replace('../sanctuarium/' + h);",
        '<title>Sanctuarium</title>',
    ):
        if needle not in redirect:
            sys.exit('self-test: Sanctuarium redirect generator is missing %s' % needle)
    redirect_path = os.path.join(ROOT, 'catholiccomedys-malfoid-stories', 'index.html')
    if not os.path.isfile(redirect_path):
        sys.exit('self-test: old Sanctuarium path has no redirect; run --build')
    if open(redirect_path, encoding='utf-8').read() != redirect:
        sys.exit('self-test: old Sanctuarium path redirect is stale; run --build')
    series_page_path = os.path.join(ROOT, 'sanctuarium', 'index.html')
    if not os.path.isfile(series_page_path):
        sys.exit('self-test: Sanctuarium page is missing; run --build')
    series_html = open(series_page_path, encoding='utf-8').read()
    for needle in (
        '<title>Sanctuarium by @catholic_comedy</title>',
        '<h1>Sanctuarium</h1>',
        'property="og:title" content="Sanctuarium by @catholic_comedy"',
        'name="twitter:title" content="Sanctuarium by @catholic_comedy"',
        'og/sanctuarium.png',
        'Sanctuarium by @catholic_comedy — Malfoid story reader',
        'id="sanctuarium"',
        'id="sanctuarium-c-15"',
        'id="sanctuarium-c-16"',
        'id="sanctuarium-c-17"',
        'id="sanctuarium-c-19"',
        'id="sanctuarium-c-20"',
        'id="sanctuarium-c-21"',
        'id="sanctuarium-sanctuarium"',
        'id="sanctuarium-malfoid-book-two-redi-domum"',
        'Malfoid, Book Two (Redi Domum)',
        'Malfoid, Book Two (Redi Domum): Chapter One: A Peacock, Naturally',
        'Malfoid, Book Two (Redi Domum): Chapter Five: Since the Norman Conquest',
        'https://x.com/i/status/2132117973317869582',
        'https://pbs.twimg.com/media/HZBcKu8XcAAu7oV.jpg',
    ):
        if needle not in series_html:
            sys.exit('self-test: Sanctuarium page is missing %s' % needle)
    if "CatholicComedy's Malfoid Stories" in series_html or 'CatholicComedy&#x27;s Malfoid Stories' in series_html:
        sys.exit('self-test: Sanctuarium page still uses the old display title')
    home_html = open(INDEX, encoding='utf-8').read()
    if "CatholicComedy's Malfoid Stories" in home_html or 'CatholicComedy&#x27;s Malfoid Stories' in home_html:
        sys.exit('self-test: home page still uses the old display title')
    if 'href="sanctuarium/"' not in home_html:
        sys.exit('self-test: home page does not link to Sanctuarium')

    fresh = {
        'id': 'sanctuarium',
        'title': 'Sanctuarium',
        'kind': 'article',
        'ingest': 'story',
        'author': {'username': 'catholic_comedy', 'id': '1392155728375259143', 'name': 'CatholicComedy'},
        'non_fic_article_titles': [index_title],
        'index_subtitles': {
            '1': 'Unless Someone Else (Nov 19)',
            '9': "The Girl I'm Seeing",
            '13': 'The Ruin (Dec 1)',
        },
        'arcs': [{'id': 'sanctuarium', 'title': SANCTUARIUM_ARC_TITLE}],
        'chapters': [],
        'skipped': {},
    }
    secret_body = 'SECRET BODY MUST NOT BE STORED'
    secret_preview = 'SECRET PREVIEW MUST NOT BE STORED'

    def story_row(pid, aid, title, created, article=True):
        post = {
            'id': pid,
            'author_id': '1392155728375259143',
            'created_at': created,
            'text': 'Announcement caption that must not be stored. ' + secret_body,
        }
        if article:
            post['article'] = {
                'title': title,
                'plain_text': secret_body,
                'preview_text': secret_preview,
                'cover_media': {'url': 'https://pbs.twimg.com/media/%s.jpg' % pid},
            }
            post['entities'] = {'urls': [{
                'expanded_url': 'https://x.com/i/article/%s' % aid}]}
        return (post, {})

    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_stories(fresh, [
            story_row('2128218628822552600', '2128218080056688640', index_title,
                      '2026-12-02T20:03:56.000Z'),
            story_row('9013', '8013', 'Santuarium, Chapter 13', '2026-12-01T14:43:31.000Z'),
            story_row('9009', '8009', 'Santuarium, Chapter 9', '2026-11-27T15:28:01.000Z'),
            story_row('9001', '8001', 'Sanctuarium, Chapter 1', '2026-11-19T18:27:45.000Z'),
            story_row('9004', '8004', 'Sanctuarium, Chapter 4: You Owe Me, Malfoy',
                      '2026-11-22T16:22:14.000Z'),
            story_row('8901', '8801', '', '2026-11-01T00:00:00.000Z', article=False),
            story_row('9101', '8101', 'Another Novel, Chapter 1', '2026-12-03T00:00:00.000Z'),
            story_row('9102', '8102', 'A Colon Tale: Opening', '2026-12-04T00:00:00.000Z'),
            story_row('9015', '8015',
                      'Malfoid, Book One (Sanctuarium): Chapter Fifteen: Lord Malfoy',
                      '2026-12-03T15:17:16.000Z'),
            story_row('9016', '8016',
                      'Malfoid, Book One (Santuarium): Chapter 16: After Easter (Dec 4)',
                      '2026-12-04T15:17:16.000Z'),
            story_row('9019', '8019',
                      'Malfoid, Book One (Sanctuarium): Chapter Nineteen: On the Porch',
                      '2026-12-07T15:28:13.000Z'),
            story_row('9201', '8201',
                      'Malfoid, Book Two (Redi Domum): Chapter One: A Peacock, Naturally',
                      '2026-12-09T15:22:02.000Z'),
            story_row('9202', '8202',
                      'Malfoid, Book Two (Redi Domum): Chapter Two: Minimal Delay',
                      '2026-12-10T15:43:46.000Z'),
        ])
    if chapter_by_post(fresh, '2128218628822552600') is not None:
        sys.exit('self-test: the index article was ingested')
    if any(norm_title(a.get('title') or '') == norm_title(index_title) for a in fresh.get('arcs') or []):
        sys.exit('self-test: the index article started an arc')
    if fresh.get('skipped', {}).get('2128218628822552600', '')[:4] == '' and '2128218628822552600' not in fresh.get('skipped', {}):
        sys.exit('self-test: the index article was not skipped')
    got = [(ch.get('chapter'), ch.get('title'), ch.get('arc')) for ch in fresh['chapters']
           if ch.get('arc') == 'sanctuarium']
    if [row[0] for row in got] != [1, 4, 9, 13, 15, 16, 19]:
        sys.exit('self-test: typo titles were not grouped in chapter order (%s)' % (got,))
    titles = {row[0]: row[1] for row in got}
    if titles[1] != 'Sanctuarium, Chapter 1: Unless Someone Else':
        sys.exit('self-test: index subtitle kept its date or was dropped (%s)' % titles[1])
    if titles[9] != "Sanctuarium, Chapter 9: The Girl I'm Seeing":
        sys.exit('self-test: Santuarium Chapter 9 was not corrected (%s)' % titles[9])
    if titles[13] != 'Sanctuarium, Chapter 13: The Ruin':
        sys.exit('self-test: Santuarium Chapter 13 was not corrected (%s)' % titles[13])
    if titles[4] != 'Sanctuarium, Chapter 4: You Owe Me, Malfoy':
        sys.exit('self-test: a subtitled Sanctuarium title was split on the colon (%s)' % titles[4])
    if titles[15] != 'Sanctuarium, Chapter 15: Lord Malfoy':
        sys.exit('self-test: Book One Chapter Fifteen was not normalized (%s)' % titles.get(15))
    if titles[16] != 'Sanctuarium, Chapter 16: After Easter':
        sys.exit('self-test: Book One Chapter 16 kept a date or the Santuarium typo (%s)' % titles.get(16))
    if titles[19] != 'Sanctuarium, Chapter 19: On the Porch':
        sys.exit('self-test: Book One Chapter Nineteen was not normalized (%s)' % titles.get(19))
    official15 = 'Malfoid, Book One (Sanctuarium): Chapter Fifteen: Lord Malfoy'
    if any(norm_title(a.get('title') or '') == norm_title(official15) for a in fresh.get('arcs') or []):
        sys.exit('self-test: the Book One title started its own section')
    book = chapter_by_post(fresh, '9015')
    if not book or book.get('arc') != 'sanctuarium' or book.get('needs_review'):
        sys.exit('self-test: Book One chapter 15 was not placed in Sanctuarium')
    if any(ch.get('arc') == 'new' or ch.get('needs_review') for ch in fresh['chapters']):
        sys.exit('self-test: a new story article was segregated for review')
    other = chapter_by_post(fresh, '9101')
    colon = chapter_by_post(fresh, '9102')
    if not other or other.get('arc') in ('sanctuarium', 'new'):
        sys.exit('self-test: another novel did not start its own section')
    other_arc = next(a for a in fresh['arcs'] if a['id'] == other['arc'])
    if other_arc.get('title') != 'Another Novel':
        sys.exit('self-test: Name, Chapter N did not join a section named Name')
    if not colon or colon.get('arc') in ('sanctuarium', 'new', other.get('arc')):
        sys.exit('self-test: a different story did not start its own section')
    book_two = chapter_by_post(fresh, '9201')
    book_two_next = chapter_by_post(fresh, '9202')
    book_two_section = 'Malfoid, Book Two (Redi Domum)'
    book_two_title = 'Malfoid, Book Two (Redi Domum): Chapter One: A Peacock, Naturally'
    if not book_two or book_two.get('arc') in ('sanctuarium', 'new') or book_two.get('needs_review'):
        sys.exit('self-test: Book Two was placed in the novel or a holding arc')
    book_two_arc = next(a for a in fresh['arcs'] if a['id'] == book_two['arc'])
    if book_two_arc.get('title') != book_two_section or book_two.get('title') != book_two_title:
        sys.exit('self-test: Book Two section is not the book title')
    if (not book_two_next or book_two_next.get('arc') != book_two.get('arc')
            or book_two_next.get('title') != 'Malfoid, Book Two (Redi Domum): Chapter Two: Minimal Delay'
            or fresh['chapters'].index(book_two) > fresh['chapters'].index(book_two_next)):
        sys.exit('self-test: Book Two chapters did not share one section in order')
    if story_prefix(colon.get('title') or '').lower() == 'a colon tale' and colon.get('arc') == 'a-colon-tale':
        sys.exit('self-test: story placement used the colon-prefix arc')
    if chapter_by_post(fresh, '8901') is not None:
        sys.exit('self-test: a non-article was ingested')
    if fresh.get('skipped', {}).get('8901') != 'not an X Article':
        sys.exit('self-test: a non-article was not skipped as not an X Article')
    fresh_blob = json.dumps(fresh)
    if secret_body in fresh_blob or secret_preview in fresh_blob or 'plain_text' in fresh_blob or 'preview_text' in fresh_blob:
        sys.exit('self-test: an article body was stored for CatholicComedy')
    if any(ch.get('text') for ch in fresh['chapters']):
        sys.exit('self-test: an announcement was stored for CatholicComedy')
    _nav, fresh_html, _shown = listing_html(fresh)
    for banned in ('blockquote', 'widgets.js', 'twitter-tweet', 'tw-pending'):
        if banned in fresh_html:
            sys.exit('self-test: story listing embeds a post (%s)' % banned)

    if json.dumps(love.get('chapters'), sort_keys=True) != love_chapters:
        sys.exit('self-test: Love at Second Sight chapters changed')
    if json.dumps(letters.get('chapters'), sort_keys=True) != letters_chapters:
        sys.exit('self-test: Letters to My Cousin chapters changed')
    if json.dumps(auron_saved.get('chapters'), sort_keys=True) != auron_chapters:
        sys.exit('self-test: Aurondarklord chapters changed')
    if json.dumps(comedy_saved.get('chapters'), sort_keys=True) != comedy_chapters_snap:
        sys.exit('self-test: CatholicComedy chapters changed')
    if json.dumps(flirt_saved.get('chapters'), sort_keys=True) != flirt_chapters_snap:
        sys.exit('self-test: Flirt chapters changed')
    if json.dumps(battle_saved.get('chapters'), sort_keys=True) != battle_chapters_snap:
        sys.exit('self-test: BoringBattlecry chapters changed')

    if flirt_saved.get('kind') != 'extracted' or flirt_saved.get('ingest') != 'year':
        sys.exit('self-test: Flirt is not an extracted year series')
    if str((flirt_saved.get('author') or {}).get('id')) != '1531338334852681729':
        sys.exit('self-test: Flirt author id mismatch')
    if flirt_saved.get('source_query') != 'from:DodgerWing -is:retweet':
        sys.exit('self-test: Flirt source_query mismatch')
    if flirt_saved.get('include_in_preview_alt') is False:
        sys.exit('self-test: Flirt is missing from the preview alt')
    assert_no_body(flirt_saved)
    expect_refuse(flirt_saved, lambda s: s['chapters'][0].__setitem__('text', 'x' * 80), 'chapter row text')
    stranger = {
        'id': 'not-copied', 'kind': 'extracted', 'ingest': 'year',
        'chapters': [{'title': 't', 'summary': 's', 'post_ids': ['1']}],
        'posts_cache': {},
    }
    try:
        assert_no_body(stranger)
    except SystemExit:
        pass
    else:
        sys.exit('self-test: a series other than Letters and Flirt was extracted')
    flirt_rows = flirt_saved.get('chapters') or []
    if len(flirt_rows) != 36:
        sys.exit('self-test: expected 36 Flirt chapters, got %d' % len(flirt_rows))
    if [ch.get('chapter') for ch in flirt_rows] != list(range(1, 37)):
        sys.exit('self-test: Flirt chapters are not in chapter order')
    if any(ch.get('arc') != 'year-4' for ch in flirt_rows):
        sys.exit('self-test: a Flirt chapter is outside Year 4')
    if flirt_rows[0].get('title') != 'Year 4, Chapter 1' or flirt_rows[0].get('post_ids') != ['2108657501407433152']:
        sys.exit('self-test: Flirt chapter 1 is not the Year-only post')
    if flirt_rows[-1].get('chapter') != 36 or flirt_rows[-1].get('post_ids') != ['2133258676857360703']:
        sys.exit('self-test: Flirt chapter 36 is not the latest post')
    latest_edits = {
        3: '2109237408558657817',
        4: '2109680916922769738',
        5: '2110063078620659985',
        7: '2110826348084363507',
        16: '2117320610997305538',
        22: '2120599246596620721',
        30: '2126027424450425101',
    }
    by_num = {ch.get('chapter'): ch for ch in flirt_rows}
    if by_num[32].get('post_ids') != ['2128181703760044522']:
        sys.exit('self-test: Flirt chapter 32 post id changed')
    if by_num[33].get('post_ids') != ['2130014491320410352']:
        sys.exit('self-test: Flirt chapter 33 post id changed')
    if by_num[34].get('post_ids') != ['2131094845536272418']:
        sys.exit('self-test: Flirt chapter 34 post id changed')
    if by_num[35].get('post_ids') != ['2132551205129691186']:
        sys.exit('self-test: Flirt chapter 35 post id changed')
    for num, pid in latest_edits.items():
        if by_num[num].get('post_ids') != [pid]:
            sys.exit('self-test: Flirt chapter %s is not the latest edit' % num)
    superseded = {
        '2109235223598899490', '2109676338215084387', '2110056334829973573',
        '2110824776197615792', '2110825401417359660', '2117311142544781363',
        '2120592406492192864', '2126026497295053001', '2130739259309015148',
    }
    stored_ids = {pid for ch in flirt_rows for pid in ch.get('post_ids') or []}
    if stored_ids & superseded:
        sys.exit('self-test: a superseded Flirt edit is listed as the chapter')
    if not superseded <= set((flirt_saved.get('skipped') or {})):
        sys.exit('self-test: a superseded Flirt edit was not skipped')
    flirt_blob = json.dumps(flirt_saved)
    if 'plain_text' in flirt_blob or 'preview_text' in flirt_blob:
        sys.exit('self-test: Flirt stored an article body field')
    for ch in flirt_rows:
        if ch.get('text') or len(json.dumps(ch)) > 500:
            sys.exit('self-test: Flirt stored more than a heading caption')
        if len(ch.get('post_ids') or []) != 1:
            sys.exit('self-test: a Flirt quote was attached as a continuation')
    for rec in (flirt_saved.get('posts_cache') or {}).values():
        if rec.get('text') or len(json.dumps(rec)) > 500:
            sys.exit('self-test: Flirt cache stored a post body')
    if series_uses_embed(flirt_saved):
        sys.exit('self-test: Flirt still uses official embeds')
    flirt_side = load_sidecar(flirt_saved)
    if len(flirt_side) != 36:
        sys.exit('self-test: expected 36 Flirt extracts, got %d' % len(flirt_side))
    _nav, flirt_html, flirt_shown = listing_html(flirt_saved)
    if flirt_shown != 36 or '<div class="letter">' in flirt_html:
        sys.exit('self-test: Flirt contents page is not a chapter list')
    if flirt_html.count('href="year-4/chapter-') != 36:
        sys.exit('self-test: Flirt contents page does not link every chapter')
    for banned in ('<blockquote', 'tw-pending', 'widgets.js', 'twitter-tweet', 'Read the article on X', 'Original post on X'):
        if banned in flirt_html:
            sys.exit('self-test: Flirt listing still embeds (%s)' % banned)
    if 'flirt-c-4-1' not in flirt_html or 'flirt-c-4-32' not in flirt_html:
        sys.exit('self-test: Flirt year anchors are missing')
    if 'href="year-4/chapter-1/"' not in flirt_html or 'href="year-4/chapter-32/"' not in flirt_html:
        sys.exit('self-test: Flirt chapter slugs are missing')
    if 'id="flirt-year-4"' not in flirt_html:
        sys.exit('self-test: Flirt Year section is missing')
    flirt_script = entry_redirect_script(flirt_saved)
    if '"flirt-c-4-1": "year-4/chapter-1/"' not in flirt_script or '"flirt-c-4-32": "year-4/chapter-32/"' not in flirt_script:
        sys.exit('self-test: Flirt chapter anchors do not redirect')
    flirt_page_path = os.path.join(ROOT, 'flirt', 'index.html')
    if not os.path.isfile(flirt_page_path):
        sys.exit('self-test: flirt/index.html is missing; run --build')
    flirt_page = open(flirt_page_path, encoding='utf-8').read()
    if flirt_html not in flirt_page or flirt_script not in flirt_page:
        sys.exit('self-test: flirt/index.html is stale; run --build')
    for banned in ('platform.twitter.com/widgets.js', '<blockquote', 'tw-pending', '<div class="letter">'):
        if banned in flirt_page:
            sys.exit('self-test: Flirt contents page still carries an extract (%s)' % banned)
    flirt_ordered = ordered_entries(flirt_saved)
    if [slug for _ch, _label, slug in flirt_ordered] != ['year-4/chapter-%d' % n for n in range(1, 37)]:
        sys.exit('self-test: Flirt entry slugs are not year-4/chapter-1 through chapter-36')
    flirt_rendered = []
    for ch, _label, slug in flirt_ordered:
        entry_path = os.path.join(ROOT, 'flirt', slug, 'index.html')
        if not os.path.isfile(entry_path):
            sys.exit('self-test: missing Flirt entry page %s' % slug)
        entry_page = open(entry_path, encoding='utf-8').read()
        if entry_page.count('<div class="letter">') != 1 or entry_page.count('Original post on X') != 1:
            sys.exit('self-test: Flirt entry %s is not one extract with one original-post link' % slug)
        assert_credit_embed(entry_page, flirt_saved, ch.get('post_ids') or [], 'flirt/%s' % slug)
        if 'tw-pending' in entry_page:
            sys.exit('self-test: Flirt entry %s lazy-loads the credit embed' % slug)
        if 'white-space:pre-wrap' not in entry_page:
            sys.exit('self-test: Flirt extract is not pre-wrap')
        if 'href="../../">Flirt</a>' not in entry_page:
            sys.exit('self-test: Flirt entry %s does not link back to the series' % slug)
        divs = re.findall(r'<div class="letter">(.*?)</div>', entry_page, re.S)
        flirt_rendered.append(letter_visible_text(divs[0]))
    ch1_page = open(os.path.join(ROOT, 'flirt', 'year-4', 'chapter-1', 'index.html'), encoding='utf-8').read()
    ch32_page = open(os.path.join(ROOT, 'flirt', 'year-4', 'chapter-32', 'index.html'), encoding='utf-8').read()
    if 'href="../../year-4/chapter-2/"' not in ch1_page or '← Chapter' in ch1_page:
        sys.exit('self-test: Flirt chapter 1 neighbors are wrong')
    if 'href="../../year-4/chapter-31/"' not in ch32_page or 'href="../../year-4/chapter-33/"' not in ch32_page:
        sys.exit('self-test: Flirt chapter 32 neighbors are wrong')
    note_mark = re.compile(
        r"(?im)\bpatreon\b|https://t\.co/|^\s*(?:a/n\b|an:\s|a\.n\.(?:\s|$)|author'?s note\b)|(?:^|\s)#[A-Za-z0-9_]+"
    )
    flirt_lengths = []
    for i, ch in enumerate(flirt_rows):
        pid = ch['post_ids'][0]
        rec = flirt_side.get(pid)
        num = ch.get('chapter')
        if rec is None or rec.get('text_source') != 'note_tweet':
            sys.exit('self-test: Flirt chapter %s has no note_tweet extract' % num)
        note = rec.get('text') or ''
        offset = int(rec.get('body_offset') or 0)
        if YEAR_HEADING_RE.search(note[:offset]) is None or '#Malfoid' not in note[:offset]:
            sys.exit('self-test: Flirt chapter %s heading was not dropped by body_offset' % num)
        raw = letter_body(note, offset)
        cleaned = clean_flirt_extract(raw, rec.get('entities_urls') or [])
        if not raw.startswith(cleaned):
            sys.exit('self-test: Flirt chapter %s extract is not the de-headed note' % num)
        if clean_flirt_extract(raw[len(cleaned):], rec.get('entities_urls') or []).strip():
            sys.exit('self-test: Flirt chapter %s dropped prose' % num)
        if flirt_rendered[i] != cleaned:
            sys.exit('self-test: Flirt chapter %s page text does not match the extract (%d vs %d)'
                     % (num, len(flirt_rendered[i]), len(cleaned)))
        if note_mark.search(cleaned):
            sys.exit('self-test: Flirt chapter %s still has a hashtag or author note' % num)
        if num != 36 and rec.get('translations'):
            sys.exit('self-test: Flirt chapter %s has translations' % num)
        flirt_lengths.append(len(cleaned))
    ch36_glosses = [
        ('Petite garce aux seins minuscules.', 'Little bitch with tiny breasts.'),
        ('Sale prostituée.', 'Filthy whore.'),
        ('Je te le volerai facilement.', "I'll steal him from you easily."),
        ('Il ne tombera jamais pour toi, putain de bas étage.',
         "He'll never fall for you, you low-class whore."),
        ('Tu n’es pas assez bien pour lui. Il comprendra à quel point il serait mieux avec moi.',
         "You're not good enough for him. He'll realize how much better off he'd be with me."),
        ('Oh, je ne m’inquiète pas. Tu n’es qu’une salope après sa célébrité. Mais moi ? Il tuera pour moi. Il vivra pour moi. Il sera mon tout, et je serai le sien.',
         "Oh, I'm not worried. You're just a slut chasing his fame. But me? He'll kill for me. He'll live for me. He'll be my everything, and I'll be his."),
    ]
    ch36_rec = flirt_side[by_num[36]['post_ids'][0]]
    if ch36_rec.get('translations') != [{'fr': fr, 'en': en} for fr, en in ch36_glosses]:
        sys.exit('self-test: Flirt chapter 36 translations changed')
    if 'needs_review' in json.dumps(ch36_rec.get('translations')):
        sys.exit('self-test: a translation set needs_review')
    ch36_idx = [ch.get('chapter') for ch in flirt_rows].index(36)
    ch36_page = open(os.path.join(ROOT, 'flirt', 'year-4', 'chapter-36', 'index.html'), encoding='utf-8').read()
    ch35_page = open(os.path.join(ROOT, 'flirt', 'year-4', 'chapter-35', 'index.html'), encoding='utf-8').read()
    if GLOSS_MARK not in ch36_page or 'class="gloss-term"' not in ch36_page:
        sys.exit('self-test: Flirt chapter 36 has no translation tooltip')
    if ch36_page.count('role="tooltip"') != len(ch36_glosses) or ch36_page.count('class="gloss"') != len(ch36_glosses):
        sys.exit('self-test: Flirt chapter 36 tooltip count is wrong')
    if 'aria-expanded="false"' not in ch36_page or 'aria-describedby="gloss-1"' not in ch36_page:
        sys.exit('self-test: Flirt chapter 36 tooltip is not keyboard focusable')
    if 'querySelectorAll(\'.gloss-term\')' not in ch36_page:
        sys.exit('self-test: Flirt chapter 36 tooltip has no tap handler')
    if GLOSS_MARK in ch35_page or 'class="gloss"' in ch35_page:
        sys.exit('self-test: a translation tooltip leaked onto another chapter')
    for fr, en in ch36_glosses:
        if fr not in flirt_rendered[ch36_idx]:
            sys.exit('self-test: French was removed from Flirt chapter 36')
        button = '<button type="button" class="gloss-term" lang="fr" aria-expanded="false" aria-describedby="'
        if button not in ch36_page or esc(fr) not in ch36_page or esc(en) not in ch36_page:
            sys.exit('self-test: Flirt chapter 36 did not render a translation')
        if en in flirt_rendered[ch36_idx]:
            sys.exit('self-test: an English translation replaced the French')
    sample = 'She said “Sale prostituée.” once.'
    sample_html = gloss_html(sample, [('Sale prostituée.', 'Filthy whore.')])
    if letter_visible_text(sample_html) != sample or 'role="tooltip"' not in sample_html:
        sys.exit('self-test: a translation changed the French or dropped the tooltip')
    try:
        gloss_html('no french here', [('Sale prostituée.', 'Filthy whore.')])
    except SystemExit as err:
        if 'not in the chapter' not in str(err):
            sys.exit('self-test: missing translation failed the wrong way (%s)' % err)
    else:
        sys.exit('self-test: a missing French phrase was ignored')
    kept = kept_translations(
        {'translations': [
            {'fr': 'Sale prostituée.', 'en': 'Filthy whore.', 'needs_review': True},
            {'fr': 'not in the note', 'en': 'Dropped.'},
        ]},
        'She said “Sale prostituée.”')
    if kept != [{'fr': 'Sale prostituée.', 'en': 'Filthy whore.'}]:
        sys.exit('self-test: translations were not kept across ingest (%s)' % kept)
    if flirt_lengths[0] != len(letter_body(
            flirt_side[flirt_rows[0]['post_ids'][0]].get('text'),
            flirt_side[flirt_rows[0]['post_ids'][0]].get('body_offset') or 0)):
        sys.exit('self-test: Flirt chapter 1 was truncated')
    ch32_rec = flirt_side[by_num[32]['post_ids'][0]]
    ch32_raw = letter_body(ch32_rec.get('text'), ch32_rec.get('body_offset') or 0)
    if flirt_lengths[31] >= len(ch32_raw) or not ch32_raw.startswith(flirt_rendered[31]):
        sys.exit('self-test: Flirt chapter 32 trailing note was not removed, or the prose was cut')
    ch32_expanded = ' '.join((u.get('expanded_url') or '') for u in (ch32_rec.get('entities_urls') or []))
    if 'patreon.com' not in ch32_expanded or '/status/' not in ch32_expanded:
        sys.exit('self-test: Flirt chapter 32 did not keep both trailing link entities')
    if "location.replace('flirt/' + h);" not in home_hash_script(d['series']):
        sys.exit('self-test: home hash script lost Flirt')

    sentinel = 'SENTINEL_BODY_MUST_NOT_BE_STORED'
    quote_body = 'QUOTED_BODY_MUST_NOT_BE_ATTACHED'
    secret_body = 'SECRET BODY MUST NOT BE STORED'
    secret_preview = 'SECRET PREVIEW MUST NOT BE STORED'

    def year_post(pid, created, note, text=None, refs=None, edits=None, article=False):
        post = {
            'id': str(pid),
            'author_id': '1531338334852681729',
            'created_at': created,
            'text': text if text is not None else note[:120],
            'note_tweet': {'text': note},
            'edit_history_post_ids': [str(x) for x in (edits or [pid])],
        }
        if refs:
            post['referenced_tweets'] = refs
        if article:
            post['article'] = {
                'title': 'Not an article chapter',
                'plain_text': secret_body,
                'preview_text': secret_preview,
            }
        return (post, {})

    ch1 = ("#Malfoid #HarryPotter #Fanfiction\n\nYear 4\n\n---\n\n" + sentinel)
    note_only = (
        "#Malfoid\n\n" + ("author note " * 30) + "\n---\n\nYear 4\n\nChapter 19\n\n---\n\n" + sentinel
    )
    if YEAR_HEADING_RE.search(note_only[:280]) is not None:
        sys.exit('self-test: truncated text was enough for a long author note')
    if year_heading({'text': note_only[:280], 'note_tweet': {'text': note_only}}) != (4, 19, 'Year 4, Chapter 19'):
        sys.exit('self-test: note_tweet Year/Chapter heading was not read')
    if letter_heading({'text': ch1})[0]:
        sys.exit('self-test: a Flirt heading matched Letters')
    routed = guess_series(d, {'text': ch1, 'note_tweet': {'text': ch1}})
    if not routed or routed.get('id') != 'flirt':
        sys.exit('self-test: a Year heading was not routed to Flirt')
    if year_heading({'text': 'Letters to my cousin - Part 3\n\nDear cousin'})[0] is not None:
        sys.exit('self-test: a Letters heading matched Flirt')
    implied = year_heading({'note_tweet': {'text': ch1}})
    if implied != (4, 1, 'Year 4, Chapter 1'):
        sys.exit('self-test: Year with no Chapter line was not chapter 1 (%s)' % (implied,))
    tight = year_heading({'text': '#Malfoid\n\nYear 4\nChapter 14\n---\n' + sentinel})
    if tight != (4, 14, 'Year 4, Chapter 14'):
        sys.exit('self-test: a missing blank line before the rule did not match (%s)' % (tight,))
    noted = year_heading({'text': "#Malfoid\n\nHappy Halloween! Please enjoy.\n---\n\nYear 4\n\nChapter 15\n\n---\n" + sentinel})
    if noted != (4, 15, 'Year 4, Chapter 15'):
        sys.exit('self-test: an author note was used as the Flirt title (%s)' % (noted,))
    if year_heading({'text': '#Malfoid\n\nJust a one-shot.'})[0] is not None:
        sys.exit('self-test: a bare #Malfoid post matched a chapter')

    fresh_year = {
        'id': 'flirt-trial',
        'title': 'Flirt',
        'kind': 'embed',
        'ingest': 'year',
        'author': {'username': 'DodgerWing', 'id': '1531338334852681729', 'name': 'DodgerWing'},
        'arcs': [],
        'chapters': [],
        'skipped': {},
    }
    # created_at and id order disagree with chapter order. Year 5 is the earliest.
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_years(fresh_year, [
            year_post('50', '2025-01-01T00:00:00.000Z',
                      '#Malfoid\n\nYear 5\n\nChapter 1\n\n---\n\n' + sentinel),
            year_post('300', '2026-01-01T00:00:00.000Z',
                      '#Malfoid\n\nYear 4\n\nChapter 10\n\n---\n\n' + sentinel),
            year_post('100', '2026-06-01T00:00:00.000Z',
                      '#Malfoid\n\nYear 4\n\nChapter 2\n\n---\n\n' + sentinel,
                      refs=[{'type': 'quoted', 'id': '500'}]),
            year_post('500', '2026-12-01T00:00:00.000Z', ch1),
            year_post('900', '2026-12-02T00:00:00.000Z',
                      '#Malfoid\n\nYear 4\nChapter 4.5\n---\n' + sentinel),
            year_post('77', '2026-11-05T00:00:00.000Z', note_only, text=note_only[:280]),
            year_post('14', '2026-10-29T00:00:00.000Z',
                      '#Malfoid\n\nYear 4\nChapter 14\n---\n' + sentinel),
            year_post('15', '2026-10-31T00:00:00.000Z',
                      '#Malfoid\n\nHappy Halloween! Please enjoy.\n---\n\nYear 4\n\nChapter 15\n\n---\n' + sentinel),
            year_post('23', '2026-11-12T00:00:00.000Z',
                      '#Malfoid\n\nMore is on my Patreon.\n---\n\nYear 4\n\nChapter 23\n\n---\n' + sentinel,
                      article=True),
            year_post('701', '2026-08-01T00:00:00.000Z',
                      '#Malfoid\n\nYear 4\n\nChapter 7\n\n---\n' + sentinel,
                      edits=['701', '702', '703']),
            year_post('40', '2026-07-01T00:00:00.000Z',
                      '#Malfoid\n\nChapter 40 of Flirt is up on Patreon.'),
            year_post('41', '2026-07-02T00:00:00.000Z',
                      '#Malfoid\n\nDelinquent Harry kept walking.'),
            year_post('42', '2026-07-03T00:00:00.000Z',
                      '#Malfoid\n\nKissing Booth, a one-shot.'),
            year_post('43', '2026-07-04T00:00:00.000Z',
                      '#Malfoid\n\nSorry, no chapter today.'),
            year_post('44', '2026-07-05T00:00:00.000Z', '#Malfoid'),
            year_post('45', '2026-07-06T00:00:00.000Z',
                      '#Malfoid\n\nA thought.\n\n' + quote_body,
                      refs=[{'type': 'quoted', 'id': '500'}]),
        ])
    got_year = [(ch.get('arc'), ch.get('chapter'), ch.get('post_ids')) for ch in fresh_year['chapters']]
    expect_year = [
        ('year-4', 1, ['500']),
        ('year-4', 2, ['100']),
        ('year-4', 4.5, ['900']),
        ('year-4', 7, ['703']),
        ('year-4', 10, ['300']),
        ('year-4', 14, ['14']),
        ('year-4', 15, ['15']),
        ('year-4', 19, ['77']),
        ('year-4', 23, ['23']),
        ('year-5', 1, ['50']),
    ]
    # 4.5 is stored as the string from stored_chapter when it contains a dot.
    expect_year[2] = ('year-4', '4.5', ['900'])
    if got_year != expect_year:
        sys.exit('self-test: Year chapters were not placed by chapter number (%s)' % (got_year,))
    if [a['id'] for a in fresh_year['arcs']] != ['year-4', 'year-5']:
        sys.exit('self-test: Year arcs were not ordered by year')
    ch15 = chapter_by_post(fresh_year, '15')
    if not ch15 or ch15.get('title') != 'Year 4, Chapter 15':
        sys.exit('self-test: an author note became the chapter title')
    if ch15.get('text') or sentinel in json.dumps(fresh_year) or quote_body in json.dumps(fresh_year):
        sys.exit('self-test: a Flirt body or quote was stored')
    if secret_body in json.dumps(fresh_year) or secret_preview in json.dumps(fresh_year):
        sys.exit('self-test: an article body was stored on a Year chapter')
    ch2 = chapter_by_post(fresh_year, '100')
    if not ch2 or ch2.get('post_ids') != ['100']:
        sys.exit('self-test: quoting the previous chapter dropped the post or attached the quote')
    if chapter_by_post(fresh_year, '40') or chapter_by_post(fresh_year, '41') or chapter_by_post(fresh_year, '42'):
        sys.exit('self-test: a non-chapter #Malfoid post was ingested')
    if chapter_by_post(fresh_year, '43') or chapter_by_post(fresh_year, '44') or chapter_by_post(fresh_year, '45'):
        sys.exit('self-test: a scheduling post, bare tag, or quote-only post was ingested')
    skipped_why = fresh_year.get('skipped') or {}
    if skipped_why.get('40') != 'Patreon announcement, not a chapter':
        sys.exit('self-test: a Patreon Flirt announcement was not skipped')
    if skipped_why.get('41') != 'not a Flirt chapter':
        sys.exit('self-test: Delinquent Harry was not skipped')
    if skipped_why.get('42') != 'not a Year/Chapter' or skipped_why.get('44') != 'not a Year/Chapter':
        sys.exit('self-test: a non-chapter #Malfoid post was not skipped')
    if skipped_why.get('43') != 'scheduling or apology post, not a chapter':
        sys.exit('self-test: a scheduling post was not skipped')
    if skipped_why.get('45') != 'quote post (not a Year/Chapter)':
        sys.exit('self-test: a quote that is not a chapter was treated as a chapter')
    if '701' not in skipped_why or '702' not in skipped_why:
        sys.exit('self-test: earlier edits were not skipped')
    if chapter_by_post(fresh_year, '703') is None:
        sys.exit('self-test: the latest edit id was not stored')
    _nav, trial_html, _shown = listing_html(fresh_year)
    if sentinel in trial_html or quote_body in trial_html or '<blockquote' not in trial_html:
        sys.exit('self-test: the Year listing copied a body or skipped the embed')
    if 'needs_review' in json.dumps(fresh_year['chapters']):
        sys.exit('self-test: a first Year placement was held for review')
    if os.path.exists(os.path.join(ROOT, 'flirt-trial', 'letters.json')):
        sys.exit('self-test: the embed placement trial wrote a sidecar')
    plug = (
        '#Malfoid #HarryPotter\n\n'
        'Happy Halloween! Please enjoy.\n---\n\n'
        'Year 4\n\nChapter 2\n\n---\n\n'
        + sentinel + '\n\n'
        '---\n\n'
        'https://t.co/AAAAAAAAAA\n'
        'Check it out on my Patreon and join if you want more of this! Thank you!'
    )
    plug_post = {
        'id': '2',
        'text': plug[:120],
        'note_tweet': {
            'text': plug,
            'entities': {'urls': [{
                'url': 'https://t.co/AAAAAAAAAA',
                'expanded_url': 'https://www.patreon.com/AndrewJTalon/posts/example',
            }]},
        },
        'edit_history_post_ids': ['2'],
    }
    plug_rec = build_year_record(fresh_year, plug_post, {}, 4, 2)
    plug_body = clean_flirt_extract(
        letter_body(plug_rec['text'], plug_rec['body_offset']), plug_rec['entities_urls'])
    if plug_body != sentinel or '#Malfoid' in plug_body or 'Halloween' in plug_body:
        sys.exit('self-test: Flirt extract kept a heading, hashtag, or author note')
    if 'patreon' in plug_body.lower() or 't.co' in plug_body or '---' in plug_body:
        sys.exit('self-test: Flirt extract cleaning left an end note')
    glued = clean_flirt_extract(
        'The last sentence stays.\n\nhttps://t.co/BBBBBBBBBB https://t.co/CCCCCCCCCC',
        [
            {'url': 'https://t.co/BBBBBBBBBB', 'expanded_url': 'https://x.com/DodgerWing/status/1'},
            {'url': 'https://t.co/CCCCCCCCCC', 'expanded_url': 'https://www.patreon.com/x'},
        ])
    if glued != 'The last sentence stays.':
        sys.exit('self-test: a trailing link glued to the last sentence was not removed')
    kept = 'One scene.\n\n---\n\nThe next scene.'
    if clean_flirt_extract(kept, []) != kept:
        sys.exit('self-test: an internal scene break was removed')
    whole = 'The whole chapter stays.\n\nThe last line stays.'
    if clean_flirt_extract(whole, []) != whole:
        sys.exit('self-test: a chapter with no end note was truncated')
    if sentinel in json.dumps(plug_rec.get('heading')):
        sys.exit('self-test: the Flirt heading caption included the chapter')

    if json.dumps(love.get('chapters'), sort_keys=True) != love_chapters:
        sys.exit('self-test: Love at Second Sight chapters changed')
    if json.dumps(letters.get('chapters'), sort_keys=True) != letters_chapters:
        sys.exit('self-test: Letters to My Cousin chapters changed')
    if json.dumps(auron_saved.get('chapters'), sort_keys=True) != auron_chapters:
        sys.exit('self-test: Aurondarklord chapters changed')
    if json.dumps(comedy_saved.get('chapters'), sort_keys=True) != comedy_chapters_snap:
        sys.exit('self-test: CatholicComedy chapters changed')
    if json.dumps(battle_saved.get('chapters'), sort_keys=True) != battle_chapters_snap:
        sys.exit('self-test: BoringBattlecry chapters changed')

    battle = battle_saved
    if battle.get('ingest') != 'prefix' or battle.get('kind') != 'article':
        sys.exit('self-test: BoringBattlecry series is not an article prefix series')
    if str((battle.get('author') or {}).get('id')) != '1565617877180375042':
        sys.exit('self-test: BoringBattlecry author id mismatch')
    if (battle.get('author') or {}).get('username') != 'BoringBattlecry':
        sys.exit('self-test: BoringBattlecry username mismatch')
    if battle.get('source_query') != 'from:BoringBattlecry -is:retweet':
        sys.exit('self-test: BoringBattlecry source_query mismatch')
    if battle.get('include_in_preview_alt') is False:
        sys.exit('self-test: BoringBattlecry is missing from the preview alt')
    if battle.get('hide_from_home') is not True:
        sys.exit('self-test: BoringBattlecry is not flagged hide_from_home')
    if battle.get('redirect_url') != 'https://www.wattpad.com/story/421474145-potters-weasleys-in-the-malfoidverse':
        sys.exit('self-test: BoringBattlecry does not redirect to Wattpad')
    if redirect_link_text(battle) != 'Continue to %s on Wattpad' % battle['title']:
        sys.exit('self-test: BoringBattlecry redirect label is wrong')
    if 'Royal Road' in redirect_link_text(battle):
        sys.exit('self-test: BoringBattlecry redirect names Royal Road')
    if battle.get('non_fic_article_titles') not in ([], None):
        sys.exit('self-test: BoringBattlecry non_fic_article_titles is not empty')
    if battle.get('newest_post_id') != '2130492262106751458':
        sys.exit('self-test: BoringBattlecry newest_post_id is not the newest post')
    battle_rows = battle.get('chapters') or []
    if len(battle_rows) != 23:
        sys.exit('self-test: expected 23 BoringBattlecry articles, got %d' % len(battle_rows))
    battle_expect = [
        ('Missed Opportunity', '2115502100440617297', '2115492698559741952', 'Missed Opportunity'),
        ('Properly', '2116213114936971646', '2116211264095461376', 'Properly'),
        ('Part 1.5 of "Properly"', '2119857310864494647', '2119856821686947840', 'Properly'),
        ('I will be home by six', '2117473350230376565', '2117465677837582336', 'I will be home by six'),
        ('Yearning is a two way street', '2119147300907819163', '2119146624408776704', 'Yearning is a two way street'),
        ('Unfinished Story -- Before you go', '2121908440469504186', '2121907442120265728', 'Unfinished Story'),
        ('Stay a while, part 1', '2122675249569247718', '2122672680893558784', 'Stay a while'),
        ('Stay a while, part 2', '2122675490070671545', '2122673064181657600', 'Stay a while'),
        ('The long way home', '2123151509945045032', '2123148194372546560', 'The long way home'),
        ('Settling in, part 1', '2124385906031222895', '2124383382507331584', 'Settling in'),
        ('Settling in, part 2', '2124386015397707789', '2124383624988426240', 'Settling in'),
        ('Settling in, part 3', '2124386095810965624', '2124383827061514240', 'Settling in'),
        ('An Average Sunday -- Part 1: Breakfast and the Burrow', '2126576964949483944', '2126574416553291776', 'An Average Sunday'),
        ('An Average Sunday -- Part 2: The Great Conspiracy', '2126672315224097058', '2126671880237002752', 'An Average Sunday'),
        ('An Average Sunday - Part 3: Lily and Her Three Gentlemen', '2126772572503093704', '2126772237017444353', 'An Average Sunday'),
        ('An Average Sunday - Part 4: Seven Gowns and a Few Secrets', '2126963559171035466', '2126962705097441280', 'An Average Sunday'),
        ('An Average Sunday - Part V: Recalculating', '2127069085049467032', '2127068370046492672', 'An Average Sunday'),
        ('An Average Sunday - Part VI: Home at last', '2127333144386802099', '2127332678626107392', 'An Average Sunday'),
        ('An Ordinary Sunday - Epilogue', '2127341490556780637', '2127340797745909760', 'An Average Sunday'),
        ("In Merlin's Name", '2128321373676154992', '2128320085815144448', "In Merlin's Name"),
    ]
    live_expect = battle_expect + [
        ('Bloody Wednesday', '2129297795303481384', '2129295309238841344', 'Bloody Wednesday'),
        ('Full Circle, Part One', '2130491982908686601', '2130479758857076736', 'Full Circle'),
        ('Full Circle, Part Two', '2130492262106751458', '2130484237971156992', 'Full Circle'),
    ]
    arc_title = {a.get('id'): a.get('title') for a in battle.get('arcs') or []}
    got_battle = [
        (ch.get('title'), (ch.get('post_ids') or [None])[0], ch.get('article_id'),
         arc_title.get(ch.get('arc')))
        for ch in battle_rows]
    if got_battle != live_expect:
        sys.exit('self-test: BoringBattlecry reading order or sections are wrong')
    section_counts = []
    for arc in battle.get('arcs') or []:
        n = sum(1 for ch in battle_rows if ch.get('arc') == arc.get('id'))
        if n:
            section_counts.append((arc.get('title'), n))
    expect_sections = [
        ('Missed Opportunity', 1), ('Properly', 2), ('I will be home by six', 1),
        ('Yearning is a two way street', 1), ('Unfinished Story', 1), ('Stay a while', 2),
        ('The long way home', 1), ('Settling in', 3), ('An Average Sunday', 7),
        ("In Merlin's Name", 1), ('Bloody Wednesday', 1), ('Full Circle', 2),
    ]
    if section_counts != expect_sections:
        sys.exit('self-test: BoringBattlecry sections are %s' % (section_counts,))
    if any(ch.get('needs_review') or ch.get('arc') == 'new' or ch.get('text') for ch in battle_rows):
        sys.exit('self-test: a BoringBattlecry article was held for review or stored a body')
    battle_blob = json.dumps(battle)
    if 'plain_text' in battle_blob or 'preview_text' in battle_blob:
        sys.exit('self-test: BoringBattlecry stored an article body field')
    for ch in battle_rows:
        if ch.get('kind') == 'embed' or not ch.get('article_url') or not ch.get('cover_url'):
            sys.exit('self-test: a BoringBattlecry card is missing its article link or cover')
        if ch.get('article_title') != ch.get('title'):
            sys.exit('self-test: a BoringBattlecry display title is not the official title')
    for rec in (battle.get('posts_cache') or {}).values():
        if rec.get('text') or 'plain_text' in rec or 'preview_text' in rec:
            sys.exit('self-test: BoringBattlecry cache stored a post body')
    rendered_battle = series_arcs(battle)
    if any(a.get('id') == 'new' or 'not yet placed' in (a.get('title') or '').lower() for a in rendered_battle):
        sys.exit('self-test: BoringBattlecry still has a holding arc')
    _nav, battle_html, battle_shown = listing_html(battle)
    if battle_shown != 23:
        sys.exit('self-test: BoringBattlecry page did not render 23 articles')
    for banned in ('blockquote', 'widgets.js', 'twitter-tweet', 'tw-pending', 'not yet placed'):
        if banned.lower() in battle_html.lower():
            sys.exit('self-test: BoringBattlecry page contains %s' % banned)
    if battle_html.count('Read the article on X') != 23 or battle_html.count('Announcement post') != 23:
        sys.exit('self-test: BoringBattlecry cards are missing article or announcement links')
    sunday_at = battle_html.find('An Average Sunday - Part VI: Home at last')
    epilogue_at = battle_html.find('An Ordinary Sunday - Epilogue')
    merlin_at = battle_html.find('In Merlin')
    if sunday_at < 0 or epilogue_at < sunday_at or merlin_at < epilogue_at:
        sys.exit('self-test: the epilogue is not in An Average Sunday before In Merlin\'s Name')
    if 'id="boringbattlecrys-malfoid-stories-stay-a-while"' not in battle_html:
        sys.exit('self-test: Stay a while is not its own section')
    if 'id="boringbattlecrys-malfoid-stories-settling-in"' not in battle_html:
        sys.exit('self-test: Settling in is not its own section')
    if 'id="boringbattlecrys-malfoid-stories-unfinished-story"' not in battle_html:
        sys.exit('self-test: Unfinished Story is not its own section')
    if 'id="boringbattlecrys-malfoid-stories-bloody-wednesday"' not in battle_html:
        sys.exit('self-test: Bloody Wednesday is not its own section')
    if battle_html.find('Bloody Wednesday') < battle_html.find("In Merlin"):
        sys.exit('self-test: Bloody Wednesday is not after In Merlin\'s Name')
    if 'id="boringbattlecrys-malfoid-stories-full-circle"' not in battle_html:
        sys.exit('self-test: Full Circle is not its own section')
    part_one = battle_html.find('Full Circle, Part One')
    part_two = battle_html.find('Full Circle, Part Two')
    bloody = battle_html.find('>Bloody Wednesday<')
    if bloody < 0 or part_one < bloody or part_two < part_one:
        sys.exit('self-test: Full Circle is not after Bloody Wednesday, Part One then Part Two')
    if 'boringbattlecrys-malfoid-stories/' not in home_hash_script(d['series']):
        sys.exit('self-test: home hash script lost BoringBattlecry')
    for title, name in (
        ('Missed Opportunity', 'Missed Opportunity'),
        ('Part 1.5 of "Properly"', 'Properly'),
        ('Unfinished Story -- Before you go', 'Unfinished Story'),
        ('Stay a while, part 2', 'Stay a while'),
        ('An Average Sunday - Part V: Recalculating', 'An Average Sunday'),
        ('An Ordinary Sunday - Epilogue', 'An Average Sunday'),
        ('An Ordinary Sunday — Part VII: Later', 'An Average Sunday'),
        ('Part 2 of "Properly"', 'Properly'),
        ("In Merlin's Name", "In Merlin's Name"),
        ('A Brand New Tale', 'A Brand New Tale'),
        ('Full Circle, Part One', 'Full Circle'),
        ('Full Circle, Part Two', 'Full Circle'),
    ):
        if prefix_story_name(title) != name:
            sys.exit('self-test: story prefix of %r was %r' % (title, prefix_story_name(title)))

    fresh_prefix = {
        'id': 'boringbattlecry-trial',
        'title': "BoringBattlecry's Malfoid Stories",
        'kind': 'article',
        'ingest': 'prefix',
        'author': {'username': 'BoringBattlecry', 'id': '1565617877180375042', 'name': 'Boring Battlecry'},
        'non_fic_article_titles': [],
        'arcs': [],
        'chapters': [],
        'skipped': {},
    }
    secret_body = 'SECRET BODY MUST NOT BE STORED'
    secret_preview = 'SECRET PREVIEW MUST NOT BE STORED'
    announce = 'ANNOUNCEMENT_CAPTION_MUST_NOT_BE_STORED'

    def prefix_row(pid, aid, title, created, article=True, repost=False):
        post = {
            'id': pid,
            'author_id': '1565617877180375042',
            'created_at': created,
            'text': announce + ' ' + secret_body,
        }
        if repost:
            post['referenced_tweets'] = [{'type': 'retweeted', 'id': '1'}]
        if article and not repost:
            post['article'] = {
                'title': title,
                'plain_text': secret_body,
                'preview_text': secret_preview,
                'cover_media': {'url': 'https://pbs.twimg.com/media/%s.jpg' % pid},
            }
            post['entities'] = {'urls': [{
                'expanded_url': 'https://x.com/i/article/%s' % aid}]}
        elif not article:
            post['note_tweet'] = {'text': secret_body}
        return (post, {})

    scrambled = [
        prefix_row('2128321373676154992', '2128320085815144448', "In Merlin's Name", '2026-12-03T02:52:12.000Z'),
        prefix_row('2119857310864494647', '2119856821686947840', 'Part 1.5 of "Properly"', '2026-11-09T18:19:02.000Z'),
        prefix_row('2127341490556780637', '2127340797745909760', 'An Ordinary Sunday - Epilogue', '2026-11-30T09:58:30.000Z'),
        prefix_row('2115502100440617297', '2115492698559741952', 'Missed Opportunity', '2026-10-28T17:52:59.000Z'),
        prefix_row('2122675490070671545', '2122673064181657600', 'Stay a while, part 2', '2026-11-17T12:57:28.000Z'),
        prefix_row('2121908440469504186', '2121907442120265728', 'Unfinished Story -- Before you go', '2026-11-15T10:09:30.000Z'),
        prefix_row('2116213114936971646', '2116211264095461376', 'Properly', '2026-10-30T16:58:18.000Z'),
        prefix_row('2124386095810965624', '2124383827061514240', 'Settling in, part 3', '2026-11-22T06:14:49.000Z'),
        prefix_row('2126576964949483944', '2126574416553291776', 'An Average Sunday -- Part 1: Breakfast and the Burrow', '2026-11-28T07:20:32.000Z'),
        prefix_row('2127333144386802099', '2127332678626107392', 'An Average Sunday - Part VI: Home at last', '2026-11-30T09:25:20.000Z'),
        prefix_row('2117473350230376565', '2117465677837582336', 'I will be home by six', '2026-11-03T04:26:02.000Z'),
        prefix_row('2124385906031222895', '2124383382507331584', 'Settling in, part 1', '2026-11-22T06:14:03.000Z'),
        prefix_row('2123151509945045032', '2123148194372546560', 'The long way home', '2026-11-18T20:29:00.000Z'),
        prefix_row('2127069085049467032', '2127068370046492672', 'An Average Sunday - Part V: Recalculating', '2026-11-29T15:56:03.000Z'),
        prefix_row('2119147300907819163', '2119146624408776704', 'Yearning is a two way street', '2026-11-07T19:17:43.000Z'),
        prefix_row('2122675249569247718', '2122672680893558784', 'Stay a while, part 1', '2026-11-17T12:56:31.000Z'),
        prefix_row('2126772572503093704', '2126772237017444353', 'An Average Sunday - Part 3: Lily and Her Three Gentlemen', '2026-11-28T20:17:49.000Z'),
        prefix_row('2124386015397707789', '2124383624988426240', 'Settling in, part 2', '2026-11-22T06:14:29.000Z'),
        prefix_row('2126963559171035466', '2126962705097441280', 'An Average Sunday - Part 4: Seven Gowns and a Few Secrets', '2026-11-29T08:56:44.000Z'),
        prefix_row('2126672315224097058', '2126671880237002752', 'An Average Sunday -- Part 2: The Great Conspiracy', '2026-11-28T13:39:26.000Z'),
        prefix_row('2115105982346915903', '0', 'Yearning is a two way street', '2026-10-27T15:38:57.000Z', article=False),
        prefix_row('2123303028216234264', '0', '', '2026-11-19T06:31:05.000Z', article=False, repost=True),
    ]
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_prefix(fresh_prefix, scrambled)
    fresh_arc_title = {a.get('id'): a.get('title') for a in fresh_prefix.get('arcs') or []}
    fresh_got = [
        (ch.get('title'), (ch.get('post_ids') or [None])[0], ch.get('article_id'),
         fresh_arc_title.get(ch.get('arc')))
        for ch in fresh_prefix['chapters']]
    if fresh_got != battle_expect:
        sys.exit('self-test: a scrambled BoringBattlecry ingest did not rebuild the ten sections')
    if chapter_by_post(fresh_prefix, '2115105982346915903') or chapter_by_post(fresh_prefix, '2123303028216234264'):
        sys.exit('self-test: a non-article was ingested for BoringBattlecry')
    if fresh_prefix.get('skipped', {}).get('2115105982346915903') != 'not an X Article':
        sys.exit('self-test: a note_tweet was not skipped as not an X Article')
    if fresh_prefix.get('skipped', {}).get('2123303028216234264') != 'repost':
        sys.exit('self-test: a repost was not skipped')
    fresh_blob = json.dumps(fresh_prefix)
    if secret_body in fresh_blob or secret_preview in fresh_blob or announce in fresh_blob or 'plain_text' in fresh_blob:
        sys.exit('self-test: an article body or announcement was stored for BoringBattlecry')
    if any(ch.get('arc') == 'new' or ch.get('needs_review') for ch in fresh_prefix['chapters']):
        sys.exit('self-test: a new BoringBattlecry article was segregated for review')
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_prefix(fresh_prefix, [
            prefix_row('3001', '4001', 'Stay a while, part 3', '2026-12-04T00:00:00.000Z'),
            prefix_row('3002', '4002', 'An Ordinary Sunday - Part VII: Later', '2026-12-04T01:00:00.000Z'),
            prefix_row('3003', '4003', 'Part 2 of "Properly"', '2026-12-04T02:00:00.000Z'),
            prefix_row('3004', '4004', 'Unfinished Story -- The next day', '2026-12-04T03:00:00.000Z'),
            prefix_row('3005', '4005', 'Settling in, part 4', '2026-12-04T04:00:00.000Z'),
            prefix_row('3006', '4006', 'A Brand New Tale', '2026-12-04T05:00:00.000Z'),
            prefix_row('3007', '4007', '', '2026-12-04T06:00:00.000Z', article=False),
        ])
    def prefix_arc(pid):
        ch = chapter_by_post(fresh_prefix, pid)
        if not ch:
            return None
        return fresh_arc_title_of(ch.get('arc'))
    def fresh_arc_title_of(arc_id):
        for a in fresh_prefix.get('arcs') or []:
            if a.get('id') == arc_id:
                return a.get('title')
        return None
    if prefix_arc('3001') != 'Stay a while' or prefix_arc('3005') != 'Settling in':
        sys.exit('self-test: a sequel part did not stay in its own section')
    if prefix_arc('3002') != 'An Average Sunday':
        sys.exit('self-test: a later Ordinary Sunday part left An Average Sunday')
    if prefix_arc('3003') != 'Properly':
        sys.exit('self-test: Part N of "Properly" did not join Properly')
    if prefix_arc('3004') != 'Unfinished Story':
        sys.exit('self-test: an Unfinished Story sequel was merged into Stay a while')
    if prefix_arc('3006') != 'A Brand New Tale':
        sys.exit('self-test: an unmatched title did not start its own section')
    if fresh_prefix['arcs'][-1].get('title') != 'A Brand New Tale':
        sys.exit('self-test: a new story section was not added at the end')
    if chapter_by_post(fresh_prefix, '3007') is not None:
        sys.exit('self-test: a later non-article was ingested')
    if any(ch.get('arc') == 'new' or ch.get('needs_review') for ch in fresh_prefix['chapters']):
        sys.exit('self-test: a future BoringBattlecry article was segregated for review')
    stay = [ch.get('title') for ch in fresh_prefix['chapters'] if fresh_arc_title_of(ch.get('arc')) == 'Stay a while']
    if stay != ['Stay a while, part 1', 'Stay a while, part 2', 'Stay a while, part 3']:
        sys.exit('self-test: Stay a while did not keep its own parts in order')
    sunday = [ch.get('title') for ch in fresh_prefix['chapters'] if fresh_arc_title_of(ch.get('arc')) == 'An Average Sunday']
    if sunday[-1] != 'An Ordinary Sunday - Part VII: Later' or 'An Ordinary Sunday - Epilogue' not in sunday:
        sys.exit('self-test: the epilogue was not kept with An Average Sunday')
    if 'needs_review' in buf.getvalue() or 'arc "new"' in buf.getvalue():
        sys.exit('self-test: prefix placement still reports a holding arc')
    _nav, prefix_html, _shown = listing_html(fresh_prefix)
    for banned in ('blockquote', 'widgets.js', 'twitter-tweet', 'tw-pending', secret_body):
        if banned in prefix_html:
            sys.exit('self-test: prefix listing embeds a post or copies a body')

    if json.dumps(love.get('chapters'), sort_keys=True) != love_chapters:
        sys.exit('self-test: Love at Second Sight chapters changed')
    if json.dumps(letters.get('chapters'), sort_keys=True) != letters_chapters:
        sys.exit('self-test: Letters to My Cousin chapters changed')
    if json.dumps(auron_saved.get('chapters'), sort_keys=True) != auron_chapters:
        sys.exit('self-test: Aurondarklord chapters changed')
    if json.dumps(comedy_saved.get('chapters'), sort_keys=True) != comedy_chapters_snap:
        sys.exit('self-test: CatholicComedy chapters changed')
    if json.dumps(flirt_saved.get('chapters'), sort_keys=True) != flirt_chapters_snap:
        sys.exit('self-test: Flirt chapters changed')
    if json.dumps(battle_saved.get('chapters'), sort_keys=True) != battle_chapters_snap:
        sys.exit('self-test: BoringBattlecry chapters changed')

    love_fresh = {
        'id': 'love-review-trial',
        'kind': 'article',
        'ingest': 'article',
        'arcs': [{'id': 'book1', 'title': 'Book 1'}, {'id': 'book2', 'title': 'Book 2'}],
        'chapters': [{
            'arc': 'book1', 'chapter': 1, 'post_ids': ['1'],
            'title': 'Chapter 1', 'summary': 'old', 'text': 'old',
        }],
        'skipped': {},
    }
    long_reply = 'This reply continues the chapter. ' * 12
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_articles(love_fresh, [
            ({
                'id': '8001',
                'created_at': '2026-12-04T00:00:00.000Z',
                'text': 'Chapter 16 is up.',
                'article': {'rest_id': '8101', 'title': 'Love at Second Sight Chapter 16'},
            }, {}),
            ({
                'id': '8002',
                'created_at': '2026-12-04T01:00:00.000Z',
                'text': long_reply,
                'referenced_tweets': [{'type': 'replied_to', 'id': '1'}],
            }, {}),
        ])
    if any(ch.get('needs_review') for ch in love_fresh['chapters']) or 'needs_review' in buf.getvalue():
        sys.exit('self-test: a new Love at Second Sight chapter was marked needs_review')
    if chapter_by_post(love_fresh, '8001') is None or chapter_by_post(love_fresh, '8002') is None:
        sys.exit('self-test: a new Love at Second Sight chapter was not inserted')

    short_fresh = {
        'id': 'short-review-trial',
        'kind': 'embed',
        'ingest': 'short',
        'arcs': [{'id': 'new', 'title': 'New'}],
        'chapters': [],
        'skipped': {},
    }
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_shorts(short_fresh, [({
            'id': '8003',
            'created_at': '2026-12-04T00:00:00.000Z',
            'text': 'A Malfoid short.',
            'attachments': {'media_keys': ['m']},
        }, {})])
    if not short_fresh['chapters'] or short_fresh['chapters'][0].get('needs_review') or 'needs_review' in buf.getvalue():
        sys.exit('self-test: a new short was marked needs_review')

    letter_fresh = {
        'id': 'letter-review-trial',
        'kind': 'embed',
        'ingest': 'letter',
        'arcs': [{'id': 'parts', 'title': 'Parts'}],
        'chapters': [{
            'arc': 'parts', 'part': '1', 'post_ids': ['7001'],
            'date': '2026-12-01', 'title': 'Part 1', 'summary': 'Posted 2026-12-01.',
        }],
        'skipped': {},
    }
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_letters(letter_fresh, [
            ({
                'id': '8004',
                'created_at': '2026-12-04T00:00:00.000Z',
                'text': 'Letters to my cousin - Part 2\n\nDear cousin',
                'edit_history_post_ids': ['8004'],
            }, {}),
            ({
                'id': '8005',
                'created_at': '2026-12-04T01:00:00.000Z',
                'text': 'Letters to my cousin - Part 1\n\nDear cousin, edited',
                'edit_history_post_ids': ['7001', '8005'],
            }, {}),
        ])
    if any(ch.get('needs_review') for ch in letter_fresh['chapters']) or 'needs_review' in buf.getvalue():
        sys.exit('self-test: a new or edited Letters part was marked needs_review')
    if chapter_by_post(letter_fresh, '8004') is None or chapter_by_post(letter_fresh, '8005') is None:
        sys.exit('self-test: a new Letters part was not inserted, or a later edit did not replace the post id')

    wedding_note = 'The Muggle at the Wedding - Part 1\n\nThe Daily Prophet'
    if letter_heading({'note_tweet': {'text': wedding_note}}, letters) != ('1', 'The Muggle at the Wedding - Part 1'):
        sys.exit('self-test: The Muggle at the Wedding heading was not recognized')
    if letter_heading({'text': 'the muggle at the wedding: part 4.5\n\nBody'}, letters)[0] != '4.5':
        sys.exit('self-test: a decimal wedding part was not recognized')
    if letter_heading({'note_tweet': {'text': 'Muggle at the Wedding  - Part 4\n\n"Mistress!"'}}, letters) != (
            '4', 'Muggle at the Wedding - Part 4'):
        sys.exit('self-test: a wedding part that drops The was not recognized')
    if letter_heading({'text': 'Part 3\n\nDear cousin'}, letters)[0]:
        sys.exit('self-test: a bare Part N matched a subsection')
    sub_series = {
        'id': 'letter-sub-trial',
        'kind': 'embed',
        'ingest': 'letter',
        'author': {'username': 'jardiniernormie', 'id': '1', 'name': 'jardiniernormie'},
        'arcs': [{'id': 'parts', 'title': 'Parts'}],
        'subsections': letters['subsections'],
        'chapters': [{
            'arc': 'parts', 'part': '23', 'post_ids': ['9001'],
            'date': '2026-12-05', 'title': 'Part 23', 'summary': 'Posted 2026-12-05.',
        }],
        'skipped': {},
    }
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_letters(sub_series, [
            ({
                'id': '9101',
                'created_at': '2026-12-05T17:09:09.000Z',
                'author_id': '1',
                'text': 'The Muggle at the Wedding - Part 1',
                'note_tweet': {'text': wedding_note + '\n\n' + ('story ' * 40)},
                'edit_history_post_ids': ['9101'],
            }, {}),
            ({
                'id': '9102',
                'created_at': '2026-12-06T00:00:00.000Z',
                'author_id': '1',
                'text': 'short',
                'note_tweet': {'text': 'The Muggle at the Wedding: Part 2\n\nMore of the prophet.'},
                'edit_history_post_ids': ['9102'],
            }, {}),
            ({
                'id': '9103',
                'created_at': '2026-12-06T01:00:00.000Z',
                'author_id': '1',
                'text': 'THIS SERIES IS PART OF A BIGGER STORY',
                'referenced_tweets': [{'type': 'replied_to', 'id': '9101'}],
            }, {}),
            ({
                'id': '9104',
                'created_at': '2026-12-06T02:00:00.000Z',
                'author_id': '1',
                'text': 'THIS IS THE END OF THIS SERIES',
                'referenced_tweets': [{'type': 'replied_to', 'id': '9102'}],
            }, {}),
            ({
                'id': '9105',
                'created_at': '2026-12-06T03:00:00.000Z',
                'author_id': '1',
                'text': 'Continued',
                'referenced_tweets': [{'type': 'replied_to', 'id': '9101'}],
            }, {}),
            ({
                'id': '9106',
                'created_at': '2026-12-06T04:00:00.000Z',
                'author_id': '1',
                'text': 'Previous letter',
                'referenced_tweets': [{'type': 'replied_to', 'id': '9001'}],
            }, {}),
            ({
                'id': '9107',
                'created_at': '2026-12-06T05:00:00.000Z',
                'author_id': '1',
                'text': 'Letters to my cousin - Part 24\n\nDear cousin',
                'note_tweet': {'text': 'Letters to my cousin - Part 24\n\nDear cousin, one more.'},
                'edit_history_post_ids': ['9107'],
            }, {}),
            ({
                'id': '9108',
                'created_at': '2026-12-06T06:00:00.000Z',
                'author_id': '1',
                'text': 'Part 3\n\nnot a heading',
                'note_tweet': {'text': 'Part 3\n\nnot a heading'},
            }, {}),
        ])
    got_sub = [(ch.get('subsection'), str(ch.get('part')), ch.get('post_ids'), ch.get('needs_review'))
               for ch in sub_series['chapters']]
    expect_sub = [
        (None, '23', ['9001'], None),
        (None, '24', ['9107'], None),
        ('muggle-at-the-wedding', '1', ['9101'], None),
        ('muggle-at-the-wedding', '2', ['9102'], None),
    ]
    if got_sub != expect_sub:
        sys.exit('self-test: subsection parts were not ordered (%s)' % (got_sub,))
    if 'needs_review' in buf.getvalue():
        sys.exit('self-test: a subsection ingest reported needs_review')
    sub_slugs = [slug for _ch, _label, slug in ordered_entries(sub_series)]
    if sub_slugs != ['part-23', 'part-24', 'muggle-at-the-wedding/part-1', 'muggle-at-the-wedding/part-2']:
        sys.exit('self-test: subsection slugs are %s' % (sub_slugs,))
    sub_keys = [progress_key(sub_series, ch) for ch in sub_series['chapters']]
    if sub_keys != ['p23', 'p24', 'muggle-at-the-wedding-p1', 'muggle-at-the-wedding-p2']:
        sys.exit('self-test: subsection progress ids are %s' % (sub_keys,))
    for pid in ('9103', '9104', '9105', '9106', '9108'):
        if chapter_by_post(sub_series, pid):
            sys.exit('self-test: a pointer or bare part became a chapter (%s)' % pid)
    if sub_series.get('skipped', {}).get('9103') != 'reply' or sub_series.get('skipped', {}).get('9105') != 'reply':
        sys.exit('self-test: a series pointer reply was not skipped')
    promote = {
        'id': 'letter-promote-trial',
        'kind': 'extracted',
        'ingest': 'letter',
        'author': {'username': 'jardiniernormie', 'id': '1', 'name': 'jardiniernormie'},
        'arcs': [{'id': 'parts', 'title': 'Parts'}],
        'subsections': letters['subsections'],
        'chapters': [{
            'arc': 'parts', 'part': '3', 'post_ids': ['9101'],
            'date': '2026-12-08', 'title': 'Part 3', 'summary': 'Posted 2026-12-08.',
            'subsection': 'muggle-at-the-wedding',
        }],
        'skipped': {
            '9109': 'not a series part',
            '9110': 'reply',
        },
    }
    try:
        buf = io.StringIO()
        with redirect_stdout(buf):
            ingest_letters(promote, [
                ({
                    'id': '9109',
                    'created_at': '2026-12-08T13:43:43.000Z',
                    'author_id': '1',
                    'text': 'Muggle at the Wedding  - Part 4',
                    'note_tweet': {'text': 'Muggle at the Wedding  - Part 4\n\n"Mistress!"'},
                    'edit_history_post_ids': ['9109'],
                }, {}),
                ({
                    'id': '9110',
                    'created_at': '2026-12-08T13:44:46.000Z',
                    'author_id': '1',
                    'text': 'Previous Part:',
                    'referenced_tweets': [
                        {'type': 'replied_to', 'id': '9109'},
                        {'type': 'quoted', 'id': '9101'},
                    ],
                    'edit_history_post_ids': ['9110'],
                }, {}),
            ])
        promoted = find_part(promote, '4', promote['subsections'][1])
        if not promoted or promoted.get('post_ids') != ['9109'] or promoted.get('needs_review'):
            sys.exit('self-test: a skipped wedding part was not promoted (%s)' % promoted)
        if promote.get('skipped', {}).get('9109'):
            sys.exit('self-test: promoted part stayed in skipped')
        if any(ch.get('part') == '3' and ch.get('post_ids') != ['9101'] for ch in promote['chapters']):
            sys.exit('self-test: promoting part 4 duplicated part 3')
        stored = load_sidecar(promote).get('9110') or {}
        if stored.get('text') != 'Previous Part:' or stored.get('quoted_post_id') != '9101':
            sys.exit('self-test: the Previous Part reply did not land in the sidecar')
        if 'needs_review' in buf.getvalue():
            sys.exit('self-test: promoting a skipped part reported needs_review')
    finally:
        trial_dir = os.path.join(ROOT, 'letter-promote-trial')
        if os.path.isdir(trial_dir):
            shutil.rmtree(trial_dir)
    if find_part(sub_series, '1') is not None:
        sys.exit('self-test: wedding Part 1 was treated as a Letters part')
    wedding = find_part(sub_series, '1', sub_series['subsections'][1])
    if not wedding or wedding.get('post_ids') != ['9101']:
        sys.exit('self-test: wedding Part 1 was not found in its subsection')

    year_fresh = {
        'id': 'year-review-trial',
        'kind': 'embed',
        'ingest': 'year',
        'arcs': [{'id': 'year-4', 'title': 'Year 4'}],
        'chapters': [{
            'arc': 'year-4', 'chapter': 1, 'post_ids': ['7101'],
            'date': '2026-12-01', 'title': 'Year 4, Chapter 1', 'summary': 'Posted 2026-12-01.',
        }],
        'skipped': {},
    }
    buf = io.StringIO()
    with redirect_stdout(buf):
        ingest_years(year_fresh, [
            year_post('7102', '2026-12-04T00:00:00.000Z',
                      '#Malfoid\n\nYear 4\n\nChapter 1\n\n---\n\n' + sentinel,
                      edits=['7101', '7102']),
            year_post('7103', '2026-12-04T01:00:00.000Z',
                      '#Malfoid\n\nYear 4\n\nChapter 3\n\n---\n\n' + sentinel),
        ])
    if any(ch.get('needs_review') for ch in year_fresh['chapters']) or 'needs_review' in buf.getvalue():
        sys.exit('self-test: a new or edited Year chapter was marked needs_review')
    if chapter_by_post(year_fresh, '7102') is None or chapter_by_post(year_fresh, '7103') is None:
        sys.exit('self-test: a Year chapter edit or insert was dropped')

    fic_edit = {
        'id': 'fic-review-trial',
        'kind': 'mixed',
        'ingest': 'fic',
        'arcs': [{'id': 'tale', 'title': 'A Tale'}],
        'chapters': [{
            'arc': 'tale', 'kind': 'article', 'post_ids': ['7201'],
            'title': 'A Tale: Part 1', 'article_title': 'A Tale: Part 1',
        }],
        'skipped': {},
        'non_fic_article_titles': [],
    }
    fic_post, fic_media = fic_row('7202', '7302', 'A Tale: Part 1')
    fic_post['edit_history_post_ids'] = ['7201', '7202']
    fic_edit['chapters'] = [{
        'arc': 'tale', 'kind': 'article', 'post_ids': ['7201'],
        'title': 'A Tale: Part 1', 'article_title': 'A Tale: Part 1',
    }]
    fic_edit['skipped'] = {}
    with redirect_stdout(io.StringIO()):
        ingest_fics(fic_edit, [(fic_post, fic_media)])
    edited = chapter_by_post(fic_edit, '7202')
    if edited is None or edited.get('needs_review') or edited.get('post_ids') != ['7202']:
        sys.exit('self-test: a later fic edit was marked needs_review or did not replace the post id')

    comic = next((s for s in d['series'] if s['id'] == 'harrydraconias-malfoid-comics'), None)
    if comic is None:
        sys.exit('self-test: HarryDraconia comics series is missing')
    if comic.get('kind') != 'comic' or comic.get('ingest') != 'comic' or comic.get('section') != 'comics':
        sys.exit('self-test: comics series kind, ingest, or section is wrong')
    if (comic.get('author') or {}).get('id') != '2114290059490844672':
        sys.exit('self-test: comics author id is wrong')
    if (comic.get('author') or {}).get('username') != 'HarryDraconia':
        sys.exit('self-test: comics author handle is wrong')
    if comic.get('newest_post_id') != '2133662605386330495':
        sys.exit('self-test: comics newest_post_id is wrong')
    if comic.get('source_query') != 'from:HarryDraconia -is:retweet':
        sys.exit('self-test: comics source_query is wrong')
    if comic.get('include_in_preview_alt') is not False:
        sys.exit('self-test: comics series would change the frozen home preview alt')
    if any(ch.get('text') or ch.get('needs_review') or ch.get('arc') == 'new' for ch in comic['chapters']):
        sys.exit('self-test: a comic page stores a body, needs review, or sits in the holding arc')
    if len(comic['chapters']) != 41:
        sys.exit('self-test: comics page count is %d' % len(comic['chapters']))
    comic_side = load_sidecar(comic)
    comic_images = []
    for rec in comic_side.values():
        if rec.get('text'):
            sys.exit('self-test: comic sidecar stores a post body')
        comic_images.extend(rec.get('media') or [])
    if len(comic_images) != 398:
        sys.exit('self-test: comic panel count is %d' % len(comic_images))
    comic_ordered = ordered_entries(comic)
    comic_slugs = [slug for _ch, _label, slug in comic_ordered]
    if (comic_slugs[0] != 'year-1/part-1' or 'year-4/part-2' not in comic_slugs
            or 'year-7/part-1' not in comic_slugs or 'year-7/part-2' not in comic_slugs
            or comic_slugs[-1] != 'year-7/chapter-22'):
        sys.exit('self-test: comic page paths are %s' % (comic_slugs,))
    if comic_slugs.index('year-7/part-2') > comic_slugs.index('year-7/chapter-1'):
        sys.exit('self-test: Year 7 parts are not listed before Year 7 chapters')
    home_html = open(INDEX, encoding='utf-8').read()
    if 'id="comics"' not in home_html or '>Comics</h2>' not in home_html:
        sys.exit('self-test: home page has no Comics section')
    if 'href="harrydraconias-malfoid-comics/"' not in home_html or 'HarryDraconia' not in home_html:
        sys.exit('self-test: home page does not list the comics series')
    if 'id="stories"' not in home_html or 'href="love-at-second-sight/"' not in home_html:
        sys.exit('self-test: home page lost the stories section')
    comic_index = os.path.join(ROOT, 'harrydraconias-malfoid-comics', 'index.html')
    if not os.path.isfile(comic_index):
        sys.exit('self-test: comics series page is missing; run --build')
    _nav, comic_listing, _comic_shown = listing_html(comic)
    comic_toc = open(comic_index, encoding='utf-8').read()
    for banned in ('blockquote', 'widgets.js', 'twitter-tweet', 'tw-pending', '<div class="letter">', '<div class="comic">'):
        if banned in comic_listing:
            sys.exit('self-test: comics contents listing contains %s' % banned)
    if comic_listing not in comic_toc:
        sys.exit('self-test: comics contents page is stale; run --build')
    if 'platform.twitter.com/widgets.js' in comic_toc or '<blockquote' in comic_toc or '<div class="letter">' in comic_toc:
        sys.exit('self-test: comics contents page embeds a post or carries prose')
    if ('href="year-1/part-1/"' not in comic_toc or 'href="year-7/chapter-17/"' not in comic_toc
            or 'href="year-7/chapter-16/"' not in comic_toc
            or 'href="year-7/chapter-15/"' not in comic_toc
            or 'href="year-7/chapter-14/"' not in comic_toc
            or 'href="year-7/chapter-13/"' not in comic_toc
            or 'href="year-7/chapter-12/"' not in comic_toc
            or 'href="year-7/chapter-11/"' not in comic_toc
            or 'href="year-7/part-1/"' not in comic_toc or 'href="year-7/part-2/"' not in comic_toc):
        sys.exit('self-test: comics contents links are missing')
    def comic_page(slug):
        path = os.path.join(ROOT, 'harrydraconias-malfoid-comics', slug, 'index.html')
        if not os.path.isfile(path):
            sys.exit('self-test: missing comic page %s' % slug)
        return open(path, encoding='utf-8').read()
    year1 = comic_page('year-1/part-1')
    if year1.count('<img ') != 4:
        sys.exit('self-test: Year 1 does not show 4 panels')
    if 'https://x.com/HarryDraconia/status/2125758455105372604' not in year1:
        sys.exit('self-test: Year 1 does not link to the original post')
    if 'Art by Draconia Malfoid (@HarryDraconia)' not in year1:
        sys.exit('self-test: Year 1 panels are not credited')
    if '<div class="letter">' in year1:
        sys.exit('self-test: Year 1 copies prose')
    for ch, _label, slug in comic_ordered:
        page = comic_page(slug)
        assert_credit_embed(page, comic, ch.get('post_ids') or [], 'harrydraconias-malfoid-comics/%s' % slug)
        if 'tw-pending' in page:
            sys.exit('self-test: comic page %s lazy-loads the credit embed' % slug)
    year4 = comic_page('year-4/part-1')
    if year4.count('<img ') != 20:
        sys.exit('self-test: Year 4 part 1 does not show 20 panels')
    prior = comic_page('year-7/chapter-5')
    if prior.count('<img ') != 6 or '2128702275472306529' not in prior or 'Professor Slughorn' not in prior:
        sys.exit('self-test: Year 7 chapter 5 page is wrong')
    chapter8 = comic_page('year-7/chapter-8')
    if chapter8.count('<img ') != 3 or '2129260655135895960' not in chapter8:
        sys.exit('self-test: Year 7 chapter 8 page is wrong')
    chapter11 = comic_page('year-7/chapter-11')
    if chapter11.count('<img ') != 7 or '2129621820542251195' not in chapter11 or 'In his presence' not in chapter11:
        sys.exit('self-test: Year 7 chapter 11 page is wrong')
    chapter14 = comic_page('year-7/chapter-14')
    if chapter14.count('<img ') != 2 or '2130788146031796243' not in chapter14:
        sys.exit('self-test: Year 7 chapter 14 page is wrong')
    if 'At first glance, they&#x27;d seemed quaint enough.' not in chapter14:
        sys.exit('self-test: Year 7 chapter 14 title is missing')
    chapter15 = comic_page('year-7/chapter-15')
    if (chapter15.count('<img ') != 5 or '2131130496427933772' not in chapter15
            or 'It was a chair.' not in chapter15):
        sys.exit('self-test: Year 7 chapter 15 page is wrong')
    chapter16 = comic_page('year-7/chapter-16')
    if (chapter16.count('<img ') != 5 or '2131420431370399976' not in chapter16
            or 'I could see it in Draconia&#x27;s eyes.' not in chapter16):
        sys.exit('self-test: Year 7 chapter 16 page is wrong')
    chapter17 = comic_page('year-7/chapter-17')
    if chapter17.count('<img ') != 2 or '2131809613582405714' not in chapter17:
        sys.exit('self-test: Year 7 chapter 17 page is wrong')
    if 'I saw it in his eyes.' not in chapter17:
        sys.exit('self-test: Year 7 chapter 17 title is missing')
    chapter18 = comic_page('year-7/chapter-18')
    if chapter18.count('<img ') != 5 or '2132483280934949030' not in chapter18:
        sys.exit('self-test: Year 7 chapter 18 page is wrong')
    if 'For an instant, I thought Aunt Petunia might say something.' not in chapter18:
        sys.exit('self-test: Year 7 chapter 18 title is missing')
    chapter19 = comic_page('year-7/chapter-19')
    if chapter19.count('<img ') != 5 or '2132849331224895647' not in chapter19:
        sys.exit('self-test: Year 7 chapter 19 page is wrong')
    if 'The offer was again put at Potter&#x27;s feet.' not in chapter19:
        sys.exit('self-test: Year 7 chapter 19 title is missing')
    chapter20 = comic_page('year-7/chapter-20')
    if chapter20.count('<img ') != 1 or '2132995126834135075' not in chapter20:
        sys.exit('self-test: Year 7 chapter 20 page is wrong')
    if 'It was simply inevitable.' not in chapter20:
        sys.exit('self-test: Year 7 chapter 20 title is missing')
    chapter21 = comic_page('year-7/chapter-21')
    if chapter21.count('<img ') != 6 or '2133263525212496035' not in chapter21:
        sys.exit('self-test: Year 7 chapter 21 page is wrong')
    if 'A Malfoid traitor&#x27;s conspiracy to capture a Death Eater.' not in chapter21:
        sys.exit('self-test: Year 7 chapter 21 title is missing')
    latest = comic_page('year-7/chapter-22')
    if latest.count('<img ') != 5 or '2133662605386330495' not in latest:
        sys.exit('self-test: the newest Year 7 chapter page is wrong')
    if 'Crabbe and Goyle ambushed Draconia.' not in latest:
        sys.exit('self-test: the newest chapter title is missing')
    if '<div class="letter">' in latest:
        sys.exit('self-test: the newest comic page copies prose')
    if 'needs_review' in latest or 'not yet placed' in latest.lower():
        sys.exit('self-test: the newest comic page is marked for review or held aside')
    part1 = comic_page('year-7/part-1')
    if part1.count('<img ') != 20 or '2129667276593045831' not in part1:
        sys.exit('self-test: Year 7 part 1 page is wrong')
    if 'needs_review' in part1 or 'not yet placed' in part1.lower():
        sys.exit('self-test: Year 7 part 1 is marked for review or held aside')
    if 'href="../../year-6/part-9/"' not in part1 or 'href="../../year-7/part-2/"' not in part1:
        sys.exit('self-test: Year 7 part 1 is not between Year 6 part 9 and Year 7 part 2')
    part2 = comic_page('year-7/part-2')
    if part2.count('<img ') != 18 or '2129668779106025621' not in part2:
        sys.exit('self-test: Year 7 part 2 page is wrong')
    if 'needs_review' in part2 or 'not yet placed' in part2.lower():
        sys.exit('self-test: Year 7 part 2 is marked for review or held aside')
    if 'href="../../year-7/part-1/"' not in part2 or 'href="../../year-7/chapter-1/"' not in part2:
        sys.exit('self-test: Year 7 part 2 does not continue into Year 7 chapter 1')
    pace = next((s for s in d['series'] if s['id'] == 'dapacemdomines-malfoid-comics'), None)
    if pace is None:
        sys.exit('self-test: DaPacemDomine comics series is missing')
    if pace.get('kind') != 'comic' or pace.get('ingest') != 'comic' or pace.get('section') != 'comics':
        sys.exit('self-test: DaPacemDomine comics kind, ingest, or section is wrong')
    if (pace.get('author') or {}).get('id') != '1011144343673921536':
        sys.exit('self-test: DaPacemDomine author id is wrong')
    if (pace.get('author') or {}).get('username') != 'da_pacem':
        sys.exit('self-test: DaPacemDomine author handle is wrong')
    if pace.get('title') != "DaPacemDomine's Malfoid Comics":
        sys.exit('self-test: DaPacemDomine home card title is wrong')
    if pace.get('newest_post_id') != '2134044154829455748':
        sys.exit('self-test: DaPacemDomine newest_post_id is wrong')
    if pace.get('source_query') != 'from:da_pacem -is:retweet':
        sys.exit('self-test: DaPacemDomine source_query is wrong')
    if pace.get('include_in_preview_alt') is not False:
        sys.exit('self-test: DaPacemDomine comics would change the frozen home preview alt')
    headings = pace.get('part_headings') or []
    if headings != [{'arc': 'deathly-hallows', 'name': 'Deathly Hallows'}]:
        sys.exit('self-test: Deathly Hallows part heading is wrong')
    if any(ch.get('text') or ch.get('needs_review') or ch.get('arc') == 'new' for ch in pace['chapters']):
        sys.exit('self-test: a Deathly Hallows page stores a body, needs review, or sits in the holding arc')
    if len(pace['chapters']) != 38:
        sys.exit('self-test: Deathly Hallows part count is %d' % len(pace['chapters']))
    if [str(ch.get('part')) for ch in pace['chapters']] != [str(n) for n in range(1, 39)]:
        sys.exit('self-test: Deathly Hallows parts are out of order')
    if any(ch.get('arc') != 'deathly-hallows' or ch.get('title') != 'Deathly Hallows Part %s' % ch.get('part')
           for ch in pace['chapters']):
        sys.exit('self-test: a Deathly Hallows page is not in that section or is mistitled')
    if pace['chapters'][0].get('summary') != 'The very 1st Deathly Hallows post.':
        sys.exit('self-test: part 1 summary is not the post caption')
    if any(not (ch.get('summary') or '').startswith('The ') or 'Deathly Hallows post' not in ch.get('summary', '')
           for ch in pace['chapters']):
        sys.exit('self-test: a Deathly Hallows summary is not the post caption')
    for banned in ('comic', 'panel', 'strip', 'copied', 'copy', 'format', 'vendored'):
        blob = ((pace.get('blurb') or '') + ' ' + (pace.get('page_credit') or '')).lower()
        if banned in blob:
            sys.exit('self-test: Deathly Hallows description mentions %s' % banned)
    if pace['skipped'].get('2123861905957876181') != 'not part of the listed comics':
        sys.exit('self-test: the bonus illustration was not skipped')
    if ('2125963235715334552' not in pace.get('skipped', {})
            or '2127151248885551274' not in pace.get('skipped', {})
            or '2130365389486125439' not in pace.get('skipped', {})):
        sys.exit('self-test: superseded Deathly Hallows edits were not skipped')
    for dup in ('2125963235715334552', '2127151248885551274', '2123861905957876181', '2130365389486125439'):
        if any(dup in (ch.get('post_ids') or []) for ch in pace['chapters']):
            sys.exit('self-test: skipped post %s is listed as a part' % dup)
    pace_side = load_sidecar(pace)
    pace_images = []
    for rec in pace_side.values():
        if rec.get('text'):
            sys.exit('self-test: Deathly Hallows sidecar stores a post body')
        pace_images.extend(rec.get('media') or [])
    if len(pace_images) != 87:
        sys.exit('self-test: Deathly Hallows panel count is %d' % len(pace_images))
    pace_ordered = ordered_entries(pace)
    pace_slugs = [slug for _ch, _label, slug in pace_ordered]
    if pace_slugs[0] != 'deathly-hallows/part-1' or pace_slugs[-1] != 'deathly-hallows/part-38':
        sys.exit('self-test: Deathly Hallows page paths are %s .. %s' % (pace_slugs[0], pace_slugs[-1]))
    if len(pace_slugs) != 38 or len(set(pace_slugs)) != 38:
        sys.exit('self-test: Deathly Hallows page paths are not unique')
    harry_at = home_html.find('href="harrydraconias-malfoid-comics/"')
    pace_at = home_html.find('href="dapacemdomines-malfoid-comics/"')
    if harry_at < 0 or pace_at < harry_at:
        sys.exit('self-test: DaPacemDomine comics are not listed after HarryDraconia')
    if "DaPacemDomine&#x27;s Malfoid Comics" not in home_html and "DaPacemDomine's Malfoid Comics" not in home_html:
        sys.exit('self-test: home page does not name DaPacemDomine comics')
    pace_index = os.path.join(ROOT, 'dapacemdomines-malfoid-comics', 'index.html')
    if not os.path.isfile(pace_index):
        sys.exit('self-test: DaPacemDomine comics page is missing; run --build')
    pace_toc = open(pace_index, encoding='utf-8').read()
    if 'Deathly Hallows' not in pace_toc or 'href="deathly-hallows/part-1/"' not in pace_toc:
        sys.exit('self-test: Deathly Hallows section is missing from the contents')
    if 'href="deathly-hallows/part-26/"' not in pace_toc:
        sys.exit('self-test: Deathly Hallows part 26 is missing from the contents')
    if 'href="deathly-hallows/part-27/"' not in pace_toc:
        sys.exit('self-test: Deathly Hallows part 27 is missing from the contents')
    if 'href="deathly-hallows/part-28/"' not in pace_toc:
        sys.exit('self-test: Deathly Hallows part 28 is missing from the contents')
    if 'href="deathly-hallows/part-32/"' not in pace_toc:
        sys.exit('self-test: Deathly Hallows part 32 is missing from the contents')
    if 'href="deathly-hallows/part-33/"' not in pace_toc:
        sys.exit('self-test: Deathly Hallows part 33 is missing from the contents')
    if 'href="deathly-hallows/part-34/"' not in pace_toc:
        sys.exit('self-test: Deathly Hallows part 34 is missing from the contents')
    if 'href="deathly-hallows/part-35/"' not in pace_toc:
        sys.exit('self-test: Deathly Hallows part 35 is missing from the contents')
    for banned in ('platform.twitter.com/widgets.js', '<blockquote', 'tw-pending', '<div class="letter">', '<div class="comic">', 'not yet placed'):
        if banned in pace_toc:
            sys.exit('self-test: Deathly Hallows contents contain %s' % banned)
    def pace_page(slug):
        path = os.path.join(ROOT, 'dapacemdomines-malfoid-comics', slug, 'index.html')
        if not os.path.isfile(path):
            sys.exit('self-test: missing Deathly Hallows page %s' % slug)
        return open(path, encoding='utf-8').read()
    pace_counts = {
        'deathly-hallows/part-1': 4,
        'deathly-hallows/part-2': 1,
        'deathly-hallows/part-13': 4,
        'deathly-hallows/part-26': 3,
        'deathly-hallows/part-27': 1,
        'deathly-hallows/part-28': 1,
        'deathly-hallows/part-29': 2,
        'deathly-hallows/part-32': 2,
        'deathly-hallows/part-33': 1,
        'deathly-hallows/part-34': 2,
        'deathly-hallows/part-35': 4,
    }
    for slug, count in pace_counts.items():
        page = pace_page(slug)
        if page.count('<img ') != count:
            sys.exit('self-test: %s does not show %d panels' % (slug, count))
        if '<div class="letter">' in page or 'needs_review' in page or 'not yet placed' in page.lower():
            sys.exit('self-test: %s copies prose or is held aside' % slug)
    opening = pace_page('deathly-hallows/part-1')
    if 'https://x.com/da_pacem/status/2123136941143261634' not in opening:
        sys.exit('self-test: Deathly Hallows part 1 does not link to the original post')
    if '2122750355381580070' in opening:
        sys.exit('self-test: Deathly Hallows part 1 includes the quoted post')
    if 'Art by DaPacemDomine (@da_pacem)' not in opening:
        sys.exit('self-test: Deathly Hallows panels are not credited')
    if 'The very 1st Deathly Hallows post.' not in opening:
        sys.exit('self-test: Deathly Hallows part 1 does not show the caption')
    previous = pace_page('deathly-hallows/part-27')
    if '2130365453063315797' not in previous or 'Deathly Hallows Part 27' not in previous:
        sys.exit('self-test: Deathly Hallows part 27 page is wrong')
    if 'href="../../deathly-hallows/part-28/"' not in previous:
        sys.exit('self-test: Deathly Hallows part 27 does not continue to part 28')
    closing = pace_page('deathly-hallows/part-28')
    if (closing.count('<img ') != 1
            or '2130676519442026818' not in closing
            or '2130676519442026818-1.jpg' not in closing
            or 'Deathly Hallows Part 28' not in closing
            or 'The 28th Deathly Hallows post. 1 strip.' not in closing
            or '2130365453063315797' in closing
            or 'needs_review' in closing
            or '<div class="letter">' in closing):
        sys.exit('self-test: Deathly Hallows part 28 page is wrong')
    part32 = pace_page('deathly-hallows/part-32')
    if (part32.count('<img ') != 2
            or '2132125677407379729' not in part32
            or 'Deathly Hallows Part 32' not in part32
            or 'The 32nd Deathly Hallows post. 2 strips.' not in part32
            or 'href="../../deathly-hallows/part-33/"' not in part32):
        sys.exit('self-test: Deathly Hallows part 32 page is wrong')
    part33 = pace_page('deathly-hallows/part-33')
    if (part33.count('<img ') != 1
            or '2132535197426143633' not in part33
            or '2132535197426143633-1.jpg' not in part33
            or 'Deathly Hallows Part 33' not in part33
            or 'The 33rd Deathly Hallows post. 1 strip.' not in part33
            or 'href="../../deathly-hallows/part-34/"' not in part33
            or 'needs_review' in part33
            or 'not yet placed' in part33.lower()
            or '<div class="letter">' in part33):
        sys.exit('self-test: Deathly Hallows part 33 page is wrong')
    part34 = pace_page('deathly-hallows/part-34')
    if (part34.count('<img ') != 2
            or '2132872000213540915' not in part34
            or '2132872000213540915-1.jpg' not in part34
            or '2132872000213540915-2.jpg' not in part34
            or 'Deathly Hallows Part 34' not in part34
            or 'The 34th Deathly Hallows post. 2 strips.' not in part34
            or 'href="../../deathly-hallows/part-35/"' not in part34
            or '2132535197426143633' in part34
            or 'needs_review' in part34
            or 'not yet placed' in part34.lower()
            or '<div class="letter">' in part34):
        sys.exit('self-test: Deathly Hallows part 34 page is wrong')
    newest_pace = pace_page('deathly-hallows/part-35')
    if (newest_pace.count('<img ') != 4
            or '2133296759573213672' not in newest_pace
            or '2133296759573213672-1.jpg' not in newest_pace
            or '2133296759573213672-2.jpg' not in newest_pace
            or '2133296759573213672-3.jpg' not in newest_pace
            or '2133296759573213672-4.jpg' not in newest_pace
            or 'Deathly Hallows Part 35' not in newest_pace
            or 'The 35th Deathly Hallows post. 4 strips. (Escape from Malfoy Manor begins)' not in newest_pace
            or 'href="../../deathly-hallows/part-34/"' not in newest_pace
            or '2132872000213540915' in newest_pace
            or 'needs_review' in newest_pace
            or 'not yet placed' in newest_pace.lower()
            or '<div class="letter">' in newest_pace):
        sys.exit('self-test: Deathly Hallows part 35 page is wrong')
    for ch, _label, slug in pace_ordered:
        page = pace_page(slug)
        assert_credit_embed(page, pace, ch.get('post_ids') or [], 'dapacemdomines-malfoid-comics/%s' % slug)
        if 'tw-pending' in page:
            sys.exit('self-test: Deathly Hallows page %s lazy-loads the credit embed' % slug)
    _pace_text, pace_prog = embedded_progress(os.path.join(
        ROOT, 'dapacemdomines-malfoid-comics', 'deathly-hallows', 'part-1', 'index.html'))
    pace_ids = [c['id'] for c in pace_prog['chapters']]
    if (pace_prog.get('current') != 'deathly-hallowsp1'
            or pace_ids != ['deathly-hallowsp%d' % n for n in range(1, 39)]
            or any(c['where'] != 'page' for c in pace_prog['chapters'])):
        sys.exit('self-test: Deathly Hallows progress order is wrong')
    cliff = next((s for s in d['series'] if s['id'] == 'cliffcosmics-malfoid-comics'), None)
    if cliff is None:
        sys.exit('self-test: Cliff Cosmic comics series is missing')
    if cliff.get('kind') != 'comic' or cliff.get('ingest') != 'comic' or cliff.get('section') != 'comics':
        sys.exit('self-test: Cliff Cosmic comics kind, ingest, or section is wrong')
    if not cliff.get('snippets'):
        sys.exit('self-test: Cliff Cosmic comics are not snippet pages')
    if (cliff.get('author') or {}).get('id') != '1800248283430068224':
        sys.exit('self-test: Cliff Cosmic author id is wrong')
    if (cliff.get('author') or {}).get('username') != 'CliffC27812':
        sys.exit('self-test: Cliff Cosmic author handle is wrong')
    if cliff.get('title') != "Cliff Cosmic's Malfoid Comics":
        sys.exit('self-test: Cliff Cosmic home card title is wrong')
    if cliff.get('newest_post_id') != '2134032243316441099':
        sys.exit('self-test: Cliff Cosmic newest_post_id is wrong')
    if cliff.get('source_query') != 'from:CliffC27812 -is:retweet':
        sys.exit('self-test: Cliff Cosmic source_query is wrong')
    if cliff.get('include_in_preview_alt') is not False:
        sys.exit('self-test: Cliff Cosmic comics would change the frozen home preview alt')
    if any(ch.get('text') or ch.get('needs_review') or ch.get('arc') == 'new'
           or ch.get('part') is not None or ch.get('chapter') is not None
           for ch in cliff['chapters']):
        sys.exit('self-test: a Cliff page stores a body, needs review, is numbered, or sits in the holding arc')
    if len(cliff['chapters']) != 44:
        sys.exit('self-test: Cliff page count is %d' % len(cliff['chapters']))
    cliff_ids = [ch['post_ids'][0] for ch in cliff['chapters']]
    if cliff_ids != [
            '2127796753214882029', '2128236879749550555', '2128873018441216437',
            '2129017350104182813', '2129125822493855750', '2129404653360332839',
            '2129608498409562493', '2129734628428926994', '2130014473675325508',
            '2130173262495891792', '2130320798149931077', '2130468410266182093',
            '2130676446750449682', '2130896132935213560', '2131020274527269296',
            '2131100138223579566', '2131254392917774734', '2131400964070621631',
            '2131568629984759983', '2131767669598921067', '2131848137769939288',
            '2131924765850182061', '2132124029842817457', '2132202756027109887',
            '2132283783487643770', '2132353893506158939', '2132451986150977669',
            '2132509300421795894', '2132544696400728402', '2132585453211762805',
            '2132640995342946789', '2132692441392378031', '2132767409929163087',
            '2132813991995134292',             '2133004454219895022', '2133036629640228965',
            '2133215372723785884', '2133307315600392386',
            '2133367093857006035', '2133552018707132908',
            '2133674281741832356', '2133729336062837129',
            '2133950677638693167', '2134032243316441099']:
        sys.exit('self-test: Cliff pages are not oldest-first (%s)' % cliff_ids)
    if [ch.get('title') for ch in cliff['chapters']] != [
            'Is there anyobody at the school NOT shipping them?',
            'This timeline got weird',
            "So that's what Ginny's been up to",
            'My first comic',
            'One last comic for tonight',
            'For those unaware, this portrayal of Dudley is based on his characterization...',
            "There's no grand story to tell, I'm just making snippets of the inanse world...",
            'Seeing the kids off',
            'This takes place long before the video',
            "So that's Hermoine's been up to",
            'Untitled',
            'Brunch with the girls',
            'I found out recently that Hogwarts has a normal grading sytem up until the O.W.L.s',
            'The first date',
            'At least the book is selling',
            'All Hermoines are cute, no matter the universe',
            'Oh look',
            'Time for grandad to spend time with the kids',
            'Meant to post it like this',
            'Poor Ron',
            'No one must know',
            'In her defense it is a catchy tune',
            'Dishing out tough love',
            'Apparation is nasty',
            'No malfoid appears in this comic, but he does come into play very soon',
            'Welcome back Dr',
            'A cursed child',
            'The saga continues',
            'Some habits are genetic',
            'Wizard pta meetings',
            "Harry's turn",
            'James Albus Severus Lily Cassie Reubus Vela and Mira',
            'Loom at her getting into the spirit',
            'A nightmare, but for how long?',
            'The Sorting Hat Saga part 2 Harry just kind started phoning it in when it came to names after a while',
            'The sorting hat Saga Part 3 Will Draconia succeed?',
            'The sorting hat saga part 4',
            'The sorting hat saga part 5',
            'The Sorting Hat Saga part 6 (fin) Tune in tomorrow to see how she takes the news',
            'I think we can all agree James was a cute baby',
            'The man knows how to handle his woman',
            'Father/son bonding time',
            'She bounced back quick',
            'The future in-laws']:
        sys.exit('self-test: Cliff titles are not the captions')
    kids_row = next(ch for ch in cliff['chapters'] if ch['post_ids'][0] == '2129734628428926994')
    if kids_row.get('summary') != 'Seeing the kids off.':
        sys.exit('self-test: Seeing the kids off summary is not the caption')
    selling_row = next(ch for ch in cliff['chapters'] if ch['post_ids'][0] == '2131020274527269296')
    if selling_row.get('summary') != 'At least the book is selling.':
        sys.exit('self-test: At least the book is selling summary is not the caption')
    if cliff['chapters'][-1].get('summary') != 'The future in-laws':
        sys.exit('self-test: the newest Cliff summary is not the caption')
    for banned in ('comic', 'panel', 'strip', 'copied', 'copy', 'format', 'vendored', 'snippet'):
        blob = ((cliff.get('blurb') or '') + ' ' + (cliff.get('page_credit') or '')).lower()
        if banned in blob:
            sys.exit('self-test: Cliff description mentions %s' % banned)
    if cliff.get('skipped', {}).get('2129703055046430997') != 'character reference sheets':
        sys.exit('self-test: the character reference sheets were not skipped')
    if cliff.get('skipped', {}).get('2129319511811874821') != 'not a Malfoid comic':
        sys.exit('self-test: the film clip was not skipped')
    for skipped_id in ('2129703055046430997', '2129319511811874821'):
        if any(skipped_id in (ch.get('post_ids') or []) for ch in cliff['chapters']):
            sys.exit('self-test: skipped post %s is listed' % skipped_id)
    cliff_side = load_sidecar(cliff)
    cliff_media = []
    for rec in cliff_side.values():
        if rec.get('text'):
            sys.exit('self-test: Cliff sidecar stores a post body')
        cliff_media.extend(rec.get('media') or [])
    if len(cliff_side) != 44 or len(cliff_media) != 57:
        sys.exit('self-test: Cliff media count is %d posts, %d files' % (len(cliff_side), len(cliff_media)))
    if sum(1 for item in cliff_media if item.get('type') == 'video') != 2:
        sys.exit('self-test: Cliff video count is wrong')
    cliff_ordered = ordered_entries(cliff)
    cliff_slugs = [slug for _ch, _label, slug in cliff_ordered]
    if cliff_slugs[0] != 'is-there-anyobody-at-the-school-not-shipping-them' or cliff_slugs[-1] != 'the-future-in-laws':
        sys.exit('self-test: Cliff page paths are %s .. %s' % (cliff_slugs[0], cliff_slugs[-1]))
    if len(cliff_slugs) != 44 or len(set(cliff_slugs)) != 44:
        sys.exit('self-test: Cliff page paths are not unique')
    cliff_at = home_html.find('href="cliffcosmics-malfoid-comics/"')
    if cliff_at < 0 or cliff_at < pace_at:
        sys.exit('self-test: Cliff Cosmic comics are not listed after DaPacemDomine')
    if "Cliff Cosmic&#x27;s Malfoid Comics" not in home_html and "Cliff Cosmic's Malfoid Comics" not in home_html:
        sys.exit('self-test: home page does not name Cliff Cosmic comics')
    cliff_index = os.path.join(ROOT, 'cliffcosmics-malfoid-comics', 'index.html')
    if not os.path.isfile(cliff_index):
        sys.exit('self-test: Cliff comics page is missing; run --build')
    cliff_toc = open(cliff_index, encoding='utf-8').read()
    if 'href="seeing-the-kids-off/"' not in cliff_toc or 'href="my-first-comic/"' not in cliff_toc:
        sys.exit('self-test: Cliff contents links are missing')
    if 'href="this-takes-place-long-before-the-video/"' not in cliff_toc:
        sys.exit('self-test: Cliff contents links are missing')
    if 'href="so-that-s-hermoine-s-been-up-to/"' not in cliff_toc:
        sys.exit('self-test: Cliff contents links are missing')
    if 'href="untitled/"' not in cliff_toc:
        sys.exit('self-test: Untitled is missing from the contents')
    if 'href="i-found-out-recently-that-hogwarts-has-a-normal-grading-sytem-up-until-t/"' not in cliff_toc:
        sys.exit('self-test: the Hogwarts grading page is missing from the contents')
    if 'href="the-first-date/">The first date</a>' not in cliff_toc:
        sys.exit('self-test: The first date is missing from the contents')
    if 'href="at-least-the-book-is-selling/">At least the book is selling</a>' not in cliff_toc:
        sys.exit('self-test: At least the book is selling is missing from the contents')
    if 'href="a-cursed-child/">A cursed child</a>' not in cliff_toc:
        sys.exit('self-test: the newest Cliff page is missing from the contents')
    if 'href="meant-to-post-it-like-this/"' not in cliff_toc:
        sys.exit('self-test: Meant to post it like this is missing from the contents')
    if 'href="harry-s-turn/">Harry&#x27;s turn</a>' not in cliff_toc:
        sys.exit('self-test: Harry\'s turn is missing from the contents')
    if 'href="james-albus-severus-lily-cassie-reubus-vela-and-mira/">James Albus Severus Lily Cassie Reubus Vela and Mira</a>' not in cliff_toc:
        sys.exit('self-test: the family lineup is missing from the contents')
    if 'href="loom-at-her-getting-into-the-spirit/">Loom at her getting into the spirit</a>' not in cliff_toc:
        sys.exit('self-test: Loom at her getting into the spirit is missing from the contents')
    if 'href="a-nightmare-but-for-how-long/">A nightmare, but for how long?</a>' not in cliff_toc:
        sys.exit('self-test: A nightmare, but for how long? is missing from the contents')
    if 'href="the-sorting-hat-saga-part-6-fin-tune-in-tomorrow-to-see-how-she-takes-th/">The Sorting Hat Saga part 6 (fin) Tune in tomorrow to see how she takes the news</a>' not in cliff_toc:
        sys.exit('self-test: Sorting Hat Saga part 6 is missing from the contents')
    if 'href="i-think-we-can-all-agree-james-was-a-cute-baby/">I think we can all agree James was a cute baby</a>' not in cliff_toc:
        sys.exit('self-test: I think we can all agree James was a cute baby is missing from the contents')
    if 'href="the-man-knows-how-to-handle-his-woman/">The man knows how to handle his woman</a>' not in cliff_toc:
        sys.exit('self-test: The man knows how to handle his woman is missing from the contents')
    if 'href="father-son-bonding-time/">Father/son bonding time</a>' not in cliff_toc:
        sys.exit('self-test: Father/son bonding time is missing from the contents')
    if 'href="she-bounced-back-quick/">She bounced back quick</a>' not in cliff_toc:
        sys.exit('self-test: She bounced back quick is missing from the contents')
    if 'href="the-future-in-laws/">The future in-laws</a>' not in cliff_toc:
        sys.exit('self-test: The future in-laws is missing from the contents')
    if '<span class="n">' in cliff_toc:
        sys.exit('self-test: Cliff contents number the snippets')
    for banned in ('platform.twitter.com/widgets.js', '<blockquote', 'tw-pending', '<div class="letter">', '<div class="comic">', 'not yet placed'):
        if banned in cliff_toc:
            sys.exit('self-test: Cliff contents contain %s' % banned)

    def cliff_page(slug):
        path = os.path.join(ROOT, 'cliffcosmics-malfoid-comics', slug, 'index.html')
        if not os.path.isfile(path):
            sys.exit('self-test: missing Cliff page %s' % slug)
        return open(path, encoding='utf-8').read()

    kids = cliff_page('seeing-the-kids-off')
    if kids.count('<img ') != 1 or '2129734628428926994' not in kids:
        sys.exit('self-test: Seeing the kids off page is wrong')
    if 'https://x.com/CliffC27812/status/2129734628428926994' not in kids:
        sys.exit('self-test: Seeing the kids off does not link to the original post')
    if 'Art by Cliff Cosmic (@CliffC27812)' not in kids:
        sys.exit('self-test: Cliff panels are not credited')
    if '<div class="letter">' in kids or 'needs_review' in kids or 'not yet placed' in kids.lower():
        sys.exit('self-test: Seeing the kids off copies prose or is held aside')
    before = cliff_page('this-takes-place-long-before-the-video')
    if before.count('<img ') != 2 or '2130014473675325508' not in before:
        sys.exit('self-test: This takes place long before the video page is wrong')
    if 'https://x.com/CliffC27812/status/2130014473675325508' not in before:
        sys.exit('self-test: This takes place long before the video does not link to the original post')
    if '<div class="letter">' in before or 'needs_review' in before or 'not yet placed' in before.lower():
        sys.exit('self-test: This takes place long before the video copies prose or is held aside')
    hermoine = cliff_page('so-that-s-hermoine-s-been-up-to')
    if hermoine.count('<img ') != 1 or '2130173262495891792' not in hermoine:
        sys.exit('self-test: So that\'s Hermoine\'s been up to page is wrong')
    if 'https://x.com/CliffC27812/status/2130173262495891792' not in hermoine:
        sys.exit('self-test: So that\'s Hermoine\'s been up to does not link to the original post')
    if '<div class="letter">' in hermoine or 'needs_review' in hermoine or 'not yet placed' in hermoine.lower():
        sys.exit('self-test: So that\'s Hermoine\'s been up to copies prose or is held aside')
    untitled = cliff_page('untitled')
    if untitled.count('<img ') != 1 or '2130320798149931077' not in untitled:
        sys.exit('self-test: Untitled page is wrong')
    if 'https://x.com/CliffC27812/status/2130320798149931077' not in untitled:
        sys.exit('self-test: Untitled does not link to the original post')
    if 'media/2130320798149931077-1.jpg' not in untitled:
        sys.exit('self-test: the newest Cliff page is missing its panel')
    if '<h1>Untitled</h1>' not in untitled:
        sys.exit('self-test: the newest Cliff page is numbered or retitled')
    if '<div class="letter">' in untitled or 'needs_review' in untitled or 'not yet placed' in untitled.lower():
        sys.exit('self-test: Untitled copies prose or is held aside')
    if '<span class="n">' in untitled:
        sys.exit('self-test: the newest Cliff page is numbered')
    owls = cliff_page('i-found-out-recently-that-hogwarts-has-a-normal-grading-sytem-up-until-t')
    if (owls.count('<img ') != 3
            or '2130676446750449682-1.jpg' not in owls
            or '2130676446750449682-2.jpg' not in owls
            or '2130676446750449682-3.jpg' not in owls
            or '2130676446750449682' not in owls):
        sys.exit('self-test: the Hogwarts grading page is missing a panel')
    if '<h1>I found out recently that Hogwarts has a normal grading sytem up until the O.W.L.s</h1>' not in owls:
        sys.exit('self-test: the Hogwarts grading title was shortened')
    if 'https://x.com/CliffC27812/status/2130676446750449682' not in owls:
        sys.exit('self-test: the Hogwarts grading page does not link to the original post')
    if '<div class="letter">' in owls or 'needs_review' in owls or 'not yet placed' in owls.lower():
        sys.exit('self-test: the Hogwarts grading page copies prose or is held aside')
    if '<span class="n">' in owls:
        sys.exit('self-test: the Hogwarts grading page is numbered')
    if 'href="../the-first-date/"' not in owls:
        sys.exit('self-test: the Hogwarts grading page does not continue to The first date')
    date = cliff_page('the-first-date')
    if (date.count('<img ') != 4
            or '2130896132935213560-1.jpg' not in date
            or '2130896132935213560-2.jpg' not in date
            or '2130896132935213560-3.jpg' not in date
            or '2130896132935213560-4.jpg' not in date
            or '2130896132935213560' not in date):
        sys.exit('self-test: The first date is missing a panel')
    if '<h1>The first date</h1>' not in date:
        sys.exit('self-test: The first date title kept the trailing period or a hashtag')
    if 'https://x.com/CliffC27812/status/2130896132935213560' not in date:
        sys.exit('self-test: The first date does not link to the original post')
    if '<div class="letter">' in date or 'needs_review' in date or 'not yet placed' in date.lower():
        sys.exit('self-test: The first date copies prose or is held aside')
    if '<span class="n">' in date:
        sys.exit('self-test: The first date is numbered')
    if 'href="../at-least-the-book-is-selling/"' not in date:
        sys.exit('self-test: The first date does not continue to At least the book is selling')
    selling = cliff_page('at-least-the-book-is-selling')
    if (selling.count('<img ') != 1
            or '2131020274527269296-1.jpg' not in selling
            or '2131020274527269296' not in selling):
        sys.exit('self-test: At least the book is selling is missing its panel')
    if '<h1>At least the book is selling</h1>' not in selling:
        sys.exit('self-test: At least the book is selling kept a hashtag, a link, or the trailing period')
    if 'https://x.com/CliffC27812/status/2131020274527269296' not in selling:
        sys.exit('self-test: At least the book is selling does not link to the original post')
    if '<div class="letter">' in selling or 'needs_review' in selling or 'not yet placed' in selling.lower():
        sys.exit('self-test: At least the book is selling copies prose or is held aside')
    if '<span class="n">' in selling:
        sys.exit('self-test: At least the book is selling is numbered')
    if 'href="../all-hermoines-are-cute-no-matter-the-universe/"' not in selling:
        sys.exit('self-test: At least the book is selling does not continue to the next snippet')
    harry_turn = cliff_page('harry-s-turn')
    if (harry_turn.count('<img ') != 1
            or '2132640995342946789-1.jpg' not in harry_turn
            or '2132640995342946789' not in harry_turn):
        sys.exit('self-test: Harry\'s turn is missing its panel')
    if '<h1>Harry&#x27;s turn</h1>' not in harry_turn:
        sys.exit('self-test: Harry\'s turn kept the trailing period or a hashtag')
    if 'https://x.com/CliffC27812/status/2132640995342946789' not in harry_turn:
        sys.exit('self-test: Harry\'s turn does not link to the original post')
    if '<div class="letter">' in harry_turn or 'needs_review' in harry_turn or 'not yet placed' in harry_turn.lower():
        sys.exit('self-test: Harry\'s turn copies prose or is held aside')
    if '<span class="n">' in harry_turn:
        sys.exit('self-test: Harry\'s turn is numbered')
    if 'href="../wizard-pta-meetings/"' not in harry_turn:
        sys.exit('self-test: Harry\'s turn does not continue from Wizard pta meetings')
    lineup = cliff_page('james-albus-severus-lily-cassie-reubus-vela-and-mira')
    if (lineup.count('<img ') != 1
            or '2132692441392378031-1.jpg' not in lineup
            or '2132692441392378031' not in lineup):
        sys.exit('self-test: the family lineup is missing its panel')
    if '<h1>James Albus Severus Lily Cassie Reubus Vela and Mira</h1>' not in lineup:
        sys.exit('self-test: the family lineup title kept a hashtag or a link')
    if 'https://x.com/CliffC27812/status/2132692441392378031' not in lineup:
        sys.exit('self-test: the family lineup does not link to the original post')
    if '<div class="letter">' in lineup or 'needs_review' in lineup or 'not yet placed' in lineup.lower():
        sys.exit('self-test: the family lineup copies prose or is held aside')
    if '<span class="n">' in lineup:
        sys.exit('self-test: the family lineup is numbered')
    if 'href="../harry-s-turn/"' not in lineup or 'href="../loom-at-her-getting-into-the-spirit/"' not in lineup:
        sys.exit('self-test: the family lineup is not between Harry\'s turn and the next snippet')
    loom = cliff_page('loom-at-her-getting-into-the-spirit')
    if (loom.count('<img ') != 1
            or '2132767409929163087-1.jpg' not in loom
            or '2132767409929163087' not in loom):
        sys.exit('self-test: Loom at her getting into the spirit is missing its panel')
    if '<h1>Loom at her getting into the spirit</h1>' not in loom:
        sys.exit('self-test: Loom at her getting into the spirit kept the trailing period or a hashtag')
    if 'https://x.com/CliffC27812/status/2132767409929163087' not in loom:
        sys.exit('self-test: Loom at her getting into the spirit does not link to the original post')
    if '<div class="letter">' in loom or 'needs_review' in loom or 'not yet placed' in loom.lower():
        sys.exit('self-test: Loom at her getting into the spirit copies prose or is held aside')
    if '<span class="n">' in loom:
        sys.exit('self-test: Loom at her getting into the spirit is numbered')
    if 'href="../james-albus-severus-lily-cassie-reubus-vela-and-mira/"' not in loom:
        sys.exit('self-test: Loom at her getting into the spirit does not continue from the family lineup')
    if 'href="../a-nightmare-but-for-how-long/"' not in loom:
        sys.exit('self-test: Loom at her getting into the spirit does not continue to the next snippet')
    nightmare = cliff_page('a-nightmare-but-for-how-long')
    if (nightmare.count('<img ') != 1
            or '2132813991995134292-1.jpg' not in nightmare
            or '2132813991995134292' not in nightmare):
        sys.exit('self-test: A nightmare, but for how long? is missing its panel')
    if '<h1>A nightmare, but for how long?</h1>' not in nightmare:
        sys.exit('self-test: A nightmare, but for how long? kept a hashtag or a link')
    if 'https://x.com/CliffC27812/status/2132813991995134292' not in nightmare:
        sys.exit('self-test: A nightmare, but for how long? does not link to the original post')
    if '<div class="letter">' in nightmare or 'needs_review' in nightmare or 'not yet placed' in nightmare.lower():
        sys.exit('self-test: A nightmare, but for how long? copies prose or is held aside')
    if '<span class="n">' in nightmare:
        sys.exit('self-test: A nightmare, but for how long? is numbered')
    if 'href="../loom-at-her-getting-into-the-spirit/"' not in nightmare:
        sys.exit('self-test: A nightmare, but for how long? does not continue from Loom at her getting into the spirit')
    brunch = cliff_page('brunch-with-the-girls')
    if 'href="../i-found-out-recently-that-hogwarts-has-a-normal-grading-sytem-up-until-t/"' not in brunch:
        sys.exit('self-test: Brunch with the girls does not continue to the Hogwarts grading page')
    finale = cliff_page('the-sorting-hat-saga-part-6-fin-tune-in-tomorrow-to-see-how-she-takes-th')
    if (finale.count('<img ') != 1
            or '2133367093857006035-1.jpg' not in finale
            or '2133367093857006035' not in finale):
        sys.exit('self-test: Sorting Hat Saga part 6 is missing its panel')
    if '<h1>The Sorting Hat Saga part 6 (fin) Tune in tomorrow to see how she takes the news</h1>' not in finale:
        sys.exit('self-test: Sorting Hat Saga part 6 kept a hashtag, a link, or the trailing period')
    if 'https://x.com/CliffC27812/status/2133367093857006035' not in finale:
        sys.exit('self-test: Sorting Hat Saga part 6 does not link to the original post')
    if 'twitter.com/CliffC27812/status/2133367093857006035' not in finale:
        sys.exit('self-test: Sorting Hat Saga part 6 is missing the hidden embed')
    if '<div class="letter">' in finale or 'needs_review' in finale or 'not yet placed' in finale.lower():
        sys.exit('self-test: Sorting Hat Saga part 6 copies prose or is held aside')
    if '<span class="n">' in finale:
        sys.exit('self-test: Sorting Hat Saga part 6 is numbered')
    if 'href="../the-sorting-hat-saga-part-5/"' not in finale:
        sys.exit('self-test: Sorting Hat Saga part 6 does not follow part 5')
    if 't.co/' in finale:
        sys.exit('self-test: Sorting Hat Saga part 6 kept a t.co link')
    if 'href="../i-think-we-can-all-agree-james-was-a-cute-baby/"' not in finale:
        sys.exit('self-test: Sorting Hat Saga part 6 does not continue to the next snippet')
    part5 = cliff_page('the-sorting-hat-saga-part-5')
    if 'href="../the-sorting-hat-saga-part-6-fin-tune-in-tomorrow-to-see-how-she-takes-th/"' not in part5:
        sys.exit('self-test: Sorting Hat Saga part 5 does not continue to part 6')
    baby = cliff_page('i-think-we-can-all-agree-james-was-a-cute-baby')
    if (baby.count('<img ') != 1
            or '2133552018707132908-1.jpg' not in baby
            or '2133552018707132908' not in baby):
        sys.exit('self-test: I think we can all agree James was a cute baby is missing its panel')
    if '<h1>I think we can all agree James was a cute baby</h1>' not in baby:
        sys.exit('self-test: I think we can all agree James was a cute baby kept a hashtag, a link, or the trailing period')
    if 'https://x.com/CliffC27812/status/2133552018707132908' not in baby:
        sys.exit('self-test: I think we can all agree James was a cute baby does not link to the original post')
    if 'twitter.com/CliffC27812/status/2133552018707132908' not in baby:
        sys.exit('self-test: I think we can all agree James was a cute baby is missing the hidden embed')
    if '<div class="letter">' in baby or 'needs_review' in baby or 'not yet placed' in baby.lower():
        sys.exit('self-test: I think we can all agree James was a cute baby copies prose or is held aside')
    if '<span class="n">' in baby:
        sys.exit('self-test: I think we can all agree James was a cute baby is numbered')
    if 'href="../the-sorting-hat-saga-part-6-fin-tune-in-tomorrow-to-see-how-she-takes-th/"' not in baby:
        sys.exit('self-test: I think we can all agree James was a cute baby does not follow Sorting Hat Saga part 6')
    if 'href="../the-man-knows-how-to-handle-his-woman/"' not in baby:
        sys.exit('self-test: I think we can all agree James was a cute baby does not continue to the next snippet')
    if 't.co/' in baby:
        sys.exit('self-test: I think we can all agree James was a cute baby kept a t.co link')
    woman = cliff_page('the-man-knows-how-to-handle-his-woman')
    if (woman.count('<img ') != 1
            or '2133674281741832356-1.jpg' not in woman
            or '2133674281741832356' not in woman):
        sys.exit('self-test: The man knows how to handle his woman is missing its panel')
    if '<h1>The man knows how to handle his woman</h1>' not in woman:
        sys.exit('self-test: The man knows how to handle his woman kept a hashtag, a link, or the trailing period')
    if 'https://x.com/CliffC27812/status/2133674281741832356' not in woman:
        sys.exit('self-test: The man knows how to handle his woman does not link to the original post')
    if 'twitter.com/CliffC27812/status/2133674281741832356' not in woman:
        sys.exit('self-test: The man knows how to handle his woman is missing the hidden embed')
    if '<div class="letter">' in woman or 'needs_review' in woman or 'not yet placed' in woman.lower():
        sys.exit('self-test: The man knows how to handle his woman copies prose or is held aside')
    if '<span class="n">' in woman:
        sys.exit('self-test: The man knows how to handle his woman is numbered')
    if 'href="../i-think-we-can-all-agree-james-was-a-cute-baby/"' not in woman:
        sys.exit('self-test: The man knows how to handle his woman does not follow the previous snippet')
    if 'href="../father-son-bonding-time/"' not in woman:
        sys.exit('self-test: The man knows how to handle his woman does not continue to the next snippet')
    if 't.co/' in woman:
        sys.exit('self-test: The man knows how to handle his woman kept a t.co link')
    bonding = cliff_page('father-son-bonding-time')
    if (bonding.count('<img ') != 1
            or '2133729336062837129-1.jpg' not in bonding
            or '2133729336062837129' not in bonding):
        sys.exit('self-test: Father/son bonding time is missing its panel')
    if '<h1>Father/son bonding time</h1>' not in bonding:
        sys.exit('self-test: Father/son bonding time kept a hashtag, a link, or the trailing period')
    if 'Father/son bonding time. Draconia needs some time to deocompress.' not in bonding:
        sys.exit('self-test: Father/son bonding time does not show the caption')
    if 'https://x.com/CliffC27812/status/2133729336062837129' not in bonding:
        sys.exit('self-test: Father/son bonding time does not link to the original post')
    if 'twitter.com/CliffC27812/status/2133729336062837129' not in bonding:
        sys.exit('self-test: Father/son bonding time is missing the hidden embed')
    if '<div class="letter">' in bonding or 'needs_review' in bonding or 'not yet placed' in bonding.lower():
        sys.exit('self-test: Father/son bonding time copies prose or is held aside')
    if '<span class="n">' in bonding:
        sys.exit('self-test: Father/son bonding time is numbered')
    if 'href="../the-man-knows-how-to-handle-his-woman/"' not in bonding:
        sys.exit('self-test: Father/son bonding time does not follow the previous snippet')
    if 'href="../she-bounced-back-quick/"' not in bonding:
        sys.exit('self-test: Father/son bonding time does not continue to the next snippet')
    if 't.co/' in bonding:
        sys.exit('self-test: Father/son bonding time kept a t.co link')
    bounced = cliff_page('she-bounced-back-quick')
    if (bounced.count('<img ') != 1
            or '2133950677638693167-1.jpg' not in bounced
            or '2133950677638693167' not in bounced):
        sys.exit('self-test: She bounced back quick is missing its panel')
    if '<h1>She bounced back quick</h1>' not in bounced:
        sys.exit('self-test: She bounced back quick kept a hashtag, a link, or the trailing period')
    if 'https://x.com/CliffC27812/status/2133950677638693167' not in bounced:
        sys.exit('self-test: She bounced back quick does not link to the original post')
    if 'twitter.com/CliffC27812/status/2133950677638693167' not in bounced:
        sys.exit('self-test: She bounced back quick is missing the hidden embed')
    if '<div class="letter">' in bounced or 'needs_review' in bounced or 'not yet placed' in bounced.lower():
        sys.exit('self-test: She bounced back quick copies prose or is held aside')
    if '<span class="n">' in bounced:
        sys.exit('self-test: She bounced back quick is numbered')
    if 'href="../father-son-bonding-time/"' not in bounced:
        sys.exit('self-test: She bounced back quick does not follow the previous snippet')
    if 'href="../the-future-in-laws/"' not in bounced:
        sys.exit('self-test: She bounced back quick does not continue to the next snippet')
    if 't.co/' in bounced or '#malfoid' in bounced.lower():
        sys.exit('self-test: She bounced back quick kept a hashtag or a t.co link')
    inlaws = cliff_page('the-future-in-laws')
    if (inlaws.count('<img ') != 1
            or '2134032243316441099-1.jpg' not in inlaws
            or '2134032243316441099' not in inlaws):
        sys.exit('self-test: The future in-laws is missing its panel')
    if '<h1>The future in-laws</h1>' not in inlaws:
        sys.exit('self-test: The future in-laws kept a hashtag, a link, or the trailing period')
    if 'https://x.com/CliffC27812/status/2134032243316441099' not in inlaws:
        sys.exit('self-test: The future in-laws does not link to the original post')
    if 'twitter.com/CliffC27812/status/2134032243316441099' not in inlaws:
        sys.exit('self-test: The future in-laws is missing the hidden embed')
    if '<div class="letter">' in inlaws or 'needs_review' in inlaws or 'not yet placed' in inlaws.lower():
        sys.exit('self-test: The future in-laws copies prose or is held aside')
    if '<span class="n">' in inlaws:
        sys.exit('self-test: The future in-laws is numbered')
    if 'href="../she-bounced-back-quick/"' not in inlaws:
        sys.exit('self-test: The future in-laws does not follow the previous snippet')
    if 't.co/' in inlaws or '#malfoid' in inlaws.lower():
        sys.exit('self-test: The future in-laws kept a hashtag or a t.co link')
    first_comic = cliff_page('my-first-comic')
    if first_comic.count('<img ') != 3:
        sys.exit('self-test: My first comic does not show 3 panels')
    dudley = cliff_page('for-those-unaware-this-portrayal-of-dudley-is-based-on-his-characterizat')
    if dudley.count('<img ') != 4:
        sys.exit('self-test: the Dudley page does not show 4 panels')
    timeline = cliff_page('this-timeline-got-weird')
    if '<video' not in timeline or '../media/2128236879749550555-1.mp4' not in timeline:
        sys.exit('self-test: This timeline got weird does not play the vendored video')
    if 'poster="../media/2128236879749550555-1-poster.jpg"' not in timeline:
        sys.exit('self-test: This timeline got weird has no poster')
    ginny = cliff_page('so-that-s-what-ginny-s-been-up-to')
    if '<video' not in ginny or '../media/2128873018441216437-1.mp4' not in ginny:
        sys.exit('self-test: Ginny\'s clip does not play the vendored video')
    for ch, _label, slug in cliff_ordered:
        page = cliff_page(slug)
        assert_credit_embed(page, cliff, ch.get('post_ids') or [], 'cliffcosmics-malfoid-comics/%s' % slug)
        if 'tw-pending' in page:
            sys.exit('self-test: Cliff page %s lazy-loads the credit embed' % slug)
    _cliff_text, cliff_prog = embedded_progress(os.path.join(
        ROOT, 'cliffcosmics-malfoid-comics', 'seeing-the-kids-off', 'index.html'))
    cliff_prog_ids = [c['id'] for c in cliff_prog['chapters']]
    if (cliff_prog.get('current') != 's2129734628428926994'
            or cliff_prog_ids != ['s' + pid for pid in cliff_ids]
            or any(c['where'] != 'page' for c in cliff_prog['chapters'])):
        sys.exit('self-test: Cliff progress order is wrong')
    if '../assets/progress.js?v=' not in kids:
        sys.exit('self-test: a Cliff page does not load reading progress')
    star = next((s for s in d['series'] if s['id'] == 'starais-malfoid-comics'), None)
    if star is None:
        sys.exit('self-test: StarAI comics series is missing')
    if star.get('kind') != 'comic' or star.get('ingest') != 'comic' or star.get('section') != 'comics':
        sys.exit('self-test: StarAI comics kind, ingest, or section is wrong')
    if star.get('comic_label') != 'starai':
        sys.exit('self-test: StarAI comic_label is wrong')
    if (star.get('author') or {}).get('id') != '1919890832431222784':
        sys.exit('self-test: StarAI author id is wrong')
    if (star.get('author') or {}).get('username') != 'StarAIStarAI':
        sys.exit('self-test: StarAI author handle is wrong')
    if (star.get('author') or {}).get('name') != 'StarAI':
        sys.exit('self-test: StarAI author name is wrong')
    if star.get('title') != "StarAI's Draconia/Potter Comics":
        sys.exit('self-test: StarAI home card title is wrong')
    if star.get('newest_post_id') != '2133152135114100960':
        sys.exit('self-test: StarAI newest_post_id is wrong')
    if star.get('source_query') != 'from:StarAIStarAI -is:retweet':
        sys.exit('self-test: StarAI source_query is wrong')
    if star.get('include_in_preview_alt') is not False:
        sys.exit('self-test: StarAI comics would change the frozen home preview alt')
    if [a.get('id') for a in star.get('arcs') or []] != [
            'issue-001', 'issue-002', 'issue-003', 'issue-004', 'new-pages']:
        sys.exit('self-test: StarAI sections are %s' % [a.get('id') for a in star.get('arcs') or []])
    if any(ch.get('text') or ch.get('needs_review') or ch.get('arc') == 'new' for ch in star['chapters']):
        sys.exit('self-test: a StarAI page stores a body, needs review, or sits in the holding arc')
    if len(star['chapters']) != 26:
        sys.exit('self-test: StarAI page count is %d' % len(star['chapters']))
    star_ids = [ch['post_ids'][0] for ch in star['chapters']]
    if star_ids != [
            '2120681694508257646',
            '2119968871834649021', '2120134175520919578', '2120327184669659622',
            '2120496835693269454', '2120629622706512184',
            '2120795258439061615', '2121015052887060704', '2121173472575369370',
            '2121326944365015535', '2121548323307847958',
            '2121728926707777836', '2121877897044505076', '2122060245560410380',
            '2122233655254827329', '2122444708043432387',
            '2122593385479377120', '2122811865218617606', '2122965212122829304',
            '2123159134162092445', '2123351809666191500',
            '2129916498965590108', '2130246668293427565',
            '2130609396107333762', '2132455887285461210',
            '2133152135114100960']:
        sys.exit('self-test: StarAI pages are not in story order')
    if star['chapters'][0].get('title') != 'Covers' or star['chapters'][0].get('part') != '0':
        sys.exit('self-test: Issue 001 does not open with Covers')
    if star['chapters'][0].get('arc') != 'issue-001':
        sys.exit('self-test: Covers is not in Issue 001')
    if [ch.get('title') for ch in star['chapters'] if ch.get('arc') == 'issue-003'] != [
            'Issue 003 Part 1', 'Issue 003 Part 2', 'Issue 003 Part 3',
            'Issue 003 Part 4', 'Issue 003 Part 5']:
        sys.exit('self-test: Issue 003 is not labeled Part 1-5')
    if star['chapters'][-1].get('arc') != 'new-pages' or star['chapters'][-1].get('title') != 'New Pages Part 5':
        sys.exit('self-test: New Pages is not the last section')
    for banned in ('comic', 'panel', 'strip', 'copied', 'copy', 'format', 'vendored', 'snippet'):
        blob = ((star.get('blurb') or '') + ' ' + (star.get('page_credit') or '')).lower()
        if banned in blob:
            sys.exit('self-test: StarAI description mentions %s' % banned)
    if star.get('skipped', {}).get('2120629439058923864') != 'near-duplicate of part 5':
        sys.exit('self-test: the near-duplicate part 5 was not skipped')
    if star.get('skipped', {}).get('2127416767580397745') != 'format sample':
        sys.exit('self-test: the sneak peek was not skipped')
    if star.get('skipped', {}).get('2127328402776453293') != 'hold announcement':
        sys.exit('self-test: the hold announcement was not skipped')
    for skipped_id in ('2120629439058923864', '2127416767580397745', '2127328402776453293'):
        if any(skipped_id in (ch.get('post_ids') or []) for ch in star['chapters']):
            sys.exit('self-test: skipped post %s is listed as a page' % skipped_id)
    star_side = load_sidecar(star)
    star_images = []
    for rec in star_side.values():
        if rec.get('text'):
            sys.exit('self-test: StarAI sidecar stores a post body')
        star_images.extend(rec.get('media') or [])
    if len(star_side) != 26 or len(star_images) != 107:
        sys.exit('self-test: StarAI panel count is %d posts, %d images' % (len(star_side), len(star_images)))
    if any(item.get('type') != 'photo' for item in star_images):
        sys.exit('self-test: a StarAI page vendored something other than a photo')
    star_ordered = ordered_entries(star)
    star_slugs = [slug for _ch, _label, slug in star_ordered]
    if star_slugs[0] != 'issue-001/part-0' or star_slugs[-1] != 'new-pages/part-5':
        sys.exit('self-test: StarAI page paths are %s .. %s' % (star_slugs[0], star_slugs[-1]))
    if 'issue-002/part-1' not in star_slugs or 'issue-004/part-5' not in star_slugs:
        sys.exit('self-test: a StarAI issue path is missing')
    if len(star_slugs) != 26 or len(set(star_slugs)) != 26:
        sys.exit('self-test: StarAI page paths are not unique')
    star_at = home_html.find('href="starais-malfoid-comics/"')
    if star_at < 0 or star_at < cliff_at:
        sys.exit('self-test: StarAI comics are not listed after Cliff Cosmic')
    if "StarAI&#x27;s Draconia/Potter Comics" not in home_html and "StarAI's Draconia/Potter Comics" not in home_html:
        sys.exit('self-test: home page does not name StarAI comics')
    star_index = os.path.join(ROOT, 'starais-malfoid-comics', 'index.html')
    if not os.path.isfile(star_index):
        sys.exit('self-test: StarAI comics page is missing; run --build')
    star_toc = open(star_index, encoding='utf-8').read()
    if 'Issue 001' not in star_toc or 'New Pages' not in star_toc:
        sys.exit('self-test: StarAI sections are missing from the contents')
    if 'href="issue-001/part-0/"' not in star_toc or 'href="new-pages/part-5/"' not in star_toc:
        sys.exit('self-test: StarAI contents links are missing')
    if 'href="issue-001/part-0/"><span class="n">0</span>' in star_toc:
        sys.exit('self-test: Covers is numbered 0 in the contents')
    for banned in ('platform.twitter.com/widgets.js', '<blockquote', 'tw-pending', '<div class="letter">', '<div class="comic">', 'not yet placed', 'needs_review'):
        if banned in star_toc:
            sys.exit('self-test: StarAI contents contain %s' % banned)

    def star_page(slug):
        path = os.path.join(ROOT, 'starais-malfoid-comics', slug, 'index.html')
        if not os.path.isfile(path):
            sys.exit('self-test: missing StarAI page %s' % slug)
        return open(path, encoding='utf-8').read()

    star_counts = {
        'issue-001/part-0': 2,
        'issue-001/part-1': 4,
        'issue-003/part-1': 6,
        'issue-003/part-5': 3,
        'issue-004/part-1': 5,
        'new-pages/part-1': 4,
        'new-pages/part-2': 8,
        'new-pages/part-4': 4,
        'new-pages/part-5': 3,
    }
    for slug, count in star_counts.items():
        page = star_page(slug)
        if page.count('<img ') != count:
            sys.exit('self-test: %s does not show %d images' % (slug, count))
        if '<div class="letter">' in page or 'needs_review' in page or 'not yet placed' in page.lower():
            sys.exit('self-test: %s copies prose or is held aside' % slug)
    opening = star_page('issue-001/part-0')
    if 'https://x.com/StarAIStarAI/status/2120681694508257646' not in opening:
        sys.exit('self-test: Covers does not link to the original post')
    if 'Art by StarAI (@StarAIStarAI)' not in opening:
        sys.exit('self-test: StarAI images are not credited')
    if opening.count('<img ') != 2:
        sys.exit('self-test: Covers does not keep both cover images')
    newest = star_page('new-pages/part-5')
    if '2133152135114100960' not in newest or 'New Pages Part 5' not in newest:
        sys.exit('self-test: New Pages part 5 is wrong')
    if newest.count('<img ') != 3 or '2133152135114100960-3.jpg' not in newest:
        sys.exit('self-test: New Pages part 5 is missing its pages')
    if 'Pansy wasted no time' in newest or 'The Room of Requirement had outdone itself' in newest:
        sys.exit('self-test: New Pages copies the story prose')
    if 'Dreamless Sleep Potion' in newest or 'To bloody well-earned treason' in newest:
        sys.exit('self-test: New Pages part 5 copies the story prose')
    for ch, _label, slug in star_ordered:
        page = star_page(slug)
        assert_credit_embed(page, star, ch.get('post_ids') or [], 'starais-malfoid-comics/%s' % slug)
        if 'tw-pending' in page:
            sys.exit('self-test: StarAI page %s lazy-loads the credit embed' % slug)
    _star_text, star_prog = embedded_progress(os.path.join(
        ROOT, 'starais-malfoid-comics', 'issue-001', 'part-0', 'index.html'))
    star_prog_ids = [c['id'] for c in star_prog['chapters']]
    expect_prog = []
    for arc_name, parts in (
            ('issue-001', ['0', '1', '2', '3', '4', '5']),
            ('issue-002', ['1', '2', '3', '4', '5']),
            ('issue-003', ['1', '2', '3', '4', '5']),
            ('issue-004', ['1', '2', '3', '4', '5']),
            ('new-pages', ['1', '2', '3', '4', '5'])):
        for part in parts:
            expect_prog.append('%sp%s' % (arc_name, part))
    if (star_prog.get('current') != 'issue-001p0'
            or star_prog_ids != expect_prog
            or any(c['where'] != 'page' for c in star_prog['chapters'])):
        sys.exit('self-test: StarAI progress order is wrong')
    if '../../assets/progress.js?v=' not in opening:
        sys.exit('self-test: a StarAI page does not load reading progress')
    trial = {
        'id': 'comic-review-trial',
        'kind': 'comic',
        'ingest': 'comic',
        'author': {'username': 'Example', 'id': '1', 'name': 'Example'},
        'arcs': [{'id': 'year-7', 'title': 'Year 7'}],
        'chapters': [{
            'arc': 'year-7', 'chapter': 1, 'post_ids': ['100'],
            'date': '2026-12-01', 'title': 'Already listed', 'summary': 'Posted 2026-12-01.',
        }],
        'skipped': {},
        'newest_post_id': '100',
    }
    photo = {'type': 'photo', 'url': 'https://pbs.twimg.com/media/abc.jpg', 'width': 800, 'height': 600}
    media_map = {'m1': photo}

    def comic_post(pid, text, refs=None):
        post = {
            'id': pid,
            'created_at': '2026-12-06T00:00:00.000Z',
            'author_id': '1',
            'text': text,
            'attachments': {'media_keys': ['m1']},
        }
        if refs:
            post['referenced_tweets'] = refs
        return post
    try:
        with redirect_stdout(io.StringIO()):
            ingest_comics(trial, [
                (comic_post('50', 'an older scattershot page'), {}),
                (comic_post('400', 'thanks', [{'type': 'replied_to', 'id': '9'}]), media_map),
                (comic_post('410', 'Year 7, part 1:', [{'type': 'replied_to', 'id': '100'}]), media_map),
                (comic_post('420', 'thanks for reading', [{'type': 'replied_to', 'id': '100'}]), media_map),
                (comic_post('350', 'Professor Sprout assigned the essay.\n#Malfoid'), media_map),
                (comic_post('300', 'Year 8, part 1:\n#Malfoid'), media_map),
                ({'id': '360', 'created_at': '2026-12-06T01:00:00.000Z', 'text': 'see the pin',
                  'author_id': '1'}, media_map),
            ])
    finally:
        trial_dir = os.path.join(ROOT, 'comic-review-trial')
        if os.path.isdir(trial_dir):
            shutil.rmtree(trial_dir)
    if any(ch.get('needs_review') or ch.get('text') or ch.get('arc') == 'new' for ch in trial['chapters']):
        sys.exit('self-test: a new comic page was marked needs_review, stored a body, or held aside')
    if any(ch['post_ids'] == ['50'] for ch in trial['chapters']):
        sys.exit('self-test: an older scattershot post became a comic page')
    if any(ch['post_ids'] == ['400'] for ch in trial['chapters']):
        sys.exit('self-test: a reply became a comic page')
    if any(ch['post_ids'] == ['420'] for ch in trial['chapters']):
        sys.exit('self-test: a non-year reply became a comic page')
    year_reply = [ch for ch in trial['chapters'] if ch.get('post_ids') == ['410']]
    if (len(year_reply) != 1 or year_reply[0].get('arc') != 'year-7' or year_reply[0].get('part') != '1'
            or year_reply[0].get('chapter') is not None or year_reply[0].get('needs_review')
            or year_reply[0].get('text') or trial['chapters'][0] is not year_reply[0]):
        sys.exit('self-test: a Year N, part M reply was not placed before that year\'s chapters')
    if any(ch['post_ids'] == ['360'] for ch in trial['chapters']):
        sys.exit('self-test: a post with no panels became a comic page')
    year8 = [ch for ch in trial['chapters'] if ch.get('arc') == 'year-8']
    if len(year8) != 1 or year8[0].get('title') != 'Year 8, part 1' or year8[0].get('part') != '1':
        sys.exit('self-test: Year 8, part 1 was not placed')
    added_chapter = [ch for ch in trial['chapters'] if ch.get('post_ids') == ['350']]
    if len(added_chapter) != 1 or added_chapter[0].get('arc') != 'year-7' or added_chapter[0].get('chapter') != 2:
        sys.exit('self-test: a new captioned comic was not the next chapter of the latest year')
    expect_refuse(comic, lambda s: s['chapters'][0].__setitem__('text', 'Once upon a time'), 'comic body')
    multi_series = {'author': {'username': 'Ada'}}
    multi_html = (
        '<style>.x-credit{position:absolute;left:-10000px;top:0;width:550px;height:1px;'
        'overflow:hidden;opacity:0;pointer-events:none}</style>\n'
        + credit_embed_html(multi_series, ['111', '222']))
    assert_credit_embed(multi_html, multi_series, ['111', '222'], 'two source posts')
    if multi_html.count('<script') != 1:
        sys.exit('self-test: a page with two posts loaded widgets.js twice')
    if 'display:none' in multi_html or 'visibility:hidden' in multi_html or 'loading=' in multi_html:
        sys.exit('self-test: the credit embed is hidden in a way widgets.js skips')
    archive_credit = (
        '<style>.x-credit{position:absolute;left:-10000px;top:0;width:550px;height:1px;'
        'overflow:hidden;opacity:0;pointer-events:none}</style>\n'
        + credit_embed_html({'author': {'username': 'Ada'}}, ['2115813195361243323'], 'gremlinfoid'))
    assert_credit_embed(
        archive_credit, {'author': {'username': 'Ada'}}, ['2115813195361243323'],
        'archived credit', 'gremlinfoid')
    if 'twitter.com/gremfoid/' in archive_credit:
        sys.exit('self-test: an archived credit embed uses the new account')

    grem = next(s for s in d['series'] if s['id'] == 'gremfoids-malfoid-comics')
    want_blurb = (
        'Chibi Malfoid comics and art by gremfoid (formerly Gremlinfoid), '
        'including archived work from the suspended @gremlinfoid account.')
    if grem.get('blurb') != want_blurb or grem.get('page_credit') != want_blurb:
        sys.exit('self-test: Gremfoid description is wrong')
    if grem.get('newest_post_id') != '2133987840992190581':
        sys.exit('self-test: Gremfoid newest post is %s' % grem.get('newest_post_id'))
    if [a.get('id') for a in grem.get('arcs') or []] != ['archived', 'pages']:
        sys.exit('self-test: Gremfoid sections are out of order')
    if grem['arcs'][0].get('title') != 'Archived (as @gremlinfoid)':
        sys.exit('self-test: the archive section is mistitled')
    if grem['arcs'][0].get('credit_username') != 'gremlinfoid':
        sys.exit('self-test: the archive section does not credit @gremlinfoid')
    archived = [ch for ch in grem['chapters'] if ch.get('arc') == 'archived']
    current = [ch for ch in grem['chapters'] if ch.get('arc') == 'pages']
    if len(archived) != 74 or len(current) != 23 or len(grem['chapters']) != 97:
        sys.exit('self-test: Gremfoid page count is %d archived, %d current' % (len(archived), len(current)))
    if any(ch.get('needs_review') or ch.get('text') or ch.get('arc') == 'new' for ch in grem['chapters']):
        sys.exit('self-test: a Gremfoid page is held aside or stores a post body')
    recovered = [ch for ch in archived if not ch.get('lost_post')]
    losts = [ch for ch in archived if ch.get('lost_post')]
    if len(recovered) != 34 or len(losts) != 40:
        sys.exit('self-test: archived split is %d recovered, %d lost' % (len(recovered), len(losts)))
    rec_ids = [ch['post_ids'][0] for ch in recovered]
    if rec_ids != sorted(rec_ids, key=int):
        sys.exit('self-test: archived posts are not in post-id order')
    want_current = [
        ('2132545814966788214', 'Gremlinfoid Escapes Prison', 'gremlinfoid-escapes-prison', '2026-12-14'),
        ('2132575192559882316', 'X prison was merely a minor inconvenience',
         'x-prison-was-merely-a-minor-inconvenience', '2026-12-14'),
        ('2132612857569370276', 'just when i thought i was out, they pull me back in',
         'just-when-i-thought-i-was-out-they-pull-me-back-in', '2026-12-14'),
        ('2132628086483243024',
         'black snape\u2019s defence against the dark arts classes are a little different',
         'black-snape-s-defence-against-the-dark-arts-classes-are-a-little-different', '2026-12-15'),
        ('2132833013465567377',
         'you made my first day back extra special. here have some chocolates',
         'you-made-my-first-day-back-extra-special-here-have-some-chocolates', '2026-12-15'),
        ('2132852883427148134', 'malfoid has resumed her extracurricular activities',
         'malfoid-has-resumed-her-extracurricular-activities', '2026-12-15'),
        ('2132892417258836176',
         'a woman with ambition, professor mcgonagall simply lacks vision',
         'a-woman-with-ambition-professor-mcgonagall-simply-lacks-vision', '2026-12-15'),
        ('2132999390570913985', 'goodfoids (1990)', 'goodfoids-1990', '2026-12-15'),
        ('2133074762934911473', 'lead them to pottah, as it was written',
         'lead-them-to-pottah-as-it-was-written', '2026-12-16'),
        ('2133217926924869695', 'patiently awaiting head pats',
         'patiently-awaiting-head-pats', '2026-12-16'),
        ('2133234026655703472', 'lisan al-foid',
         'lisan-al-foid', '2026-12-16'),
        ('2133264828403941602', 'ginny always leaves such a mess',
         'ginny-always-leaves-such-a-mess', '2026-12-16'),
        ('2133322620263383171', 'malfoid has delegated her legal affairs',
         'malfoid-has-delegated-her-legal-affairs', '2026-12-16'),
        ('2133421105863950497', 'professor lupin has much to learn',
         'professor-lupin-has-much-to-learn', '2026-12-17'),
        ('2133556076662415614', 'avengers: foidsday',
         'avengers-foidsday', '2026-12-17'),
        ('2133635176156570093', 'some prophecies require a little corruption',
         'some-prophecies-require-a-little-corruption', '2026-12-17'),
        ('2133680065326010593', 'ginny has been repurposed',
         'ginny-has-been-repurposed', '2026-12-17'),
        ('2133747034955915338', 'tea time with the girls',
         'tea-time-with-the-girls', '2026-12-17'),
        ('2133784510160363885',
         'malfoid and pearl after christmas eve dinner at the malfoy manor',
         'malfoid-and-pearl-after-christmas-eve-dinner-at-the-malfoy-manor', '2026-12-17'),
        ('2133923484795552168',
         'pearl has been promoted to commanding officer and takes her new position very seriously',
         'pearl-has-been-promoted-to-commanding-officer-and-takes-her-new-position-very-seriously', '2026-12-18'),
        ('2133937457007559119',
         'a severe case of pottah deficiency',
         'a-severe-case-of-pottah-deficiency', '2026-12-18'),
        ('2133955954152452399',
         'fear not, pottah. malfoid is here',
         'fear-not-pottah-malfoid-is-here', '2026-12-18'),
        ('2133987840992190581',
         'here is a pocket sized malfoid for you',
         'here-is-a-pocket-sized-malfoid-for-you', '2026-12-18'),
    ]
    if [(ch.get('post_ids') or [None])[0] for ch in current] != [row[0] for row in want_current]:
        sys.exit('self-test: the @gremfoid pages are wrong')
    seen_pages = False
    for ch in grem['chapters']:
        if ch.get('arc') == 'pages':
            seen_pages = True
        elif seen_pages:
            sys.exit('self-test: an archived page follows a main page')
    for ch, (pid, title, slug, date) in zip(current, want_current):
        if (ch.get('post_ids') != [pid] or ch.get('title') != title or ch.get('slug') != slug
                or ch.get('date') != date or ch.get('arc') != 'pages'
                or ch.get('part') is not None or ch.get('chapter') is not None
                or ch.get('summary') or ch.get('text') or ch.get('needs_review')
                or ch.get('lost_post') or set(ch) != {'arc', 'post_ids', 'title', 'slug', 'date'}):
            sys.exit('self-test: main page %s is modeled wrong' % pid)
    if (recovered[0].get('post_ids') != ['2115813195361243323']
            or recovered[0].get('title') != 'Two creatures. Zero thoughts.'):
        sys.exit('self-test: the first archived page is wrong')
    grem_side = load_sidecar(grem)
    grem_images = []
    for rec in grem_side.values():
        if rec.get('text'):
            sys.exit('self-test: Gremfoid sidecar stores a post body')
        grem_images.extend(rec.get('media') or [])
    if len(grem_images) != 97:
        sys.exit('self-test: Gremfoid image count is %d' % len(grem_images))
    want_captions = {
        '2132612857569370276':
            '\u201cjust when i thought i was out, they pull me back in\u201d \u2014 silvio dante',
        '2132628086483243024':
            'black snape\u2019s defence against the dark arts classes are a little different',
        '2132833013465567377':
            'you made my first day back extra special. here have some chocolates',
        '2132852883427148134': 'malfoid has resumed her extracurricular activities',
        '2132892417258836176':
            'a woman with ambition, professor mcgonagall simply lacks vision',
        '2132999390570913985': 'goodfoids (1990)',
        '2133074762934911473': 'lead them to pottah, as it was written',
        '2133217926924869695': 'patiently awaiting head pats',
        '2133234026655703472': 'lisan al-foid',
        '2133264828403941602': 'ginny always leaves such a mess',
        '2133322620263383171': 'malfoid has delegated her legal affairs',
        '2133421105863950497': 'professor lupin has much to learn',
        '2133556076662415614': 'avengers: foidsday',
        '2133635176156570093': 'some prophecies require a little corruption',
        '2133680065326010593': 'ginny has been repurposed',
        '2133747034955915338': 'tea time with the girls',
        '2133784510160363885':
            'malfoid and pearl after christmas eve dinner at the malfoy manor',
        '2133923484795552168':
            'pearl has been promoted to commanding officer and takes her new position very seriously',
        '2133937457007559119':
            'a severe case of pottah deficiency',
        '2133955954152452399':
            'fear not, pottah. malfoid is here',
        '2133987840992190581':
            'here is a pocket sized malfoid for you',
    }
    for pid, caption in want_captions.items():
        rec = grem_side.get(pid) or {}
        media = rec.get('media') or []
        if (rec.get('text') or rec.get('caption') != caption or len(media) != 1
                or media[0].get('file') != 'media/%s-1.jpg' % pid
                or media[0].get('type') != 'photo'):
            sys.exit('self-test: main page media %s is stored wrong' % pid)

    def grem_page(slug):
        path = os.path.join(ROOT, 'gremfoids-malfoid-comics', slug, 'index.html')
        if not os.path.isfile(path):
            sys.exit('self-test: missing Gremfoid page %s; run --build' % slug)
        return open(path, encoding='utf-8').read()

    first = grem_page(recovered[0]['slug'])
    if 'https://x.com/gremlinfoid/status/2115813195361243323' not in first:
        sys.exit('self-test: the first archived page does not link the old account')
    if 'https://twitter.com/gremlinfoid/status/2115813195361243323' not in first:
        sys.exit('self-test: the first archived page hides the wrong embed')
    if 'twitter.com/gremfoid/status/2115813195361243323' in first:
        sys.exit('self-test: an archived embed points at @gremfoid')
    if ('The Malfoid Artwork Archive' not in first or 'account was suspended' not in first
            or 'topovn.github.io/malfoid-artwork-archive/?artist=gremlinfoid' not in first):
        sys.exit('self-test: the archive note is missing')
    for pid, _title, slug, _date in want_current[2:]:
        page = grem_page(slug)
        if ('https://x.com/gremfoid/status/%s' % pid not in page
                or 'https://twitter.com/gremfoid/status/%s' % pid not in page
                or '%s-1.jpg' % pid not in page
                or 'class="x-credit"' not in page
                or page.count('<img ') != 1):
            sys.exit('self-test: main page %s is wrong' % pid)
        if 'gremlinfoid/status/' in page or 'Artwork Archive' in page or 'account was suspended' in page:
            sys.exit('self-test: main page %s carries the archive note' % pid)
    newest = grem_page(current[-1]['slug'])
    if ('https://x.com/gremfoid/status/2133987840992190581' not in newest
            or '2133987840992190581-1.jpg' not in newest
            or newest.count('<img ') != 1):
        sys.exit('self-test: the newest Gremfoid page is wrong')
    if 'gremlinfoid/status/' in newest or 'Artwork Archive' in newest or 'account was suspended' in newest:
        sys.exit('self-test: the newest page carries the archive note')
    lost_html = grem_page(losts[0]['slug'])
    if ('class="twitter-tweet"' in lost_html or 'widgets.js' in lost_html or 'Original post on X' in lost_html):
        sys.exit('self-test: a lost archive page embeds a missing post')
    if 'not recovered' not in lost_html or 'The Malfoid Artwork Archive' not in lost_html:
        sys.exit('self-test: a lost archive page is missing its note')
    if losts[0].get('post_ids') != ['404-01']:
        sys.exit('self-test: the first lost archive page changed')
    reshare = 'https://x.com/4rchangel07/status/2132566371385196551'
    want_tail = [
        ('2132566371385196551-01', 'am wizard.', 'am-wizard', '2132566371385196551-01.jpg'),
        ('2132566371385196551-03', "don't tell Snape.", 'don-t-tell-snape', '2132566371385196551-03.jpg'),
        ('2132566371385196551-04', 'Inflatus!', 'inflatus', '2132566371385196551-04.jpg'),
        ('2132566371385196551-13', 'boo!', 'boo', '2132566371385196551-13.jpg'),
        ('2132566371385196551-14', 'dementor! dementor!', 'dementor-dementor', '2132566371385196551-14.jpg'),
        ('2132566371385196551-17', 'Slytherin umbrella', 'slytherin-umbrella', '2132566371385196551-17.jpg'),
        ('2132566371385196551-19', 'Target practice', 'target-practice', '2132566371385196551-19.jpg'),
    ]
    tail = archived[-len(want_tail):]
    if [ch.get('post_ids') for ch in tail] != [[row[0]] for row in want_tail]:
        sys.exit('self-test: reshared archive pages are not at the end of the archive')
    for ch, (pid, title, slug, filename) in zip(tail, want_tail):
        if (ch.get('title') != title or ch.get('slug') != slug or not ch.get('lost_post')
                or ch.get('needs_review') or ch.get('date') or ch.get('text')
                or ch.get('arc') != 'archived' or len(ch) != 5):
            sys.exit('self-test: reshared archive page %s is modeled wrong' % pid)
        page = grem_page(slug)
        if (filename not in page or reshare not in page or 're-shared by' not in page
                or 'Source post on X' not in page or page.count('<img ') != 1):
            sys.exit('self-test: reshared archive page %s does not credit the source post' % pid)
        if ('class="twitter-tweet"' in page or 'widgets.js' in page
                or 'Original post on X' in page or 'The Malfoid Artwork Archive' in page
                or 'gremlinfoid/status/' in page):
            sys.exit('self-test: reshared archive page %s embeds a post or cites the artwork archive' % pid)
        rec = grem_side.get(pid) or {}
        media = rec.get('media') or []
        if (rec.get('text') or rec.get('caption') != title or len(media) != 1
                or media[0].get('file') != 'media/' + filename
                or media[0].get('source_url') != reshare
                or media[0].get('downloaded_from') != reshare):
            sys.exit('self-test: reshared archive media %s is stored wrong' % pid)
    grem_toc = open(os.path.join(ROOT, 'gremfoids-malfoid-comics', 'index.html'), encoding='utf-8').read()
    if 'Archived (as @gremlinfoid)' not in grem_toc or 'X prison was merely a minor inconvenience' not in grem_toc:
        sys.exit('self-test: Gremfoid contents are missing a section')
    if grem_toc.find('Archived (as @gremlinfoid)') > grem_toc.find('Gremlinfoid Escapes Prison'):
        sys.exit('self-test: the archive section is not first')
    main_positions = [grem_toc.find('>' + title + '<') for _pid, title, _slug, _date in want_current]
    if any(pos < 0 for pos in main_positions) or main_positions != sorted(main_positions):
        sys.exit('self-test: main Gremfoid pages are out of order')
    if (grem_toc.find('>am wizard.<') < grem_toc.find('Gremlinfoid archive #29')
            or grem_toc.find('>Target practice<') > grem_toc.find('Gremlinfoid Escapes Prison')
            or grem_toc.find('>am wizard.<') > grem_toc.find('>don&#x27;t tell Snape.<')
            or grem_toc.find('>don&#x27;t tell Snape.<') > grem_toc.find('>Inflatus!<')
            or grem_toc.find('>Inflatus!<') > grem_toc.find('>boo!<')
            or grem_toc.find('>boo!<') > grem_toc.find('>dementor! dementor!<')
            or grem_toc.find('>dementor! dementor!<') > grem_toc.find('>Slytherin umbrella<')
            or grem_toc.find('>Slytherin umbrella<') > grem_toc.find('>Target practice<')):
        sys.exit('self-test: reshared archive pages are out of order in the contents')
    for banned in ('platform.twitter.com/widgets.js', '<blockquote', 'tw-pending', '<div class="comic">', 'not yet placed'):
        if banned in grem_toc:
            sys.exit('self-test: Gremfoid contents contain %s' % banned)

    check_series_previews(d)
    check_reading_progress(d)
    assert_comic_reader_pages(d)
    assert_text_reader_pages(d)

    print('self-test ok (%d parts, %d flirt chapters; chapter 1 %d chars, chapter 32 %d chars; %d part pages, %d chapter pages)'
          % (shown, len(flirt_rows), flirt_lengths[0], flirt_lengths[-1], len(letters_ordered), len(flirt_ordered)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='*')
    ap.add_argument('--build', action='store_true')
    ap.add_argument('--og', action='store_true', help='redraw every series link-preview image')
    ap.add_argument('--fetch-media', action='store_true')
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--move'); ap.add_argument('--after'); ap.add_argument('--arc')
    ap.add_argument('--set'); ap.add_argument('--title'); ap.add_argument('--summary')
    ap.add_argument('--reviewed', action='store_true')
    ap.add_argument('--attach'); ap.add_argument('--to')
    ap.add_argument('--exclude'); ap.add_argument('--include')
    ap.add_argument('--updated')
    a = ap.parse_args()
    d = load()
    if 'series' not in d:
        sys.exit('chapters.json has no series list; it should be the multi-series reader file')
    if a.self_test:
        self_test(d)
        return
    if a.files:
        ingest(d, a.files, [a.include] if a.include else None)
    if a.move:
        move(d, a.move, a.after or 'START', a.arc)
    if a.set:
        series, idx = find(d, a.set)
        ch = series['chapters'][idx]
        if a.title: ch['title'] = a.title
        if a.summary: ch['summary'] = a.summary
        if a.arc: ch['arc'] = a.arc
        if a.reviewed: ch.pop('needs_review', None)
    if a.attach:
        series, idx = find(d, a.to)
        ch = series['chapters'][idx]
        if a.attach not in ch['post_ids']:
            ch['post_ids'].append(a.attach)
        series.get('skipped', {}).pop(a.attach, None)
        series.get('excluded', {}).pop(a.attach, None)
        if series.get('kind') == 'extracted':
            side = load_sidecar(series)
            if lookup_letter(side, a.attach) is None:
                sys.exit('no extracted text for %s; ingest a response containing it first' % a.attach)
            ch['needs_review'] = True
        for x in list(series['chapters']):
            if x is not ch and x['post_ids'] == [a.attach]:
                series['chapters'].remove(x)
    if a.exclude:
        series, idx = find(d, a.exclude)
        ch = series['chapters'].pop(idx)
        series.setdefault('excluded', {})[a.exclude] = 'removed by hand: ' + ch.get('title', '')
        if ch.get('kind') == 'extract':
            # The note and any cached title snippet leave with the chapter.
            ids = {str(a.exclude)}
            ids.update(str(x) for x in (ch.get('post_ids') or []))
            side = load_sidecar(series)
            for pid in list(side):
                rec = side.get(pid) or {}
                hist = {str(pid)}
                hist.update(str(x) for x in (rec.get('edit_history_post_ids') or []))
                if hist & ids:
                    del side[pid]
            save_sidecar(series, side)
            cache = series.get('posts_cache') or {}
            for pid in ids:
                cache.pop(pid, None)
    if a.include:
        if is_owner_excluded(post_id=a.include, title=a.title):
            sys.exit('refusing to include excluded post %s' % a.include)
        found = None
        for series in d['series']:
            c = series.get('posts_cache', {}).get(a.include)
            if c:
                found = (series, c)
                break
        if not found:
            sys.exit('no cached caption for %s; ingest a response containing it first' % a.include)
        series, c = found
        if is_owner_excluded(
                post_id=a.include,
                title=a.title or c.get('article_title') or c.get('title'),
                article_id=c.get('article_id')):
            sys.exit('refusing to include excluded post %s' % a.include)
        series.get('excluded', {}).pop(a.include, None)
        series.get('skipped', {}).pop(a.include, None)
        already = None
        for ch in series['chapters']:
            if a.include in (ch.get('post_ids') or []):
                already = ch
                break
        if already is not None and already.get('kind') == 'extract':
            rec = PENDING_EXTRACTS.get((series['id'], a.include))
            if rec:
                side = load_sidecar(series)
                side[a.include] = carry_media_hashes(
                    lookup_letter(side, a.include) or {}, rec)
                save_sidecar(series, side)
            if a.title:
                already['title'] = a.title[:CAPTION_LIMIT]
            already['summary'] = a.summary or posted_summary(already.get('date') or '', [])
            already.pop('needs_review', None)
            already.pop('text', None)
            if a.after:
                move(d, a.include, a.after, a.arc)
        elif already is not None:
            # Ingest in this same command already stored the page.
            if str(a.include) not in ADDED_THIS_RUN and not (
                    set(str(x) for x in (already.get('post_ids') or [])) & ADDED_THIS_RUN):
                sys.exit('post %s is already a chapter' % a.include)
        else:
            caption = c.get('text') or c.get('caption') or ''
            entry = {'arc': a.arc or default_arc(series, None), 'post_ids': [a.include],
                     'date': (c.get('created_at') or '')[:10],
                     'title': a.title or (caption[:60] if caption else 'Untitled'),
                     'summary': a.summary or (caption[:140] if caption else '')}
            if ingest_mode(series) == 'short':
                if len(entry.get('summary') or '') > 140 and not a.summary:
                    entry['summary'] = (entry.get('summary') or '')[:140]
            elif ingest_mode(series) == 'fic':
                if not a.summary:
                    entry.pop('summary', None)
                if not entry.get('date'):
                    entry.pop('date', None)
                if c.get('article_id') or c.get('article_title'):
                    entry['kind'] = 'article'
                    entry['title'] = a.title or c.get('article_title') or entry['title']
                    entry['article_title'] = c.get('article_title') or entry['title']
                    if c.get('article_id'):
                        entry['article_id'] = c['article_id']
                        entry['article_url'] = c.get('article_url') or ('https://x.com/i/article/%s' % c['article_id'])
                    if c.get('cover_url'):
                        entry['cover_url'] = c['cover_url']
                else:
                    # An explicit include of a non-article. The note lives in the
                    # sidecar. The chapter row stays a short title and a date line.
                    entry['kind'] = 'extract'
                    entry.pop('text', None)
                    entry['title'] = (a.title or c.get('title') or entry['title'])[:CAPTION_LIMIT]
                    entry['summary'] = a.summary or posted_summary(entry.get('date') or '', [])
                    rec = PENDING_EXTRACTS.pop((series['id'], a.include), None)
                    if rec is None:
                        rec = lookup_letter(load_sidecar(series), a.include)
                    if not (rec or {}).get('text', '').strip():
                        sys.exit('no extract text for %s; ingest a response containing it first' % a.include)
                    side = load_sidecar(series)
                    side[a.include] = rec
                    save_sidecar(series, side)
                    entry.pop('needs_review', None)
            elif ingest_mode(series) == 'story':
                if not a.summary:
                    entry.pop('summary', None)
                if not entry.get('date'):
                    entry.pop('date', None)
                entry['kind'] = 'article'
                official = c.get('article_title') or entry['title']
                entry['title'] = a.title or official
                entry['article_title'] = a.title or official
                if c.get('article_id'):
                    entry['article_id'] = c['article_id']
                    entry['article_url'] = c.get('article_url') or ('https://x.com/i/article/%s' % c['article_id'])
                if c.get('cover_url'):
                    entry['cover_url'] = c['cover_url']
            elif ingest_mode(series) == 'prefix':
                if not a.summary:
                    entry.pop('summary', None)
                if not entry.get('date'):
                    entry.pop('date', None)
                entry['kind'] = 'article'
                official = c.get('article_title') or entry['title']
                entry['title'] = a.title or official
                entry['article_title'] = a.title or official
                if c.get('article_id'):
                    entry['article_id'] = c['article_id']
                    entry['article_url'] = c.get('article_url') or ('https://x.com/i/article/%s' % c['article_id'])
                if c.get('cover_url'):
                    entry['cover_url'] = c['cover_url']
            elif ingest_mode(series) == 'year':
                entry.pop('text', None)
                caption = c.get('caption') or ''
                if c.get('chapter') is not None:
                    entry['chapter'] = c['chapter']
                if c.get('year'):
                    entry['arc'] = ensure_year_arc(series, c['year'])
                entry['title'] = a.title or caption or entry['title']
                if a.summary:
                    entry['summary'] = a.summary
                elif caption:
                    entry['summary'] = caption[:140]
            elif ingest_mode(series) == 'comic':
                entry.pop('text', None)
                caption = c.get('caption') or ''
                if c.get('part'):
                    entry['part'] = c['part']
                if c.get('chapter') is not None:
                    entry['chapter'] = c['chapter']
                if c.get('arc') and not c.get('year'):
                    entry['arc'] = c['arc']
                if c.get('year'):
                    entry['arc'] = ensure_year_arc(series, c['year'])
                entry['title'] = a.title or c.get('title') or (caption[:80] if caption else entry['title'])
                if comic_snippets(series):
                    entry['title'] = a.title or c.get('title') or snippet_title(caption) or entry['title']
                    entry.pop('part', None)
                    entry.pop('chapter', None)
                    entry['slug'] = snippet_slug(series, entry['title'], a.include)
                if a.summary:
                    entry['summary'] = a.summary
                elif caption:
                    entry['summary'] = caption[:CAPTION_LIMIT]
            elif series.get('kind') in ('embed', 'extracted'):
                entry['part'] = c.get('part') or a.title or a.include
                if caption:
                    entry['summary'] = a.summary or caption[:140]
            else:
                entry['text'] = caption
                if c.get('article_id'):
                    entry['article_id'] = c['article_id']
                    entry['article_url'] = c.get('article_url') or ('https://x.com/i/article/%s' % c['article_id'])
                if c.get('article_title'):
                    entry['article_title'] = c['article_title']
                if c.get('cover_url'):
                    entry['cover_url'] = c['cover_url']
            if ingest_mode(series) == 'fic' and not a.arc and not a.after:
                place_fic_chapter(series, entry)
            elif ingest_mode(series) == 'story' and not a.arc and not a.after:
                place_story_chapter(series, entry, entry.get('article_title') or entry.get('title'))
            elif ingest_mode(series) == 'prefix' and not a.arc and not a.after:
                place_prefix_chapter(series, entry)
            elif ingest_mode(series) == 'year' and not a.after:
                if not entry.get('arc'):
                    entry['arc'] = a.arc or default_arc(series, None)
                insert_year_chapter(series, entry)
            elif ingest_mode(series) == 'comic' and not a.after:
                if not entry.get('arc'):
                    entry['arc'] = a.arc or default_arc(series, None)
                insert_comic_entry(series, entry)
            else:
                if 'arc' not in entry:
                    entry['arc'] = a.arc or default_arc(series, None)
                series['chapters'].append(entry)
                if a.after:
                    move(d, a.include, a.after, a.arc)
    if a.updated:
        d['updated'] = a.updated
    if a.fetch_media:
        fetch_media(d)
    if a.og:
        ensure_series_og(d, force=True)
    save(d)
    build(d)


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Qualification, reply text, and a mocked dry run. No X credentials required."""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import auto_update
import qualify
import update
import xapi

SHA = 'a4e6264d0d45845df9bf63ad08804f2562b88615'
PHOTO = {
    'type': 'photo',
    'url': 'https://pbs.twimg.com/media/abc.jpg',
    'width': 800,
    'height': 600,
}


def load_data():
    with open(update.DATA, encoding='utf-8') as handle:
        return json.load(handle)


def series_by_id(data, sid):
    for series in data['series']:
        if series['id'] == sid:
            return series
    raise AssertionError(sid)


def fresh(series):
    """Same rules and arcs, with no chapters, so a rebuilt post is not 'already listed'."""
    copy = json.loads(json.dumps(series))
    copy['chapters'] = []
    copy['skipped'] = {}
    copy['excluded'] = {}
    copy['posts_cache'] = {}
    return copy


def panels(count):
    keys = ['mk%d' % n for n in range(count)]
    media = {key: dict(PHOTO, media_key=key) for key in keys}
    return {'media_keys': keys}, media


def article_post(pid, title, author_id):
    return {
        'id': pid,
        'author_id': author_id,
        'created_at': '2026-12-06T12:00:00.000Z',
        'text': 'New chapter',
        'article': {
            'title': title,
            'rest_id': '8' + pid,
            'plain_text': 'DO NOT STORE ' + ('x' * 50),
            'preview_text': 'DO NOT STORE PREVIEW',
        },
    }


def letter_text(series, chapter):
    heading = 'Letters to my cousin'
    for sub in series.get('subsections') or []:
        if chapter.get('subsection') and sub.get('id') == chapter.get('subsection'):
            heading = sub.get('heading') or heading
            break
    return '%s - Part %s\n\nThe letter itself stays in the sidecar.\n' % (heading, chapter.get('part'))


def flirt_text(chapter):
    year = chapter['arc'].split('-', 1)[1]
    number = chapter.get('chapter')
    if str(number) == '1':
        return '#Malfoid\n\nYear %s\n\n---\n\nThe chapter prose.\n' % year
    return '#Malfoid\n\nYear %s\n\nChapter %s\n\n---\n\nThe chapter prose.\n' % (year, number)


class QualificationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_data()
        cls.disk = hashlib.sha256(open(update.DATA, 'rb').read()).hexdigest()

    def tearDown(self):
        root = update.ROOT
        for name in os.listdir(root):
            if name.startswith('preview-'):
                path = os.path.join(root, name)
                if os.path.isdir(path):
                    shutil.rmtree(path)
        digest = hashlib.sha256(open(update.DATA, 'rb').read()).hexdigest()
        self.assertEqual(digest, self.disk, 'chapters.json changed during a unit test')

    def test_reply_labels_and_last_eight(self):
        words = {
            'love-at-second-sight': 'Story index',
            'aurondarklords-malfoid-fics': 'Story index',
            'sanctuarium': 'Story index',
            'boringbattlecrys-malfoid-stories': 'Story index',
            'yandere-malfoid': 'Story index',
            'silver-and-mud': 'All parts',
            'flirt': 'All parts',
            'harrydraconias-malfoid-comics': 'All parts',
            'dapacemdomines-malfoid-comics': 'All parts',
            'starais-malfoid-comics': 'All parts',
            'gremfoids-malfoid-comics': 'All parts',
            'karlas-malfoid-comics': 'All parts',
        }
        self.assertEqual(set(words), {series['id'] for series in self.data['series']})
        sha8 = SHA[-8:]
        self.assertEqual(sha8, '62b88615')
        self.assertNotEqual(sha8, SHA[:8])
        for series in self.data['series']:
            text = qualify.reply_text(self.data, series, SHA)
            self.assertTrue(text.startswith(words[series['id']] + ': '))
            url = qualify.series_index_url(self.data, series)
            self.assertTrue(url.startswith('https://rguillimanxiii.github.io/malfoid-reader/'))
            self.assertTrue(url.endswith(series['id'] + '/'))
            self.assertEqual(text, '%s: %s?v=%s' % (words[series['id']], url, sha8))
            self.assertIn(qualify.series_url_marker(self.data, series), text)
            self.assertEqual(
                auto_update.reply_template(self.data, series),
                '%s: %s?v=<sha8>' % (words[series['id']], url))

    def test_reply_text_rejects_a_short_sha(self):
        series = series_by_id(self.data, 'flirt')
        with self.assertRaises(ValueError):
            qualify.reply_text(self.data, series, 'abc')

    def test_existing_chapters_qualify(self):
        for series in self.data['series']:
            author = series['author']['id']
            blank = fresh(series)
            mode = update.ingest_mode(series)
            for index, chapter in enumerate(series['chapters']):
                pid = '9%03d%s' % (index, chapter['post_ids'][0][-6:])
                media = {}
                if mode == 'article' or mode in ('fic', 'story', 'prefix'):
                    title = chapter.get('article_title') or chapter.get('title')
                    post = article_post(pid, title, author)
                elif mode == 'letter':
                    post = {
                        'id': pid, 'author_id': author,
                        'created_at': '2026-12-06T12:00:00.000Z',
                        'text': 'truncated',
                        'note_tweet': {'text': letter_text(series, chapter)},
                    }
                elif mode == 'year':
                    post = {
                        'id': pid, 'author_id': author,
                        'created_at': '2026-12-06T12:00:00.000Z',
                        'text': 'truncated',
                        'note_tweet': {'text': flirt_text(chapter)},
                    }
                elif mode == 'comic' and update.comic_snippets(series):
                    text = (chapter.get('summary') or chapter.get('title') or 'A scene') + ' #malfoid'
                    attach, media = panels(1)
                    post = {
                        'id': pid, 'author_id': author,
                        'created_at': '2026-12-06T12:00:00.000Z',
                        'text': text,
                        'attachments': attach,
                    }
                elif mode == 'comic':
                    heading = update.sample_comic_heading(series, chapter)
                    if heading:
                        text = heading
                        attach, media = panels(2)
                    elif chapter.get('part') is not None:
                        text = chapter['title']
                        attach, media = panels(1)
                    else:
                        text = chapter.get('summary') or chapter.get('title')
                        attach, media = panels(3)
                    post = {
                        'id': pid, 'author_id': author,
                        'created_at': '2026-12-06T12:00:00.000Z',
                        'text': text,
                        'attachments': attach,
                    }
                else:
                    self.fail(mode)
                decision = qualify.classify_post(blank, post, media)
                self.assertEqual(
                    decision.action, 'add',
                    '%s %s -> %s %s' % (series['id'], chapter.get('title'), decision.action, decision.reason))
                self.assertNotIn('plain_text', json.dumps(post))
                self.assertNotIn('DO NOT STORE', decision.label)
                self.assertFalse(decision.withhold)

    def test_listed_ids_are_not_added_again(self):
        series = series_by_id(self.data, 'love-at-second-sight')
        chapter = series['chapters'][0]
        post = article_post(chapter['post_ids'][0], chapter['article_title'], series['author']['id'])
        decision = qualify.classify_post(series, post, {})
        self.assertEqual(decision.action, 'known')
        comic = series_by_id(self.data, 'harrydraconias-malfoid-comics')
        skipped = next(iter(comic['skipped']))
        post = {'id': skipped, 'author_id': comic['author']['id'], 'text': 'Year 9, part 1:'}
        attach, media = panels(2)
        post['attachments'] = attach
        decision = qualify.classify_post(comic, post, media)
        self.assertEqual(decision.action, 'known')

    def test_rejections_match_the_readme(self):
        love = fresh(series_by_id(self.data, 'love-at-second-sight'))
        other = article_post('100', 'Some Other Article', love['author']['id'])
        decision = qualify.classify_post(love, other, {})
        self.assertEqual(decision.action, 'skip')
        self.assertIn('other article', decision.reason)
        reply = {
            'id': '101', 'author_id': love['author']['id'], 'text': 'nice',
            'referenced_tweets': [{'type': 'replied_to', 'id': '1'}],
        }
        self.assertEqual(qualify.classify_post(love, reply, {}).action, 'skip')

        auron = fresh(series_by_id(self.data, 'aurondarklords-malfoid-fics'))
        for title in auron['non_fic_article_titles']:
            post = article_post('200', title, auron['author']['id'])
            decision = qualify.classify_post(auron, post, {})
            self.assertEqual(decision.action, 'skip', title)
            if title == 'Auron, you monster!':
                self.assertEqual(decision.reason, 'excluded', title)
                self.assertTrue(decision.withhold, title)
            else:
                self.assertIn('meta or non-fic', decision.reason)
        long_form = {
            'id': '201', 'author_id': auron['author']['id'],
            'text': 'x' * 400,
        }
        decision = qualify.classify_post(auron, long_form, {})
        self.assertEqual(decision.action, 'skip')
        self.assertIn('not an X Article', decision.reason)

        sanct = fresh(series_by_id(self.data, 'sanctuarium'))
        index = article_post('300', sanct['non_fic_article_titles'][0], sanct['author']['id'])
        self.assertEqual(qualify.classify_post(sanct, index, {}).action, 'skip')
        typo = article_post('301', 'Santuarium, Chapter 9: The Typo', sanct['author']['id'])
        self.assertEqual(qualify.classify_post(sanct, typo, {}).action, 'add')
        book = article_post(
            '302', 'Malfoid, Book One (Sanctuarium): Chapter Fifteen: The Door', sanct['author']['id'])
        self.assertEqual(qualify.classify_post(sanct, book, {}).action, 'add')
        poster = {'id': '303', 'author_id': sanct['author']['id'], 'text': 'a poster'}
        self.assertEqual(qualify.classify_post(sanct, poster, {}).reason, 'not an X Article')

        letters = fresh(series_by_id(self.data, 'silver-and-mud'))
        bare = {'id': '400', 'author_id': letters['author']['id'], 'text': 'Part 3\n\nNot a letter.'}
        decision = qualify.classify_post(letters, bare, {})
        self.assertEqual(decision.action, 'skip')
        muggle = {
            'id': '401', 'author_id': letters['author']['id'], 'text': 'truncated',
            'note_tweet': {'text': 'The Muggle at the Wedding - Part 4\n\nContinued.\n'},
        }
        decision = qualify.classify_post(letters, muggle, {})
        self.assertEqual(decision.action, 'add')
        self.assertEqual(decision.label, 'Part 4')
        quote = {
            'id': '402', 'author_id': letters['author']['id'],
            'text': 'truncated',
            'note_tweet': {'text': 'Letters to my cousin - part 4.5\n\nBetween.\n'},
            'referenced_tweets': [{'type': 'quoted', 'id': '9'}],
        }
        self.assertEqual(qualify.classify_post(letters, quote, {}).action, 'add')

        flirt = fresh(series_by_id(self.data, 'flirt'))
        patreon = {
            'id': '500', 'author_id': flirt['author']['id'],
            'text': 'Chapter 3 of Flirt is up on Patreon',
        }
        self.assertIn('Patreon', qualify.classify_post(flirt, patreon, {}).reason)
        bare_tag = {
            'id': '501', 'author_id': flirt['author']['id'],
            'text': '#Malfoid a short that is not a chapter',
        }
        self.assertEqual(qualify.classify_post(flirt, bare_tag, {}).action, 'skip')

        boring = fresh(series_by_id(self.data, 'boringbattlecrys-malfoid-stories'))
        ordinary = article_post('600', 'An Ordinary Sunday - Epilogue', boring['author']['id'])
        self.assertEqual(qualify.classify_post(boring, ordinary, {}).action, 'add')
        photo = {'id': '601', 'author_id': boring['author']['id'], 'text': 'a photo post'}
        self.assertEqual(qualify.classify_post(boring, photo, {}).reason, 'not an X Article')

    def test_auron_monster_article_stays_excluded(self):
        auron = series_by_id(self.data, 'aurondarklords-malfoid-fics')
        self.assertIn('Auron, you monster!', auron['non_fic_article_titles'])
        self.assertEqual(auron['excluded'].get('2129999511313645689'), 'excluded')
        self.assertNotIn('auron-you-monster', {a['id'] for a in auron['arcs']})
        self.assertFalse(any(
            ch.get('title') == 'Auron, you monster!' or '2129999511313645689' in (ch.get('post_ids') or [])
            for ch in auron['chapters']))
        author = auron['author']['id']
        original = article_post('2129999511313645689', 'Auron, you monster!', author)
        original['article']['rest_id'] = '2129961575586869248'
        same_title = article_post('9100', 'Auron, you monster!', author)
        renamed = article_post('2129999511313645689', 'The Battle of Hogwarts: Not This', author)
        renamed['article']['rest_id'] = '2129961575586869248'
        rows_posts = [original, same_title, renamed]
        for post in rows_posts:
            decision = qualify.classify_post(auron, post, {})
            self.assertEqual(decision.action, 'skip', post['id'])
            self.assertEqual(decision.reason, 'excluded', post['id'])
            self.assertTrue(decision.withhold, post['id'])
            forced = qualify.force_include(decision, [post['id']])
            self.assertEqual(forced.action, 'skip', post['id'])
            self.assertEqual(forced.reason, 'excluded', post['id'])
        rows = auto_update.classify_pages(
            auron, [{'data': rows_posts, 'includes': {}}], {'2129999511313645689'})
        self.assertTrue(all(row[0].reason == 'excluded' for row in rows))
        kept = auto_update.keep_ids(rows)
        self.assertNotIn('2129999511313645689', kept)
        self.assertNotIn('9100', kept)
        with self.assertLogs('malfoid.auto_update', level='INFO') as logs:
            auto_update.log_rows(self.data, auron, rows)
        blob = '\n'.join(logs.output)
        self.assertIn('skipped: excluded', blob)
        self.assertIn('skipped: excluded (2129999511313645689)', blob)
        self.assertIn('skipped: excluded (9100)', blob)
        self.assertNotIn('reply to 2129999511313645689', blob)
        view = auto_update.series_view(auron, {'2129999511313645689'})
        self.assertIn('2129999511313645689', view['excluded'])
        trial = json.loads(json.dumps(auron))
        before = len(trial['chapters'])
        newest = trial.get('newest_post_id')
        auto_update.release_includes(trial, {'2129999511313645689'}, rows)
        self.assertEqual(trial['excluded'].get('2129999511313645689'), 'excluded')
        self.assertEqual(auto_update.remember_withheld(trial, rows), 0)
        self.assertEqual(len(trial['chapters']), before)
        self.assertEqual(trial.get('newest_post_id'), newest)
        self.assertNotIn('2129999511313645689', trial.get('posts_cache') or {})

    def test_boringbattlecry_stargate_crossover_is_skipped(self):
        boring = fresh(series_by_id(self.data, 'boringbattlecrys-malfoid-stories'))
        author = boring['author']['id']
        newest = boring.get('newest_post_id')

        def article(pid, title, preview='a quiet lane', plain='the chapter body', text='New chapter'):
            post = article_post(pid, title, author)
            post['text'] = text
            post['article']['preview_text'] = preview
            post['article']['plain_text'] = plain
            return post

        for index, title in enumerate((
            'Properly, Part 9: Stargate',
            'sg-1 at the manor',
            'SG 1',
            'The SGC',
            'SGA, Part 1',
            "Goa'uld",
            'The Goa\u2019uld at Hogwarts',
            'Jaffa',
            'ASGARD',
            "Tok'ra",
            'tokra',
            'Stargate Atlantis',
        )):
            post = article(str(800 + index), title)
            decision = qualify.classify_post(boring, post, {})
            self.assertEqual(decision.action, 'skip', title)
            self.assertEqual(decision.reason, qualify.STARGATE_REASON, title)
            self.assertTrue(decision.withhold, title)
            self.assertNotIn('preview_text', post['article'])
            self.assertNotIn('plain_text', post['article'])
            self.assertNotIn('plain_text', json.dumps(post))

        preview_only = article('830', 'Yearning is a two way street, Part 2', preview="A Tok'ra visits")
        self.assertEqual(
            qualify.classify_post(boring, preview_only, {}).reason, qualify.STARGATE_REASON)
        cover = article('831', 'Stay a while')
        cover['article']['cover_media'] = {'media_key': 'cv', 'alt_text': 'SG-1 gate'}
        self.assertEqual(qualify.classify_post(boring, cover, {}).reason, qualify.STARGATE_REASON)
        via_media = article('832', 'Settling in')
        via_media['article']['cover_media'] = 'cv2'
        media = {'cv2': {'media_key': 'cv2', 'alt_text': 'a Jaffa staff'}}
        self.assertEqual(
            qualify.classify_post(boring, via_media, media).reason, qualify.STARGATE_REASON)

        body_only = article(
            '833', 'Bloody Wednesday',
            plain='They opened the Stargate in the first scene.',
            text='Stargate crossover announcement')
        self.assertFalse(qualify.is_stargate_crossover(qualify.crossover_hint_text(body_only)))
        self.assertEqual(qualify.classify_post(boring, body_only, {}).action, 'add')
        myth = article('834', 'The Lost City of Atlantis', preview='An old myth.')
        self.assertEqual(qualify.classify_post(boring, myth, {}).action, 'add')
        show = article('835', 'Atlantis', preview='orders from the SGC')
        self.assertEqual(qualify.classify_post(boring, show, {}).reason, qualify.STARGATE_REASON)
        self.assertEqual(
            qualify.classify_post(boring, article('836', 'The Asgardian'), {}).action, 'add')

        photo = {'id': '837', 'author_id': author, 'text': 'Stargate fanart'}
        self.assertEqual(qualify.classify_post(boring, photo, {}).reason, 'not an X Article')

        auron = fresh(series_by_id(self.data, 'aurondarklords-malfoid-fics'))
        other = article_post('838', 'The Battle of Hogwarts: Stargate', auron['author']['id'])
        self.assertEqual(qualify.classify_post(auron, other, {}).action, 'add')
        stranger = fresh(boring)
        stranger['id'] = 'preview-other-prefix'
        stranger['author'] = {'id': '1', 'username': 'SomeoneElse'}
        self.assertEqual(
            qualify.classify_post(stranger, article('839', 'Stargate', preview='a quiet lane'), {}).action,
            'add')

        forced_post = article('840', "In Merlin's Name: Goauld")
        forced = qualify.force_include(qualify.classify_post(boring, forced_post, {}), ['840'])
        self.assertEqual(forced.action, 'add')
        self.assertFalse(forced.withhold)

        # The API client drops preview_text before qualify sees the page.
        early = article('841', 'Missed Opportunity, Part 3', preview='PREVIEWMARKER a Jaffa')
        early['article']['plain_text'] = 'BODYMARKER'
        page = {'data': [early], 'includes': {}}
        qualify.redact_page(page)
        qualify.redact_page(page)
        self.assertNotIn('preview_text', early['article'])
        self.assertNotIn('PREVIEWMARKER', json.dumps(page))
        self.assertNotIn('BODYMARKER', json.dumps(page))
        self.assertTrue(early.get('_stargate_crossover'))
        self.assertEqual(qualify.classify_post(boring, early, {}).reason, qualify.STARGATE_REASON)
        self.assertNotIn('_stargate_crossover', early)

        normal = article('842', 'A Brand New Story')
        crossover = article('843', 'The long way home, Part 2', preview='the Goauld')
        rows = auto_update.classify_pages(
            boring, [{'data': [crossover, normal], 'includes': {}}], set())
        self.assertEqual(rows[0][0].reason, qualify.STARGATE_REASON)
        self.assertEqual(rows[1][0].action, 'add')
        self.assertNotIn('843', auto_update.keep_ids(rows))
        self.assertIn('842', auto_update.keep_ids(rows))
        self.assertEqual(auto_update.remember_withheld(boring, rows), 0)
        self.assertEqual(boring.get('newest_post_id'), newest)
        self.assertNotIn('843', boring.get('skipped') or {})
        with self.assertNoLogs('malfoid.auto_update', level='WARNING'):
            included = auto_update.classify_pages(
                boring,
                [{'data': [article('843', 'The long way home, Part 2', preview='the Goauld')]}],
                {'843'})
        self.assertEqual(included[0][0].action, 'add')
        self.assertIn('843', auto_update.keep_ids(included))
        photo = {'id': '844', 'author_id': author, 'text': 'Stargate fanart'}
        with self.assertLogs('malfoid.auto_update', level='WARNING') as warned:
            stayed = auto_update.classify_pages(
                boring, [{'data': [photo], 'includes': {}}], {'844'})
        self.assertEqual(stayed[0][0].action, 'skip')
        self.assertIn('stays skipped', '\n'.join(warned.output))
        with self.assertLogs('malfoid.auto_update', level='INFO') as logs:
            adds, _uncertain = auto_update.log_rows(self.data, boring, rows)
        blob = '\n'.join(logs.output)
        self.assertIn('skipped: Stargate crossover (843)', blob)
        self.assertNotIn('reply to 843', blob)
        self.assertIn('reply to 842:', blob)
        self.assertNotIn('Goauld', blob)
        self.assertEqual(adds, 1)

    def test_comic_uncertainty_is_not_a_guess(self):
        comic = fresh(series_by_id(self.data, 'harrydraconias-malfoid-comics'))
        comic['chapters'] = [{
            'arc': 'year-7', 'chapter': 1, 'post_ids': ['100'],
            'title': 'Already', 'summary': 'Posted 2026-12-01.',
        }]
        author = comic['author']['id']

        def post(pid, text, refs=None, count=1):
            attach, media = panels(count)
            body = {
                'id': pid, 'author_id': author, 'text': text,
                'created_at': '2026-12-06T12:00:00.000Z',
                'attachments': attach,
            }
            if refs:
                body['referenced_tweets'] = refs
            return body, media

        year, media = post('910', 'Year 7, part 3:', count=1)
        decision = qualify.classify_post(comic, year, media)
        self.assertEqual(decision.action, 'add')
        self.assertIn('Year 7', decision.label)

        reply, media = post('911', 'thanks', [{'type': 'replied_to', 'id': '1'}])
        self.assertEqual(qualify.classify_post(comic, reply, media).reason, 'reply')
        repost, media = post('912', 'Year 7, part 4:', [{'type': 'retweeted', 'id': '1'}])
        self.assertEqual(qualify.classify_post(comic, repost, media).reason, 'repost')
        empty, _media = post('913', 'Year 8')
        empty.pop('attachments')
        self.assertEqual(qualify.classify_post(comic, empty, {}).reason, 'not a comic page')

        followers, media = post('914', 'thank you for 1,000 followers', count=4)
        decision = qualify.classify_post(comic, followers, media)
        self.assertEqual(decision.reason, qualify.FOLLOWER_REASON)
        self.assertTrue(decision.withhold)

        sketch, media = post('915', 'sketch')
        decision = qualify.classify_post(comic, sketch, media)
        self.assertEqual(decision.reason, qualify.ILLUSTRATION_REASON)
        self.assertTrue(decision.withhold)

        one, media = post('916', 'Harry waited in the corridor.')
        decision = qualify.classify_post(comic, one, media)
        self.assertEqual(decision.action, 'uncertain')
        self.assertTrue(decision.withhold)
        forced = qualify.force_include(decision, ['916'])
        self.assertEqual(forced.action, 'add')
        self.assertFalse(forced.withhold)

        many, media = post('917', 'Harry waited in the corridor.', count=4)
        decision = qualify.classify_post(comic, many, media)
        self.assertEqual(decision.action, 'add')
        self.assertFalse(decision.withhold)

        old, media = post('50', 'Year 1:')
        self.assertEqual(qualify.classify_post(comic, old, media).reason, 'not part of the listed comics')

    def test_deathly_hallows_heading_is_the_next_part(self):
        series = fresh(series_by_id(self.data, 'dapacemdomines-malfoid-comics'))
        author = series['author']['id']
        self.assertEqual(series['author']['username'], 'da_pacem')
        self.assertEqual(qualify.reply_word(series), 'All parts')

        def post(pid, text, refs=None, count=2):
            body = {
                'id': pid, 'author_id': author, 'text': text,
                'created_at': '2026-12-07T12:00:00.000Z',
            }
            media = {}
            if count:
                attach, media = panels(count)
                body['attachments'] = attach
            if refs:
                body['referenced_tweets'] = refs
            return body, media

        first, media = post('930', 'The very 1st #malfoid Deathly Hallows post.')
        decision = qualify.classify_post(series, first, media)
        self.assertEqual(decision.action, 'add')
        self.assertEqual(decision.label, 'Deathly Hallows Part 1')
        self.assertFalse(decision.withhold)

        for number, word in (
                (2, '2nd'), (3, '3rd'), (11, '11th'), (12, '12th'),
                (13, '13th'), (21, '21st'), (22, '22nd'), (23, '23rd')):
            body, media = post(str(930 + number), 'The %s #malfoid Deathly Hallows post.' % word, count=1)
            decision = qualify.classify_post(series, body, media)
            self.assertEqual(decision.action, 'add', word)
            self.assertEqual(decision.label, 'Deathly Hallows Part %d' % number)

        extra, media = post(
            '960',
            'The 14th #malfoid Deathly Hallows post. 3 strips. (Following up the courtyard scene)\n\n'
            '#malfoid #Malfoy #HarryPotter https://t.co/BfL54G7ERB')
        self.assertEqual(qualify.classify_post(series, extra, media).action, 'add')

        quoted, media = post(
            '961', 'The 27th #malfoid Deathly Hallows post. 2 strips.',
            [{'type': 'quoted', 'id': '960'}], count=1)
        decision = qualify.classify_post(series, quoted, media)
        self.assertEqual(decision.action, 'add')
        self.assertEqual(decision.label, 'Deathly Hallows Part 27')

        bonus, media = post(
            '2123861905957876181',
            'The next #malfoid Deathly Hallows post will be up tomorrow. '
            'For now, here are Harry and Dracy after the main story watching a movie')
        decision = qualify.classify_post(series, bonus, media)
        self.assertEqual(decision.action, 'skip')
        self.assertEqual(decision.reason, 'not part of the listed comics')
        self.assertFalse(decision.withhold)
        forced = qualify.force_include(decision, ['2123861905957876181'])
        self.assertEqual(forced.action, 'skip')

        reply, media = post('962', 'The 28th #malfoid Deathly Hallows post.', [{'type': 'replied_to', 'id': '1'}])
        self.assertEqual(qualify.classify_post(series, reply, media).reason, 'reply')
        repost, media = post('963', 'The 28th #malfoid Deathly Hallows post.', [{'type': 'retweeted', 'id': '1'}])
        self.assertEqual(qualify.classify_post(series, repost, media).reason, 'repost')
        empty, _media = post('964', 'The 28th #malfoid Deathly Hallows post.', count=0)
        self.assertEqual(qualify.classify_post(series, empty, {}).reason, 'not a comic page')
        other, media = post('965', 'Year 7, part 1:')
        self.assertEqual(qualify.classify_post(series, other, media).reason, 'not part of the listed comics')

        series['chapters'] = [{
            'arc': 'deathly-hallows', 'part': '13', 'post_ids': ['2125965957768355877'],
            'title': 'Deathly Hallows Part 13',
            'summary': 'The 13th Deathly Hallows post.',
        }]
        duplicate, media = post('2130000000000000001', 'The 13th #malfoid Deathly Hallows post. 4 strip.')
        decision = qualify.classify_post(series, duplicate, media)
        self.assertEqual(decision.action, 'skip')
        self.assertEqual(decision.reason, 'duplicate part 13')
        nxt, media = post('2130000000000000002', 'The 27th #malfoid Deathly Hallows post.', count=1)
        self.assertEqual(qualify.classify_post(series, nxt, media).action, 'add')

    def test_snippet_comics_use_the_caption_and_the_typo(self):
        series = {
            'id': 'preview-snippet-comics',
            'kind': 'comic',
            'ingest': 'comic',
            'snippets': True,
            'author': {'username': 'SnippetAuthor', 'id': '1', 'name': 'Snippet'},
            'chapters': [],
            'skipped': {},
            'excluded': {},
            'posts_cache': {},
            'arcs': [{'id': 'scenes', 'title': 'Scenes'}],
        }
        author = series['author']['id']
        self.assertTrue(series.get('snippets'))
        self.assertEqual(qualify.reply_word(series), 'All parts')
        fields = qualify.field_params(series)
        self.assertIn('variants', fields['media.fields'])
        self.assertIn('preview_image_url', fields['media.fields'])
        harry_fields = qualify.field_params(series_by_id(self.data, 'harrydraconias-malfoid-comics'))
        self.assertNotIn('variants', harry_fields['media.fields'])

        def post(pid, text, refs=None, count=1, video=False):
            body = {
                'id': pid, 'author_id': author, 'text': text,
                'created_at': '2026-12-0%sT12:00:00.000Z' % (pid[-1] if pid[-1] in '1234567' else '7'),
            }
            media = {}
            if video:
                key = 'vid' + pid
                body['attachments'] = {'media_keys': [key]}
                media = {key: {
                    'media_key': key, 'type': 'video', 'duration_ms': 21000,
                    'width': 966, 'height': 720,
                    'preview_image_url': 'https://pbs.twimg.com/amplify_video_thumb/x/img/p.jpg',
                    'variants': [{
                        'bit_rate': 832000, 'content_type': 'video/mp4',
                        'url': 'https://video.twimg.com/amplify_video/x/vid/a.mp4',
                    }],
                }}
            elif count:
                attach, media = panels(count)
                body['attachments'] = attach
            if refs:
                body['referenced_tweets'] = refs
            return body, media

        tagged, media = post('2127796753214882029', '#Malfoid\nIs there anyobody at the school NOT shipping them?')
        decision = qualify.classify_post(series, tagged, media)
        self.assertEqual(decision.action, 'add')
        self.assertEqual(decision.label, 'Is there anyobody at the school NOT shipping them?')

        typo, media = post('2129404653360332839', '#maldoid\nFor those unaware, Dudley is here.')
        decision = qualify.classify_post(series, typo, media)
        self.assertEqual(decision.action, 'add')
        self.assertEqual(decision.label, 'For those unaware, Dudley is here')

        clip, media = post('2128236879749550555', '#malfoid\nThis timeline got weird.', video=True)
        decision = qualify.classify_post(series, clip, media)
        self.assertEqual(decision.action, 'add')
        self.assertEqual(decision.label, 'This timeline got weird')

        bare, media = post('2129319511811874821', 'I forgot that I made this as a prequel.')
        self.assertEqual(qualify.classify_post(series, bare, media).reason, 'not a malfoid comic')
        quoted, media = post(
            '2129319511811874822', 'A prequel. #malfoid',
            [{'type': 'quoted', 'id': '1'}], video=True)
        self.assertEqual(qualify.classify_post(series, quoted, media).reason, 'quote post')
        reply, media = post('9', '#malfoid a reply', [{'type': 'replied_to', 'id': '1'}])
        self.assertEqual(qualify.classify_post(series, reply, media).reason, 'reply')
        repost, media = post('8', '#malfoid a repost', [{'type': 'retweeted', 'id': '1'}])
        self.assertEqual(qualify.classify_post(series, repost, media).reason, 'repost')
        empty, _media = post('7', '#malfoid no picture', count=0)
        self.assertEqual(qualify.classify_post(series, empty, {}).reason, 'not a comic page')

        harry = fresh(series_by_id(self.data, 'harrydraconias-malfoid-comics'))
        year_video, vmedia = post('9100', 'Year 7, part 9:', video=True)
        year_video['author_id'] = harry['author']['id']
        self.assertEqual(qualify.classify_post(harry, year_video, vmedia).reason, 'not a comic page')

        older, media = post('2127000000000000001', '#malfoid\nSeeing the kids off.')
        newer, nmedia = post('2128000000000000002', 'One last comic for tonight\n#malfoid', count=2)
        update.ingest_comics(series, [(newer, nmedia), (older, media), (quoted, {})])
        titles = [ch['title'] for ch in series['chapters']]
        self.assertEqual(titles, ['Seeing the kids off', 'One last comic for tonight'])
        self.assertEqual(
            [ch['post_ids'][0] for ch in series['chapters']],
            ['2127000000000000001', '2128000000000000002'])
        self.assertTrue(all(ch.get('slug') and 'chapter' not in ch and 'part' not in ch for ch in series['chapters']))
        self.assertTrue(all(not ch.get('needs_review') and not ch.get('text') for ch in series['chapters']))
        self.assertNotIn('new', [ch.get('arc') for ch in series['chapters']])
        self.assertEqual(series['skipped'].get(quoted['id']), 'quote post')
        side = update.load_sidecar(series)
        self.assertTrue(all('text' not in rec for rec in side.values()))
        self.assertEqual(side['2127000000000000001']['caption'], 'Seeing the kids off.')
        folder = os.path.join(update.ROOT, 'preview-snippet-comics')
        if os.path.isdir(folder):
            shutil.rmtree(folder)

    def test_starai_issue_labels_need_two_images(self):
        series = fresh(series_by_id(self.data, 'starais-malfoid-comics'))
        series['id'] = 'preview-starai-comics'
        author = series['author']['id']
        self.assertEqual(series['author']['username'], 'StarAIStarAI')
        self.assertEqual(series.get('comic_label'), 'starai')
        self.assertEqual(qualify.reply_word(series), 'All parts')

        def post(pid, text, refs=None, count=2):
            body = {
                'id': pid, 'author_id': author, 'text': text,
                'created_at': '2026-12-07T12:00:00.000Z',
            }
            media = {}
            if count:
                attach, media = panels(count)
                body['attachments'] = attach
            if refs:
                body['referenced_tweets'] = refs
            return body, media

        first, media = post(
            '2119968871834649021',
            'Draconia and Potter Comic (Part 1/2)\n\n#Malfoy #Malfoid #HarryPotter')
        decision = qualify.classify_post(series, first, media)
        self.assertEqual(decision.action, 'add')
        self.assertEqual(decision.label, 'Issue 001 Part 1')

        issue3, media = post(
            '2121728926707777836',
            'Draconia/Potter Comic Issue 003 (Part 1/3)\n\n#Malfoid', count=6)
        decision = qualify.classify_post(series, issue3, media)
        self.assertEqual(decision.action, 'add')
        self.assertEqual(decision.label, 'Issue 003 Part 1')
        later, media = post(
            '2122060245560410380',
            'Draconia/Potter Comic Issue 003 (Part 3/5)\n\n#Malfoid')
        self.assertEqual(qualify.classify_post(series, later, media).label, 'Issue 003 Part 3')

        covers, media = post(
            '2120681694508257646',
            'here is the Cover Page of Issue 1 + 2.\n\n#Malfoid')
        self.assertEqual(qualify.classify_post(series, covers, media).label, 'Covers')

        pages, media = post(
            '2129916498965590108',
            'New Pages \U0001f609\n\nShould i really continue it like this?\n\n#Malfoid', count=4)
        self.assertEqual(qualify.classify_post(series, pages, media).label, 'New Pages Part 1')

        named, media = post('2131000000000000001', 'Draconia/Potter Comic\n\n#Malfoid')
        self.assertEqual(qualify.classify_post(series, named, media).label, 'Issue 004 Part 1')

        one, media = post(
            '2131000000000000002',
            'Draconia/Potter Comic Issue 005 (Part 1/5)\n\n#Malfoid', count=1)
        decision = qualify.classify_post(series, one, media)
        self.assertEqual(decision.action, 'skip')
        self.assertEqual(decision.reason, 'single-image illustration')
        self.assertFalse(decision.withhold)
        forced = qualify.force_include(decision, ['2131000000000000002'])
        self.assertEqual(forced.action, 'skip')

        sketch, media = post('2131000000000000003', 'Kneel before your Queen\n\n#Malfoid', count=1)
        self.assertEqual(qualify.classify_post(series, sketch, media).reason, 'single-image illustration')
        angry, media = post('2131000000000000004', 'Angry Malfoid\n\n#Malfoid', count=2)
        self.assertEqual(qualify.classify_post(series, angry, media).reason, 'not part of the listed comics')

        reply, media = post(
            '2131000000000000005',
            'Draconia/Potter Comic Issue 005 (Part 1/5)\n\n#Malfoid',
            [{'type': 'replied_to', 'id': '1'}])
        self.assertEqual(qualify.classify_post(series, reply, media).reason, 'reply')
        repost, media = post(
            '2131000000000000006',
            'New Pages\n\n#Malfoid',
            [{'type': 'retweeted', 'id': '1'}])
        self.assertEqual(qualify.classify_post(series, repost, media).reason, 'repost')
        bare, media = post('2131000000000000007', 'New Pages')
        self.assertEqual(qualify.classify_post(series, bare, media).reason, 'not part of the listed comics')

        series['chapters'] = [{
            'arc': 'issue-001', 'part': '5', 'post_ids': ['2120629622706512184'],
            'title': 'Issue 001 Part 5',
        }]
        duplicate, media = post(
            '2120629439058923864',
            'Draconia and Potter Comic (Part 5/5)\n\n#Malfoid')
        decision = qualify.classify_post(series, duplicate, media)
        self.assertEqual(decision.action, 'skip')
        self.assertEqual(decision.reason, 'duplicate part 5')

        blank = fresh(series_by_id(self.data, 'starais-malfoid-comics'))
        blank['id'] = 'preview-starai-ingest'
        blank['chapters'] = []
        blank['skipped'] = {'2120629439058923864': 'near-duplicate of part 5'}
        rows = []
        for pid, text, count in (
                ('2120629439058923864', 'Draconia and Potter Comic (Part 5/5)\n\n#Malfoid', 4),
                ('2120629622706512184', 'Draconia and Potter Comic (Part 5/5)\n\n#Malfoid', 4),
                ('2120681694508257646', 'Cover Page of Issue 1 + 2.\n\n#Malfoid', 2),
                ('2120795258439061615', 'Draconia/Potter Comic Issue 002 (Part 1/5)\n\n#Malfoid', 4),
                ('2129916498965590108', 'New Pages\n\n#Malfoid', 4),
                ('2132000000000000001', 'New Pages again\n\n#Malfoid', 4),
                ('2132000000000000002', 'Give me your Neck Potter\n\n#Malfoid', 1),
        ):
            body, media = post(pid, text, count=count)
            body['author_id'] = blank['author']['id']
            rows.append((body, media))
        try:
            update.ingest_comics(blank, rows)
            titles = [(ch['arc'], ch['part'], ch['title']) for ch in blank['chapters']]
            self.assertEqual(titles, [
                ('issue-001', '0', 'Covers'),
                ('issue-001', '5', 'Issue 001 Part 5'),
                ('issue-002', '1', 'Issue 002 Part 1'),
                ('new-pages', '1', 'New Pages Part 1'),
                ('new-pages', '2', 'New Pages Part 2'),
            ])
            self.assertEqual([a['id'] for a in blank['arcs'] if a['id'] == 'new-pages'], ['new-pages'])
            self.assertLess(
                [a['id'] for a in blank['arcs']].index('issue-002'),
                [a['id'] for a in blank['arcs']].index('new-pages'))
            self.assertTrue(all(not ch.get('needs_review') and not ch.get('text') for ch in blank['chapters']))
            self.assertNotIn('new', [ch.get('arc') for ch in blank['chapters']])
            self.assertEqual(blank['skipped'].get('2120629439058923864'), 'near-duplicate of part 5')
            self.assertEqual(blank['skipped'].get('2132000000000000002'), 'single-image illustration')
            side = update.load_sidecar(blank)
            self.assertTrue(all('text' not in rec for rec in side.values()))
            self.assertEqual(len(side['2120681694508257646']['media']), 2)
            self.assertNotIn('needs_review', json.dumps(blank['chapters']))
        finally:
            folder = os.path.join(update.ROOT, 'preview-starai-ingest')
            if os.path.isdir(folder):
                shutil.rmtree(folder)

    def test_deathly_hallows_ingest_keeps_the_caption(self):
        series = {
            'id': 'preview-deathly-hallows',
            'kind': 'comic',
            'ingest': 'comic',
            'author': {'id': '1011144343673921536', 'username': 'da_pacem', 'name': 'DaPacemDomine'},
            'part_headings': [{'arc': 'deathly-hallows', 'name': 'Deathly Hallows'}],
            'arcs': [{'id': 'deathly-hallows', 'title': 'Deathly Hallows'}],
            'chapters': [],
            'skipped': {},
            'newest_post_id': '0',
        }
        attach, media = panels(2)
        latest = {
            'id': '2125965957768355877',
            'author_id': series['author']['id'],
            'created_at': '2026-11-26T14:52:37.000Z',
            'text': 'The 13th #malfoid Deathly Hallows post. 4 strip. '
                    '(The courtyard scene continued. More to come) \n\n#malfoid https://t.co/cZfTpSdjry',
            'edit_history_tweet_ids': ['2125963235715334552', '2125965957768355877'],
            'attachments': attach,
            'referenced_tweets': [{'type': 'quoted', 'id': '2125657988266697035'}],
        }
        bonus = {
            'id': '2123861905957876181',
            'author_id': series['author']['id'],
            'created_at': '2026-11-20T19:31:52.000Z',
            'text': 'The next #malfoid Deathly Hallows post will be up tomorrow.',
            'attachments': {'media_keys': ['mk0']},
        }
        try:
            update.ingest_comics(series, [(latest, media), (bonus, media)])
            self.assertEqual(len(series['chapters']), 1)
            added = series['chapters'][0]
            self.assertEqual(added['arc'], 'deathly-hallows')
            self.assertEqual(added['part'], '13')
            self.assertEqual(added['post_ids'], ['2125965957768355877'])
            self.assertEqual(added['title'], 'Deathly Hallows Part 13')
            self.assertEqual(
                added['summary'],
                'The 13th Deathly Hallows post. 4 strip. (The courtyard scene continued. More to come)')
            self.assertNotIn('needs_review', added)
            self.assertNotIn('text', added)
            self.assertNotIn('arc "new"', json.dumps(series))
            self.assertNotIn('not yet placed', json.dumps(series).lower())
            self.assertEqual(series['skipped'].get('2125963235715334552'), 'earlier edit of part 13')
            self.assertEqual(series['skipped'].get('2123861905957876181'), 'not part of the listed comics')
            side = update.load_sidecar(series)
            rec = side['2125965957768355877']
            self.assertNotIn('text', rec)
            self.assertTrue(rec['caption'].startswith('The 13th Deathly Hallows post.'))
            self.assertEqual(len(rec['media']), 2)
            self.assertNotIn('2125657988266697035', json.dumps(rec))
        finally:
            folder = os.path.join(update.ROOT, 'preview-deathly-hallows')
            if os.path.isdir(folder):
                shutil.rmtree(folder)

    def test_karla_comics_are_numbered_pages(self):
        ids = [series['id'] for series in self.data['series']]
        self.assertIn('karlas-malfoid-comics', ids)
        self.assertNotIn('karlas-malfoid-shorts', ids)
        karla = fresh(series_by_id(self.data, 'karlas-malfoid-comics'))
        post = {
            'id': '9001',
            'author_id': '2009643135618756609',
            'created_at': '2026-12-31T00:00:00.000Z',
            'text': 'Malfoid',
            'attachments': {'media_keys': ['m1']},
        }
        media = {'m1': dict(PHOTO, media_key='m1')}
        decision = qualify.classify_post(karla, post, media)
        self.assertEqual(decision.action, 'add')
        self.assertTrue(decision.label.startswith('Comic '))
        reply = dict(post, id='9002', referenced_tweets=[{'type': 'replied_to', 'id': '1'}])
        skipped = qualify.classify_post(karla, reply, media)
        self.assertEqual(skipped.action, 'skip')
        chosen = auto_update.select_series(self.data, [])
        self.assertTrue(any(series['id'] == 'karlas-malfoid-comics' for series in chosen))
        self.assertTrue(all(not update.removed_series_reason(series) for series in chosen))

    def test_ingest_places_what_qualify_accepts(self):
        auron = {
            'id': 'preview-fic',
            'kind': 'mixed',
            'ingest': 'fic',
            'author': {'id': '1349059326346932224', 'username': 'Aurondarklord'},
            'arcs': [{'id': 'battle-of-hogwarts', 'title': 'The Battle of Hogwarts'}],
            'chapters': [{
                'arc': 'battle-of-hogwarts', 'kind': 'article', 'post_ids': ['1'],
                'title': 'The Battle of Hogwarts: Already',
                'article_title': 'The Battle of Hogwarts: Already',
            }],
            'skipped': {},
            'excluded': {},
            'non_fic_article_titles': ['Unforgivable Curses: What it means to "mean it".'],
            'newest_post_id': '1',
        }
        post = article_post('710', 'The Battle of Hogwarts: Next Skirmish', auron['author']['id'])
        self.assertEqual(qualify.classify_post(auron, post, {}).action, 'add')
        blocked = article_post('711', 'Unforgivable Curses: What it means to "mean it".', auron['author']['id'])
        self.assertEqual(qualify.classify_post(auron, blocked, {}).action, 'skip')
        update.ingest_fics(auron, [(post, {})])
        added = auron['chapters'][-1]
        self.assertEqual(added['arc'], 'battle-of-hogwarts')
        self.assertNotIn('needs_review', added)
        self.assertNotIn('plain_text', json.dumps(added))
        self.assertNotIn('text', added)

        comic = {
            'id': 'preview-comic-uncertain',
            'kind': 'comic',
            'ingest': 'comic',
            'author': {'id': '2114290059490844672', 'username': 'HarryDraconia'},
            'arcs': [{'id': 'year-7', 'title': 'Year 7'}],
            'chapters': [{
                'arc': 'year-7', 'chapter': 1, 'post_ids': ['300'],
                'title': 'Listed', 'summary': 'Posted 2026-12-01.',
            }],
            'skipped': {},
            'newest_post_id': '300',
        }
        attach, media = panels(1)
        guess = {
            'id': '720', 'author_id': comic['author']['id'],
            'created_at': '2026-12-06T12:00:00.000Z',
            'text': 'A quiet panel.',
            'attachments': attach,
        }
        decision = qualify.classify_post(comic, guess, media)
        self.assertEqual(decision.action, 'uncertain')
        try:
            update.ingest_comics(comic, [(guess, media)])
            self.assertTrue(any(ch.get('post_ids') == ['720'] for ch in comic['chapters']))
            self.assertTrue(all(not ch.get('needs_review') for ch in comic['chapters']))
            self.assertNotIn('"text"', json.dumps(comic['chapters']))
        finally:
            folder = os.path.join(update.ROOT, 'preview-comic-uncertain')
            if os.path.isdir(folder):
                shutil.rmtree(folder)

    def test_duplicate_reply_detection(self):
        marker = 'rguillimanxiii.github.io/malfoid-reader/flirt/'
        reply = {
            'id': '50', 'author_id': '9',
            'text': 'All parts: https://rguillimanxiii.github.io/malfoid-reader/flirt/?v=62b88615',
            'referenced_tweets': [{'type': 'replied_to', 'id': '40'}],
        }
        self.assertTrue(xapi.tweet_is_series_reply(reply, '40', marker, '9'))
        self.assertFalse(xapi.tweet_is_series_reply(reply, '41', marker, '9'))
        self.assertFalse(xapi.tweet_is_series_reply(reply, '40', marker, '8'))
        other = dict(reply, text='All parts: https://rguillimanxiii.github.io/malfoid-reader/silver-and-mud/?v=62b88615')
        self.assertFalse(xapi.tweet_is_series_reply(other, '40', marker, '9'))

    def test_dotenv_does_not_override_or_echo(self):
        path = tempfile.NamedTemporaryFile('w', delete=False, encoding='utf-8')
        try:
            path.write('X_BEARER_TOKEN=from-file\n# comment\nNOT_A_SECRET=1\n')
            path.close()
            previous = os.environ.get('X_BEARER_TOKEN')
            os.environ['X_BEARER_TOKEN'] = 'already'
            try:
                xapi.load_dotenv(path.name)
                self.assertEqual(os.environ['X_BEARER_TOKEN'], 'already')
            finally:
                if previous is None:
                    os.environ.pop('X_BEARER_TOKEN', None)
                else:
                    os.environ['X_BEARER_TOKEN'] = previous
        finally:
            os.remove(path.name)


class PlannerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = load_data()
        cls.disk = open(update.DATA, 'rb').read()

    def tearDown(self):
        self.assertEqual(open(update.DATA, 'rb').read(), self.disk)

    def test_push_is_never_forced(self):
        self.assertEqual(auto_update.GIT_PUSH, ['push', 'origin', 'master'])
        self.assertNotIn('--force', auto_update.GIT_PUSH)
        self.assertNotIn('-f', auto_update.GIT_PUSH)
        with mock.patch('auto_update.subprocess.run') as run:
            with self.assertRaises(SystemExit):
                auto_update.run_git(['push', '--force', 'origin', 'master'])
            run.assert_not_called()

    def test_forbidden_paths(self):
        self.assertTrue(auto_update.forbidden_path('.env'))
        self.assertTrue(auto_update.forbidden_path('.cache/pending-replies.json'))
        self.assertTrue(auto_update.forbidden_path('resp_veydrick.resp.json'))
        self.assertFalse(auto_update.forbidden_path('.env.example'))
        self.assertFalse(auto_update.forbidden_path('chapters.json'))
        self.assertFalse(auto_update.forbidden_path('index.html'))

    def test_new_chapters_are_the_ones_without_a_mark(self):
        data = {'series': [{'id': 's', 'chapters': [
            {'post_ids': ['1'], auto_update.MARK: True},
            {'post_ids': ['2'], 'title': 'Chapter 2'},
        ]}]}
        found = auto_update.collect_new(data)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0][1]['post_ids'], ['2'])
        self.assertNotIn(auto_update.MARK, data['series'][0]['chapters'][0])

    def test_needs_review_aborts(self):
        data = {'series': [{'id': 's', 'chapters': [
            {'post_ids': ['3'], 'needs_review': True},
        ]}]}
        with self.assertRaises(SystemExit):
            auto_update.collect_new(data)

    def test_wait_polls_until_the_post_id_is_served(self):
        calls = {'n': 0}

        def fetch(url):
            calls['n'] += 1
            if calls['n'] == 1:
                return 'not yet', 200
            return 'status/42 is live', 200

        slept = []
        pending = auto_update.wait_for_pages(
            [('https://rguillimanxiii.github.io/malfoid-reader/flirt/year-4/chapter-33/', '42')],
            30, fetch, slept.append)
        self.assertEqual(pending, [])
        self.assertEqual(calls['n'], 2)
        self.assertTrue(slept)

    def test_wait_timeout_does_not_spin_when_the_budget_is_zero(self):
        def fetch(url):
            raise AssertionError('should not fetch after the deadline')

        pending = auto_update.wait_for_pages([('https://example.test/', '7')], 0, fetch, lambda _s: None)
        self.assertEqual(pending, [('https://example.test/', '7')])

    def test_send_skips_a_reply_that_is_already_there(self):
        series = series_by_id(self.data, 'silver-and-mud')
        item = {
            'series_id': series['id'],
            'post_id': '4242',
            'text': qualify.reply_text(self.data, series, SHA),
        }
        self.assertTrue(auto_update.valid_reply(self.data, item))
        bad = dict(item, text='Go read my site')
        self.assertFalse(auto_update.valid_reply(self.data, bad))

        class Fake(object):
            def __init__(self):
                self.posted = []

            def can_post(self):
                return True

            def already_replied(self, tweet_id, marker):
                return tweet_id == '4242'

            def post_reply(self, tweet_id, text):
                self.posted.append((tweet_id, text))
                return '1'

        fake = Fake()
        unsent, failed = auto_update.send_replies(fake, self.data, [item], True, lambda *_args: True)
        self.assertEqual(fake.posted, [])
        self.assertEqual(unsent, [])
        self.assertFalse(failed)
        fake.already_replied = lambda tweet_id, marker: False
        unsent, failed = auto_update.send_replies(fake, self.data, [item], False, lambda *_args: False)
        self.assertEqual(fake.posted, [])
        self.assertEqual(unsent, [item])
        unsent, failed = auto_update.send_replies(fake, self.data, [item], True, lambda *_args: False)
        self.assertEqual(fake.posted, [('4242', item['text'])])
        self.assertEqual(unsent, [])

    def test_dry_run_with_a_mocked_api_does_not_write(self):
        love = series_by_id(self.data, 'love-at-second-sight')
        author = love['author']['id']

        class Fake(object):
            def __init__(self):
                self.posted = []

            def fetch_user_posts(self, series):
                if series['id'] != 'love-at-second-sight':
                    return []
                return [{
                    'data': [
                        {
                            'id': '3001',
                            'author_id': author,
                            'created_at': '2026-12-06T12:00:00.000Z',
                            'text': 'up',
                            'article': {
                                'title': 'Love at Second Sight Chapter 99',
                                'rest_id': '990099',
                                'plain_text': 'SECRET BODY SHOULD NOT LEAK',
                                'preview_text': 'SECRET PREVIEW',
                            },
                        },
                        {
                            'id': '3002',
                            'author_id': author,
                            'text': 'nice chapter',
                            'referenced_tweets': [{'type': 'replied_to', 'id': '1'}],
                        },
                    ],
                    'includes': {},
                }]

            def fetch_tweets_by_ids(self, ids):
                return {'data': [], 'includes': {}}

            def can_post(self):
                return True

            def post_reply(self, tweet_id, text):
                self.posted.append(text)
                return '1'

        fake = Fake()
        with self.assertLogs('malfoid.auto_update', level='INFO') as logs:
            code = auto_update.run(
                ['--series', 'love-at-second-sight'],
                client=fake, isatty=False)
        self.assertEqual(code, 0)
        self.assertEqual(fake.posted, [])
        blob = '\n'.join(logs.output)
        self.assertIn('add 3001 Chapter 99', blob)
        self.assertIn('skip 3002 [reply]', blob)
        self.assertIn(
            'reply to 3001: Story index: https://rguillimanxiii.github.io/malfoid-reader/love-at-second-sight/?v=<sha8>',
            blob)
        self.assertIn('Dry run.', blob)
        self.assertNotIn('SECRET BODY', blob)
        self.assertNotIn('SECRET PREVIEW', blob)
        self.assertNotIn('plain_text', blob)
        self.assertEqual(open(update.DATA, 'rb').read(), self.disk)

    def test_dry_run_logs_a_stargate_skip_and_does_not_reply(self):
        boring = series_by_id(self.data, 'boringbattlecrys-malfoid-stories')
        author = boring['author']['id']

        class Fake(object):
            def __init__(self):
                self.posted = []

            def fetch_user_posts(self, series):
                if series['id'] != 'boringbattlecrys-malfoid-stories':
                    return []
                crossover = article_post('9100', 'Missed Opportunity, Part 9', author)
                crossover['article']['preview_text'] = 'PREVIEWMARKER the Tok\'ra'
                crossover['article']['plain_text'] = 'BODYMARKER opened a Stargate'
                normal = article_post('9101', 'A Brand New Story', author)
                normal['article']['preview_text'] = 'Just a story.'
                normal['article']['plain_text'] = 'BODYMARKER too'
                return [{'data': [crossover, normal], 'includes': {}}]

            def fetch_tweets_by_ids(self, ids):
                return {'data': [], 'includes': {}}

            def can_post(self):
                return True

            def post_reply(self, tweet_id, text):
                self.posted.append(text)
                return '1'

        fake = Fake()
        with self.assertLogs('malfoid.auto_update', level='INFO') as logs:
            code = auto_update.run(
                ['--series', 'boringbattlecrys-malfoid-stories'],
                client=fake, isatty=False)
        self.assertEqual(code, 0)
        self.assertEqual(fake.posted, [])
        blob = '\n'.join(logs.output)
        self.assertIn('skipped: Stargate crossover (9100)', blob)
        self.assertIn('add 9101 A Brand New Story', blob)
        self.assertNotIn('reply to 9100', blob)
        self.assertIn(
            'reply to 9101: Story index: https://rguillimanxiii.github.io/malfoid-reader/'
            'boringbattlecrys-malfoid-stories/?v=<sha8>',
            blob)
        self.assertIn('Dry run.', blob)
        self.assertNotIn('PREVIEWMARKER', blob)
        self.assertNotIn('BODYMARKER', blob)
        self.assertNotIn('plain_text', blob)
        self.assertEqual(open(update.DATA, 'rb').read(), self.disk)

    def test_post_without_a_terminal_refuses_before_fetching(self):
        class Fake(object):
            def fetch_user_posts(self, series):
                raise AssertionError('fetched during a refused post')

        code = auto_update.run(['--post'], client=Fake(), isatty=False)
        self.assertEqual(code, 2)

    def test_unknown_series_is_an_error(self):
        code = auto_update.run(['--series', 'karlas-malfoid-shorts'], client=object(), isatty=False)
        self.assertEqual(code, 1)
        code = auto_update.run(['--series', 'cliffcosmics-malfoid-comics'], client=object(), isatty=False)
        self.assertEqual(code, 1)


if __name__ == '__main__':
    unittest.main()

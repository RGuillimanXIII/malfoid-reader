#!/usr/bin/env python3
"""X API v2 reads and reply posts for the local auto-update script.

Reads use an app bearer token when one is set, otherwise an OAuth 2.0 user
access token, otherwise OAuth 1.0a user-context keys. Posting a reply needs
user context: OAuth 1.0a (API key, secret, access token, access secret) or
an OAuth 2.0 user access token with tweet.write. The app-only bearer cannot
post. Tokens are read from the environment or a gitignored .env file.
"""
import os
import re
import time

import requests

import qualify
import update

API_BASE = 'https://api.x.com'
USER_AGENT = 'malfoid-reader auto-update'
ENV_NAMES = (
    'X_BEARER_TOKEN',
    'X_API_KEY',
    'X_API_SECRET',
    'X_ACCESS_TOKEN',
    'X_ACCESS_TOKEN_SECRET',
    'X_USER_ACCESS_TOKEN',
)
# Drop a query field the product rejects, then retry. Article fields are new
# enough that a token can 400 on them while the rest of the payload is valid.
REJECTED_FIELD_RE = re.compile(r'\[([A-Za-z0-9_.]+)\]')
SECRET_RE = re.compile(r'(bearer\s+)[A-Za-z0-9%._\-]{8,}', re.I)


class XAPIError(Exception):
    def __init__(self, message, status=None):
        super(XAPIError, self).__init__(message)
        self.status = status


def load_dotenv(path):
    """Load KEY=VALUE lines. Existing environment variables win. Never logs values."""
    if not path or not os.path.isfile(path):
        return
    with open(path, encoding='utf-8') as handle:
        for line in handle:
            line = line.strip()
            if not line or line.startswith('#') or '=' not in line:
                continue
            key, value = line.split('=', 1)
            key = key.strip()
            if not key or key in os.environ:
                continue
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            os.environ[key] = value


def scrub(text):
    """Shorten an error body and drop anything that looks like a token or article text."""
    text = SECRET_RE.sub(r'\1…', text or '')
    text = re.sub(
        r'"(?:plain_text|preview_text)"\s*:\s*"(?:\\.|[^"\\])*"',
        '"plain_text":""',
        text)
    return text[:400]


def tweet_is_series_reply(tweet, in_reply_to, marker, author_id=None):
    """True when this tweet is the owner's reply and it already cites the series URL."""
    if not isinstance(tweet, dict):
        return False
    if author_id and str(tweet.get('author_id') or '') not in ('', str(author_id)):
        return False
    text = tweet.get('text') or ''
    if marker not in text:
        return False
    refs = update.ref_map(tweet)
    replied = str(refs.get('replied_to') or '')
    target = str(in_reply_to)
    if replied:
        return replied == target
    return str(tweet.get('conversation_id') or '') == target


class XClient(object):
    def __init__(self, session=None, read_auth=None, write_auth=None, bearer=None,
                 user_token=None, api_base=API_BASE):
        self.session = session or requests.Session()
        self.session.headers.setdefault('User-Agent', USER_AGENT)
        self.read_auth = read_auth
        self.write_auth = write_auth
        self.bearer = bearer or ''
        self.user_token = user_token or ''
        self.api_base = api_base.rstrip('/')
        self._me = None

    @classmethod
    def from_env(cls, env_path=None):
        if env_path is None:
            env_path = os.path.join(update.ROOT, '.env')
        load_dotenv(env_path)
        bearer = os.environ.get('X_BEARER_TOKEN', '').strip()
        user_token = os.environ.get('X_USER_ACCESS_TOKEN', '').strip()
        key = os.environ.get('X_API_KEY', '').strip()
        secret = os.environ.get('X_API_SECRET', '').strip()
        token = os.environ.get('X_ACCESS_TOKEN', '').strip()
        token_secret = os.environ.get('X_ACCESS_TOKEN_SECRET', '').strip()
        oauth1 = None
        if key and secret and token and token_secret:
            try:
                from requests_oauthlib import OAuth1
            except ImportError:
                raise XAPIError(
                    'OAuth 1.0a keys are set but requests-oauthlib is not installed. '
                    'Run: python3 -m pip install -r requirements.txt')
            oauth1 = OAuth1(key, secret, token, token_secret)
        read_auth = None
        read_bearer = bearer or user_token
        if not read_bearer and oauth1 is None:
            raise XAPIError(
                'No X read credentials. Set X_BEARER_TOKEN, or X_USER_ACCESS_TOKEN, '
                'or X_API_KEY, X_API_SECRET, X_ACCESS_TOKEN, and X_ACCESS_TOKEN_SECRET. '
                'See .env.example.')
        write_auth = oauth1
        write_token = '' if oauth1 is not None else user_token
        return cls(
            read_auth=read_auth, write_auth=write_auth,
            bearer=read_bearer, user_token=write_token)

    def can_post(self):
        return self.write_auth is not None or bool(self.user_token)

    def _request(self, method, path, params=None, json_body=None, write=False):
        url = self.api_base + path
        headers = {}
        auth = None
        if write:
            if self.write_auth is not None:
                auth = self.write_auth
            elif self.user_token:
                headers['Authorization'] = 'Bearer ' + self.user_token
            else:
                raise XAPIError(
                    'Posting a reply needs user context. Set the OAuth 1.0a access '
                    'token pair, or X_USER_ACCESS_TOKEN with tweet.write. '
                    'X_BEARER_TOKEN cannot post.')
        elif self.bearer:
            headers['Authorization'] = 'Bearer ' + self.bearer
        elif self.write_auth is not None:
            auth = self.write_auth
        else:
            raise XAPIError('No X read credentials.')
        delays = (0, 2, 5)
        last = None
        for attempt, delay in enumerate(delays):
            if delay:
                time.sleep(delay)
            try:
                response = self.session.request(
                    method, url, params=params, json=json_body,
                    headers=headers, auth=auth, timeout=45)
            except requests.RequestException as exc:
                last = XAPIError('X API request failed: %s' % scrub(str(exc)))
                continue
            if response.status_code == 429 and attempt < len(delays) - 1:
                wait = _retry_wait(response)
                if wait is None:
                    last = XAPIError('X API rate limited and no short reset was given.', 429)
                    break
                time.sleep(wait)
                continue
            if response.status_code >= 500 and attempt < len(delays) - 1:
                last = XAPIError('X API %s' % response.status_code, response.status_code)
                continue
            if response.status_code >= 400:
                raise XAPIError(
                    'X API %s %s: %s' % (response.status_code, path, scrub(response.text)),
                    response.status_code)
            try:
                payload = response.json()
            except ValueError:
                raise XAPIError('X API returned non-JSON from %s' % path, response.status_code)
            return payload
        raise last or XAPIError('X API request failed')

    def _get(self, path, params):
        """GET, dropping a rejected field a few times. Article bodies are stripped."""
        params = dict(params or {})
        for _ in range(4):
            try:
                page = self._request('GET', path, params=params)
            except XAPIError as exc:
                if exc.status != 400:
                    raise
                dropped = _drop_rejected_param(params, str(exc))
                if not dropped:
                    raise
                continue
            return qualify.redact_page(page)
        raise XAPIError('X API kept rejecting query fields for %s' % path, 400)

    def fetch_user_posts(self, series):
        """Posts newer than series newest_post_id. Retweets are excluded.

        This is the user-timeline form of the README search
        `from:<username> -is:retweet` with since_id. Pages follow
        meta.next_token as pagination_token. Each returned page is redacted.
        """
        author = series.get('author') or {}
        user_id = str(author.get('id') or '')
        username = author.get('username') or ''
        if update.post_is_removed({'author_id': user_id, 'username': username}):
            raise XAPIError("Refusing to fetch @%s. Karla's Malfoid Shorts is not a series." % username)
        if update.removed_series_reason(series):
            raise XAPIError('Refusing to fetch a removed series.')
        since_id = str(series.get('newest_post_id') or '')
        if not user_id.isdigit() or not since_id.isdigit():
            raise XAPIError('Series %s needs a numeric author id and newest_post_id.' % series.get('id'))
        params = qualify.field_params(series)
        params.update({
            'since_id': since_id,
            'max_results': '25',
            'exclude': 'retweets',
        })
        return self._paginate('/2/users/%s/tweets' % user_id, params)

    def fetch_tweets_by_ids(self, ids):
        """Lookup used by --include when the post is older than the timeline page."""
        clean = []
        for raw in ids or []:
            text = str(raw).strip()
            if text.isdigit() and text not in clean:
                clean.append(text)
        if not clean:
            return {'data': [], 'includes': {}}
        params = qualify.union_field_params()
        pages = []
        for start in range(0, len(clean), 100):
            chunk = clean[start:start + 100]
            params['ids'] = ','.join(chunk)
            pages.append(self._get('/2/tweets', params))
        if len(pages) == 1:
            return pages[0]
        data = []
        media = []
        for page in pages:
            data.extend(page.get('data') or [])
            media.extend(((page.get('includes') or {}).get('media')) or [])
        return qualify.redact_page({'data': data, 'includes': {'media': media}})

    def _paginate(self, path, params):
        pages = []
        seen = set()
        token = None
        for _ in range(40):
            query = dict(params)
            if token:
                query['pagination_token'] = token
            page = self._get(path, query)
            pages.append(page)
            token = ((page.get('meta') or {}).get('next_token')) or ''
            if not token:
                break
            if token in seen:
                raise XAPIError('X API repeated pagination_token; stopping.')
            seen.add(token)
        else:
            raise XAPIError('X API pagination exceeded 40 pages.')
        return pages

    def me(self):
        if self._me:
            return self._me
        payload = self._request('GET', '/2/users/me', params={'user.fields': 'id,username'}, write=True)
        user = payload.get('data') or {}
        if not user.get('id') or not user.get('username'):
            raise XAPIError('X API /2/users/me did not return the owner id and username.')
        self._me = {'id': str(user['id']), 'username': user['username']}
        return self._me

    def already_replied(self, tweet_id, marker):
        """True when the owner already replied to tweet_id with this series URL.

        Recent search covers the conversation. The owner's recent posts cover
        a reply that search does not return. A lookup failure refuses the post
        rather than risking a duplicate.
        """
        owner = self.me()
        tweet_id = str(tweet_id)
        if self._conversation_has_reply(tweet_id, marker, owner):
            return True
        if self._timeline_has_reply(tweet_id, marker, owner):
            return True
        return False

    def _conversation_has_reply(self, tweet_id, marker, owner):
        query = 'conversation_id:%s from:%s is:reply' % (tweet_id, owner['username'])
        params = {
            'query': query,
            'max_results': '25',
            'tweet.fields': 'author_id,conversation_id,referenced_tweets,text',
        }
        try:
            pages = self._paginate('/2/tweets/search/recent', params)
        except XAPIError as exc:
            # Recent search is a paid product on some apps. The timeline check
            # still runs. Other errors must stop the post.
            if exc.status in (400, 402, 403):
                return False
            raise
        return _pages_have_reply(pages, tweet_id, marker, owner['id'])

    def _timeline_has_reply(self, tweet_id, marker, owner):
        params = {
            'max_results': '100',
            'exclude': 'retweets',
            'tweet.fields': 'author_id,conversation_id,referenced_tweets,text',
            'expansions': 'referenced_tweets.id',
        }
        pages = []
        token = None
        seen = set()
        for _ in range(4):
            query = dict(params)
            if token:
                query['pagination_token'] = token
            page = self._get('/2/users/%s/tweets' % owner['id'], query)
            pages.append(page)
            if _pages_have_reply([page], tweet_id, marker, owner['id']):
                return True
            token = ((page.get('meta') or {}).get('next_token')) or ''
            if not token or token in seen:
                break
            seen.add(token)
        return False

    def post_reply(self, tweet_id, text):
        if not self.can_post():
            raise XAPIError(
                'Posting a reply needs OAuth 1.0a user keys or X_USER_ACCESS_TOKEN.')
        body = {
            'text': text,
            'reply': {'in_reply_to_tweet_id': str(tweet_id)},
        }
        payload = self._request('POST', '/2/tweets', json_body=body, write=True)
        posted = (payload.get('data') or {}).get('id')
        if not posted:
            raise XAPIError('X API accepted the reply but returned no id.')
        return str(posted)


def _pages_have_reply(pages, tweet_id, marker, author_id):
    for post, _media in qualify.iter_posts(pages):
        if tweet_is_series_reply(post, tweet_id, marker, author_id):
            return True
    return False


def _retry_wait(response):
    reset = response.headers.get('x-rate-limit-reset')
    if not reset or not str(reset).isdigit():
        return None
    wait = int(reset) - int(time.time()) + 1
    if wait < 1:
        return 1
    if wait > 90:
        return None
    return wait


def _drop_rejected_param(params, message):
    """Remove one field named in a 400 body. Returns True when params changed."""
    match = REJECTED_FIELD_RE.search(message or '')
    if not match:
        return False
    name = match.group(1)
    changed = False
    for key in ('tweet.fields', 'expansions', 'media.fields', 'user.fields'):
        raw = params.get(key)
        if not raw:
            continue
        parts = [part for part in raw.split(',') if part and part != name]
        if len(parts) != len(raw.split(',')):
            if parts:
                params[key] = ','.join(parts)
            else:
                params.pop(key, None)
            changed = True
    return changed

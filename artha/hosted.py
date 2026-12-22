"""The password and limits for a site other people can reach. artha/share.py turns this on by setting ARTHA_SITE. Without it none of this is used.
    ARTHA_SITE       the site's address without https://
    ARTHA_PASSWORD   the password. It is never stored or shown
    PORT             where the site listens on this computer. Only this computer can reach it there, so every visitor comes through the https address"""
from collections import deque
from http.cookies import CookieError, SimpleCookie
from threading import Lock
from time import time
import hashlib, hmac, os, re, secrets

SITE = os.getenv('ARTHA_SITE', '').strip().lower()
ON = bool(SITE)
NAME = '__Host-artha'  # browsers accept this name only over https, for this one site
LEAST, DAYS, WRONG, WINDOW = 14, 30, 8, 900  # stay logged in this long; this many wrong passwords in this many seconds
FRESH, AGAIN, DAILY = 12*3600, 900, 60  # reuse a collection this young; after Refresh, this young; collections in a day
guard, wrong, started = Lock(), deque(), deque()
key = b''


class SettingsError(Exception): pass


def prepare(folder):
    """Check the settings and make the key that signs logins. The site must not start open to everyone."""
    global key
    password = os.getenv('ARTHA_PASSWORD', '').strip()
    if not re.fullmatch(r'[a-z0-9]([a-z0-9.-]*[a-z0-9])?(:\d{1,5})?', SITE): raise SettingsError('ARTHA_SITE must be the address alone, for example artha.tail1234.ts.net, without https:// or a slash.')
    if len(password) < LEAST: raise SettingsError(f'ARTHA_PASSWORD must be set and have at least {LEAST} characters.')
    store = folder/'login.key'
    if not store.exists():
        store.write_bytes(secrets.token_bytes(32))
        try: store.chmod(0o600)
        except OSError: pass
    # The password is part of the key, so changing it logs everyone out.
    key = hashlib.scrypt(password.encode(), salt=store.read_bytes(), n=2**14, r=8, p=1, dklen=32)


def mark(): return hmac.new(key, b'artha check', hashlib.sha256).digest()
def remember(folder): (folder/'login.check').write_bytes(mark())
def same(folder):
    """Whether this is the password used last time. Only a scrambled mark is kept, not the password."""
    f = folder/'login.check'
    return f.exists() and hmac.compare_digest(f.read_bytes(), mark())


def sign(until): return hmac.new(key, f'artha {until}'.encode(), hashlib.sha256).hexdigest()


def known(header):
    """Whether the request carries a login this site gave out and that has not run out."""
    if not key: return False
    try: held = SimpleCookie(header or '').get(NAME)
    except CookieError: return False
    until, _, seal = held.value.partition('.') if held else ('', '', '')
    return bool(re.fullmatch(r'\d{10}', until)) and int(until) > time() and hmac.compare_digest(seal.encode('utf8', 'replace'), sign(until).encode())


def old(times, span):
    while times and times[0] < time()-span: times.popleft()


def blocked():
    """Too many wrong passwords lately. This counts everyone together, because a visitor's own address can be faked."""
    with guard: old(wrong, WINDOW); return len(wrong) >= WRONG


def login(password):
    """The cookie for a right password, or None."""
    try: tried = hashlib.scrypt(password.encode('utf8', 'replace'), salt=salt_(), n=2**14, r=8, p=1, dklen=32)
    except ValueError: tried = b''
    if key and hmac.compare_digest(tried, key):
        until = str(int(time())+DAYS*86400)
        return f'{NAME}={until}.{sign(until)}; Path=/; Max-Age={DAYS*86400}; HttpOnly; Secure; SameSite=Strict'
    with guard: wrong.append(time())
    return None


def logout(): return f'{NAME}=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Strict'


def salt_():
    from .audit import CACHE
    return (CACHE/'login.key').read_bytes()


def allowed(age, again):
    """Whether to collect a company now. None: go ahead. 'saved': the copy held is new enough. 'full': the day's limit is reached."""
    if age is not None and age < (AGAIN if again else FRESH): return 'saved'
    with guard:
        old(started, 86400)
        if len(started) >= DAILY: return 'full'
        started.append(time())

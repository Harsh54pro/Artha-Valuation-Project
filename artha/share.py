"""Share the site from this computer with people you know: python serve.py --share

Tailscale Funnel, which is free for personal use, gives this computer a fixed https address. It works while this window is open, and stops when you close it.
Everyone needs the password. Nothing else on this computer is shared."""
from getpass import getpass
from pathlib import Path
import ctypes, json, os, shutil, subprocess, sys, threading, time

PORT = '8742'
PLACES = [r'C:\Program Files\Tailscale\tailscale.exe', '/Applications/Tailscale.app/Contents/MacOS/Tailscale']


def tool():
    found = shutil.which('tailscale') or next((p for p in PLACES if Path(p).exists()), None)
    if not found: raise SystemExit('Tailscale is not installed yet. It is free for personal use: https://tailscale.com/download\nInstall it, sign in, then run this again. The steps are in docs/SHARING.md.')
    return [found]


def address(run):
    """This computer's fixed web address, from Tailscale."""
    try: state = json.loads(subprocess.run([*run, 'status', '--json'], capture_output=True, text=True, encoding='utf8', timeout=20).stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired): raise SystemExit('Tailscale did not answer. Open the Tailscale app, then run this again.') from None
    name = ((state.get('Self') or {}).get('DNSName') or '').rstrip('.').lower()
    if state.get('BackendState') != 'Running' or not name: raise SystemExit('Tailscale is installed but not connected. Open the Tailscale app, sign in, then run this again.')
    return name


def password(hosted, folder, ask=getpass, say=print):
    """Asked for in this window and never saved. A changed password has to be typed twice, so that a slip does not lock everyone out."""
    first = not (folder/'login.check').exists()
    if first: say(f'Choose a password for the people you invite, at least {hosted.LEAST} characters. Nothing shows while you type.')
    while True:
        word = ask('New password: ' if first else 'Password: ').strip()
        if len(word) < hosted.LEAST: say(f'It needs at least {hosted.LEAST} characters.'); continue
        os.environ['ARTHA_PASSWORD'] = word
        hosted.prepare(folder)
        if not first and hosted.same(folder): return
        if not first: say('That is not the password used last time. Press Enter to try again, or type the new one again to change it. Changing it logs everyone out.')
        again = ask('Type it again: ').strip()
        if again == word: hosted.remember(folder); return
        if again or first: say('Those two were different.')


def awake(on):
    """Windows would otherwise go to sleep and cut everyone off. It returns to normal when sharing stops."""
    if os.name == 'nt': ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | (1 if on else 0))


def main():
    run = tool(); site = address(run)
    os.environ.update(ARTHA_SITE=site, PORT=PORT)
    from . import hosted, serve  # they read the settings above
    from .audit import CACHE
    if 'ARTHA_PASSWORD' not in os.environ: password(hosted, CACHE)
    problem = []
    def site_():
        try: serve.main()
        except (SystemExit, OSError) as e: problem.append(str(e))
    threading.Thread(target=site_, daemon=True).start()
    time.sleep(1.5)
    if problem: raise SystemExit(f'The site could not start: {problem[0]}\nIs it already being shared in another window?')
    print(f'\nSharing at:  https://{site}\nSend people that address, and the password separately. Close this window or press Ctrl+C to stop.\nThe first time, Tailscale may show a link below. Open it to allow sharing. The address can then take up to 10 minutes to work.\n', flush=True)
    awake(True)
    tunnel = subprocess.Popen([*run, 'funnel', PORT])
    try:
        while tunnel.poll() is None and not problem: time.sleep(.5)
        if problem: raise SystemExit(f'The site stopped: {problem[0]}')
        raise SystemExit('Tailscale stopped sharing. Any reason is shown above.')
    except KeyboardInterrupt: print('\nNo longer shared.')
    finally:
        awake(False)
        if tunnel.poll() is None:
            tunnel.terminate()
            try: tunnel.wait(5)
            except subprocess.TimeoutExpired: tunnel.kill()

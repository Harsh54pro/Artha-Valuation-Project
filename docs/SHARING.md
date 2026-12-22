# Share Artha from your own computer

People you know can use the full version, with real companies, while your computer is on. It is free, and they install nothing. You give them an address and a password.

It uses [Tailscale Funnel](https://tailscale.com/kb/1223/funnel), which gives your computer a fixed https address. It is free for personal, non-commercial use. Tailscale still calls Funnel a beta feature.

## Set up once

1. Install Tailscale from [tailscale.com/download](https://tailscale.com/download), and sign in. This makes a free account.
2. **Give your computer a plain name.** The name becomes part of the web address, and anyone can look such addresses up. On the [Machines page](https://login.tailscale.com/admin/machines), open the menu beside your computer, choose Edit machine name, and use something like `artha`.
3. In the project folder, run:

   ```
   python serve.py --share
   ```

4. Choose a password of at least 14 characters that you use nowhere else. Nothing shows while you type.
5. The first time, Tailscale shows a link. Open it and allow Funnel.

The window then shows your address, such as `https://artha.tail1234.ts.net`. The first time, it can take up to 10 minutes to start working.

## Each time after that

Run `python serve.py --share` and type the same password. The address stays the same, so people can save it. Press Ctrl+C or close the window to stop. Your computer will not go to sleep by itself while it is sharing, but closing a laptop's lid can still stop it.

You can keep using `python serve.py` for yourself at the same time.

## What people can and cannot do

- They see a login page, and with the password, the company pages and Excel downloads.
- They cannot reach your files, the older single-company study, or anything else on your computer.
- After eight wrong passwords in 15 minutes, new logins stop for a while.
- A login lasts 30 days on that browser. To remove someone, choose a new password. That logs everyone out.
- Companies they look up are collected by your computer and kept in `.local`. One collected in the last 12 hours is reused, and at most 60 are collected each time you share, or in any day.

Send the password separately from the address, and only to people you trust. NSE, Yahoo Finance and the other sources limit republishing their data, and a password does not change those terms. For everyone else there is the [public demo](https://harsh54pro.github.io/Artha-Valuation-Project/).

## If something is wrong

| What you see | What to do |
|---|---|
| "Tailscale is installed but not connected" | Open the Tailscale app and sign in |
| The address does not open | Wait 10 minutes the first time. If you use another VPN, such as Cloudflare WARP, turn it off and try again |
| Error 403 | The computer's name was changed while sharing. Stop, and start again |
| "Is it already being shared in another window?" | Close the other window first |

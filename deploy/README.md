# Run Artha as a private site

This puts the full version, with real companies, on a hosting company's computer behind one password. You can then open it from your phone or any other computer.

**Keep it private.** NSE, Yahoo Finance and the other sources each have their own terms, and they limit republishing their data. A password for you, and perhaps a few people you trust, is not the same as permission. For everyone else there is the [public demo](https://harsh54pro.github.io/Artha-Valuation-Project/).

## What it needs

- About 400 MB of memory at its busiest, so 1 GB is comfortable and 512 MB is tight.
- Storage that survives restarts: about 10 MB for each company.

Prices read on the hosts' own pages on 23 December 2026, in US dollars a month, before tax. Check them again before you pay.

| Host | Price | Fit |
|---|---|---|
| [Railway](https://railway.com/pricing), Hobby | $5, which includes $5 of use. Memory is $10 per GB, storage $0.15 per GB | Best fit. You pay for what is used, and light use should stay near $5. Storage is limited to 5 GB, roughly 500 companies |
| [Render](https://render.com/pricing) | $7 for 512 MB or $25 for 2 GB, plus $0.25 per GB of storage | Fixed price, but the small size is tight |
| [Fly.io](https://docs.fly.io/about/pricing) | About $8.50 for 1 GB in Singapore, plus $0.15 per GB of storage | Good value, but set up by typing commands |

## Steps on Railway

1. Sign up at [railway.com](https://railway.com) and choose the Hobby plan.
2. Make a new project from this GitHub repository. The first start fails until the settings below are in place. That is expected.
3. **Settings → Networking:** choose Generate Domain, and copy the address.
4. **Storage:** right-click the project, create a volume, connect it to the service, and set its mount path to `/data`.
5. **Variables:** add these three.

   | Name | Value |
   |---|---|
   | `RAILWAY_DOCKERFILE_PATH` | `/deploy/Dockerfile` |
   | `ARTHA_SITE` | the address from step 3, without `https://` |
   | `ARTHA_PASSWORD` | a new password of at least 14 characters, not used anywhere else |

6. **Settings:** set the health check path to `/health`, and turn on Wait for CI, so a version that fails its tests is not used.
7. **Workspace usage:** set a spending limit. The lowest hard limit Railway allows is $10. The site goes offline if it is reached.
8. Deploy, open the address and log in.

Type the password only in Railway's Variables page. Never put it in a file here, in an issue, or in a chat.

## How it protects itself

- It will not start without a password of 14 characters or more.
- Strangers see only the login page. After eight wrong passwords in 15 minutes, nobody can try for a while. People already logged in are not affected.
- A login lasts 30 days on that browser. Changing `ARTHA_PASSWORD` logs everyone out.
- A company collected in the last 12 hours is reused, or 15 minutes after Refresh data. At most 60 companies are collected in a day, to stay light on the sources.
- Only the company page is online. The older single-company study and its import tools stay on your own computer.

Everyone shares the one password and the collected companies. Changed assumptions stay in each person's own browser.

## If something is wrong

| What you see | What to do |
|---|---|
| "The site did not start" in the logs | The rest of that line says which setting is missing |
| Error 403 on every page | `ARTHA_SITE` does not match the address in the browser |
| Everyone is logged out, or companies are gone, after an update | The volume is not attached at `/data` |
| Some sources fail | The host's address may be blocked or limited. Try again later. Your own computer still works |

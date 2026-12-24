# Page visits

AI draft, not reviewed by a person.

The 24 December review asked whether anyone reaches the public site. A visit here means
one successful page request. Repeat loads count. A browser cache can hide a load and a
bot can look like a browser. These numbers cannot establish how many people read a page
or whether they were outside the project.

## Operator handoff to Claude

Collection is off by default. The public build works with an empty list and displays
“Not measured yet”. No service, timer or deployment is part of the build hook.

1. Review [the complete Caddy snippet](../../deploy/visits.caddy). The only site-block
   change in [site.Caddyfile](../../deploy/site.Caddyfile) is an import after the loopback
   bind, with an empty `visits_off` snippet as its default. The host proxy, editor, preview,
   existing address forwarding and application logs do not change.
2. Before replacing a container, check the deployed image supports the matchers, filters
   and timed rotation. The local fixture used Caddy 2.11.9. From the deployment checkout
   the following check uses an already cached image with no network or upstream mounts.

   ```sh
   docker run --rm --pull=never --network none --tmpfs /visits \
     -e SITE_VISITS=visits.caddy \
     -v "$PWD/deploy/site.Caddyfile:/etc/caddy/Caddyfile:ro" \
     -v "$PWD/deploy/visits.caddy:/etc/caddy/visits.caddy:ro" \
     caddy:2-alpine caddy validate --config /etc/caddy/Caddyfile --adapter caddyfile
   ```

3. After successful validation, use `OSOS_VISITS=1 TEST_PORT=8092 sh deploy/run-site.sh`
   for the trial container. Check a public directory page with a synthetic browser
   agent, dummy query and dummy cookie. Check the trial log contains only day, page,
   status, optional reader flag and Caddy's constant message, level and logger fields.
   Verify a request to an unknown page creates no entry. Stop if anything else appears.
4. For the planned live change use `OSOS_VISITS=1 sh deploy/run-site.sh` through the usual
   release procedure. This recreates the site container. Keep that setting for future
   replacements. The launcher passes `SITE_VISITS=visits.caddy`, mounts the snippet
   read-only beside the Caddyfile and adds a private 32 MiB tmpfs at `/visits` (0700).
   To turn collection off, import the last counts first, then recreate with
   `OSOS_VISITS=0`. The unaggregated log disappears on container stop.

## Import before the public build

Once a day, away from midnight UTC and before any container replacement, run this from
the deployment checkout under the normal single-writer release lock. Use Bash with
Docker access. Check both exit codes and the ledger diff before including it in a
reviewed release. Do not copy logs into Git, the build tree or backups.

```bash
set -o pipefail
docker exec osos-site sh -ec 'cat /visits/pages*.log' |
  python3 -B tools/visits.py count --dist site/_build/html
git diff -- site/finances/visits.yml
```

Supply one complete snapshot, including the active file and each rotation once. Rerun
after a failed read or concurrent rotation. The importer takes the larger of the prior
and newly observed counts for each UTC day and page. This preserves history and makes
overlapping imports repeatable. A rotation that discards data before import, an outage,
or a mid-day restart with disjoint samples can cause an undercount. Never add two
overlapping snapshots. To test offline use `--ledger PATH` before `count` or `render`.

The only retained aggregate is a list of `day` (quoted ISO date), `page` (public directory
path including language) and positive integer `count` in [visits.yml](../../site/finances/visits.yml).
The finance ledger loader ignores this file. The late hook reads it for both finance
pages at `#visits`. It shows recorded Monday weeks within eight weeks ending on the last
recorded day and up to five current pages for the same period. Retired pages still
contribute to weekly history. Missing weeks are unknown. Small counts are public and
could reveal that a rarely used page was requested on a particular day.

## What crosses the log boundary

- Caddy checks GET, the decoded directory path under `/en/` or `/fa/` and an existing
  public index file. It skips snapshot selection, redirects outside those paths, assets,
  missing pages and private routes. The root language chooser leads to the counted page.
- [log_append](https://caddyserver.com/docs/caddyfile/directives/log_append) adds only
  the path and a constant reader flag for a nonblank agent without obvious automated
  markers. The server probe sends no agent. Scripted checks should use curl's default
  agent or `OSOS-health`. The importer requires that flag, status 200 or 304, a valid
  UTC date and a matching public index in the supplied build. It ignores malformed
  lines, unexpected fields and raw access logs without printing them.
- The [Caddy log filter](https://caddyserver.com/docs/caddyfile/directives/log) deletes
  the entire request and response headers, identity and transport details. The access
  log never needs the address, cookies, query, referrer or agent. The date format
  omits clock time. Files are mode 0600 outside the served tree. Midnight rotation
  runs even on quiet days. Size rotation at 4 MiB can shorten retention. Five
  backups and a 120-hour age limit on rotation leave room within seven days for
  the active file and cleanup on the next roll.
- The scope is this access log. Application security checks can still use addresses
  in memory. There is no analytics script, client identifier or third-party request.

## Offline verification

Run `python3 -B tests/test_visits.py` and `python3 -B tools/finances.py check`.
With Caddy installed, setting `VISITS_TEST_DIR` to a writable scratch directory
also runs the snippet against synthetic HTTP requests on a temporary Unix socket.
The fixture has no reverse proxies. It checks the raw filtered log and runs the
counter on its output. Check the Farsi wording with a native reader.

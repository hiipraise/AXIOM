# Operations runbook

Everything an operator needs that the product does not do for itself: backups,
a rehearsed restore, uptime probing and alerting. Roadmap items #15, #17 and
#18.

## What is at risk

| Data | Where it lives | Covered by |
|---|---|---|
| Users, CVs, CV history, interviews, analytics, audit log | MongoDB (`DB_NAME`, default `proofwright`) | `mongodump` archive |
| Interview recordings, voice notes | `MEDIA_DIR` on local disk | `rsync` into the backup directory |
| Generated PDFs | MongoDB `pdf_cache` | Not needed — regenerated on demand, 1-hour TTL |
| Config and secrets | deployment environment / secret store | **Not backed up here**; keep them in the secret store |

Two things the application does not do, and this runbook assumes you handle:

- MongoDB TTL indexes drop the `interview_recordings` **row** after 30 days, but
  nothing deletes the file under `MEDIA_DIR`. Disk grows until you prune it, and
  a backup copies whatever is still there.
- There are no migration scripts. A restore must use the same `DB_NAME` and
  `MONGO_URL` shape the deployment expects.

## Backup

`scripts/backup.sh` writes one directory per run:

```
${BACKUP_DIR}/20261208T021700Z/
├── mongo-proofwright.archive    # mongodump --gzip
├── media/                       # interview recordings, if MEDIA_DIR is set
├── manifest.txt                 # host, database name, tool version, timestamp
└── SHA256SUMS                   # integrity check for every file above
```

Run it from cron at an hour you are willing to be paged in:

```
MAILTO=ops@example.com
17 2 * * * MONGO_URL='mongodb://user:pass@mongo:27017/proofwright?authSource=admin' \
  MEDIA_DIR=/data/proofwright-media BACKUP_DIR=/var/backups/proofwright \
  RETENTION_DAYS=14 /opt/proofwright/scripts/backup.sh
```

Notes:

- `RETENTION_DAYS` deletes **whole timestamped directories** older than the
  window. Point `BACKUP_DIR` at a dedicated path, never at `/` or a directory
  that holds anything else.
- `umask 077` keeps archives readable by their owner only. They contain real CVs
  and voice/video recordings.
- Copy the directory off the host (object storage, another server). A backup on
  the same disk as the database survives neither a dead disk nor a lost VM.
- `sha256sum` and GNU `mongodump` are assumed; on a non-Linux host adjust the
  checksum step.
- Retention is enforced by the script, not by MongoDB or the filesystem.

## Restore rehearsal

A backup nobody has restored is a belief, not a backup. Rehearse into a scratch
database — never into the live one — and record the result below.

1. **Pick a backup and verify it.**

   ```bash
   cd /var/backups/proofwright/<timestamp>
   sha256sum -c SHA256SUMS
   cat manifest.txt
   ```

2. **Restore into a scratch database.**

   ```bash
   mongorestore --uri="$MONGO_URL" \
     --archive=mongo-proofwright.archive --gzip \
     --nsFrom='proofwright.*' --nsTo='proofwright_restore_check.*'
   ```

3. **Check the numbers against production.** All five should be the same order
   of magnitude as the live counts, and users/CVs should never be zero.

   ```bash
   mongosh "$MONGO_URL/proofwright_restore_check" --quiet --eval '
     ["users","cvs","cv_history","interview_sessions","saved_jobs"].forEach(c =>
       print(c, db.getCollection(c).countDocuments({})))
   '
   ```

4. **Spot-check one real document.** Read one CV and confirm `data.summary` and
   `data.experience` are populated, not empty placeholders.

5. **Restore the media directory** beside it and confirm the newest recording
   referenced by `interview_recordings` exists on disk:

   ```bash
   rsync -a media/ /tmp/proofwright-media-check/
   ls -la /tmp/proofwright-media-check | head
   ```

6. **Drop the scratch database.**

   ```bash
   mongosh "$MONGO_URL/proofwright_restore_check" --quiet --eval 'db.dropDatabase()'
   ```

7. **Record the rehearsal.** Fill in one row per run; a stale row means the
   backup story is untested.

   | Date (UTC) | Backup timestamp | Archive OK | Counts OK | Media OK | Restored by | Notes |
   |---|---|---|---|---|---|---|
   | _not yet rehearsed_ | | | | | | |

If the archive fails `sha256sum -c`, treat the backup as lost: fix the backup
job before the next deploy, not after the next incident.

## Uptime and alerting

`scripts/uptime-check.sh` probes two things and exits non-zero on failure:

1. `GET {API_BASE}/health` — must be HTTP 200 with `"status": "ok"`. A `503`
   means MongoDB did not answer. `"playwright": false` fails the probe because
   PDF export is broken for every user; `"playwright": null` is normal until the
   first export starts Chromium.
2. `GET {WEB_BASE}/` — the public site, so a dead frontend or a bad CDN rule is
   noticed even when the API is healthy.

Schedule it every minute. Cron's `MAILTO` is the alert channel by default; set
`ALERT_WEBHOOK_URL` to post a `{"text": ...}` payload to Slack, Discord or a
generic webhook instead.

```
MAILTO=ops@example.com
* * * * * API_BASE=https://api.example.com WEB_BASE=https://example.com \
  /opt/proofwright/scripts/uptime-check.sh
```

Pair it with a hosted monitor (any external HTTP checker) if you want alerting
when the host itself is unreachable — a cron job on a dead host cannot report
that it is dead.

Sentry (`SENTRY_DSN`) is the other half and not a substitute: it reports
unhandled exceptions with the request path and method, and stays inert while
the variable is unset.

## AI spend guard

Every AI generation is charged to the owner's Groq account, so the API enforces
a per-user daily allowance and alerts on fleet-wide volume. Roadmap item #16.

| Variable | Default | Meaning |
|---|---|---|
| `AI_DAILY_QUOTA` | `100` | Generations per user per UTC day. Over the limit, AI endpoints answer `429` with `Retry-After` until 00:00 UTC. |
| `AI_DAILY_ALERT_CALLS` | `500` | Fleet-wide generations in one UTC day at which exactly one alert is sent. `0` disables the alert. |
| `ALERT_WEBHOOK_URL` | unset | Receives `{"text": ...}`. Unset means the alert is only a `WARNING` log line. |

The allowance covers every route that spends AI: `/cv/ai/*`, CV file extraction,
`/jobs/match-cv`, `/jobs/cover-letter`, interview start and answer, and review
card generation. Cheap lookups (difficulty advice) are not counted.

What you will see:

- **A user at the ceiling** gets `429` with `"Daily AI limit reached (100
  generations)"` and `Retry-After` in seconds. The UI surfaces it as a failed
  action; nothing is silently dropped.
- **The alert** is one `WARNING` log line and, if the webhook is set, one
  message per day. It is deduped by an `ops_alerts` document with `_id`
  `ai-spend:<YYYY-MM-DD>`, so the day cannot page you twice.

Counters live in `ai_usage_daily` (`user:<day>:<id>` and `global:<day>`). To see
who is spending today:

```bash
mongosh "$MONGO_URL" --quiet --eval '
  const day = new Date().toISOString().slice(0, 10);
  printjson(db.ai_usage_daily.find({ day, user_id: { $exists: true } })
    .sort({ count: -1 }).limit(10).toArray());
'
```

A user who legitimately needs more (a long practice session) can be raised
individually by increasing their counter's day or by moving the deployment-wide
quota; do the former for one person. Old rows are inert — the date is part of the
key, so no cleanup job is needed for correctness, only for tidiness.

The Groq console spend cap is the other half of this and is set by the owner, not
by the deployment: the quota bounds one account, the console cap bounds the
month.

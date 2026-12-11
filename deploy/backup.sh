#!/bin/sh
# Backup of everything OSOS cannot rebuild: the Git host (all repositories, accounts, its database), this repository with every
# local branch, the editor's private files and the private queues. Foundation "backup" of docs/CRITIQUE-2026-12-11-B.md section 5.
#
#   deploy/backup.sh                  make one backup, keep the newest BACKUP_KEEP, then run the restore test
#   deploy/backup.sh --restore-test   only test the newest backup: unpack it, check every repository, compare with what is live
#
# Env (all optional):
#   BACKUP_DIR        where backups are kept (default: ../osos-backup next to this repository; chmod 700; never inside a repository)
#   BACKUP_KEEP       how many to keep (default 3)
#   BACKUP_EXTRA      more private folders to include, separated by ':' (default: ../osos-say and ../osos-private when they exist)
#   FORGE_CONTAINER   the Git host's container (default osos-forge)
#   BACKUP_GPG_RECIPIENT  encrypt to this GnuPG key (the author's; the private key must NOT be on this machine)
#   BACKUP_PASSFILE       or: encrypt with the passphrase in this file (chmod 600; keep a copy elsewhere)
#   BACKUP_REMOTE     where the encrypted file goes off this machine: an rclone target ("remote:folder") or an rsync target ("user@host:folder").
#                     Refused unless the backup is encrypted. Until this is set the backup protects against a deleted volume, a failed
#                     upgrade or a wrong command, NOT against a dead disk, theft or fire.
#
# Writes deploy/backup/status.yml (date, sizes, counts, the Git host's version, the restore test; no path, no name), which
# tools/vision_score.py reads. Private content never enters this repository.
set -eu
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
DIR="${BACKUP_DIR:-$(dirname "$ROOT")/osos-backup}"
KEEP="${BACKUP_KEEP:-3}"
FORGE="${FORGE_CONTAINER:-osos-forge}"
STATUS="$ROOT/deploy/backup/status.yml"
STAMP="$(date -u +%Y-%m-%dT%H%M%SZ)"
umask 077
mkdir -p "$DIR" "$ROOT/deploy/backup"; chmod 700 "$DIR"
case "$DIR/" in "$ROOT"/*) echo "BACKUP_DIR must be outside the repository" >&2; exit 1;; esac

decrypt_to() {   # $1 archive (.tar or .tar.gpg), $2 target folder
  case "$1" in
    *.gpg) if [ -n "${BACKUP_PASSFILE:-}" ]; then gpg --batch --quiet --pinentry-mode loopback --passphrase-file "$BACKUP_PASSFILE" -d "$1" | tar -x -C "$2"
           else gpg --batch --quiet -d "$1" | tar -x -C "$2"; fi;;
    *) tar -xf "$1" -C "$2";;
  esac
}

restore_test() {
  A="$(ls -1 "$DIR"/osos-backup-*.tar* 2>/dev/null | sort | tail -1)"
  [ -n "$A" ] || { echo "no backup to test in the backup folder" >&2; return 1; }
  T="$(mktemp -d "$DIR/.restore.XXXXXX")"; trap 'rm -rf "$T"' EXIT
  OK=true; N=0; BAD=0; WHY=""
  decrypt_to "$A" "$T" || { OK=false; WHY="could not unpack"; }
  if $OK; then
    # 1. this repository: the bundle must be complete and hold the commit that was HEAD when the backup was made
    git -C "$ROOT" bundle verify "$T/repo.bundle" >/dev/null 2>&1 || { OK=false; WHY="bundle of this repository is not valid"; }
    git clone -q --bare "$T/repo.bundle" "$T/repo.git" 2>/dev/null || { OK=false; WHY="bundle does not clone"; }
    WANT="$(cat "$T/HEAD.txt")"
    git -C "$T/repo.git" cat-file -e "$WANT^{commit}" 2>/dev/null || { OK=false; WHY="the backed-up commit is missing from the bundle"; }
    # 2. the Git host: unpack its dump, check the database file is there and every repository passes git fsck
    mkdir "$T/forge"; unzip -q "$T/forge-dump.zip" -d "$T/forge" || { OK=false; WHY="the Git host's dump does not unzip"; }
    [ -s "$T/forge/forgejo-db.sql" ] || [ -s "$T/forge/gitea-db.sql" ] || { OK=false; WHY="no database in the Git host's dump"; }
    for r in $(find "$T/forge" -type d -name '*.git' -prune); do
      N=$((N+1)); git --git-dir="$r" fsck --no-dangling >/dev/null 2>&1 || { BAD=$((BAD+1)); OK=false; WHY="$BAD repositories fail git fsck"; }
    done
    [ "$N" -gt 0 ] || { OK=false; WHY="no repository in the Git host's dump"; }
    # 3. the newest commit of each repository in the dump equals the live one (when the Git host is running)
    if $OK && docker inspect "$FORGE" >/dev/null 2>&1; then
      DIFF=0
      for r in $(find "$T/forge" -type d -name '*.git' -prune); do
        rel="${r#*/repos/}"
        live="$(docker exec -u git "$FORGE" sh -c "git --git-dir=/data/git/repositories/$rel rev-parse --verify -q HEAD 2>/dev/null" || true)"
        mine="$(git --git-dir="$r" rev-parse --verify -q HEAD 2>/dev/null || true)"
        [ "$live" = "$mine" ] || DIFF=$((DIFF+1))
      done
      echo "restore test: $N repositories checked, $DIFF changed on the Git host since the backup"
    fi
  fi
  AT="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  # keep the other lines of the status file; replace only the restore test
  { grep -v '^restore_test:' "$STATUS" 2>/dev/null || true
    echo "restore_test: {ok: $OK, at: \"$AT\", repositories_checked: $N, note: \"${WHY:-unpacked, every repository passed git fsck, this repository's commit found}\"}"; } > "$STATUS.new"
  mv "$STATUS.new" "$STATUS"
  rm -rf "$T"; trap - EXIT
  $OK && echo "restore test passed ($N repositories)" || { echo "RESTORE TEST FAILED: $WHY" >&2; return 1; }
}

if [ "${1:-}" = "--restore-test" ]; then restore_test; exit $?; fi

W="$(mktemp -d "$DIR/.work.XXXXXX")"; trap 'rm -rf "$W"' EXIT
# 1. the Git host: its own dump (repositories, database, settings, attachments)
FV="$(docker exec -u git "$FORGE" forgejo --version | sed -n 's/^[Ff]orgejo version \([0-9.]*\).*/\1/p')"
docker exec -u git "$FORGE" sh -c 'rm -f /tmp/osos-dump.zip; cd /tmp && forgejo dump -c /data/gitea/conf/app.ini --type zip -f /tmp/osos-dump.zip --quiet' >/dev/null
docker cp -q "$FORGE:/tmp/osos-dump.zip" "$W/forge-dump.zip"
docker exec -u git "$FORGE" rm -f /tmp/osos-dump.zip
# 2. this repository, every branch and tag, including commits that were never pushed
git -C "$ROOT" bundle create -q "$W/repo.bundle" --all
git -C "$ROOT" rev-parse HEAD > "$W/HEAD.txt"
# 3. private files that are in no repository: the editor's local files, the queues, the private records
( cd "$ROOT" && ls editor/*.local.* 2>/dev/null | tar -cf "$W/editor-private.tar" -T - )
EXTRA="${BACKUP_EXTRA:-$(dirname "$ROOT")/osos-say:$(dirname "$ROOT")/osos-private}"
i=0; IFS=:; for p in $EXTRA; do [ -d "$p" ] || continue; i=$((i+1)); tar -cf "$W/extra-$i.tar" -C "$(dirname "$p")" "$(basename "$p")"; done; unset IFS
REPOS="$(unzip -Z1 "$W/forge-dump.zip" | grep -c '\.git/HEAD$' || true)"
# 4. one archive, encrypted when a key or a passphrase file is given
OUT="$DIR/osos-backup-$STAMP.tar"; ENC=false
if [ -n "${BACKUP_GPG_RECIPIENT:-}" ]; then tar -cf - -C "$W" . | gpg --batch --yes --trust-model always -e -r "$BACKUP_GPG_RECIPIENT" -o "$OUT.gpg"; OUT="$OUT.gpg"; ENC=true
elif [ -n "${BACKUP_PASSFILE:-}" ]; then tar -cf - -C "$W" . | gpg --batch --yes --pinentry-mode loopback --passphrase-file "$BACKUP_PASSFILE" --cipher-algo AES256 -c -o "$OUT.gpg"; OUT="$OUT.gpg"; ENC=true
else tar -cf "$OUT" -C "$W" .; fi
rm -rf "$W"; trap - EXIT
# 5. off this machine, only when encrypted
OFF=false
if [ -n "${BACKUP_REMOTE:-}" ]; then
  $ENC || { echo "BACKUP_REMOTE is set and the backup is not encrypted: refusing to send it" >&2; exit 1; }
  case "$BACKUP_REMOTE" in *@*:*) rsync -q "$OUT" "$BACKUP_REMOTE/";; *) rclone copy "$OUT" "$BACKUP_REMOTE";; esac
  OFF=true
fi
# 6. keep the newest KEEP
ls -1 "$DIR"/osos-backup-*.tar* | sort | head -n -"$KEEP" | while read -r old; do rm -f "$old"; done
SIZE="$(du -m "$OUT" | cut -f1)"
{ echo "# Written by deploy/backup.sh. No path and no name: the backup itself is private and outside every repository."
  echo "last_run: \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\""
  echo "offmachine: $OFF"
  echo "encrypted: $ENC"
  echo "forge_version: \"$FV\""
  echo "repositories: $REPOS"
  echo "size_mb: $SIZE"
  grep '^restore_test:' "$STATUS" 2>/dev/null || true; } > "$STATUS.new"
mv "$STATUS.new" "$STATUS"
echo "backup made: $SIZE MB, $REPOS repositories on the Git host, encrypted: $ENC, off this machine: $OFF"
restore_test

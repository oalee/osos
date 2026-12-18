#!/bin/sh
# Legacy capture plus optional frozen recovery export. Legacy scope includes the Git host (all repositories, accounts, its database), this repository with every
# local branch, the editor's private files and the private queues. Foundation "backup" of docs/CRITIQUE-2026-12-11-B.md section 5.
#
#   deploy/backup.sh                  make one backup, check before encryption and rotation
#   deploy/backup.sh --restore-test   explicitly decrypt and test latest on recovery host
#   deploy/backup.sh --verify         verify latest stored bytes without any keys
#
# Env (all optional):
#   BACKUP_DIR        where backups are kept (default: ../osos-backup next to this repository; chmod 700; never inside a repository)
#   BACKUP_KEEP       how many to keep (default 3)
#   BACKUP_EXTRA      more private folders to include, separated by ':' (default: ../osos-say and ../osos-private when they exist)
#   FORGE_CONTAINER   the Git host's container (default osos-forge)
#   BACKUP_GPG_RECIPIENT  encrypt to this GnuPG key (the author's; the private key must NOT be on this machine)
#   BACKUP_PASSFILE       or: encrypt with the passphrase in this file (chmod 600; keep a copy elsewhere)
#   BACKUP_EXPORT     optional frozen export directory (requires encryption)
#   BACKUP_INVENTORY  independent export policy (defaults to deploy/recovery.json)
#   BACKUP_REMOTE     disabled pending author decision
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
POLICY="${BACKUP_INVENTORY:-$ROOT/deploy/recovery.json}"
umask 077
case "$KEEP" in ""|0*|*[!0-9]*) exit 2;; esac
case "$DIR/" in "$ROOT"/*) echo "BACKUP_DIR must be outside the repository" >&2; exit 1;; esac

latest() {
  A="$(ls -1 "$DIR"/osos-backup-*.tar "$DIR"/osos-backup-*.tar.gpg 2>/dev/null | sort | tail -1)"
  [ -n "$A" ] || { echo "no backup to test" >&2; exit 1; }
}

verify_bytes() {
  [ -s "$1" ] && [ -s "$1.sha256" ] &&
    [ "$(sha256sum < "$1")" = "$(cat "$1.sha256")" ] ||
    { echo "backup checksum failed" >&2; exit 1; }
}

decrypt_to() {
  case "$1" in
    *.gpg)
      if [ -n "${BACKUP_PASSFILE:-}" ]; then
        gpg --batch --quiet --pinentry-mode loopback --passphrase-file "$BACKUP_PASSFILE" -o "$2/plain.tar" -d "$1" || return 1
      else
        gpg --batch --quiet -o "$2/plain.tar" -d "$1" || return 1
      fi
      tar -xf "$2/plain.tar" -C "$2";;
    *) tar -xf "$1" -C "$2";;
  esac
}

check_archive() {
  OK=true; N=0; BAD=0; WHY=""
  decrypt_to "$1" "$T" || { OK=false; WHY="could not unpack"; }
  if $OK; then
    if [ -e "$T/state" ] || [ -e "$T/manifest.json" ] || [ -n "${BACKUP_EXPORT:-}" ]; then
      python3 -B "$ROOT/tools/recovery.py" restore "$T/state" "$T/manifest.json" --inventory "$POLICY" --scratch-parent "$T" ||
        { OK=false; WHY="state inventory failed"; }
    fi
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
  fi
}

restore_test() {
  latest
  verify_bytes "$A"
  T="$(mktemp -d "$DIR/.restore.XXXXXX")"; trap 'rm -rf "$T"' EXIT
  if [ -f "$A.inventory" ]; then BACKUP_EXPORT=required; fi
  check_archive "$A"
  AT="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  # keep the other lines of the status file; replace only the restore test
  { grep -v '^restore_test:' "$STATUS" 2>/dev/null || true
    echo "restore_test: {ok: $OK, at: \"$AT\", repositories_checked: $N, note: \"${WHY:-unpacked, every repository passed git fsck, this repository's commit found}\"}"; } > "$STATUS.new"
  mv "$STATUS.new" "$STATUS"
  rm -rf "$T"; trap - EXIT
  $OK && echo "restore test passed ($N repositories)" || { echo "RESTORE TEST FAILED: $WHY" >&2; return 1; }
}

case "${1:-}" in
  --verify) latest; verify_bytes "$A"; echo "stored checksum passed"; exit 0;;
  --restore-test) restore_test; exit $?;;
  "") ;;
  *) exit 2;;
esac
[ -z "${BACKUP_REMOTE:-}" ] || { echo "remote storage disabled" >&2; exit 1; }
mkdir -p "$DIR" "$ROOT/deploy/backup"; chmod 700 "$DIR"

W="$(mktemp -d "$DIR/.work.XXXXXX")"; trap 'rm -rf "$W"' EXIT
if [ -n "${BACKUP_EXPORT:-}" ]; then
  [ -n "${BACKUP_GPG_RECIPIENT:-}${BACKUP_PASSFILE:-}" ] || { echo "state export requires encryption" >&2; exit 1; }
  python3 -B "$ROOT/tools/recovery.py" seal "$BACKUP_EXPORT" "$W/manifest.json" --inventory "$POLICY"
  cp -R "$BACKUP_EXPORT" "$W/state"
fi
# 1. the Git host: its own dump (repositories, database, settings, attachments)
FV="$(docker exec -u git "$FORGE" forgejo --version | sed -n 's/^[Ff]orgejo version \([0-9.]*\).*/\1/p')"
docker exec -u git "$FORGE" sh -c 'rm -f /tmp/osos-dump.zip; cd /tmp && forgejo dump -c /data/gitea/conf/app.ini --type zip -f /tmp/osos-dump.zip --quiet' >/dev/null
docker cp -q "$FORGE:/tmp/osos-dump.zip" "$W/forge-dump.zip"
docker exec -u git "$FORGE" rm -f /tmp/osos-dump.zip
# 2. this repository, every branch and tag, including commits that were never pushed
git -C "$ROOT" bundle create -q "$W/repo.bundle" --all
git -C "$ROOT" rev-parse HEAD > "$W/HEAD.txt"
# 3. Keep legacy capture separate. Frozen exports exclude sessions and practice.
if [ -z "${BACKUP_EXPORT:-}" ]; then
  ( cd "$ROOT" && ls editor/*.local.* 2>/dev/null | tar -cf "$W/editor-private.tar" -T - )
  EXTRA="${BACKUP_EXTRA:-$(dirname "$ROOT")/osos-say:$(dirname "$ROOT")/osos-private}"
  i=0; IFS=:; for p in $EXTRA; do [ -d "$p" ] || continue; i=$((i+1)); tar -cf "$W/extra-$i.tar" -C "$(dirname "$p")" "$(basename "$p")"; done; unset IFS
fi
REPOS="$(unzip -Z1 "$W/forge-dump.zip" | grep -c '\.git/HEAD$' || true)"
# 4. Check a complete plaintext archive before encrypting. No recovery key here.
trap 'rm -rf "$W" "$W.tar"' EXIT
tar -cf "$W.tar" -C "$W" .
T="$W/check"; mkdir "$T"
check_archive "$W.tar"
$OK && [ "$N" = "$REPOS" ] || { echo "archive check failed" >&2; exit 1; }
OUT="$DIR/osos-backup-$STAMP.tar"; ENC=false; OFF=false
if [ -n "${BACKUP_GPG_RECIPIENT:-}" ]; then
  gpg --batch --yes --trust-model always -e -r "$BACKUP_GPG_RECIPIENT" -o "$W/out" "$W.tar"
  OUT="$OUT.gpg"; ENC=true
elif [ -n "${BACKUP_PASSFILE:-}" ]; then
  gpg --batch --yes --pinentry-mode loopback --passphrase-file "$BACKUP_PASSFILE" --cipher-algo AES256 -c -o "$W/out" "$W.tar"
  OUT="$OUT.gpg"; ENC=true
else
  mv "$W.tar" "$W/out"
fi
[ ! -e "$OUT" ]
sha256sum < "$W/out" > "$OUT.sha256"
if [ -n "${BACKUP_EXPORT:-}" ]; then
  # Pin until an independent restore and retention policy are approved.
  touch "$OUT.inventory"
fi
mv "$W/out" "$OUT"
verify_bytes "$OUT"
# 5. Rotate only checked local archives. Preserve older copies without sidecars.
ls -1 "$DIR"/osos-backup-*.tar "$DIR"/osos-backup-*.tar.gpg 2>/dev/null | sort | head -n -"$KEEP" | while read -r old; do
  if [ -f "$old.sha256" ] && [ ! -f "$old.inventory" ]; then
    rm -f "$old" "$old.sha256"
  fi
done
SIZE="$(du -m "$OUT" | cut -f1)"
{ echo "# Written by deploy/backup.sh. No path and no name: the backup itself is private and outside every repository."
  echo "last_run: \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\""
  echo "offmachine: $OFF"
  echo "encrypted: $ENC"
  echo "forge_version: \"$FV\""
  echo "repositories: $REPOS"
  echo "size_mb: $SIZE"
  echo 'restore_test: {ok: false, repositories_checked: 0, note: "awaiting independent restore"}'; } > "$STATUS.new"
mv "$STATUS.new" "$STATUS"
echo "backup made: $SIZE MB, $REPOS repositories on the Git host, encrypted: $ENC, off this machine: $OFF"

#!/usr/bin/env bash
# Put OSOS online at https://ososcience.duckdns.org via the existing Caddy (HTTPS on 443 only).
# Exposes ONLY: the static public site (127.0.0.1:8091) and the read-only Git record under /git/
# (Forgejo, 127.0.0.1:3001). Editors, dashboard and test services stay local.
# Run as your normal user: it calls sudo for the two root-owned changes. Safe to re-run.
set -euo pipefail
DOMAIN=ososcience.duckdns.org
CF=/etc/caddy/Caddyfile

if ! sudo grep -q "https://$DOMAIN" "$CF"; then
  sudo cp "$CF" "$CF.before-osos"
  sudo tee -a "$CF" >/dev/null <<EOF

https://$DOMAIN {
	import tls443
	header {
		X-Content-Type-Options nosniff
		Referrer-Policy no-referrer
		-Server
	}
	# read-only public Git record (Forgejo configured with ROOT_URL https://$DOMAIN/git/)
	redir /git /git/
	handle_path /git/* {
		reverse_proxy localhost:3001
	}
	# public site, incl. /en/ and /fa/ (and a /learn/ redirect)
	handle {
		reverse_proxy localhost:8091
	}
}
EOF
fi
sudo caddy validate --config "$CF" --adapter caddyfile
sudo systemctl reload caddy
echo "Caddy: $DOMAIN added (backup at $CF.before-osos)."

# Keep ososcience in the DuckDNS updater (SITE_DOMAIN is already used by another site, so add OSOS_DOMAIN).
ENV_FILE="${MUSIC_ENV_FILE:-$HOME/.config/music-setup.env}"
grep -q "^OSOS_DOMAIN=" "$ENV_FILE" || echo "OSOS_DOMAIN=$DOMAIN" >> "$ENV_FILE"
UPD=/usr/local/bin/duckdns-update
if ! grep -q "OSOS_DOMAIN" "$UPD"; then
  sudo cp "$UPD" "$UPD.before-osos"
  sudo sed -i 's|^\(DOMAINS=".*\)"$|\1${OSOS_DOMAIN:+,${OSOS_DOMAIN%.duckdns.org}}"|' "$UPD"
fi
grep "^DOMAINS=" "$UPD"
"$UPD" && echo "DuckDNS: updated (music, books, catalog, osos)."

#!/bin/sh
# Starts the web app. The Dockerfile runs this as: /bin/sh /app/start.sh
# It is a script, not `sh -c "..."` in the Dockerfile, because Unraid's "Use Tailscale" option joins the
# image's command into one string and runs it again with eval, which breaks a quoted command.
cd /app
# Tailscale Serve/Funnel (Unraid's "Use Tailscale" with Serve) proxies from inside the container (127.0.0.1)
# and passes the visitor's address in X-Forwarded-For. Trusting that one local proxy gives the app the real
# address (failed-login lockout and log per device); headers from anyone else are still removed.
exec waitress-serve --listen=0.0.0.0:${PORT:-8080} --threads=8 \
  --trusted-proxy=127.0.0.1 --trusted-proxy-headers="x-forwarded-for x-forwarded-proto" \
  main:app

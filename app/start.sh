#!/bin/sh
# Starts the web app. The Dockerfile runs this as: /bin/sh /app/start.sh
# It is a script, not `sh -c "..."` in the Dockerfile, because Unraid's "Use Tailscale" option joins the
# image's command into one string and runs it again with eval, which breaks a quoted command.
cd /app
exec waitress-serve --listen=0.0.0.0:${PORT:-8080} --threads=8 main:app

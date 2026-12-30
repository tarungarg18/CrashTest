#!/bin/sh
set -eu
# Set ownership of the dedicated mounted directory, never copy local databases.
mkdir -p /var/data
chown jury:jury /var/data
exec gosu jury python -m uvicorn backend.api:app --host 0.0.0.0 --port "${PORT:-10000}" --workers 1 --no-access-log

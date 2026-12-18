#!/bin/sh
set -eu

# Amvera can restore an Artifacts/venv archive without all requested packages.
# Repair the runtime environment before starting the ASGI server.
if ! python -c "import uvicorn" >/dev/null 2>&1; then
  echo "Uvicorn is missing from the runtime venv; installing requirements.txt"
  python -m pip install --no-cache-dir -r requirements.txt
fi

# Fail fast with a clear diagnostic instead of a generic module-not-found loop.
python -c "import fastapi, uvicorn; print('Runtime dependencies OK:', fastapi.__version__, uvicorn.__version__)"
exec python -m uvicorn app.main:app --host 0.0.0.0 --port 80

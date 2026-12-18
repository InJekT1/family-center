#!/bin/sh
set -eu

# Amvera can restore an Artifacts/venv archive without all requested packages.
# Repair the runtime environment before starting the ASGI server.
if ! python -c "import fastapi, uvicorn" >/dev/null 2>&1; then
  echo "Runtime dependencies are missing; installing requirements.txt"
  PIP_DISABLE_PIP_VERSION_CHECK=1 python -m pip install --no-cache-dir --no-compile -r requirements.txt
fi

# Fail fast with a clear diagnostic instead of a generic module-not-found loop.
python -c "import fastapi, uvicorn; print('Runtime dependencies OK:', fastapi.__version__, uvicorn.__version__)"
exec python -m uvicorn app.main:app --host 0.0.0.0 --port 80

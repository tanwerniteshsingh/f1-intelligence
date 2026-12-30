#!/bin/sh
set -eu

if [ "${INIT_DB:-false}" = "true" ]; then
  python -m database.init_db
fi

exec streamlit run app/streamlit_app.py \
  --server.port "${PORT:-8501}" \
  --server.address 0.0.0.0 \
  --server.headless true

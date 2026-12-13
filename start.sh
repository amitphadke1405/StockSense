#!/usr/bin/env bash
cd "$(dirname "$0")"

if [ ! -f .venv/ready ]; then
    echo "First run, setting up. This takes a few minutes."
    if ! { python3 -m venv .venv && .venv/bin/python -m pip install -e .; }; then
        echo "Setup failed. Check that Python 3.11 or newer is installed and you are online."
        exit 1
    fi
    echo ok > .venv/ready
fi

echo "Checking price data..."
.venv/bin/python scripts/download_data.py
.venv/bin/python -m stocksense.data.updater
.venv/bin/python -m streamlit run app/dashboard.py
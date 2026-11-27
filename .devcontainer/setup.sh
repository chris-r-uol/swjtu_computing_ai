#!/usr/bin/env bash
# Runs once, when your Codespace is first created.
# It should take two to four minutes. You can watch the log as it goes.
set -u

echo "=============================================="
echo " Computing with AI — setting up your Codespace"
echo "=============================================="

python -m pip install --upgrade pip --quiet

echo ""
echo "[1/4] Installing the core teaching stack (Python, pandas, PyTorch)..."
if python -m pip install -r requirements.txt --quiet; then
  echo "      done."
else
  echo "      WARNING: some packages failed. Run this yourself to see why:"
  echo "        pip install -r requirements.txt"
fi

echo ""
echo "[2/4] Installing the course module in editable mode..."
python -m pip install -e . --quiet || echo "      WARNING: editable install failed."

echo ""
echo "[3/4] Building the local data files..."
python tools/make_data.py || echo "      WARNING: data build failed. Run: python tools/make_data.py"

echo ""
echo "[4/4] Installing TensorFlow (optional, used in one section of Tutorial 3)..."
# This one is large. If it fails, the course still works — Tutorial 3 handles
# a missing TensorFlow gracefully.
if python -m pip install -r requirements-deep.txt --quiet; then
  echo "      done."
else
  echo "      TensorFlow is not installed. That is fine. If you want it later:"
  echo "        pip install -r requirements-deep.txt"
fi

echo ""
echo "=============================================="
echo " Ready."
echo ""
echo " Open notebooks/00_start_here.ipynb to begin."
echo " Check your setup at any time with:  python tools/doctor.py"
echo "=============================================="

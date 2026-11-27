#!/usr/bin/env bash
# Runs once, when your Codespace is first created.
# It should take two to four minutes. You can watch the log as it goes.
#
# A note on why this script is fussy about failure. An earlier version
# printed a warning and carried on when pip failed, so a Codespace with no
# working Python environment still finished with "Ready." The first thing
# anybody noticed was that notebooks had no kernel, which is a confusing way
# to discover that an install broke twenty minutes ago. Now the core steps
# are fatal and say so.
set -u

CORE_FAILED=0

echo "=============================================="
echo " Computing with AI — setting up your Codespace"
echo "=============================================="

python -m pip install --upgrade pip --quiet 2>&1 | grep -v "^\[notice\]" || true

echo ""
echo "[1/5] Installing the core teaching stack..."
echo "      (pandas, scikit-learn, Jupyter, and the CPU build of PyTorch)"
if python -m pip install -r requirements.txt --quiet 2>&1 | grep -v "^\[notice\]"; then
  echo "      done."
else
  if ! python -c "import pandas, torch, ipykernel" >/dev/null 2>&1; then
    CORE_FAILED=1
    echo ""
    echo "      ERROR: the core install did not finish."
    echo "      Run this to see the real error message:"
    echo "          pip install -r requirements.txt"
  else
    echo "      done."
  fi
fi

echo ""
echo "[2/5] Installing the course module in editable mode..."
python -m pip install -e . --quiet 2>&1 | grep -v "^\[notice\]" || true
if ! python -c "import transport_ai" >/dev/null 2>&1; then
  CORE_FAILED=1
  echo "      ERROR: transport_ai will not import. Try:  pip install -e ."
else
  echo "      done."
fi

echo ""
echo "[3/5] Building the local data files..."
if python tools/make_data.py >/dev/null; then
  echo "      done."
else
  CORE_FAILED=1
  echo "      ERROR: data build failed. Run:  python tools/make_data.py"
fi

echo ""
echo "[4/5] Checking the notebook kernel..."
# This is the step that would have caught the problem the old script hid.
# If ipykernel cannot start, every notebook in the repository is unusable,
# and it is much better to know now.
if python -m ipykernel --version >/dev/null 2>&1; then
  python -m ipykernel install --user --name python3 \
      --display-name "Python 3 (Computing with AI)" >/dev/null 2>&1 || true
  echo "      kernel registered (ipykernel $(python -c 'import ipykernel; print(ipykernel.__version__)' 2>/dev/null))"
else
  CORE_FAILED=1
  echo "      ERROR: ipykernel is not working, so notebooks will not run."
  echo "      Try:  pip install ipykernel"
fi

echo ""
echo "[5/5] Installing TensorFlow (optional, one section of Tutorial 3)..."
# Genuinely optional, so a failure here is only a note.
if python -m pip install -r requirements-deep.txt --quiet 2>&1 | grep -v "^\[notice\]"; then
  echo "      done."
else
  echo "      Not installed. That is fine — Tutorial 3 handles it. If you"
  echo "      want it later:  pip install -r requirements-deep.txt"
fi

echo ""
echo "=============================================="
if [ "$CORE_FAILED" -ne 0 ]; then
  echo " SETUP DID NOT FINISH CLEANLY"
  echo ""
  echo " Something above failed, and notebooks may not run. Start with:"
  echo "     python tools/doctor.py"
  echo ""
  echo " It checks everything and gives you the command that fixes each"
  echo " problem. If you cannot get past it, delete this Codespace and"
  echo " create a new one — nothing is lost as long as your work is"
  echo " committed."
  echo "=============================================="
  exit 1
fi

echo " Ready."
echo ""
echo " Open notebooks/00_start_here.ipynb to begin."
echo " Check your setup at any time with:  python tools/doctor.py"
echo "=============================================="

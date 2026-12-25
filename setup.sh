#!/usr/bin/env bash
set -euo pipefail

echo "=== CapTrader Setup ==="
echo ""

# --- Find Python 3.12–3.13 (3.11 fails pandas-ta resolution; 3.14+ has compatibility issues with pandas-ta/numba) ---
PYTHON_CMD=""

# Helper: check if a command provides Python 3.12–3.13
check_python() {
    local cmd="$1"
    local version
    version=$("$cmd" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null) || return 1
    local major minor
    major=$(echo "$version" | cut -d. -f1)
    minor=$(echo "$version" | cut -d. -f2)
    [ "$major" -ge 3 ] && [ "$minor" -ge 12 ] && [ "$minor" -le 13 ]
}

# Try py launcher with specific version first (Windows), then generic commands
for cmd in python3.13 python3.12 python3 python; do
    if command -v "$cmd" &>/dev/null && check_python "$cmd"; then
        PYTHON_CMD="$cmd"
        break
    fi
done

# Windows py launcher fallback: create venv directly if py launcher works
if [ -z "$PYTHON_CMD" ] && command -v py &>/dev/null; then
    for minor in 13 12; do
        if py "-3.${minor}" --version &>/dev/null; then
            echo "Found Python 3.${minor} via py launcher"
            if [ ! -d "venv" ]; then
                echo "Creating virtual environment..."
                py "-3.${minor}" -m venv venv
                echo "  Done."
            fi
            # After venv creation, use the venv python directly
            if [ -f "venv/Scripts/python.exe" ]; then
                PYTHON_CMD="venv/Scripts/python.exe"
            elif [ -f "venv/bin/python" ]; then
                PYTHON_CMD="venv/bin/python"
            fi
            break
        fi
    done
fi

if [ -z "$PYTHON_CMD" ]; then
    echo "ERROR: Python 3.12+ is required but not found."
    echo "  Install Python 3.12+ and ensure it's on your PATH."
    exit 1
fi

echo "Using $PYTHON_CMD ($("$PYTHON_CMD" --version))"
echo ""

# --- Create virtual environment ---
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    "$PYTHON_CMD" -m venv venv
    echo "  Done."
else
    echo "Virtual environment already exists."
fi

# --- Activate venv (Windows or Linux/Mac) ---
if [ -f "venv/Scripts/activate" ]; then
    source venv/Scripts/activate
elif [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
else
    echo "ERROR: Could not find venv activation script."
    exit 1
fi

echo "Virtual environment activated."
echo ""

# --- Install dependencies ---
echo "Installing dependencies..."
python -m pip install --upgrade pip --quiet
python -m pip install -r requirements.txt --quiet
echo "  Dependencies installed."
echo ""

# --- Initialize SQLite database ---
echo "Initializing database..."
python -c "from data.database import init_db; init_db()"
echo "  Database initialized (captrader.db)."
echo ""

# --- Generate .env from template ---
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo "Created .env from .env.example"
    echo "  >>> Fill in your API keys in .env before running CapTrader <<<"
else
    echo ".env already exists (not overwritten)."
fi

echo ""
echo "=== Setup complete ==="
echo ""
echo "Next steps:"
echo "  1. Edit .env and add your API keys"
echo "  2. Run 'python doctor.py' to verify everything works"
echo "  3. Run 'python main.py' to start (paper mode)"

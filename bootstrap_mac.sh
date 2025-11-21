#!/usr/bin/env bash
set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$PROJECT_DIR/.venv"

echo "Bootstrapping Fillable PDF Editor on macOS"
echo "Project dir: $PROJECT_DIR"
echo

# Create venv if missing
if [ ! -d "$VENV_DIR" ]; then
  echo "Creating virtualenv at $VENV_DIR"
  python3 -m venv "$VENV_DIR"
fi

# Activate
echo "Activating virtualenv..."
source "$VENV_DIR/bin/activate"

echo "Upgrading pip and installing the package from the project directory..."
pip install --upgrade pip setuptools wheel
pip install "$PROJECT_DIR"

echo
echo "Installation complete."
echo "Run the CLI with: fillable-editor"
echo "Or activate env manually: source $VENV_DIR/bin/activate && fillable-editor"

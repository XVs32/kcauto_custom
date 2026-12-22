#!/bin/bash
set -euo pipefail

VENV_PATH="../../.venv"
BIN_PATH="../../bin"
ROOT_PATH="../../"

# Ensure script is run from ./tool/execution_packer
if [ "$(basename "$PWD")" != "execution_packer" ]; then
	echo "Error: must run this script from ./tool/execution_packer (current: $PWD)"
	exit 1
fi

# Use the virtual environment if there is one, otherwise the python on PATH
# (e.g. GitHub Actions, where actions/setup-python provides it)
USE_VENV=""
if [ -f "${VENV_PATH}/bin/activate" ]; then
	echo "Using virtual environment: ${VENV_PATH}"
	# shellcheck disable=SC1091
	source "${VENV_PATH}/bin/activate"
	USE_VENV=1
	PYTHON=python
else
	echo "No virtual environment at ${VENV_PATH}, using python on PATH"
	PYTHON=$(command -v python3 || command -v python || true)
fi

if [ -z "$PYTHON" ] || ! "$PYTHON" -m PyInstaller --version > /dev/null 2>&1; then
	echo "Error: \"python -m PyInstaller\" does not work."
	echo "       Install the requirements first: python3 -m pip install -r ../../requirements.txt"
	exit 1
fi
echo "Python: $("$PYTHON" -c 'import sys; print(sys.executable)')"

# Start from an empty bin/ so outputs of older builds (e.g. bin/kcauto_custom/__main__/)
# are never shipped again
rm -rf "${BIN_PATH}"

# ---------------------------------------------------------
# 1. Build core executable (placed in bin/)
# ---------------------------------------------------------
SRC_CUSTOM="../../kcauto/__main__.py"

echo "Building Core: kcauto_custom..."
"$PYTHON" -m PyInstaller -D --clean $SRC_CUSTOM -p ../../kcauto/ --distpath $BIN_PATH --name "kcauto_custom"
 
# Create a soft link in ../kcauto pointing to the built kcauto_custom
TARGET_LINK="../../kcauto_custom"
if [ -e "${BIN_PATH}/kcauto_custom/kcauto_custom" ]; then
	if [ -L "$TARGET_LINK" ] || [ -e "$TARGET_LINK" ]; then
		rm -f "$TARGET_LINK"
	fi
	ln -s "./bin/kcauto_custom/kcauto_custom" "$TARGET_LINK"
	echo "Created symlink: $TARGET_LINK -> ./bin/kcauto_custom/kcauto_custom"
else
	echo "Warning: ${BIN_PATH}/kcauto_custom/kcauto_custom not found; skipping symlink creation"
fi

# ---------------------------------------------------------
# 2. Build CUI launcher (single file, placed in root directory)
# ---------------------------------------------------------
SRC_CUI="../../kcauto/kcauto_cui.py"
rm -f "${ROOT_PATH}kcauto_cui"

echo "Building Launcher: kcauto_cui..."
# theme.tcss and locales/*.json are read relative to the cui package, so they go to the "cui" folder inside the bundle
"$PYTHON" -m PyInstaller -F --clean $SRC_CUI -p ../../kcauto/ --distpath $ROOT_PATH --name "kcauto_cui" \
	--add-data "../../kcauto/cui/theme.tcss:cui" \
	--add-data "../../kcauto/cui/locales:cui/locales" \
	--collect-all textual

# ---------------------------------------------------------
# 3. Clean up temporary files
# ---------------------------------------------------------
echo "Cleaning up temporary files..."
rm -rf ./dist
rm -rf ./build
rm -f ./kcauto_custom.spec
rm -f ./kcauto_cui.spec

# Deactivate the virtual environment
if [ -n "$USE_VENV" ]; then
	deactivate
fi

echo ""
echo "======================================================"
echo "Build Complete!"
echo "Root Directory:"
echo " - kcauto_cui     (Launcher/Console)"
echo "======================================================"

#!/bin/bash
set -euo pipefail

# Script #2: Execution pack script for Linux
# Builds the executables, removes development-only files/folders,
# and archives the entire folder as kcauto_custom_linux.tar.
#
# Usage: run from the execution_packer directory inside kcauto_custom_linux
#   cd tool/execution_packer && bash pack_linux.sh

ROOT_PATH="../../"

# Ensure script is run from ./tool/execution_packer
if [ "$(basename "$PWD")" != "execution_packer" ]; then
	echo "Error: must run this script from ./tool/execution_packer (current: $PWD)"
	exit 1
fi

# ---------------------------------------------------------
# Step 1: Build executables
# ---------------------------------------------------------
echo "Step 1: Building executables..."
if [ ! -f "x_packer.sh" ]; then
	echo "Error: x_packer.sh not found in $(pwd)"
	exit 1
fi
if ! bash x_packer.sh; then
	echo "Error: x_packer.sh failed"
	exit 1
fi

# ---------------------------------------------------------
# Step 2: Remove development-only files and folders
# ---------------------------------------------------------
echo "Step 2: Removing unnecessary files and folders..."
cd "$ROOT_PATH"
# The version must be read before kcauto/ is removed
PYTHON=$(command -v python3 || command -v python)
VERSION=$("$PYTHON" tool/execution_packer/make_manifest.py version)

rm -rf .git
rm -rf .github
rm -rf .githooks
rm -rf .claude
rm -rf .venv
rm -rf crash_screenshots
rm -rf kcauto
rm -rf reference
rm -rf tests
rm -rf wiki
rm -f .gitignore
rm -f .gitattributes
rm -f AGENTS.md
rm -f CLAUDE.md
# Keep only tool/execution_packer (this script lives there); the other tools are
# developer-only and linked from the wiki on GitHub
find tool -mindepth 1 -maxdepth 1 ! -name execution_packer -exec rm -rf {} +

# ---------------------------------------------------------
# Step 3: Create tar archive of the whole folder
# ---------------------------------------------------------
echo "Step 3: Creating tar archive..."
# The updater compares the user's files with this list
"$PYTHON" tool/execution_packer/make_manifest.py write "$VERSION"
FOLDER_NAME=$(basename "$PWD")
cd ..
tar -czf "${FOLDER_NAME}.tar.gz" "${FOLDER_NAME}"

echo ""
echo "======================================================"
echo "Pack Complete!"
echo " - $(realpath "${FOLDER_NAME}.tar.gz")"
echo "======================================================"

#!/bin/bash
# Installs the extension for this user and drives the real LibreOffice. Needs a screen (xvfb-run) and python3-uno.
set -e
(cd src && rm -f ../oddcell.oxt && zip -qr ../oddcell.oxt . -x '*__pycache__*')
unopkg add --force oddcell.oxt
soffice --version
soffice --norestore --nologo --nofirststartwizard "--accept=socket,host=127.0.0.1,port=2002;urp;" &
trap 'kill %1 2>/dev/null; pkill -u "$USER" soffice.bin || true' EXIT
timeout 180 /usr/bin/python3 tests/drive.py "$1"

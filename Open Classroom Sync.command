#!/bin/zsh
cd "${0:A:h}" || exit 1
exec "./Classroom Sync.app/Contents/MacOS/Campus" "$@"

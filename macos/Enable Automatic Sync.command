#!/bin/zsh
cd "${0:A:h:h}" || exit 1
echo "At login and every 30 minutes, sync Calendar and Tasks for 5th Sem courses."
echo "Only the recent 30-day window is included. Gemini and solution emails stay off."
./run.sh autostart && ./run.sh autostart-status
result=$?
read -r '?Press Return to close.'
exit "$result"

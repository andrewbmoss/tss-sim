#!/bin/bash
# For each experiment id in a list file (first |-separated field), fetch its file listing with curl.
# The server takes about 2 min a request, more than the 120 s timeout of tss.data.madrigal.
LIST="${1:?list}"; OUT="${2:?out dir}"
mkdir -p "$OUT"
while IFS='|' read -r id rest; do
  f="$OUT/files_${id}.txt"
  [ -s "$f" ] && continue
  curl -s -m 400 -o "$f.part" -w "$id %{http_code} %{time_total}s\n" "https://cedar.openmadrigal.org/getExperimentFilesService.py?id=$id" \
    && [ -s "$f.part" ] && mv "$f.part" "$f" || echo "$id failed"
  sleep 2
done < "$LIST"
echo done

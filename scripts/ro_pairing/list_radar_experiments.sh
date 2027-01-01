#!/bin/bash
# List Madrigal experiments per radar over 2006-2026, one request per radar, sequentially.
# The server needs about 3 min a request, more than the 120 s timeout of tss.data.madrigal, so curl is used.
# Output: <out_dir>/exp_<code>.txt (raw getExperimentsService lines), read later with tss.data.madrigal.parse_experiments.
OUT="${1:?out dir}"
mkdir -p "$OUT"
for code in ${CODES:-10 32 31 30 20 21 61 91 92 80}; do
  f="$OUT/exp_${code}.txt"
  [ -s "$f" ] && { echo "$code cached"; continue; }
  curl -s -m 1500 -o "$f.part" -w "$code %{http_code} %{time_total}s\n" \
   "https://cedar.openmadrigal.org/getExperimentsService.py?code=$code&startyear=2006&startmonth=1&startday=1&starthour=0&startmin=0&startsec=0&endyear=2026&endmonth=12&endday=1&endhour=0&endmin=0&endsec=0&local=1" \
   && [ -s "$f.part" ] && mv "$f.part" "$f" || echo "$code failed or empty"
  sleep 2
done

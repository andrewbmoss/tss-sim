#!/bin/bash
# List Madrigal experiments per radar and year, one request at a time (the service answers in about 20 s for a one-year window
# when it is healthy, but times out for the full 2006-2026 span).  Output: <out>/exp_<code>_<year>.txt
OUT="${1:?out dir}"; mkdir -p "$OUT"
for code in ${CODES:-30 32 31 20 21}; do
  last=2026; case $code in 20|21) last=2020;; esac
  for y in $(seq 2006 $last); do
    f="$OUT/exp_${code}_${y}.txt"
    [ -e "$f" ] && continue
    curl -s -m 300 -o "$f.part" -w "$code $y %{http_code} %{time_total}s\n" \
     "https://cedar.openmadrigal.org/getExperimentsService.py?code=$code&startyear=$y&startmonth=1&startday=1&starthour=0&startmin=0&startsec=0&endyear=$((y+1))&endmonth=1&endday=1&endhour=0&endmin=0&endsec=0&local=0" \
     && mv "$f.part" "$f" || { echo "$code $y failed"; rm -f "$f.part"; }
    sleep 1
  done
done
echo done

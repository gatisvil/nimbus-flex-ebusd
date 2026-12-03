#!/bin/sh
# Archive of ebusd raw log lines + grab/find snapshots (added 16.11.2026, merge mode 16.11.2026 evening).
# Usage: archive_daily.sh [YYYY-MM-DD]
#   no argument  = yesterday + snapshots (cron 00:10)
#   with a date  = merge that day's lines only, no snapshots (cron hourly with today's date)
# Lines already in the archive are kept, so a log truncated by an ebusd/VM restart loses at most one hour.
# Read-only towards ebusd.
D=${1:-$(date -d yesterday +%F)}
L=/opt/ebusd/log
A=/opt/ebusd/archive
T="$A/ebus_raw_$D.log.gz"
mkdir -p "$A/snapshots"
if [ -f "$T" ] && ! gzip -t "$T" 2>/dev/null; then
  mv "$T" "$T.corrupt.$(date +%s)"
fi
{ [ -f "$T" ] && zcat "$T"; cat "$L"/ebus_raw.log*.old "$L"/ebus_raw.log* 2>/dev/null | grep "^$D "; } | sort -u | gzip -9 > "$T.tmp" && mv "$T.tmp" "$T"
if [ -z "$1" ]; then
  docker exec ebusd ebusctl grab result all | gzip -9 > "$A/snapshots/grab_$D.txt.gz"
  docker exec ebusd ebusctl find -d | gzip -9 > "$A/snapshots/find_d_$D.txt.gz"
  docker exec ebusd ebusctl info > "$A/snapshots/info_$D.txt"
fi

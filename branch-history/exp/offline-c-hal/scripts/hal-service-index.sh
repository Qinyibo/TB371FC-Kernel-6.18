#!/bin/bash
# Emit a compact, de-duplicated service index from the extract TSV.
# Usage: service-index.sh <vendor-extract.tsv>
set -euo pipefail
TSV="${1:?usage: service-index.sh <vendor-extract.tsv>}"
awk -F'\t' '
  $1 == "### SECTION services" { sec=1; next }
  /^### / { sec=0 }
  !sec { next }
  $1 == "rc_file" { next }
  # A blank line in the TSV yields an empty service name. It used to become a
  # phantom row, which is what made the index 204 rows instead of 203. Drop it.
  $2 == "" { next }
  {
    key = $2
    if (!(key in seen)) {
      seen[key] = 1
      order[++n] = key
      rc[key] = $1; bin[key] = $3; cls[key] = $4; usr[key] = $5
      one[key] = $7; dis[key] = $8; extra[key] = $9
    } else {
      rc[key] = rc[key] "," $1
      if ($7 == "oneshot") one[key] = "oneshot"
      if ($8 == "disabled") dis[key] = "disabled"
      if ($9 != "") extra[key] = extra[key] (extra[key] == "" ? "" : "; ") $9
    }
  }
  END {
    printf "service\trc\tbinary\tclass\tuser\toneshot\tdisabled\tinterfaces\n"
    for (i = 1; i <= n; i++) {
      k = order[i]
      iface = extra[k]
      gsub(/capabilities[^;]*;? ?/, "", iface)
      gsub(/ioprio[^;]*;? ?/, "", iface)
      gsub(/task_profiles[^;]*;? ?/, "", iface)
      gsub(/setenv[^;]*;? ?/, "", iface)
      gsub(/writepid[^;]*;? ?/, "", iface)
      gsub(/rlimit[^;]*;? ?/, "", iface)
      gsub(/socket[^;]*;? ?/, "", iface)
      gsub(/shutdown[^;]*;? ?/, "", iface)
      gsub(/keycodes[^;]*;? ?/, "", iface)
      gsub(/file [^;]*;? ?/, "", iface)
      gsub(/onrestart[^;]*;? ?/, "", iface)
      gsub(/override/, "", iface)
      gsub(/^; ?|; ?$/, "", iface)
      printf "%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s\n", k, rc[k], bin[k], cls[k], usr[k], one[k], dis[k], iface
    }
  }
' "$TSV"

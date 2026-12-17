#!/bin/bash
echo "=== wsl git repos with offline-round1 ==="
for d in /root /var/tmp /home; do
  find "$d" -maxdepth 4 -name '.git' -type d 2>/dev/null | while read -r g; do
    r=$(dirname "$g")
    b=$(git -C "$r" branch --show-current 2>/dev/null)
    if [ -n "$b" ] && [ "$b" != "HEAD" ]; then
      echo "$r  [$b]"
    fi
  done
done | head -40

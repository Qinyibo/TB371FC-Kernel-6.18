# Called in the existing inflate/sparse pipeline. Only verified bytes reach gunzip.
receive_chunks()
{
    image_name=$1
    expected_bytes=$2
    committed=0
    index=0
    chunk_file=/tb371fc-images/.receive-chunk
    while read -r chunk_name sequence size expected_hash; do
        [ "$chunk_name" = "$image_name" ] || continue
        [ "$sequence" = "$(printf '%05d' "$index")" ] || return 1
        [ "$size" -gt 0 ] && [ "$size" -le 8388608 ] || return 1
        attempt=1
        until [ "$attempt" -gt 3 ]; do
            printf '<6>TB371FC_NATIVE_CHUNK_READY %s %s %s %s %s\n' \
                "$image_name" "$sequence" "$size" "$attempt" "$expected_hash" > /dev/kmsg
            if /bin/tb371fc-cdc-receive "$size" ncm > "$chunk_file" 2>/dev/kmsg &&
                printf '%s  %s\n' "$expected_hash" "$chunk_file" |
                    "$bb" sha256sum -c - >/dev/null 2>/dev/kmsg; then
                break
            fi
            attempt=$((attempt + 1))
        done
        [ "$attempt" -le 3 ] || return 1
        "$bb" cat "$chunk_file" || return 1
        committed=$((committed + size))
        index=$((index + 1))
        printf '<6>TB371FC_NATIVE_CHUNK_COMMITTED %s %s bytes=%s\n' \
            "$image_name" "$sequence" "$committed" > /dev/kmsg
    done < /tb371fc-ncm-chunks
    "$bb" rm -f "$chunk_file"
    [ "$committed" -eq "$expected_bytes" ]
}

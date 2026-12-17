# Sourced by the Stage-2 CDC command server. Staging stays in RAM.
module_dir=/dev/tb371fc-modules
module_name=
module_size=0
module_sha=
module_bytes=0
module_sealed=

safe_module_name()
{
    case "$1" in
        .*|-*|*[!a-zA-Z0-9_.-]*|.ko) return 1 ;;
        *.ko) [ "${#1}" -le 96 ] ;;
        *) return 1 ;;
    esac
}

module_begin()
{
    [ "$#" -eq 4 ] || return 1
    safe_module_name "$1" || return 1
    case "$2" in ''|0*|*[!0-9]*) return 1 ;; esac
    [ "${#2}" -le 7 ] && [ "$2" -le 8388608 ] || return 1
    printf '%s\n' "$3" | "$bb" grep -Eq '^[0-9a-f]{64}$' || return 1
    [ "$4" = "$("$bb" uname -r)" ] || return 1
    [ -d "$module_dir" ] || "$bb" mkdir -m 0700 "$module_dir" || return 1
    "$bb" rm -f "$module_dir/sealed.ko" || return 1
    (umask 077; : > "$module_dir/incoming") || return 1
    module_name=$1
    module_size=$2
    module_sha=$3
    module_bytes=0
    module_sealed=
}

module_data()
{
    [ "$#" -eq 1 ] && [ -n "$module_name" ] && [ -z "$module_sealed" ] || return 1
    case "$1" in ''|*[!a-zA-Z0-9+/=]*) return 1 ;; esac
    [ "${#1}" -le 4096 ] || return 1
    printf '%s' "$1" | "$bb" base64 -d > "$module_dir/chunk" || return 1
    count=$("$bb" wc -c < "$module_dir/chunk") || return 1
    [ "$count" -gt 0 ] && [ "$((module_bytes + count))" -le "$module_size" ] || return 1
    "$bb" cat "$module_dir/chunk" >> "$module_dir/incoming" || return 1
    module_bytes=$((module_bytes + count))
}

module_seal()
{
    [ "$#" -eq 0 ] && [ -n "$module_name" ] && [ -z "$module_sealed" ] &&
        [ "$module_bytes" -eq "$module_size" ] || return 1
    digest=$("$bb" sha256sum "$module_dir/incoming") || return 1
    [ "${digest%% *}" = "$module_sha" ] || return 1
    "$bb" mv "$module_dir/incoming" "$module_dir/sealed.ko" || return 1
    module_sealed=$module_name
}

module_load()
{
    [ "$#" -eq 1 ] && [ -n "$module_sealed" ] && [ "$1" = "$module_sealed" ] || return 1
    log "insmod $module_sealed sha256=$module_sha"
    "$bb" timeout -s KILL 30 "$bb" insmod "$module_dir/sealed.ko" &&
        "$bb" rm -f "$module_dir/sealed.ko" || return 1
    module_sealed=
    module_name=
}

module_command()
{
    # Split the fixed protocol fields without pathname expansion.
    set -f
    set -- $1
    set +f
    command=$1
    shift
    case "$command" in
        module-begin) module_begin "$@" ;;
        module-data) module_data "$@" ;;
        module-seal) module_seal "$@" ;;
        module-load) module_load "$@" ;;
        *) return 1 ;;
    esac
}

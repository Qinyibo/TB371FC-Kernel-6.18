#!/system/bin/sh
# TB371FC route-2 limited-event tracer (phase 2A).
# No function_graph, no function tracer, no per-event printk.
# Run as root via adb. Does not reboot the device.

TR=/sys/kernel/tracing
if [ ! -d "$TR" ]; then
  TR=/sys/kernel/debug/tracing
fi
if [ ! -d "$TR" ]; then
  echo "ERROR: tracing fs not found" >&2
  exit 1
fi

cmd=${1:-status}

disable_all() {
  echo 0 > "$TR/tracing_on" 2>/dev/null
  echo nop > "$TR/current_tracer" 2>/dev/null
  # clear event enable bits
  if [ -f "$TR/events/enable" ]; then
    echo 0 > "$TR/events/enable"
  fi
  # do not leave function tracers selected
  echo nop > "$TR/current_tracer"
}

enable_whitelist() {
  disable_all
  echo nop > "$TR/current_tracer"
  # 64 KiB per CPU, ~512 KiB on 8 cores. overwrite=1 avoids stalling subjects.
  echo 64 > "$TR/buffer_size_kb"
  if [ -f "$TR/options/overwrite" ]; then
    echo 1 > "$TR/options/overwrite"
  fi
  # clock: mono is easier to align with host
  if [ -f "$TR/trace_clock" ]; then
    echo mono > "$TR/trace_clock" 2>/dev/null || echo local > "$TR/trace_clock"
  fi
  echo "" > "$TR/trace"

  en() {
    ev=$1
    filt=$2
    if [ ! -d "$TR/events/$ev" ]; then
      echo "WARN: missing event $ev" >&2
      return 0
    fi
    if [ -n "$filt" ]; then
      echo "$filt" > "$TR/events/$ev/filter" || echo "WARN: filter failed for $ev : $filt" >&2
    fi
    echo 1 > "$TR/events/$ev/enable" || echo "WARN: enable failed for $ev" >&2
  }

  # Binder (existing TRACE_EVENTs)
  en binder/binder_ioctl ""
  en binder/binder_ioctl_done ""
  en binder/binder_write_done ""
  en binder/binder_read_done ""
  en binder/binder_command ""
  en binder/binder_return ""
  en binder/binder_transaction ""
  en binder/binder_transaction_received ""
  en binder/binder_transaction_alloc_buf ""
  en binder/binder_transaction_buffer_release ""

  # fork/clone/exec/exit — low rate
  en sched/sched_process_fork ""
  en sched/sched_process_exec ""
  en sched/sched_process_exit ""
  en sched/sched_process_free ""

  # scheduler: FILTERED. Never enable sched_stat or preemptirq.
  # comm glob: system_server, zygote, Binder threads, *servicemanager*
  SCHED_FILT='prev_comm ~ "system_server*" || next_comm ~ "system_server*" || prev_comm ~ "zygote*" || next_comm ~ "zygote*" || prev_comm ~ "Binder:*" || next_comm ~ "Binder:*" || prev_comm ~ "*servicemanager*" || next_comm ~ "*servicemanager*" || prev_comm ~ "adsprpcd*" || next_comm ~ "adsprpcd*" || prev_comm ~ "cdsprpcd*" || next_comm ~ "cdsprpcd*"'
  en sched/sched_switch "$SCHED_FILT"
  en sched/sched_waking "$SCHED_FILT"
  en sched/sched_wakeup "$SCHED_FILT"

  # syscalls: only clone/clone3/memfd_create/mmap (arm64 ids)
  # clone=220 clone3=435 mmap=222 memfd_create=279 execve=221
  SYS_FILT='id == 220 || id == 435 || id == 222 || id == 279 || id == 221'
  en raw_syscalls/sys_enter "$SYS_FILT"
  en raw_syscalls/sys_exit "$SYS_FILT"

  # cgroup attach/migrate if present
  en cgroup/cgroup_attach_task ""
  en cgroup/cgroup_transfer_tasks ""
  en cgroup/cgroup_migrate ""

  # Confirm no global function tracer
  cur=$(cat "$TR/current_tracer")
  if [ "$cur" != "nop" ]; then
    echo "ERROR: current_tracer=$cur, forcing nop" >&2
    echo nop > "$TR/current_tracer"
  fi

  echo 1 > "$TR/tracing_on"
  echo "route2-enable: tracing_on=1 tracer=$(cat $TR/current_tracer) buf=$(cat $TR/buffer_size_kb)k"
}

status() {
  echo "tracing_fs=$TR"
  echo "current_tracer=$(cat $TR/current_tracer 2>/dev/null)"
  echo "tracing_on=$(cat $TR/tracing_on 2>/dev/null)"
  echo "buffer_size_kb=$(cat $TR/buffer_size_kb 2>/dev/null)"
  echo "trace_clock=$(cat $TR/trace_clock 2>/dev/null)"
  echo "overwrite=$(cat $TR/options/overwrite 2>/dev/null)"
  echo "enabled events:"
  if [ -d "$TR/events" ]; then
    # list only enabled
    for f in $(find "$TR/events" -name enable 2>/dev/null); do
      val=$(cat "$f" 2>/dev/null)
      if [ "$val" = "1" ]; then
        echo "  ${f#$TR/events/}"
      fi
    done
  fi
}

case "$cmd" in
  enable) enable_whitelist ;;
  disable) disable_all; echo "route2-enable: disabled" ;;
  status) status ;;
  *) echo "usage: $0 enable|disable|status" >&2; exit 2 ;;
esac

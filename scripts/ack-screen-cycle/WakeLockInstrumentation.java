package com.tb371fc.diag.screencycle;

import android.app.Activity;
import android.app.Instrumentation;
import android.os.Bundle;
import android.os.PowerManager;
import android.os.SystemClock;

public final class WakeLockInstrumentation extends Instrumentation {
    @Override
    public void onCreate(Bundle args) {
        super.onCreate(args);
        start();
    }

    @Override
    public void onStart() {
        PowerManager power = getTargetContext().getSystemService(PowerManager.class);
        PowerManager.WakeLock lock =
                power.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "tb371fc-display-cycle");
        lock.acquire(120_000L);
        try {
            SystemClock.sleep(120_000L);
        } finally {
            if (lock.isHeld()) {
                lock.release();
            }
            finish(Activity.RESULT_OK, new Bundle());
        }
    }
}

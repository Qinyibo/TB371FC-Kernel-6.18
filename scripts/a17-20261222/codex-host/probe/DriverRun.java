// SPDX-License-Identifier: Apache-2.0
package org.example.tucheck.r6;

import android.app.Instrumentation;
import android.content.Intent;
import android.os.Bundle;
import android.util.Log;
import java.lang.reflect.Method;
import java.io.File;

/** Selects a single test driver before HWUI starts in the video probe process. */
public final class DriverRun extends Instrumentation {
    private static final String TAG = "TurnipRun";
    private int route, clip;
    private static native int doColor(String path, int kind);
    private static native int display();

    @Override public void onCreate(Bundle args) {
        super.onCreate(args);
        try {
            route = Integer.parseInt(args.getString("route"));
            clip = Integer.parseInt(args.getString("clip"));
            if (args.getString("driver", "test").equals("test")) {
                String apk = getContext().getApplicationInfo().sourceDir;
                Method select = Class.forName("android.os.GraphicsEnvironment")
                        .getDeclaredMethod("setDriverPathAndSphalLibraries", String.class, String.class);
                select.setAccessible(true);
                select.invoke(null, apk + "!/assets/driver", "libdrm.so:libzstd.so:libsync.so");
                Log.i(TAG, "Requested test APK driver");
            }
            start();
        } catch (Exception e) {
            Log.e(TAG, "Driver selection failed", e);
            finish(1, new Bundle());
        }
    }

    @Override public void onStart() {
        if (route == 5) {
            try {
                System.loadLibrary("color");
                Log.i(TAG, "KMS_END result=" + display());
                HdrSample.run(this, clip);
                Log.i(TAG, "HDR_END");
            } catch(Exception e) {
                Log.e(TAG, "ERROR " + e, e);
            }
            return;
        }
        if (route == 9) {
            System.loadLibrary("color");
            Log.i(TAG, "KMS_END result=" + display());
            File readback = new File(getTargetContext().getCacheDir(), "p010.bin");
            int result = doColor(readback.getAbsolutePath(), clip);
            Log.i(TAG, "COLOR_END code=" + result + " bytes=" + readback.length());
            return;
        }
        Intent launch = new Intent().setClassName(getTargetContext().getPackageName(),
                "org.example.tbvideo.VideoTest").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                .putExtra("route", route).putExtra("clip", clip);
        startActivitySync(launch);
        Log.i(TAG, "Test activity started");
    }
}

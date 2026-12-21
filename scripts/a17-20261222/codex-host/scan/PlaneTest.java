// SPDX-License-Identifier: Apache-2.0
package org.example.tucheck.r6;
import android.hardware.DataSpace;
import android.hardware.HardwareBuffer;
import android.view.SurfaceControl;
import java.util.concurrent.*;
import static org.example.tucheck.r6.HdrSample.log;

/** A single, opaque, unscaled, synthetic buffer on the app's own SurfaceView. */
final class PlaneTest {
    private static native int fill(HardwareBuffer b);
    static void show(HdrWindow win,int clip)throws Exception {
        System.loadLibrary("sinktest");
        int[] formats={HardwareBuffer.RGBA_8888,HardwareBuffer.RGBA_1010102,HardwareBuffer.RGBA_1010102,HardwareBuffer.RGBA_1010102,HardwareBuffer.YCBCR_P010,HardwareBuffer.YCBCR_P010,HardwareBuffer.YCBCR_P010,HardwareBuffer.YCBCR_420_888};
        int[] spaces={DataSpace.DATASPACE_SRGB,DataSpace.DATASPACE_SRGB,DataSpace.DATASPACE_BT2020_PQ,DataSpace.DATASPACE_BT2020_HLG,DataSpace.DATASPACE_BT709,
            DataSpace.pack(DataSpace.STANDARD_BT2020,DataSpace.TRANSFER_ST2084,DataSpace.RANGE_LIMITED),
            DataSpace.pack(DataSpace.STANDARD_BT2020,DataSpace.TRANSFER_HLG,DataSpace.RANGE_LIMITED),DataSpace.DATASPACE_BT709};
        int format=formats[clip];
        int width=win.view.getWidth(),height=win.view.getHeight();
        long usage=HardwareBuffer.USAGE_CPU_WRITE_OFTEN|HardwareBuffer.USAGE_GPU_SAMPLED_IMAGE|HardwareBuffer.USAGE_COMPOSER_OVERLAY;
        boolean ok=HardwareBuffer.isSupported(width,height,format,1,usage);
        log("PLAIN fmt="+format+" data=0x"+Integer.toHexString(spaces[clip])+" supported="+ok+" size="+width+"x"+height);
        if(!ok)return;
        try(HardwareBuffer b=HardwareBuffer.create(width,height,format,1,usage)){
            int rc=fill(b);
            if(rc!=0)throw new IllegalStateException("fill="+rc);
            win.layer=new SurfaceControl.Builder().setName("HdrPlaneCheck").setParent(win.view.getSurfaceControl()).setOpaque(true).build();
            CompletableFuture<Boolean> committed=new CompletableFuture<>();
            try(SurfaceControl.Transaction tr=new SurfaceControl.Transaction()){
                tr.setBuffer(win.layer,b).setDataSpace(win.layer,spaces[clip]).setLayer(win.layer,1)
                   .setVisibility(win.layer,true)
                   .addTransactionCommittedListener(win.getMainExecutor(),()->committed.complete(true)).apply();
            }
            committed.get(3,TimeUnit.SECONDS);
            log("DIRECT committed=true fmt="+b.getFormat()+" size="+b.getWidth()+"x"+b.getHeight());
        }
    }
}

// SPDX-License-Identifier: Apache-2.0
package org.example.tucheck.r6;
import android.graphics.PixelFormat;
import android.hardware.HardwareBuffer;
import android.media.Image;
import android.media.ImageReader;
import android.os.Handler;
import android.os.Looper;
import android.view.Surface;
import java.nio.*;
import java.util.HashSet;
import java.util.concurrent.*;
import static org.example.tucheck.r6.HdrSample.log;

final class SinkCheck {
    private static native int write(Surface surface,boolean patched);
    static void run()throws Exception {
        System.loadLibrary("sinktest");
        for (int fmt:new int[]{PixelFormat.RGBA_8888,PixelFormat.RGBA_1010102}){
            for(int mode=0;mode<=1;mode++){
                try(ImageReader output=ImageReader.newInstance(1024,16,fmt,3)){
                    CountDownLatch got=new CountDownLatch(1);
                    output.setOnImageAvailableListener(r->got.countDown(),new Handler(Looper.getMainLooper()));
                    int rc=write(output.getSurface(),mode==1);
                    if(rc!=0)throw new IllegalStateException("native="+rc);
                    if(!got.await(4,TimeUnit.SECONDS))throw new TimeoutException();
                    try(Image image=output.acquireLatestImage();HardwareBuffer hb=image.getHardwareBuffer()){
                        int actual=hb.getFormat();
                        Image.Plane p=image.getPlanes()[0];
                        ByteBuffer b=p.getBuffer().duplicate().order(ByteOrder.nativeOrder());
                        int bad=0,down=0,last=-1;
                        HashSet<Integer> codes=new HashSet<>();
                        for(int x=0;x<1024;x++){
                            int q=b.position()+p.getRowStride()*8+p.getPixelStride()*x;
                            int code=actual==PixelFormat.RGBA_1010102?b.getInt(q)&1023:b.get(q)&255;
                            if(code!=(actual==1?x>>2:x))bad++;
                            if(code<last)down++;
                            last=code;codes.add(code);
                        }
                        log("SINK_RESULT mode="+mode+" requested="+fmt+" image="+image.getFormat()+" actual="+actual+" distinct="+codes.size()+" mismatch="+bad+" down="+down);
                        if((mode==1&&actual!=fmt)||bad!=0||down!=0)throw new IllegalStateException("readback");
                    }
                }
            }
        }
    }
}

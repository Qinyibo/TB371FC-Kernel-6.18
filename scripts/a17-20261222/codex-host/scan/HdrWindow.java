// SPDX-License-Identifier: Apache-2.0
package org.example.tucheck.r6;
import android.app.*;
import android.content.*;
import android.graphics.*;
import android.hardware.display.*;
import android.media.*;
import android.os.*;
import android.view.*;
import java.nio.*;
import java.util.*;
import java.util.concurrent.*;

/** Only content generated in this process. No projection or screen capture. */
public final class HdrWindow extends Activity {
    final CompletableFuture<Surface> ready=new CompletableFuture<>();
    final CompletableFuture<Boolean> composed=new CompletableFuture<>();
    ImageReader output;
    VirtualDisplay local;
    Presentation scene;
    SurfaceView view;
    SurfaceControl layer;
    int samples,maxLevels,observed=-1;
    int mode;
    final Handler handler=new Handler(Looper.getMainLooper());
    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        mode=getIntent().getIntExtra("mode",4);
        try {
            Display d=getDisplay();
            HdrSample.log("PANEL hdrTypes="+Arrays.toString(d.getHdrCapabilities().getSupportedHdrTypes())+
                " ratio="+(d.isHdrSdrRatioAvailable()?d.getHdrSdrRatio():-1)+" wide="+d.isWideColorGamut()+" rate="+d.getRefreshRate());
            if(mode==4 || mode==3) {
                setContentView(makeView(this));
            } else {
                setContentView(new View(this));
                int type=mode==6?PixelFormat.RGBA_8888:PixelFormat.RGBA_1010102;
                output=ImageReader.newInstance(1920,1080,type,4);
                output.setOnImageAvailableListener(this::read,handler);
                local=getSystemService(DisplayManager.class).createVirtualDisplay("HdrTestOnly",1920,1080,240,output.getSurface(),
                      DisplayManager.VIRTUAL_DISPLAY_FLAG_OWN_CONTENT_ONLY|DisplayManager.VIRTUAL_DISPLAY_FLAG_PRESENTATION);
                scene=new Presentation(this,local.getDisplay(),android.R.style.Theme_Material_NoActionBar_Fullscreen);
                scene.setContentView(makeView(scene.getContext()));
                scene.show();
            }
        }catch(Exception e){ready.completeExceptionally(e);}
    }
    SurfaceView makeView(Context ctx) {
        SurfaceView v=new SurfaceView(ctx);
        view=v;
        v.getHolder().addCallback(new SurfaceHolder.Callback(){
            public void surfaceCreated(SurfaceHolder h){}
            public void surfaceChanged(SurfaceHolder h,int f,int w,int ht){
                HdrSample.log("SINK route="+mode+" dimensions="+w+"x"+ht+" format="+f);
                ready.complete(h.getSurface());
            }
            public void surfaceDestroyed(SurfaceHolder h){}
        });
        return v;
    }
    void read(ImageReader source) {
        try(Image im=source.acquireLatestImage()) {
            if(im==null)return;
            Image.Plane p=im.getPlanes()[0];
            ByteBuffer b=p.getBuffer().duplicate().order(ByteOrder.LITTLE_ENDIAN);
            int fmt;
            try(android.hardware.HardwareBuffer buffer=im.getHardwareBuffer()){
                fmt=buffer.getFormat();
                if(fmt!=observed) {
                    HdrSample.log("RECEIVED requested="+source.getImageFormat()+" image="+im.getFormat()+" hardware="+fmt+
                        " row="+p.getRowStride()+" pixel="+p.getPixelStride()+" usage=0x"+Long.toHexString(buffer.getUsage()));
                    observed=fmt;
                }
            }
            if(p.getPixelStride()!=4||!(fmt==PixelFormat.RGBA_8888||fmt==PixelFormat.RGBA_1010102))
                throw new IllegalStateException("format="+fmt+" stride="+p.getPixelStride());
            int down=0,last=-1;
            HashSet<Integer> codes=new HashSet<>();
            StringBuilder values=new StringBuilder();
            for(int i=0;i<64;i++){
                int v=b.getInt(b.position()+540*p.getRowStride()+(i*30+15)*4)&(fmt==PixelFormat.RGBA_1010102?1023:255);
                if(i!=0)values.append(',');
                values.append(v);
                codes.add(v);
                if(v<last)down++;
                last=v;
            }
            samples++;
            if(codes.size()>maxLevels){
                maxLevels=codes.size();
                HdrSample.log("COMPOSED route="+mode+" frame="+samples+" fmt="+fmt+" space="+im.getDataSpace()+
                     " levels="+maxLevels+" down="+down+" values="+values);
                if(maxLevels>2) {
                    StringBuilder packed=new StringBuilder();
                    for(int i=0;i<64;i++){
                        if(i!=0)packed.append(',');
                        packed.append(Integer.toHexString(b.getInt(b.position()+540*p.getRowStride()+(i*30+15)*4)));
                    }
                    HdrSample.log("PACKED words="+packed);
                }
            }
            if(codes.size()>2)composed.complete(true);
        }catch(Exception e){composed.completeExceptionally(e);}
    }
    void releaseTestDisplay(){
        if(scene!=null){scene.dismiss();scene=null;}
        if(local!=null){local.release();local=null;}
        if(output!=null){output.setOnImageAvailableListener(null,null);output.close();output=null;}
    }
    @Override protected void onDestroy(){
        if(layer!=null){
            try(SurfaceControl.Transaction t=new SurfaceControl.Transaction()){t.reparent(layer,null).apply();}
            layer.release();
        }
        releaseTestDisplay();super.onDestroy();
    }
}

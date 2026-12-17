package com.tb371fc.camerastability;
import android.app.Activity;
import android.os.*;
import android.content.Intent;
import android.hardware.camera2.*;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.Image;
import android.media.ImageReader;
import android.graphics.ImageFormat;
import android.util.Size;
import android.widget.TextView;
import java.nio.ByteBuffer;
import java.io.FileOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;

public final class Stable extends Activity {
    final int[] NEED={45,90,45};
    HandlerThread bg;
    Handler tick;
    CameraDevice dev;
    CameraCaptureSession seq;
    ImageReader yuv,jpg;
    boolean requested,finished,backgroundStage;
    int cycle,frames,epoch;
    long latest;
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        TextView tv=new TextView(this);
        tv.setText("Camera2 stability: three cycles and background/resume. No photos saved.");
        setContentView(tv);
        bg=new HandlerThread("Camera2 stability");
        bg.start();tick=new Handler(bg.getLooper());
        evidence("ACTIVITY_CREATED");
    }
    void evidence(String s) {
        try(FileOutputStream f=openFileOutput("result.txt",MODE_APPEND)){
            f.write((s+"\n").getBytes(StandardCharsets.UTF_8));
            f.flush();
        }catch(Exception e){android.util.Log.e("TB371FC_STABLE", s,e);}
    }
    @Override public void onResume(){super.onResume();tick.post(()->{if(!finished&&dev==null)open();});}
    @Override public void onPause(){super.onPause();tick.post(this::close);}
    @Override public void onDestroy(){
        tick.post(()->{finished=true;close();bg.quitSafely();});
        super.onDestroy();
    }
    void close(){
        epoch++;
        if(seq!=null){seq.close();seq=null;}
        if(dev!=null){dev.close();dev=null;}
        if(yuv!=null){yuv.close();yuv=null;}
        if(jpg!=null){jpg.close();jpg=null;}
    }
    void done(String s){
        if(finished)return;
        finished=true;evidence(s);close();runOnUiThread(this::finish);
    }
    Size choose(Size[] xs,int w,int h){
        if(xs==null||xs.length==0)throw new IllegalArgumentException("missing stream format");
        Size t=xs[0];for(Size x:xs){
            if(x.getWidth()==w&&x.getHeight()==h)return x;
            if((long)x.getWidth()*x.getHeight()<(long)t.getWidth()*t.getHeight())t=x;
        }
        return t;
    }
    @SuppressWarnings("deprecation") void open(){
        final int token=++epoch;
        requested=false;frames=0;latest=0;
        try{
            CameraManager m=getSystemService(CameraManager.class);
            for(String id:m.getCameraIdList()){
                CameraCharacteristics cc=m.getCameraCharacteristics(id);
                Integer facing=cc.get(CameraCharacteristics.LENS_FACING);
                if(facing==null||facing!=CameraCharacteristics.LENS_FACING_BACK)continue;
                StreamConfigurationMap cfg=cc.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
                if(cfg==null)throw new IllegalArgumentException("no stream map");
                Size ys=choose(cfg.getOutputSizes(ImageFormat.YUV_420_888),640,480);
                Size js=choose(cfg.getOutputSizes(ImageFormat.JPEG),1280,960);
                yuv=ImageReader.newInstance(ys.getWidth(),ys.getHeight(),ImageFormat.YUV_420_888,4);
                jpg=ImageReader.newInstance(js.getWidth(),js.getHeight(),ImageFormat.JPEG,2);
                yuv.setOnImageAvailableListener(r->preview(r,token),tick);
                jpg.setOnImageAvailableListener(r->jpeg(r,token),tick);
                m.openCamera(id,new CameraDevice.StateCallback(){
                    public void onOpened(CameraDevice d){
                        if(token!=epoch){d.close();return;}
                        evidence("OPEN_OK cycle="+cycle);
                        dev=d;
                        try{
                            d.createCaptureSession(Arrays.asList(yuv.getSurface(),jpg.getSurface()),
                                new CameraCaptureSession.StateCallback(){
                                    public void onConfigureFailed(CameraCaptureSession s){if(token==epoch)done("CONFIG_ERROR");}
                                    public void onConfigured(CameraCaptureSession s){
                                        if(token!=epoch){s.close();return;}
                                        seq=s;
                                        try{
                                            CaptureRequest.Builder b=d.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
                                            b.addTarget(yuv.getSurface());
                                            b.set(CaptureRequest.FLASH_MODE,CaptureRequest.FLASH_MODE_OFF);
                                            s.setRepeatingRequest(b.build(),failures(token),tick);
                                        }catch(Exception e){done("REPEAT_ERROR "+e);}
                                    }
                                },tick);
                        }catch(Exception e){done("CONFIG_ERROR "+e);}
                    }
                    public void onDisconnected(CameraDevice d){d.close();if(token==epoch)done("DISCONNECTED");}
                    public void onError(CameraDevice d,int err){d.close();if(token==epoch)done("OPEN_ERROR "+err);}
                },tick);
                tick.postDelayed(()->{if(token==epoch)done("CYCLE_TIMEOUT cycle="+cycle+" frames="+frames);},18000);
                return;
            }
            done("NO_BACK_CAMERA");
        }catch(Exception e){done("OPEN_EXCEPTION "+e);}
    }
    CameraCaptureSession.CaptureCallback failures(final int token){
        return new CameraCaptureSession.CaptureCallback(){
            @Override public void onCaptureFailed(CameraCaptureSession s,CaptureRequest r,CaptureFailure f){
                if(token==epoch)done("CAPTURE_FAILURE cycle="+cycle+" frames="+frames+" reason="+f.getReason());
            }
        };
    }
    void preview(ImageReader r,int token){
        if(token!=epoch)return;
        try(Image m=r.acquireNextImage()){
            if(m==null)return;
            if(m.getTimestamp()<=latest||m.getPlanes().length!=3){done("INVALID_YUV");return;}
            latest=m.getTimestamp();
            if(++frames>=NEED[cycle]&&!requested){
                requested=true;
                evidence("PREVIEW_OK cycle="+cycle+" frames="+frames+" "+m.getWidth()+"x"+m.getHeight());
                CaptureRequest.Builder b=dev.createCaptureRequest(CameraDevice.TEMPLATE_STILL_CAPTURE);
                b.addTarget(jpg.getSurface());
                b.set(CaptureRequest.FLASH_MODE,CaptureRequest.FLASH_MODE_OFF);
                seq.capture(b.build(),failures(token),tick);
            }
        }catch(Exception e){done("YUV_ERROR "+e);}
    }
    void jpeg(ImageReader r,int token){
        if(token!=epoch)return;
        try(Image m=r.acquireNextImage()){
            if(m==null)return;
            ByteBuffer b=m.getPlanes()[0].getBuffer();
            int p=b.position(),q=b.limit(),n=b.remaining();
            if(n<1024||(b.get(p)&255)!=255||(b.get(p+1)&255)!=216||
                (b.get(q-2)&255)!=255||(b.get(q-1)&255)!=217){done("BAD_JPEG");return;}
            evidence("JPEG_OK cycle="+cycle+" "+m.getWidth()+"x"+m.getHeight()+" bytes="+n);
        }catch(Exception e){done("JPEG_ERROR "+e);return;}
        close();cycle++;
        if(cycle==NEED.length){done("CAMERA2_STABILITY_OK cycles=3 frames>=180 jpeg=3 background-resume=1");return;}
        if(cycle==1&&!backgroundStage){
            backgroundStage=true;evidence("BACKGROUND_HANDOFF");
            runOnUiThread(()->startActivity(new Intent(this,Pause.class)));
        }else tick.postDelayed(()->{if(!finished&&dev==null)open();},350);
    }
    public static final class Pause extends Activity {
        public void onCreate(Bundle b){
            super.onCreate(b);
            TextView tv=new TextView(this);tv.setText("Camera released; returning");
            setContentView(tv);new Handler(Looper.getMainLooper()).postDelayed(this::finish,1000);
        }
    }
}

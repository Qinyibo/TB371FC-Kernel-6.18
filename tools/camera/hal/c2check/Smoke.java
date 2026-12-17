package com.tb371fc.cameracheck;
import android.app.Activity;
import android.os.Bundle;
import android.os.Handler;
import android.os.HandlerThread;
import android.hardware.camera2.*;
import android.hardware.camera2.params.StreamConfigurationMap;
import android.media.Image;
import android.media.ImageReader;
import android.graphics.ImageFormat;
import android.util.Size;
import android.util.Log;
import android.view.Surface;
import android.widget.TextView;
import java.nio.ByteBuffer;
import java.util.Arrays;

public final class Smoke extends Activity {
    static final String TAG="TB371FC_C2_CHECK";
    HandlerThread thread;
    Handler worker;
    CameraDevice device;
    CameraCaptureSession session;
    ImageReader yuv,jpeg;
    boolean requested;
    int previewCount;
    void stop(String log) { Log.i(TAG,log); runOnUiThread(this::finish); }
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        TextView label=new TextView(this);
        label.setText("Rear camera diagnostic: brief preview and one JPEG in memory. No pictures saved.");
        setContentView(label);
        thread=new HandlerThread("rear-camera-diagnostic");thread.start();
        worker=new Handler(thread.getLooper());
        worker.postDelayed(()->stop("TIMEOUT"),16000);
        worker.post(this::go);
    }
    private void go() {
        try {
            CameraManager cm=getSystemService(CameraManager.class);
            for(String id:cm.getCameraIdList()){
                CameraCharacteristics ch=cm.getCameraCharacteristics(id);
                Integer f=ch.get(CameraCharacteristics.LENS_FACING);
                if(f==null||f!=CameraCharacteristics.LENS_FACING_BACK)continue;
                StreamConfigurationMap formats=ch.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
                if(formats==null)throw new IllegalStateException("no formats");
                Size ys=choose(formats.getOutputSizes(ImageFormat.YUV_420_888),640,480);
                Size js=choose(formats.getOutputSizes(ImageFormat.JPEG),1280,960);
                yuv=ImageReader.newInstance(ys.getWidth(),ys.getHeight(),ImageFormat.YUV_420_888,3);
                jpeg=ImageReader.newInstance(js.getWidth(),js.getHeight(),ImageFormat.JPEG,2);
                yuv.setOnImageAvailableListener(this::onYuv,worker);
                jpeg.setOnImageAvailableListener(this::onJpeg,worker);
                cm.openCamera(id,new CameraDevice.StateCallback(){
                    @Override public void onOpened(CameraDevice d){device=d;start();}
                    @Override public void onDisconnected(CameraDevice d){d.close();stop("DISCONNECTED");}
                    @Override public void onError(CameraDevice d,int error){d.close();stop("OPEN_ERROR_"+error);}
                },worker);
                return;
            }
            stop("NO_REAR_CAMERA");
        } catch(Exception e){stop("ERROR "+e);}
    }
    private Size choose(Size[] sizes,int w,int h){
        if(sizes==null||sizes.length==0)throw new IllegalStateException("empty sizes");
        for(Size s:sizes)if(s.getWidth()==w&&s.getHeight()==h)return s;
        Size best=sizes[0];
        for(Size s:sizes)if((long)s.getWidth()*s.getHeight()<(long)best.getWidth()*best.getHeight())best=s;
        return best;
    }
    @SuppressWarnings("deprecation") private void start(){
        try {
            device.createCaptureSession(Arrays.asList(yuv.getSurface(),jpeg.getSurface()),new CameraCaptureSession.StateCallback(){
                @Override public void onConfigureFailed(CameraCaptureSession s){stop("CONFIG_ERROR");}
                @Override public void onConfigured(CameraCaptureSession s){
                    session=s;
                    try {
                        CaptureRequest.Builder b=device.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
                        b.addTarget(yuv.getSurface());
                        b.set(CaptureRequest.FLASH_MODE,CaptureRequest.FLASH_MODE_OFF);
                        s.setRepeatingRequest(b.build(),null,worker);
                    } catch(Exception e){stop("START_ERROR "+e);}
                }
            },worker);
        } catch(Exception e){stop("SESSION_ERROR "+e);}
    }
    private void onYuv(ImageReader r) {
        try(Image im=r.acquireLatestImage()){
            if(im==null)return;
            if(++previewCount==3 && !requested){
                requested=true;
                Log.i(TAG,"YUV_3_OK "+im.getWidth()+"x"+im.getHeight());
                CaptureRequest.Builder b=device.createCaptureRequest(CameraDevice.TEMPLATE_STILL_CAPTURE);
                b.addTarget(jpeg.getSurface());
                b.set(CaptureRequest.FLASH_MODE,CaptureRequest.FLASH_MODE_OFF);
                session.capture(b.build(),null,worker);
            }
        } catch(Exception e){stop("YUV_ERROR "+e);}
    }
    private void onJpeg(ImageReader r) {
        try(Image im=r.acquireNextImage()){
            if(im==null)return;
            ByteBuffer q=im.getPlanes()[0].getBuffer();
            int n=q.remaining(),p=q.position(),z=q.limit();
            boolean ok=n>1024&&(q.get(p)&255)==255&&(q.get(p+1)&255)==216
                          &&(q.get(z-2)&255)==255&&(q.get(z-1)&255)==217;
            stop((ok?"JPEG_OK ":"JPEG_INVALID ")+im.getWidth()+"x"+im.getHeight()+" bytes="+n);
        } catch(Exception e){stop("JPEG_ERROR "+e);}
    }
    @Override public void onDestroy(){
        if(worker!=null)worker.post(()->{
            worker.removeCallbacksAndMessages(null);
            if(session!=null)session.close(); if(device!=null)device.close();
            if(yuv!=null)yuv.close(); if(jpeg!=null)jpeg.close(); thread.quitSafely();
        });
        super.onDestroy();
    }
}

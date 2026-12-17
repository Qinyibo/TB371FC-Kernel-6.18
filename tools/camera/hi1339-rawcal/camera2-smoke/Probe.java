package com.tb371fc.rawcalprobe;
import android.app.Activity;
import android.os.*;
import android.hardware.camera2.*;
import android.hardware.camera2.params.*;
import android.media.*;
import android.view.Surface;
import android.util.Size;
import android.widget.TextView;
import java.util.*;
import java.io.*; import java.nio.ByteBuffer;
import java.util.concurrent.*;
public final class Probe extends Activity {
 HandlerThread ht;
 Handler h;
 volatile CameraDevice camera;
 volatile CameraCaptureSession session;
 volatile String error="";
 void out(String s) {
  android.util.Log.i("TB371FC_VIDPROBE",s);
  try(FileOutputStream f=openFileOutput("result.txt",MODE_APPEND)) {f.write((s+"\n").getBytes(java.nio.charset.StandardCharsets.UTF_8));}
  catch(Exception e){android.util.Log.e("TB371FC_VIDPROBE","file",e);}
 }
 @Override public void onCreate(Bundle b) {
  super.onCreate(b);
  TextView text=new TextView(this);text.setText("Camera / AVC diagnostic. No video or audio is saved.");setContentView(text);
  ht=new HandlerThread("camera-probe");ht.start();h=new Handler(ht.getLooper());new Thread(this::go,"video-probe").start();
 }
 void go(){
  try{
   CameraManager m=getSystemService(CameraManager.class);
   String id=null;
   for(String c:m.getCameraIdList())if(Objects.equals(m.getCameraCharacteristics(c).get(CameraCharacteristics.LENS_FACING),CameraCharacteristics.LENS_FACING_FRONT)){id=c;break;}
   if(id==null)throw new IllegalStateException("No front camera");
   StreamConfigurationMap map=m.getCameraCharacteristics(id).get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP);
   out("CAMERA="+id+" CODEC_SIZES="+Arrays.toString(map.getOutputSizes(MediaCodec.class)));
   for(int q:new int[]{CamcorderProfile.QUALITY_480P,CamcorderProfile.QUALITY_720P,CamcorderProfile.QUALITY_1080P}){
    EncoderProfiles p=CamcorderProfile.getAll(id,q);
    out("PROFILE "+q+" "+(p==null?"missing":p.getVideoProfiles().get(0).getWidth()+"x"+p.getVideoProfiles().get(0).getHeight()+"@"+p.getVideoProfiles().get(0).getFrameRate()));
   }
   ArrayList<String> sw=new ArrayList<>();
   for(MediaCodecInfo i:new MediaCodecList(MediaCodecList.REGULAR_CODECS).getCodecInfos()){
    if(!i.isEncoder()||!Arrays.asList(i.getSupportedTypes()).contains("video/avc"))continue;
    boolean surf=false; for(int f:i.getCapabilitiesForType("video/avc").colorFormats)if(f==MediaCodecInfo.CodecCapabilities.COLOR_FormatSurface)surf=true;
    out("ENCODER "+i.getName()+" surface="+surf+" software="+i.isSoftwareOnly());
    if(i.isSoftwareOnly()&&surf)sw.add(i.getName());
   }
   if(getIntent().getBooleanExtra("profilesOnly",false))return;
   run(m,id,null);
   if(!sw.isEmpty())run(m,id,sw.get(0));
  }catch(Throwable e){out("PROBE_ERROR "+e);}
  finally{out("PROBE_END");ht.quitSafely();runOnUiThread(this::finish);}
 }
 void run(CameraManager m,String id,String name){
  String label=name==null?"default":name;
  MediaCodec codec=null;Surface surface=null;ImageReader jpeg=null;
  try{
   error="";
   codec=name==null?MediaCodec.createEncoderByType("video/avc"):MediaCodec.createByCodecName(name);
   out("TRY "+label+" chosen="+codec.getName());
   MediaFormat f=MediaFormat.createVideoFormat("video/avc",640,480);
   f.setInteger(MediaFormat.KEY_COLOR_FORMAT,MediaCodecInfo.CodecCapabilities.COLOR_FormatSurface);
   f.setInteger(MediaFormat.KEY_BIT_RATE,1200000);f.setInteger(MediaFormat.KEY_FRAME_RATE,15);f.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL,1);
   codec.configure(f,null,null,MediaCodec.CONFIGURE_FLAG_ENCODE);out("CODEC_CONFIGURED "+label);
   surface=codec.createInputSurface();out("INPUT_SURFACE "+label);codec.start();
   CountDownLatch opened=new CountDownLatch(1);
   m.openCamera(id,new CameraDevice.StateCallback(){
    public void onOpened(CameraDevice c){camera=c;opened.countDown();}
    public void onDisconnected(CameraDevice c){error="DISCONNECTED";c.close();opened.countDown();}
    public void onError(CameraDevice c,int e){error="CAMERA_ERROR="+e;c.close();opened.countDown();}
   },h);
   if(!opened.await(4,TimeUnit.SECONDS)||camera==null)throw new IllegalStateException("open "+error);
   CountDownLatch configured=new CountDownLatch(1);
   final java.util.concurrent.atomic.AtomicInteger photos=new java.util.concurrent.atomic.AtomicInteger();
   Size[] js=m.getCameraCharacteristics(id).get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP).getOutputSizes(android.graphics.ImageFormat.JPEG);Size j=Collections.min(Arrays.asList(js),Comparator.comparingInt(z->z.getWidth()*z.getHeight()));
   jpeg=ImageReader.newInstance(j.getWidth(),j.getHeight(),android.graphics.ImageFormat.JPEG,2); jpeg.setOnImageAvailableListener(r->{try(Image im=r.acquireNextImage()){if(im==null)return; ByteBuffer data=im.getPlanes()[0].getBuffer();int n=data.remaining(); if(n>256 && (data.get(0)&255)==255 && (data.get(1)&255)==216 && (data.get(n-2)&255)==255 && (data.get(n-1)&255)==217){photos.incrementAndGet();out("JPEG_PASS "+j+" bytes="+n);}}},h);
   camera.createCaptureSession(Arrays.asList(surface,jpeg.getSurface()),new CameraCaptureSession.StateCallback(){
    public void onConfigured(CameraCaptureSession s){session=s;configured.countDown();}
    public void onConfigureFailed(CameraCaptureSession s){error="SESSION_REJECTED";configured.countDown();}
   },h);
   if(!configured.await(4,TimeUnit.SECONDS)||session==null)throw new IllegalStateException("configure "+error);
   CaptureRequest.Builder b=camera.createCaptureRequest(CameraDevice.TEMPLATE_RECORD);
   b.addTarget(surface);
   final java.util.concurrent.atomic.AtomicInteger good=new java.util.concurrent.atomic.AtomicInteger(),bad=new java.util.concurrent.atomic.AtomicInteger();
   session.setRepeatingRequest(b.build(),new CameraCaptureSession.CaptureCallback(){
    public void onCaptureCompleted(CameraCaptureSession s,CaptureRequest q,TotalCaptureResult c){good.incrementAndGet();}
    public void onCaptureFailed(CameraCaptureSession s,CaptureRequest q,CaptureFailure failure){if(bad.incrementAndGet()==1)out("FIRST_CAPTURE_FAILURE reason="+failure.getReason());}
   },h);
   CaptureRequest.Builder shot=camera.createCaptureRequest(CameraDevice.TEMPLATE_VIDEO_SNAPSHOT);shot.addTarget(jpeg.getSurface()); session.capture(shot.build(),null,h);
   long stop=SystemClock.elapsedRealtime()+6500;
   int frames=0;long pts=-1, bytes=0;
   MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
   while(SystemClock.elapsedRealtime()<stop&&frames<40&&bad.get()<12){
    int index=codec.dequeueOutputBuffer(info,100000);
    if(index<0)continue;
    if(info.size>0&&(info.flags&MediaCodec.BUFFER_FLAG_CODEC_CONFIG)==0){
     if(info.presentationTimeUs<=pts)throw new IllegalStateException("Bad PTS: "+info.presentationTimeUs+" after "+pts);
     pts=info.presentationTimeUs;bytes+=info.size;frames++;
    }
    codec.releaseOutputBuffer(index,false);
   }
   out("ENCODE_"+(frames>=20&&photos.get()==1?"PASS":"FAIL")+" "+label+" n="+frames+" bytes="+bytes+" camera="+good.get()+" errors="+bad.get());
  }catch(Throwable e){out("FAILED "+label+" "+e);}
  finally{
   try{if(session!=null)session.close();}catch(Exception ignored){}session=null;
   try{if(camera!=null)camera.close();}catch(Exception ignored){}camera=null;
   if(codec!=null){try{codec.stop();}catch(Exception ignored){}codec.release();}
   if(jpeg!=null)jpeg.close(); if(surface!=null)surface.release();
   SystemClock.sleep(500);
  }
 }
}

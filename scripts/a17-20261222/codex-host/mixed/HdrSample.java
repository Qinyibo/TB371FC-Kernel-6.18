// SPDX-License-Identifier: Apache-2.0
package org.example.tucheck.r6;

import android.app.Instrumentation;
import android.content.res.AssetFileDescriptor;
import android.graphics.*;
import android.hardware.HardwareBuffer;
import android.media.*;
import android.os.*;
import android.util.Half;
import android.util.Log;
import android.view.*;
import java.nio.*;
import java.util.*;
import java.util.concurrent.*;

final class HdrSample {
    static final String[] names={"sdr","pq","hlg","pq1000","hlg1000","pq4000"};
    static final int[] tops={940,509,502,723,940,855};
    static final Handler main=new Handler(Looper.getMainLooper());
    static void log(String s){Log.i("TurnipRun",s);}
    static void measure(Surface s,Rect r,Bitmap.Config fmt,ColorSpace.Named space)throws Exception{
        Bitmap b=Bitmap.createBitmap(256,32,fmt,true,ColorSpace.get(space));
        try{
            CompletableFuture<Integer> result=new CompletableFuture<>();
            PixelCopy.request(s,r,b,result::complete,main);
            int rc=result.get(4,TimeUnit.SECONDS);
            if(rc!=PixelCopy.SUCCESS)throw new IllegalStateException("PixelCopy="+rc);
            ByteBuffer buf=ByteBuffer.allocateDirect(b.getByteCount()).order(ByteOrder.nativeOrder());
            b.copyPixelsToBuffer(buf);
            int step=b.getRowBytes();
            StringBuilder raw=new StringBuilder();
            Set<Float> seen=new HashSet<>();
            float last=-10,delta=0;
            int falls=0,opaque=0;
            for(int i=0;i<64;i++){
                int a=16*step+(4*i+2)*(fmt==Bitmap.Config.RGBA_F16?8:4);
                float red,g,blue,alpha;
                if(fmt==Bitmap.Config.RGBA_F16){
                    red=Half.toFloat(buf.getShort(a));g=Half.toFloat(buf.getShort(a+2));
                    blue=Half.toFloat(buf.getShort(a+4));alpha=Half.toFloat(buf.getShort(a+6));
                }else if(fmt==Bitmap.Config.RGBA_1010102){
                    int v=buf.getInt(a);
                    red=(v&1023)/1023f;g=((v>>>10)&1023)/1023f;blue=((v>>>20)&1023)/1023f;alpha=(v>>>30)/3f;
                }else{
                    int v=b.getPixel(4*i+2,16);
                    red=Color.red(v)/255f;g=Color.green(v)/255f;blue=Color.blue(v)/255f;alpha=Color.alpha(v)/255f;
                }
                if(!Float.isFinite(red))throw new IllegalArgumentException("nonfinite");
                if(alpha==1)opaque++;
                delta=Math.max(delta,Math.max(Math.abs(g-red),Math.abs(blue-red)));
                if(red<last)falls++;
                last=red;seen.add(red);
                if(i!=0)raw.append(',');
                raw.append(red);
            }
            log("SCALE out="+fmt+" target="+space+" actual="+b.getColorSpace().getId()+" distinct="+seen.size()+" descents="+falls+" opaque="+opaque+" tint="+delta+" values="+raw);
        }finally{b.recycle();}
    }
    static void run(Instrumentation ins,int clip)throws Exception{
        final String file=names[clip]+".mp4";
        ColorSpace.Named encoded=clip==0?ColorSpace.Named.BT709:
            (clip==2||clip==4)?ColorSpace.Named.BT2020_HLG:ColorSpace.Named.BT2020_PQ;
        MediaExtractor ex=new MediaExtractor();
        MediaCodec codec=null;
        boolean running=false;
        CountDownLatch ready=new CountDownLatch(1);
        try(AssetFileDescriptor asset=(clip<3?ins.getTargetContext():ins.getContext()).getAssets().openFd(file);
            ImageReader ir=ImageReader.newInstance(3840,2160,ImageFormat.YCBCR_P010,4,
                HardwareBuffer.USAGE_GPU_SAMPLED_IMAGE|HardwareBuffer.USAGE_CPU_READ_OFTEN)){
            ir.setOnImageAvailableListener(r->ready.countDown(),main);
            ex.setDataSource(asset.getFileDescriptor(),asset.getStartOffset(),asset.getLength());
            ex.selectTrack(0);
            MediaFormat f=ex.getTrackFormat(0);
            if(ex.getTrackCount()!=1||!"video/hevc".equals(f.getString(MediaFormat.KEY_MIME)))throw new IllegalArgumentException(file);
            codec=MediaCodec.createDecoderByType("video/hevc");
            log("DECODE file="+file+" decoder="+codec.getName()+" hw="+codec.getCodecInfo().isHardwareAccelerated()+" transfer="+f.getInteger(MediaFormat.KEY_COLOR_TRANSFER,-1));
            Surface sink=ir.getSurface();
            codec.configure(f,sink,null,0);
            codec.start();running=true;
            boolean eos=false,done=false,seen=false;
            int frames=0;
            MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
            long until=SystemClock.elapsedRealtime()+18000;
            while(!done&&SystemClock.elapsedRealtime()<until) {
                if(!eos){
                    int n=codec.dequeueInputBuffer(5000);
                    if(n>=0){
                        ByteBuffer b=codec.getInputBuffer(n);
                        int size=ex.readSampleData(b,0);
                        if(size<0){
                            codec.queueInputBuffer(n,0,0,0,MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                            eos=true;
                        }else{
                            codec.queueInputBuffer(n,0,size,ex.getSampleTime(),0);ex.advance();
                        }
                    }
                }
                int idx=codec.dequeueOutputBuffer(info,5000);
                if(idx==MediaCodec.INFO_OUTPUT_FORMAT_CHANGED){
                    MediaFormat o=codec.getOutputFormat();
                    ByteBuffer md=o.getByteBuffer(MediaFormat.KEY_HDR_STATIC_INFO);
                    int cll=md!=null && md.remaining()==25?(md.duplicate().order(ByteOrder.LITTLE_ENDIAN).getShort(md.position()+21)&65535):-1;
                    log("FORMAT transfer="+o.getInteger(MediaFormat.KEY_COLOR_TRANSFER,-1)+" range="+o.getInteger(MediaFormat.KEY_COLOR_RANGE,-1)+" standard="+o.getInteger(MediaFormat.KEY_COLOR_STANDARD,-1)+" maxCLL="+cll);
                }
                if(idx<0)continue;
                done=(info.flags&MediaCodec.BUFFER_FLAG_END_OF_STREAM)!=0;
                boolean image=info.size>0&&(info.flags&MediaCodec.BUFFER_FLAG_CODEC_CONFIG)==0;
                if(image)frames++;
                codec.releaseOutputBuffer(idx,image&&!seen);
                if(image&&!seen) {
                    if(!ready.await(3,TimeUnit.SECONDS))throw new TimeoutException("image");
                    try(Image im=ir.acquireNextImage()){
                        Rect r=im.getCropRect();
                        if(im.getFormat()!=ImageFormat.YCBCR_P010||r.width()!=3840||r.height()!=2160)throw new IllegalStateException("unexpected format or crop");
                        log("HDR_BUFFER width="+im.getWidth()+" height="+im.getHeight()+" dataspace=0x"+Integer.toHexString(im.getDataSpace()));
                        measure(sink,r,Bitmap.Config.RGBA_F16,encoded);
                        measure(sink,r,Bitmap.Config.RGBA_1010102,encoded);
                        measure(sink,r,Bitmap.Config.RGBA_F16,ColorSpace.Named.EXTENDED_SRGB);
                        measure(sink,r,Bitmap.Config.RGBA_F16,ColorSpace.Named.LINEAR_EXTENDED_SRGB);
                        measure(sink,r,Bitmap.Config.ARGB_8888,ColorSpace.Named.SRGB);
                        Image.Plane p=im.getPlanes()[0];
                        ByteBuffer raw=p.getBuffer().duplicate().order(ByteOrder.LITTLE_ENDIAN);
                        int good=0;
                        for(int i=0;i<64;i++){
                            int off=(r.top+1080)*p.getRowStride()+(r.left+60*i+30)*p.getPixelStride();
                            int word=raw.getShort(raw.position()+off)&65535;
                            if(word==((64+(tops[clip]-64)*i/63)<<6))good++;
                        }
                        log("RAW correct="+good+"/64 stride="+p.getRowStride());
                        seen=true;
                    }
                }
            }
            if(!done||!seen||frames!=12)throw new IllegalStateException("EOS "+done+" "+frames);
            log("HDR_EOS frames="+frames);
        }finally{
            if(codec!=null){try{if(running)codec.stop();}finally{codec.release();}}
            ex.release();
        }
    }
}

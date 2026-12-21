package org.example.tbcodec11;

import android.app.Instrumentation;
import android.graphics.ImageFormat;
import android.graphics.Rect;
import android.media.*;
import android.os.Bundle;
import android.os.SystemClock;
import java.nio.ByteBuffer;
import java.util.*;
import static android.media.MediaCodec.*;

public final class Verify11 extends Instrumentation {
    final StringBuilder report = new StringBuilder();
    final MediaCodecList list = new MediaCodecList(MediaCodecList.REGULAR_CODECS);
    static void require(boolean b, String why) {
        if (!b) throw new AssertionError(why);
    }
    void log(String msg) { report.append(msg).append('\n'); }
    static long pts(int n) { return 1_000_000L + n * 1_000_000L / 30; }
    static int y(int n, int band) { return 32 + n * 12 + band * 40; }
    static MediaFormat format(String codec, int w, int h, int rate, int bits) {
        MediaFormat f = MediaFormat.createVideoFormat("video/" + codec, w, h);
        f.setInteger(MediaFormat.KEY_COLOR_FORMAT, MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420Flexible);
        f.setInteger(MediaFormat.KEY_FRAME_RATE,rate);
        f.setInteger(MediaFormat.KEY_BIT_RATE,bits);
        f.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL,1);
        if ("hevc".equals(codec)) f.setInteger(MediaFormat.KEY_PROFILE,MediaCodecInfo.CodecProfileLevel.HEVCProfileMain);
        return f;
    }
    void limits() {
        int[][] cases = {{8192,4320,30,8000000},{1920,1080,90,8000000},{1920,1080,30,50000000}};
        for (int[] x: cases) {
            MediaFormat f = format("hevc",x[0],x[1],x[2],x[3]);
            String selected = list.findEncoderForFormat(f);
            log("LIMIT " + Arrays.toString(x) + " selected=" + selected);
            require(!"c2.v4l2.hevc.encoder".equals(selected),"out of range");
        }
    }
    static void fill(ByteBuffer b,int w,int h,int n) {
        b.clear();
        byte[] row = new byte[w];
        for(int k=0;k<4;k++) Arrays.fill(row,k*w/4,(k+1)*w/4,(byte)y(n,k));
        for(int j=0;j<h;j++) b.put(row);
        Arrays.fill(row,(byte)128);
        for(int j=0;j<h/2;j++) b.put(row);
    }
    static int pixels(Image image,int w,int h,int n) {
        require(image != null && image.getFormat()==ImageFormat.YUV_420_888,"YUV image");
        Rect r=image.getCropRect();
        require(r.width()==w && r.height()==h,"crop "+r);
        int err=0;
        for(int k=0;k<3;k++) {
            Image.Plane p=image.getPlanes()[k];
            ByteBuffer b=p.getBuffer();
            int sub=k==0?1:2;
            for(int ix=0;ix<16;ix++) for(int iy=0;iy<8;iy++) {
                int x=(r.left+w*(2*ix+1)/32)/sub;
                int yy=(r.top+h*(2*iy+1)/16)/sub;
                int z=255 & b.get(b.position()+yy*p.getRowStride()+x*p.getPixelStride());
                err=Math.max(err,Math.abs(z-(k==0?y(n,ix/4):128)));
            }
        }
        return err;
    }
    static byte[] copy(ByteBuffer b) {
        byte[] a=new byte[b.remaining()];
        b.duplicate().get(a);
        return a;
    }
    static Set<Integer> nalTypes(byte[] b,boolean hevc) {
        Set<Integer> types=new TreeSet<>();
        for(int i=0;i+3<b.length;i++)
            if (b[i]==0 && b[i+1]==0 && b[i+2]==1) types.add(hevc?(b[i+3]>>1)&63:b[i+3]&31);
        return types;
    }
    void pass(String codec,int w,int h,int count) throws Exception {
        boolean hevc=codec.equals("hevc");
        String name="c2.v4l2."+codec;
        ArrayList<byte[]> packets=new ArrayList<>();
        MediaFormat f=format(codec,w,h,30,w>1920?20000000:8000000);
        MediaFormat df=MediaFormat.createVideoFormat("video/"+codec,w,h);
        df.setInteger(MediaFormat.KEY_COLOR_FORMAT,MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420Flexible);
        MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
        for (boolean enc:new boolean[]{true,false}) {
            String selected=enc?list.findEncoderForFormat(f):list.findDecoderForFormat(df);
            log("SELECT "+w+"x"+h+" "+selected);
            require((name+(enc?".encoder":".decoder")).equals(selected),"hardware selection "+selected);
            MediaCodec c=MediaCodec.createByCodecName(selected);
            int fed=0,got=0,maxErr=0,keys=0;
            boolean sent=false,eos=false;
            Set<Integer> csd=new TreeSet<>();
            try {
                require(c.getCodecInfo().isHardwareAccelerated(),"hardware flag");
                c.configure(enc?f:df,null,null,enc?CONFIGURE_FLAG_ENCODE:0);
                c.start();
                long deadline=SystemClock.elapsedRealtime()+12000;
                while(!eos && SystemClock.elapsedRealtime()<deadline) {
                    int i=sent?-1:c.dequeueInputBuffer(10000);
                    if(i>=0){
                        if(fed==count){
                            c.queueInputBuffer(i,0,0,pts(fed),BUFFER_FLAG_END_OF_STREAM);
                            sent=true;
                        } else {
                            ByteBuffer b=c.getInputBuffer(i);
                            if(enc)fill(b,w,h,fed);else b.clear().put(packets.get(fed));
                            c.queueInputBuffer(i,0,b.position(),pts(fed),0);
                            fed++;
                        }
                    }
                    int o=c.dequeueOutputBuffer(info,15000);
                    if(o==INFO_OUTPUT_FORMAT_CHANGED && enc){
                        MediaFormat of=c.getOutputFormat();
                        if(hevc) require(of.getInteger(MediaFormat.KEY_PROFILE)==1,"Main");
                        for(int k=0;k<(hevc?1:2);k++){
                            String key="csd-"+k;
                            byte[] data=copy(of.getByteBuffer(key));
                            csd.addAll(nalTypes(data,hevc));
                            df.setByteBuffer(key,ByteBuffer.wrap(data));
                        }
                        require(csd.containsAll(hevc?Arrays.asList(32,33,34):Arrays.asList(7,8)),"CSD "+csd);
                    }
                    if(o<0)continue;
                    try {
                        if(info.size>0 && (info.flags & BUFFER_FLAG_CODEC_CONFIG)==0) {
                            require(info.presentationTimeUs==pts(got),"PTS "+got+" got="+info.presentationTimeUs);
                            if(enc) {
                                if((info.flags & BUFFER_FLAG_KEY_FRAME)!=0) keys++;
                                packets.add(copy(c.getOutputBuffer(o)));
                            } else {
                                try (Image img=c.getOutputImage(o)){
                                    maxErr=Math.max(maxErr,pixels(img,w,h,got));
                                }
                            }
                            got++;
                        }
                        eos=(info.flags & BUFFER_FLAG_END_OF_STREAM)!=0;
                    } finally { c.releaseOutputBuffer(o,false); }
                }
                c.stop();
            } finally { c.release(); }
            log((enc?"ENC":"DEC")+" frames="+got+" ptsOK=true eos="+eos+(enc?" csd="+csd+" keys="+keys:" sampleCount="+got*384+" maxErr="+maxErr));
            require(fed==count && got==count && sent && eos,"frame count or EOS");
            require(enc ? keys>=1 && !csd.isEmpty() : maxErr<=5,"CSD, key or pixel mismatch");
        }
    }
    @Override public void onCreate(Bundle args){super.onCreate(args);start();}
    @Override public void onStart(){
        int result=0;
        try{
            int uid=android.os.Process.myUid();
            log("APP uidIsApp="+(uid>=10000));
            require(uid>=10000,"not app");
            limits();
            pass("hevc",1920,1080,6);
            pass("avc",1920,1080,6);
            pass("hevc",3840,2160,4);
            pass("avc",3840,2160,4);
            pass("hevc",1920,1080,6);
            result=-1;log("VERIFIED_APP");
        }catch(Throwable e){log(android.util.Log.getStackTraceString(e));}
        Bundle b=new Bundle();b.putString("stream",report.toString());finish(result,b);
    }
}

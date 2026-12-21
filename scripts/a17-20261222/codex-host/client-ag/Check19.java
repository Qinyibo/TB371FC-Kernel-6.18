import android.media.*;
import java.nio.ByteBuffer;
import java.util.*;
public class Check19 {
 static MediaFormat fmt(String mime,int w,int h){
  MediaFormat f=MediaFormat.createVideoFormat(mime,w,h);
  f.setInteger(MediaFormat.KEY_FRAME_RATE,30);
  f.setInteger(MediaFormat.KEY_BIT_RATE,8000000);
  f.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL,1);
  f.setInteger(MediaFormat.KEY_COLOR_FORMAT,MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420Flexible);
  if(mime.endsWith("hevc")) f.setInteger(MediaFormat.KEY_PROFILE,MediaCodecInfo.CodecProfileLevel.HEVCProfileMain);
  return f;
 }
 public static void main(String[] args) throws Exception{
  System.out.println("uid="+android.os.Process.myUid());
  MediaCodecList list=new MediaCodecList(MediaCodecList.REGULAR_CODECS);
  for(String m:new String[]{"video/hevc","video/avc"}){
   for(int w:new int[]{1920,3840}){
    int h=w*9/16;
    MediaFormat f=fmt(m,w,h);
    System.out.println(m+" "+w+"x"+h+" selected="+list.findEncoderForFormat(f));
    for(MediaCodecInfo c:list.getCodecInfos()) if(c.isEncoder() && Arrays.asList(c.getSupportedTypes()).contains(m))
     System.out.println(c.getName()+" HW="+c.isHardwareAccelerated()+" supports="+c.getCapabilitiesForType(m).isFormatSupported(f));
   }
  }
  MediaCodec c=MediaCodec.createByCodecName("c2.v4l2.avc.encoder");
  try{
   c.configure(fmt("video/avc",1920,1080),null,null,MediaCodec.CONFIGURE_FLAG_ENCODE);c.start();
   int n=0,frames=0; boolean eos=false,csd=false,pts=true;
   long last=-1,deadline=android.os.SystemClock.elapsedRealtime()+8000;
   MediaCodec.BufferInfo info=new MediaCodec.BufferInfo();
   while(!eos && android.os.SystemClock.elapsedRealtime()<deadline){
    if(n<=4){
     int i=c.dequeueInputBuffer(10000);
     if(i>=0){
      if(n<4){
       ByteBuffer b=c.getInputBuffer(i);b.clear();
       byte[] line=new byte[1920]; Arrays.fill(line,(byte)(32+n*32));
       for(int y=0;y<1080;y++) b.put(line);
       Arrays.fill(line,(byte)128);for(int y=0;y<540;y++) b.put(line);
       c.queueInputBuffer(i,0,b.position(),n*33333L,0);
      } else c.queueInputBuffer(i,0,0,n*33333L,MediaCodec.BUFFER_FLAG_END_OF_STREAM);
      n++;
     }
    }
    int j=c.dequeueOutputBuffer(info,10000);
    if(j==MediaCodec.INFO_OUTPUT_FORMAT_CHANGED){
     MediaFormat o=c.getOutputFormat();csd=o.containsKey("csd-0")&&o.containsKey("csd-1");
    } else if(j>=0){
     if((info.flags&MediaCodec.BUFFER_FLAG_CODEC_CONFIG)==0 && info.size>0){
      pts&=info.presentationTimeUs>last;last=info.presentationTimeUs;frames++;
     }
     eos=(info.flags&MediaCodec.BUFFER_FLAG_END_OF_STREAM)!=0;
     c.releaseOutputBuffer(j,false);
    }
   }
   System.out.println(c.getName()+" frames="+frames+" monotonicPTS="+pts+" CSD0+1="+csd+" EOS="+eos);
   c.stop();
   if(frames!=4||!pts||!csd||!eos)throw new Exception("AVC incomplete");
  }finally{c.release();}
 }
}

import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaCodecList;
import android.media.MediaFormat;
import java.io.ByteArrayOutputStream;
import java.nio.ByteBuffer;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public class HevcEncProbe {
    static class EncOut {
        byte[] csd;
        List<byte[]> packets = new ArrayList<>();
        List<Long> pts = new ArrayList<>();
        int keyFrames = 0;
        boolean sawEos = false;
    }

    static EncOut runEncode(int w, int h, int frames, int fps, int bitrate) throws Exception {
        MediaFormat fmt = MediaFormat.createVideoFormat("video/hevc", w, h);
        fmt.setInteger(MediaFormat.KEY_COLOR_FORMAT, MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420Flexible);
        fmt.setInteger(MediaFormat.KEY_BIT_RATE, bitrate);
        fmt.setInteger(MediaFormat.KEY_FRAME_RATE, fps);
        fmt.setInteger(MediaFormat.KEY_I_FRAME_INTERVAL, 1);
        fmt.setInteger(MediaFormat.KEY_PROFILE, MediaCodecInfo.CodecProfileLevel.HEVCProfileMain);

        MediaCodecList list = new MediaCodecList(MediaCodecList.REGULAR_CODECS);
        String encName = list.findEncoderForFormat(fmt);
        System.out.println("QUERY " + w + "x" + h + " -> " + encName);
        if (encName == null) throw new RuntimeException("findEncoderForFormat returned null");

        MediaCodec enc = MediaCodec.createByCodecName(encName);
        EncOut out = new EncOut();
        try {
            enc.configure(fmt, null, null, MediaCodec.CONFIGURE_FLAG_ENCODE);
            enc.start();
            MediaCodec.BufferInfo info = new MediaCodec.BufferInfo();
            int inIdxCount = 0;
            boolean inDone = false;
            long deadline = System.currentTimeMillis() + 12000;
            while (!out.sawEos && System.currentTimeMillis() < deadline) {
                if (!inDone) {
                    int ii = enc.dequeueInputBuffer(10000);
                    if (ii >= 0) {
                        if (inIdxCount >= frames) {
                            enc.queueInputBuffer(ii, 0, 0, inIdxCount * 1000000L / fps,
                                    MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                            inDone = true;
                        } else {
                            ByteBuffer ib = enc.getInputBuffer(ii);
                            int ySize = w * h;
                            int uvSize = ySize / 2;
                            int need = ySize + uvSize;
                            if (ib.capacity() < need) {
                                ib.clear();
                                need = ib.capacity();
                            } else {
                                ib.clear();
                            }
                            byte yVal = (byte) (32 + (inIdxCount * 24) % 180);
                            byte[] chunk = new byte[Math.min(need, 65536)];
                            Arrays.fill(chunk, yVal);
                            int rem = need;
                            while (rem > 0) {
                                int n = Math.min(rem, chunk.length);
                                ib.put(chunk, 0, n);
                                rem -= n;
                            }
                            enc.queueInputBuffer(ii, 0, need, inIdxCount * 1000000L / fps, 0);
                            inIdxCount++;
                        }
                    }
                }
                int oi = enc.dequeueOutputBuffer(info, 20000);
                if (oi >= 0) {
                    ByteBuffer ob = enc.getOutputBuffer(oi);
                    if (info.size > 0 && ob != null) {
                        byte[] pkt = new byte[info.size];
                        ob.position(info.offset);
                        ob.limit(info.offset + info.size);
                        ob.get(pkt);
                        if ((info.flags & MediaCodec.BUFFER_FLAG_CODEC_CONFIG) != 0) {
                            out.csd = pkt;
                            System.out.println("  CSD bytes=" + pkt.length + " head=" + hexHead(pkt, 12));
                        } else {
                            out.packets.add(pkt);
                            out.pts.add(info.presentationTimeUs);
                            if ((info.flags & MediaCodec.BUFFER_FLAG_KEY_FRAME) != 0) out.keyFrames++;
                        }
                    }
                    if ((info.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) out.sawEos = true;
                    enc.releaseOutputBuffer(oi, false);
                } else if (oi == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    MediaFormat of = enc.getOutputFormat();
                    ByteBuffer csd0 = of.getByteBuffer("csd-0");
                    if (csd0 != null && out.csd == null) {
                        byte[] c = new byte[csd0.remaining()];
                        csd0.duplicate().get(c);
                        out.csd = c;
                        System.out.println("  OF_CSD0 bytes=" + c.length + " head=" + hexHead(c, 12));
                    }
                    System.out.println("  OUT_FMT=" + of);
                }
            }
        } finally {
            try { enc.stop(); } catch (Throwable ignored) {}
            enc.release();
        }
        System.out.println("  ENC_DONE " + w + "x" + h + " pkts=" + out.packets.size()
                + " keys=" + out.keyFrames + " eos=" + out.sawEos + " pts=" + out.pts);
        return out;
    }

    static int runDecodeRoundTrip(int w, int h, EncOut encOut) throws Exception {
        MediaFormat df = MediaFormat.createVideoFormat("video/hevc", w, h);
        if (encOut.csd != null) df.setByteBuffer("csd-0", ByteBuffer.wrap(encOut.csd));
        MediaCodec dec = MediaCodec.createByCodecName("c2.v4l2.hevc.decoder");
        int outFrames = 0;
        boolean eos = false;
        try {
            dec.configure(df, null, null, 0);
            dec.start();
            MediaCodec.BufferInfo info = new MediaCodec.BufferInfo();
            int idx = 0;
            boolean inDone = false;
            long deadline = System.currentTimeMillis() + 10000;
            while (!eos && System.currentTimeMillis() < deadline) {
                if (!inDone) {
                    int ii = dec.dequeueInputBuffer(10000);
                    if (ii >= 0) {
                        if (idx >= encOut.packets.size()) {
                            dec.queueInputBuffer(ii, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                            inDone = true;
                        } else {
                            byte[] p = encOut.packets.get(idx);
                            ByteBuffer ib = dec.getInputBuffer(ii);
                            ib.clear();
                            ib.put(p);
                            dec.queueInputBuffer(ii, 0, p.length, encOut.pts.get(idx), 0);
                            idx++;
                        }
                    }
                }
                int oi = dec.dequeueOutputBuffer(info, 20000);
                if (oi >= 0) {
                    if (info.size > 0) outFrames++;
                    if ((info.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) eos = true;
                    dec.releaseOutputBuffer(oi, false);
                }
            }
        } finally {
            try { dec.stop(); } catch (Throwable ignored) {}
            dec.release();
        }
        System.out.println("  DEC_ROUNDTRIP " + w + "x" + h + " decoded=" + outFrames + " eos=" + eos);
        return outFrames;
    }

    static String hexHead(byte[] b, int max) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < Math.min(b.length, max); i++) {
            sb.append(String.format("%02x", b[i] & 0xff));
        }
        return sb.toString();
    }

    public static void main(String[] args) {
        int rc = 0;
        try {
            // Stress 3 rounds of 1080p encode + decode (#19 + #20)
            for (int r = 1; r <= 2; r++) {
                System.out.println("=== ROUND " + r + " 1080p ===");
                EncOut e1080 = runEncode(1920, 1080, 6, 30, 8_000_000);
                int dec1080 = runDecodeRoundTrip(1920, 1080, e1080);
                if (e1080.packets.isEmpty() || !e1080.sawEos || e1080.csd == null || dec1080 == 0) {
                    rc = 1;
                }
            }
            System.out.println("=== 2160p ===");
            EncOut e2160 = runEncode(3840, 2160, 4, 30, 20_000_000);
            int dec2160 = runDecodeRoundTrip(3840, 2160, e2160);
            if (e2160.packets.isEmpty() || !e2160.sawEos || e2160.csd == null || dec2160 == 0) {
                rc = 2;
            }
            System.out.println("HEVC_ENC_PROBE_RC=" + rc);
        } catch (Throwable t) {
            t.printStackTrace(System.out);
            rc = 3;
        }
        System.exit(rc);
    }
}

import android.graphics.ImageFormat;
import android.media.ImageReader;
import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaCodecList;
import android.media.MediaFormat;
import java.io.FileInputStream;
import java.nio.ByteBuffer;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * Silent CLI probe (via app_process) that checks:
 * 1) c2.v4l2.hevc.decoder advertised HDR10+ profile (HEVCProfileMain10HDR10Plus = 8192)
 * 2) Optionally decodes an Annex-B HEVC file silently (ByteBuffer mode) and prints
 *    per-frame KEY_HDR10_PLUS_INFO length + hex prefix for exact ST 2094-40 verification.
 */
public class Hdr10pProbe {
    static List<byte[]> splitAnnexB(byte[] data) {
        List<int[]> starts = new ArrayList<>();
        int i = 0;
        while (i + 3 < data.length) {
            if (data[i] == 0 && data[i + 1] == 0 && data[i + 2] == 1) {
                starts.add(new int[]{i, 3});
                i += 3;
            } else if (i + 4 < data.length && data[i] == 0 && data[i + 1] == 0
                    && data[i + 2] == 0 && data[i + 3] == 1) {
                starts.add(new int[]{i, 4});
                i += 4;
            } else {
                i++;
            }
        }
        List<byte[]> nals = new ArrayList<>();
        for (int k = 0; k < starts.size(); k++) {
            int s = starts.get(k)[0];
            int e = (k + 1 < starts.size()) ? starts.get(k + 1)[0] : data.length;
            nals.add(Arrays.copyOfRange(data, s, e));
        }
        return nals;
    }

    static String toHex(ByteBuffer bb, int maxLen) {
        StringBuilder sb = new StringBuilder();
        int lim = Math.min(bb.remaining(), maxLen);
        int pos = bb.position();
        for (int i = 0; i < lim; i++) {
            sb.append(String.format("%02x", bb.get(pos + i) & 0xff));
        }
        return sb.toString();
    }

    public static void main(String[] args) throws Exception {
        MediaCodecList list = new MediaCodecList(MediaCodecList.ALL_CODECS);
        for (MediaCodecInfo info : list.getCodecInfos()) {
            if (info.isEncoder()) continue;
            if (!info.getName().contains("hevc")) continue;
            MediaCodecInfo.CodecCapabilities caps = info.getCapabilitiesForType("video/hevc");
            StringBuilder pls = new StringBuilder();
            for (MediaCodecInfo.CodecProfileLevel pl : caps.profileLevels) {
                pls.append(pl.profile).append("/").append(pl.level).append(",");
            }
            System.out.println("CODEC=" + info.getName() + " profiles=" + pls);
        }
        if (args.length < 3) return;
        String path = args[0];
        int width = Integer.parseInt(args[1]);
        int height = Integer.parseInt(args[2]);
        byte[] raw;
        try (FileInputStream fis = new FileInputStream(path)) {
            raw = fis.readAllBytes();
        }
        List<byte[]> nals = splitAnnexB(raw);
        // Group NALs into access units (split on first VCL NAL with type < 32 after seeing a VCL)
        List<byte[]> aus = new ArrayList<>();
        List<byte[]> cur = new ArrayList<>();
        List<byte[]> csd = new ArrayList<>();
        boolean curHasVcl = false;
        for (byte[] nal : nals) {
            int off = (nal[2] == 1) ? 3 : 4;
            int nalType = (nal[off] >> 1) & 0x3f;
            if ((nalType == 32 || nalType == 33 || nalType == 34) && csd.size() < 3) {
                csd.add(nal);
            }
            if ((nalType == 35 || nalType < 32) && curHasVcl) {
                int sz = 0;
                for (byte[] x : cur) sz += x.length;
                byte[] au = new byte[sz];
                int p = 0;
                for (byte[] x : cur) { System.arraycopy(x, 0, au, p, x.length); p += x.length; }
                aus.add(au);
                cur.clear();
                curHasVcl = false;
            }
            cur.add(nal);
            if (nalType < 32) curHasVcl = true;
        }
        if (!cur.isEmpty()) {
            int sz = 0;
            for (byte[] x : cur) sz += x.length;
            byte[] au = new byte[sz];
            int p = 0;
            for (byte[] x : cur) { System.arraycopy(x, 0, au, p, x.length); p += x.length; }
            aus.add(au);
        }
        System.out.println("ACCESS_UNITS=" + aus.size() + " CSD_NALS=" + csd.size());

        MediaFormat fmt = MediaFormat.createVideoFormat("video/hevc", width, height);
        int csdSz = 0;
        for (byte[] x : csd) csdSz += x.length;
        byte[] csdBuf = new byte[csdSz];
        int cp = 0;
        for (byte[] x : csd) { System.arraycopy(x, 0, csdBuf, cp, x.length); cp += x.length; }
        fmt.setByteBuffer("csd-0", ByteBuffer.wrap(csdBuf));

        ImageReader ir = ImageReader.newInstance(width, height, ImageFormat.YCBCR_P010, 4);
        MediaCodec dec = MediaCodec.createByCodecName("c2.v4l2.hevc.decoder");
        dec.configure(fmt, ir.getSurface(), null, 0);
        dec.start();

        MediaCodec.BufferInfo bi = new MediaCodec.BufferInfo();
        int inIdx = 0;
        boolean eosQueued = false;
        int outCount = 0;
        long deadline = System.currentTimeMillis() + 10000;
        while (System.currentTimeMillis() < deadline) {
            if (!eosQueued) {
                int ii = dec.dequeueInputBuffer(10000);
                if (ii >= 0) {
                    ByteBuffer ib = dec.getInputBuffer(ii);
                    if (inIdx < aus.size()) {
                        byte[] au = aus.get(inIdx);
                        ib.clear();
                        ib.put(au);
                        dec.queueInputBuffer(ii, 0, au.length, inIdx * 33333L, 0);
                        inIdx++;
                    } else {
                        dec.queueInputBuffer(ii, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                        eosQueued = true;
                    }
                }
            }
            int oi = dec.dequeueOutputBuffer(bi, 10000);
            if (oi == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                MediaFormat of = dec.getOutputFormat();
                ByteBuffer h10p = of.getByteBuffer(MediaFormat.KEY_HDR10_PLUS_INFO);
                System.out.println("FMT_CHANGED w=" + of.getInteger(MediaFormat.KEY_WIDTH)
                        + " h=" + of.getInteger(MediaFormat.KEY_HEIGHT)
                        + " h10p=" + (h10p == null ? "null" : (h10p.remaining() + ":" + toHex(h10p, 48))));
            } else if (oi >= 0) {
                MediaFormat of = dec.getOutputFormat(oi);
                ByteBuffer h10p = of.getByteBuffer(MediaFormat.KEY_HDR10_PLUS_INFO);
                System.out.println("FRAME=" + outCount + " pts=" + bi.presentationTimeUs
                        + " flags=" + bi.flags
                        + " h10p=" + (h10p == null ? "null" : (h10p.remaining() + ":" + toHex(h10p, 128))));
                outCount++;
                dec.releaseOutputBuffer(oi, false);
                if ((bi.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) break;
            }
        }
        dec.stop();
        dec.release();
        ir.close();
        System.out.println("DONE_FRAMES=" + outCount);
    }
}

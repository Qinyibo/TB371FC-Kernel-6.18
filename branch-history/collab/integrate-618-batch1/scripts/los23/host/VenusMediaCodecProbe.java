import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaCodecList;
import android.media.MediaFormat;
import android.os.SystemClock;
import android.graphics.SurfaceTexture;
import android.view.Surface;

import java.io.DataInputStream;
import java.io.FileInputStream;
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.util.Arrays;
import java.util.List;

public final class VenusMediaCodecProbe {
    private static final String AVC = "video/avc";
    private static final String HEVC = "video/hevc";

    public static void main(String[] args) {
        try {
            run(args);
        } catch (Exception error) {
            error.printStackTrace(System.err);
            System.exit(1);
        }
    }

    private static void run(String[] args) throws Exception {
        if (args.length == 6 && (args[1].equals("--elementary")
                || args[1].equals("--elementary-software"))) {
            String prefix = args[2];
            String mime = prefix.endsWith(".hevc") ? HEVC : AVC;
            if (!prefix.endsWith(".hevc") && !prefix.endsWith(".h264")) {
                throw new IllegalArgumentException("Expected an Annex B .h264 or .hevc file");
            }
            String component = args[0];
            if (component.equals("--default")) {
                MediaCodec selected = MediaCodec.createDecoderByType(mime);
                try {
                    component = selected.getName();
                    System.out.printf("Default decoder for %s: %s%n", mime, component);
                } finally {
                    selected.release();
                }
            }
            requireComponent(component, mime, args[1].equals("--elementary"));
            int width = Integer.parseInt(args[3]);
            int height = Integer.parseInt(args[4]);
            int frames = Integer.parseInt(args[5]);
            if (width <= 0 || height <= 0 || frames <= 0) {
                throw new IllegalArgumentException("Invalid dimensions or frame count");
            }
            decodeSurface(component, prefix, Paths.get(prefix + ".info"), mime, false,
                    width, height, frames);
            return;
        }
        if (args.length < 1 || args.length > 5) {
            throw new IllegalArgumentException(
                    "usage: codec [fixture-directory [--inline-csd] [--surface] [--hevc]]"
                    + " or codec|--default [--elementary|--elementary-software] file width height frames");
        }
        boolean inlineCsd = false;
        boolean surfaceOutput = false;
        String mime = AVC;
        for (int i = 2; i < args.length; i++) {
            switch (args[i]) {
                case "--inline-csd": inlineCsd = true; break;
                case "--surface": surfaceOutput = true; break;
                case "--hevc": mime = HEVC; break;
                default: throw new IllegalArgumentException("Unknown option " + args[i]);
            }
        }
        String component = args[0];
        requireComponent(component, mime, true);
        if (args.length == 1) return;
        String prefix = args[1] + (mime.equals(HEVC) ? "/bbb_hevc_176x144_176kbps_60fps"
                : "/bbb_avc_176x144_300kbps_60fps");
        String input = prefix + (mime.equals(HEVC) ? ".hevc" : ".h264");
        Path metadata = Paths.get(prefix + ".info");
        if (surfaceOutput) {
            decodeSurface(component, input, metadata, mime, inlineCsd, 176, 144, 60);
        } else {
            decode(component, input, metadata, mime, inlineCsd, 176, 144, 60, null);
        }
    }

    private static void requireComponent(String component, String mime, boolean hardware) {
        MediaCodecInfo selected = null;
        for (MediaCodecInfo info : new MediaCodecList(MediaCodecList.ALL_CODECS).getCodecInfos()) {
            if (!info.isEncoder() && Arrays.asList(info.getSupportedTypes()).contains(mime)) {
                System.out.printf("%s %s hardware=%b software=%b%n",
                        mime, info.getName(), info.isHardwareAccelerated(), info.isSoftwareOnly());
                if (info.getName().equals(component)) selected = info;
            }
        }
        if (selected == null) throw new IllegalStateException(mime + " component absent: " + component);
        if (hardware && (!selected.isHardwareAccelerated() || selected.isSoftwareOnly())) {
            throw new IllegalStateException("Component is not advertised as hardware: " + component);
        }
        if (!hardware && (!selected.isSoftwareOnly() || selected.isHardwareAccelerated())) {
            throw new IllegalStateException("Component is not advertised as software: " + component);
        }
    }

    private static void decodeSurface(String component, String input, Path metadata, String mime,
            boolean inlineCsd, int width, int height, int expectedFrames) throws Exception {
        SurfaceTexture texture = new SurfaceTexture(false);
        try {
            Surface surface = new Surface(texture);
            try {
                decode(component, input, metadata, mime, inlineCsd, width, height, expectedFrames,
                        surface);
            } finally {
                surface.release();
            }
        } finally {
            texture.release();
        }
    }

    private static void decode(String component, String inputPath, Path metadata, String mime,
            boolean inlineCsd, int width, int height, int expectedFrames, Surface surface)
            throws Exception {
        List<String> samples = Files.readAllLines(metadata);
        System.out.printf("Creating %s resolution=%dx%d%n", component, width, height);
        MediaCodec codec = MediaCodec.createByCodecName(component);
        try (DataInputStream stream = new DataInputStream(
                new FileInputStream(inputPath))) {
            codec.configure(MediaFormat.createVideoFormat(mime, width, height), surface, null, 0);
            codec.start();
            MediaCodec.BufferInfo output = new MediaCodec.BufferInfo();
            long deadline = SystemClock.elapsedRealtime() + (width > 176 ? 60000 : 15000);
            int next = 0;
            int frames = 0;
            boolean inputDone = false;
            while (SystemClock.elapsedRealtime() < deadline) {
                int index = inputDone ? -1 : codec.dequeueInputBuffer(5000);
                if (index >= 0 && next == samples.size()) {
                    if (stream.read() != -1) throw new IllegalStateException("Unexpected trailing input");
                    codec.queueInputBuffer(index, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                    inputDone = true;
                } else if (index >= 0) {
                    ByteBuffer input = codec.getInputBuffer(index);
                    int flags;
                    long timestamp;
                    do {
                        String[] fields = samples.get(next++).trim().split("\\s+");
                        int size = Integer.parseInt(fields[0]);
                        flags = (Integer.parseInt(fields[1]) & 128) != 0
                                ? MediaCodec.BUFFER_FLAG_CODEC_CONFIG : 0;
                        timestamp = Long.parseLong(fields[2]);
                        if (size <= 0 || size > input.remaining()) {
                            throw new IllegalStateException("Invalid access unit size " + size);
                        }
                        byte[] packet = new byte[size];
                        stream.readFully(packet);
                        input.put(packet);
                    } while (inlineCsd && flags != 0 && next < samples.size());
                    codec.queueInputBuffer(index, 0, input.position(), timestamp, flags);
                }
                int outputIndex = codec.dequeueOutputBuffer(output, 5000);
                if (outputIndex == MediaCodec.INFO_OUTPUT_FORMAT_CHANGED) {
                    System.out.println("Output format " + codec.getOutputFormat());
                }
                if (outputIndex < 0) continue;
                if (output.size > 0 && (output.flags & MediaCodec.BUFFER_FLAG_CODEC_CONFIG) == 0) {
                    frames++;
                }
                codec.releaseOutputBuffer(outputIndex, false);
                if ((output.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) {
                    if (!inputDone || frames != expectedFrames) {
                        throw new IllegalStateException("Unexpected EOS, frames=" + frames);
                    }
                    System.out.printf("PASS component=%s decoded_frames=%d eos=true%n",
                            codec.getName(), frames);
                    return;
                }
            }
            throw new IllegalStateException("Decode timed out, frames=" + frames
                    + ", inputRows=" + next + "/" + samples.size() + ", inputEos=" + inputDone);
        } finally {
            codec.release();
        }
    }
}

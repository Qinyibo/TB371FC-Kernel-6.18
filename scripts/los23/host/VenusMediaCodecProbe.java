import android.graphics.ImageFormat;
import android.graphics.Rect;
import android.hardware.HardwareBuffer;
import android.media.Image;
import android.media.ImageReader;
import android.media.MediaCodec;
import android.media.MediaCodecInfo;
import android.media.MediaCodecList;
import android.media.MediaExtractor;
import android.media.MediaFormat;
import android.os.SystemClock;
import android.graphics.SurfaceTexture;
import android.view.Surface;

import java.io.BufferedOutputStream;
import java.io.DataInputStream;
import java.io.FileInputStream;
import java.nio.ByteBuffer;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.security.MessageDigest;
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
        if ((args.length == 8 || args.length == 9) && (args[1].equals("--image-buffer")
                || args[1].equals("--hash-buffer")
                || args[1].equals("--image-surface") || args[1].equals("--image-software")
                || args[1].equals("--image-software-surface"))) {
            String mime = annexBMime(args[2]);
            requireComponent(args[0], mime, !args[1].startsWith("--image-software"));
            int width = Integer.parseInt(args[3]);
            int height = Integer.parseInt(args[4]);
            int frames = Integer.parseInt(args[5]);
            int captureFrames = Integer.parseInt(args[7]);
            if (width <= 0 || height <= 0 || frames <= 0 || captureFrames <= 0
                    || captureFrames > frames || ((width | height) & 1) != 0) {
                throw new IllegalArgumentException("Invalid YUV420 capture dimensions or frame count");
            }
            MediaFormat format = args.length == 9
                    ? containerFormat(args[8], mime)
                    : MediaFormat.createVideoFormat(mime, width, height);
            try (ImageReader reader = args[1].endsWith("-surface")
                        ? ImageReader.newInstance(width, height, ImageFormat.YUV_420_888, 2) : null;
                    BufferedOutputStream pixels = new BufferedOutputStream(
                            Files.newOutputStream(Paths.get(args[6])))) {
                decode(args[0], args[2], Paths.get(args[2] + ".info"), format, false,
                        width, height, frames, reader == null ? null : reader.getSurface(),
                        reader, pixels, captureFrames, args[1].equals("--hash-buffer"));
            }
            return;
        }
        if (args.length == 6 && (args[1].equals("--elementary")
                || args[1].equals("--elementary-software"))) {
            String prefix = args[2];
            String mime = annexBMime(prefix);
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
                    + " or codec|--default [--elementary|--elementary-software] file width height frames"
                    + " or codec --image-{buffer,surface,software,software-surface}"
                    + " file width height frames output.i420 capture_frames [container-with-csd]");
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
            decode(component, input, metadata, MediaFormat.createVideoFormat(mime, 176, 144),
                    inlineCsd, 176, 144, 60, null, null, null, 0, false);
        }
    }

    private static MediaFormat containerFormat(String filename, String mime) throws Exception {
        MediaExtractor extractor = new MediaExtractor();
        try {
            extractor.setDataSource(filename);
            for (int track = 0; track < extractor.getTrackCount(); track++) {
                MediaFormat format = extractor.getTrackFormat(track);
                if (mime.equals(format.getString(MediaFormat.KEY_MIME))) return format;
            }
        } finally {
            extractor.release();
        }
        throw new IllegalArgumentException("Container has no " + mime + " video track");
    }

    private static String annexBMime(String file) {
        if (file.endsWith(".hevc")) return HEVC;
        if (file.endsWith(".h264")) return AVC;
        throw new IllegalArgumentException("Expected an Annex B .h264 or .hevc file");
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
                decode(component, input, metadata, MediaFormat.createVideoFormat(mime, width, height),
                        inlineCsd, width, height, expectedFrames, surface, null, null, 0, false);
            } finally {
                surface.release();
            }
        } finally {
            texture.release();
        }
    }

    private static void decode(String component, String inputPath, Path metadata, MediaFormat format,
            boolean inlineCsd, int width, int height, int expectedFrames, Surface surface, ImageReader reader, BufferedOutputStream pixels,
            int captureFrames, boolean hashFrames) throws Exception {
        List<String> samples = Files.readAllLines(metadata);
        System.out.printf("Creating %s resolution=%dx%d%n", component, width, height);
        MediaCodec codec = MediaCodec.createByCodecName(component);
        try (DataInputStream stream = new DataInputStream(
                new FileInputStream(inputPath))) {
            if (pixels != null && surface == null) {
                format.setInteger(MediaFormat.KEY_COLOR_FORMAT,
                        MediaCodecInfo.CodecCapabilities.COLOR_FormatYUV420Flexible);
            }
            codec.configure(format, surface, null, 0);
            byte[] row = pixels == null ? null : new byte[width];
            MessageDigest hash = hashFrames ? MessageDigest.getInstance("SHA-256") : null;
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
                boolean frame = output.size > 0
                        && (output.flags & MediaCodec.BUFFER_FLAG_CODEC_CONFIG) == 0;
                if (frame && frames < captureFrames) {
                    if (reader != null) {
                        long timestamp = output.presentationTimeUs * 1000;
                        codec.releaseOutputBuffer(outputIndex, timestamp);
                        try (Image image = awaitImage(reader)) {
                            if (image.getTimestamp() != timestamp) {
                                throw new IllegalStateException("Surface image timestamp mismatch");
                            }
                            try (HardwareBuffer buffer = image.getHardwareBuffer()) {
                                if (buffer != null) {
                                    System.out.printf("BUFFER %d id=%d format=%d%n", frames,
                                            buffer.getId(), buffer.getFormat());
                                }
                            }
                            writeImage(image, pixels, hash, row, width, height, frames == 0);
                        }
                    } else {
                        try (Image image = codec.getOutputImage(outputIndex)) {
                            writeImage(image, pixels, hash, row, width, height, frames == 0);
                        } finally {
                            codec.releaseOutputBuffer(outputIndex, false);
                        }
                    }
                    if (hash != null) {
                        outputHash(pixels, hash);
                    }
                    System.out.printf("FRAME %d %d%n", frames, output.presentationTimeUs);
                } else {
                    codec.releaseOutputBuffer(outputIndex, false);
                }
                if (frame) frames++;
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

    private static Image awaitImage(ImageReader reader) {
        long deadline = SystemClock.elapsedRealtime() + 3000;
        do {
            Image image = reader.acquireNextImage();
            if (image != null) return image;
            SystemClock.sleep(2);
        } while (SystemClock.elapsedRealtime() < deadline);
        throw new IllegalStateException("Timed out waiting for the rendered Surface image");
    }

    private static void outputHash(BufferedOutputStream out, MessageDigest hash) throws java.io.IOException {
        for (byte b : hash.digest()) {
            out.write(Character.forDigit((b >>> 4) & 15, 16));
            out.write(Character.forDigit(b & 15, 16));
        }
        out.write('\n');
    }

    private static void writeImage(Image image, BufferedOutputStream output, MessageDigest hash,
            byte[] row,
            int width, int height, boolean describe) throws Exception {
        if (image == null || image.getFormat() != ImageFormat.YUV_420_888) {
            throw new IllegalStateException("Decoder did not supply a flexible YUV420 Image");
        }
        Rect crop = image.getCropRect();
        if (crop.width() < width || crop.height() < height || ((crop.left | crop.top) & 1) != 0) {
            throw new IllegalStateException("Unexpected YUV image crop " + crop);
        }
        Image.Plane[] planes = image.getPlanes();
        if (planes.length != 3) {
            throw new IllegalStateException("Expected three YUV image planes");
        }
        for (int index = 0; index < planes.length; index++) {
            int shift = index == 0 ? 0 : 1;
            int columns = width >> shift;
            int rows = height >> shift;
            Image.Plane plane = planes[index];
            ByteBuffer data = plane.getBuffer();
            int pixelStride = plane.getPixelStride();
            int rowStride = plane.getRowStride();
            if (describe) {
                System.out.printf("PLANE %d crop=%s rowStride=%d pixelStride=%d remaining=%d%n",
                        index, crop, rowStride, pixelStride, data.remaining());
            }
            // The input fixture supplies the visible size. A Surface crop can include
            // the bottom padding of a coded frame (e.g. 2176 rows for 2160p).
            int offset = data.position() + (crop.top >> shift) * rowStride
                    + (crop.left >> shift) * pixelStride;
            for (int y = 0; y < rows; y++, offset += rowStride) {
                if (pixelStride == 1) {
                    data.position(offset);
                    data.get(row, 0, columns);
                } else if (index != 0 && pixelStride == 2) {
                    // Each chroma plane ends at its own last sample, not the next UV pair.
                    data.position(offset);
                    data.get(row, 0, 2 * columns - 1);
                    for (int x = 1; x < columns; x++) row[x] = row[x * 2];
                } else {
                    for (int x = 0; x < columns; x++) row[x] = data.get(offset + x * pixelStride);
                }
                if (hash == null) output.write(row, 0, columns);
                else hash.update(row, 0, columns);
            }
        }
    }
}

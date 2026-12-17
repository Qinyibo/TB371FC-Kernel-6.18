// SPDX-License-Identifier: Apache-2.0
import android.graphics.ImageFormat;
import android.media.Image;
import android.media.ImageReader;
import android.media.MediaCodec;
import android.media.MediaExtractor;
import android.media.MediaFormat;
import android.os.SystemClock;

import java.nio.ByteBuffer;
import java.util.concurrent.Semaphore;
import java.util.concurrent.TimeUnit;
import android.os.Handler;
import android.os.HandlerThread;

public final class VenusSeek {
    static final String NAME = "c2.v4l2.hevc.decoder";
    static final int W = 3840, H = 2160;

    static void require(boolean condition, String message) {
        if (!condition) throw new IllegalStateException(message);
    }

    static void play(MediaCodec codec, MediaExtractor ex, ImageReader reader,
                     Semaphore signal, int start) throws Exception {
        int sent = start, received = start;
        long[] pts = new long[240];
        boolean eos = false;
        long begin = SystemClock.elapsedRealtime();
        MediaCodec.BufferInfo info = new MediaCodec.BufferInfo();
        while (SystemClock.elapsedRealtime() - begin < 60000) {
            int in = eos ? -1 : codec.dequeueInputBuffer(3000);
            if (in >= 0) {
                int size = ex.readSampleData(codec.getInputBuffer(in), 0);
                if (size < 0) {
                    require(sent == 240, "unexpected input length " + sent);
                    codec.queueInputBuffer(in, 0, 0, 0, MediaCodec.BUFFER_FLAG_END_OF_STREAM);
                    eos = true;
                } else {
                    long t = ex.getSampleTime();
                    require(sent < 240 && size > 0 && Math.abs(t - Math.round(sent * 1e6 / 30)) <= 1,
                            "bad fixture " + sent + " " + t);
                    pts[sent++] = t;
                    codec.queueInputBuffer(in, 0, size, t, 0);
                    ex.advance();
                }
            }
            int out = codec.dequeueOutputBuffer(info, 3000);
            if (out < 0) continue;
            boolean frame = info.size > 0 && (info.flags & MediaCodec.BUFFER_FLAG_CODEC_CONFIG) == 0;
            if (frame) {
                require(received < sent && info.presentationTimeUs == pts[received],
                        "stale or reordered " + received + " " + info.presentationTimeUs);
                long ns = pts[received] * 1000;
                codec.releaseOutputBuffer(out, ns);
                require(signal.tryAcquire(3, TimeUnit.SECONDS), "no image " + received);
                try (Image image = reader.acquireNextImage()) {
                    require(image != null && image.getTimestamp() == ns, "wrong image " + received);
                    require(image.getCropRect().width() == W && image.getCropRect().height() == H,
                            "bad crop " + image.getCropRect());
                    ByteBuffer y = image.getPlanes()[0].getBuffer();
                    require(y.hasRemaining(), "empty frame");
                    System.out.println("IMAGE " + received + " " + pts[received] + " " + (y.get(0) & 255));
                }
                received++;
            } else {
                codec.releaseOutputBuffer(out, false);
            }
            if ((info.flags & MediaCodec.BUFFER_FLAG_END_OF_STREAM) != 0) {
                require(eos && received == 240 && signal.availablePermits() == 0,
                        "unexpected EOS " + received);
                System.out.println("EOS " + (received - start) + " frames in "
                        + (SystemClock.elapsedRealtime() - begin) + " ms");
                return;
            }
        }
        throw new IllegalStateException("timeout sent=" + sent + " received=" + received);
    }

    static void run(String path, Handler handler, boolean seek, boolean explicitStop) throws Exception {
        MediaExtractor ex = new MediaExtractor();
        try (ImageReader reader = ImageReader.newInstance(W, H, ImageFormat.YUV_420_888, 4)) {
            Semaphore frames = new Semaphore(0);
            reader.setOnImageAvailableListener(r -> frames.release(), handler);
            ex.setDataSource(path);
            require(ex.getTrackCount() == 1, "expected single track");
            ex.selectTrack(0);
            MediaFormat fmt = ex.getTrackFormat(0);
            require("video/hevc".equals(fmt.getString(MediaFormat.KEY_MIME)), "wrong track");
            MediaCodec codec = MediaCodec.createByCodecName(NAME);
            try {
                require(codec.getCodecInfo().isHardwareAccelerated() &&
                        !codec.getCodecInfo().isSoftwareOnly() && codec.getName().equals(NAME), "not Venus");
                System.out.println("OPEN " + codec.getName());
                codec.configure(fmt, reader.getSurface(), null, 0);
                codec.start();
                play(codec, ex, reader, frames, 0);
                if (seek) {
                    codec.flush(); // Synchronous MediaCodec resumes on dequeueInputBuffer.
                    ex.seekTo(4100000, MediaExtractor.SEEK_TO_PREVIOUS_SYNC);
                    require(ex.getSampleTime() == 4000000, "wrong IDR");
                    play(codec, ex, reader, frames, 120);
                }
                if (explicitStop) codec.stop();
            } finally {
                codec.release();
            }
        } finally {
            ex.release();
        }
    }

    public static void main(String[] args) throws Exception {
        HandlerThread t = new HandlerThread("image-ready");
        t.start();
        try {
            Handler handler = new Handler(t.getLooper());
            if (args.length == 2 && args[1].equals("--cycle")) {
                for (int cycle = 1; cycle <= 10; ++cycle) {
                    run(args[0], handler, false, true);
                    System.out.println("STOP " + cycle);
                }
                System.out.println("PASS 10 explicit stops");
            } else {
                require(args.length == 1, "expected clip [--cycle]");
                run(args[0], handler, true, false);
                run(args[0], handler, false, false);
                System.out.println("PASS Surface 240 seek 120 reopen 240");
            }
        } finally {
            t.quitSafely();
            t.join();
        }
    }
}

import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioTrack;
import android.media.audiofx.AudioEffect;
import java.lang.reflect.Constructor;
import java.util.UUID;

public class JdspStreamProbe {
    static final UUID TYPE_JDSP = UUID.fromString("f98765f4-c321-5de6-9a45-123459495ab2");
    static final UUID UUID_JDSP = UUID.fromString("f27317f4-c984-4de6-9a90-545759495bf2");

    public static void main(String[] args) throws Exception {
        int sr = 48000;
        int minBuf = AudioTrack.getMinBufferSize(sr, AudioFormat.CHANNEL_OUT_STEREO, AudioFormat.ENCODING_PCM_16BIT);
        AudioAttributes attrs = new AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_MEDIA)
                .setContentType(AudioAttributes.CONTENT_TYPE_MUSIC)
                .build();
        AudioFormat fmt = new AudioFormat.Builder()
                .setSampleRate(sr)
                .setChannelMask(AudioFormat.CHANNEL_OUT_STEREO)
                .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                .build();
        AudioTrack tr = new AudioTrack(attrs, fmt, minBuf * 2, AudioTrack.MODE_STREAM, AudioManager.AUDIO_SESSION_ID_GENERATE);
        int sid = tr.getAudioSessionId();
        System.out.println("TRACK_SESSION=" + sid);
        // Attach JamesDSP on this music track session (strictly silent all-zero samples!)
        Constructor<AudioEffect> ctor = AudioEffect.class.getDeclaredConstructor(UUID.class, UUID.class, int.class, int.class);
        AudioEffect fx = ctor.newInstance(TYPE_JDSP, UUID_JDSP, 0, sid);
        System.out.println("JDSP_ATTACHED id=" + fx.getId() + " enRc=" + fx.setEnabled(true));
        tr.setVolume(0.0f);
        byte[] zeros = new byte[minBuf];
        tr.play();
        for (int i = 0; i < 6; i++) {
            tr.write(zeros, 0, zeros.length);
        }
        Thread.sleep(600);
        // Signal readiness for dumpsys inspection via stdout or stay alive briefly
        System.out.println("SILENT_FRAMES_WRITTEN=6");
        Thread.sleep(1500);
        int disRc = fx.setEnabled(false);
        fx.release();
        tr.stop();
        tr.release();
        System.out.println("JDSP_STREAM_PROBE_PASS disRc=" + disRc);
    }
}

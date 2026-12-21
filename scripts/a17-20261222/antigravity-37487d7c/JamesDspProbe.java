import android.media.audiofx.AudioEffect;
import java.lang.reflect.Constructor;
import java.lang.reflect.Method;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.util.UUID;

public class JamesDspProbe {
    static final UUID EFFECT_TYPE_CUSTOM = UUID.fromString("f98765f4-c321-5de6-9a45-123459495ab2");
    static final UUID EFFECT_JAMESDSP    = UUID.fromString("f27317f4-c984-4de6-9a90-545759495bf2");

    static int getParamInt(AudioEffect fx, Method getParameter, int param) throws Exception {
        byte[] p = ByteBuffer.allocate(4).order(ByteOrder.LITTLE_ENDIAN).putInt(param).array();
        byte[] v = new byte[4];
        int rc = (Integer) getParameter.invoke(fx, p, v);
        int val = ByteBuffer.wrap(v).order(ByteOrder.LITTLE_ENDIAN).getInt();
        System.out.println("GET_PARAM " + param + " rc=" + rc + " val=" + val);
        return val;
    }

    static int setParamShort(AudioEffect fx, Method setParameter, int param, short value) throws Exception {
        byte[] p = ByteBuffer.allocate(4).order(ByteOrder.LITTLE_ENDIAN).putInt(param).array();
        byte[] v = ByteBuffer.allocate(2).order(ByteOrder.LITTLE_ENDIAN).putShort(value).array();
        int rc = (Integer) setParameter.invoke(fx, p, v);
        System.out.println("SET_PARAM_SHORT " + param + "=" + value + " rc=" + rc);
        return rc;
    }

    public static void main(String[] args) throws Exception {
        AudioEffect.Descriptor[] ds = AudioEffect.queryEffects();
        boolean found = false;
        if (ds != null) {
            for (AudioEffect.Descriptor d : ds) {
                if (EFFECT_JAMESDSP.equals(d.uuid)) {
                    System.out.println("FOUND name=" + d.name + " type=" + d.type
                            + " uuid=" + d.uuid + " impl=" + d.implementor + " mode=" + d.connectMode);
                    found = true;
                }
            }
        }
        if (!found) {
            System.out.println("JAMESDSP_NOT_FOUND");
            System.exit(2);
        }
        Constructor<AudioEffect> ctor = AudioEffect.class.getConstructor(
                UUID.class, UUID.class, Integer.TYPE, Integer.TYPE);
        AudioEffect fx = ctor.newInstance(EFFECT_TYPE_CUSTOM, EFFECT_JAMESDSP, 0, 0);
        try {
            AudioEffect.Descriptor d = fx.getDescriptor();
            System.out.println("OPENED name=" + d.name + " uuid=" + d.uuid + " id=" + fx.getId());
            Method getParameter = AudioEffect.class.getMethod("getParameter", byte[].class, byte[].class);
            Method setParameter = AudioEffect.class.getMethod("setParameter", byte[].class, byte[].class);
            int initCnt = getParamInt(fx, getParameter, 19998);
            int blockSz = getParamInt(fx, getParameter, 19999);
            int maxBlk  = getParamInt(fx, getParameter, 20000);
            int sr      = getParamInt(fx, getParameter, 20001);
            int pid     = getParamInt(fx, getParameter, 20002);
            // Toggle enable -> send harmless neutral switch -> disable (tablet stays silent).
            int enRc = fx.setEnabled(true);
            System.out.println("ENABLE rc=" + enRc + " enabled=" + fx.getEnabled());
            setParamShort(fx, setParameter, 1200, (short) 0); // compressor off
            setParamShort(fx, setParameter, 1201, (short) 0); // bassboost off
            int disRc = fx.setEnabled(false);
            System.out.println("DISABLE rc=" + disRc + " enabled=" + fx.getEnabled());
            if (pid <= 0 || sr <= 0 || blockSz <= 0 || maxBlk <= 0 || enRc != 0 || disRc != 0) {
                System.out.println("PROBE_FAIL init=" + initCnt + " blk=" + blockSz + " max=" + maxBlk + " sr=" + sr + " pid=" + pid);
                System.exit(3);
            }
            System.out.println("JAMESDSP_PROBE_PASS");
        } finally {
            fx.release();
        }
    }
}

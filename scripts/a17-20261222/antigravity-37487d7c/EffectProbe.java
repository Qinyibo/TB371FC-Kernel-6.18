import android.media.audiofx.AudioEffect;

public class EffectProbe {
    public static void main(String[] args) {
        AudioEffect.Descriptor[] ds = AudioEffect.queryEffects();
        System.out.println("EFFECT_COUNT=" + (ds == null ? -1 : ds.length));
        if (ds != null) {
            for (AudioEffect.Descriptor d : ds) {
                System.out.println("EFF name=" + d.name + " | impl=" + d.implementor
                        + " | type=" + d.type + " | uuid=" + d.uuid
                        + " | mode=" + d.connectMode);
            }
        }
    }
}

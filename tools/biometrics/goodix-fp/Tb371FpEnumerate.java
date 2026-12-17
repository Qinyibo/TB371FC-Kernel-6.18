public final class Tb371FpEnumerate {
    private static final String INTERFACE =
            "android.hardware.biometrics.fingerprint@2.1::IBiometricsFingerprint";

    public static void main(String[] args) throws Exception {
        boolean reload = args.length == 1 && args[0].equals("reload-user-zero");
        if (args.length != 0 && !reload) {
            throw new IllegalArgumentException("Expected no argument or reload-user-zero");
        }
        Class<?> hwBinder = Class.forName("android.os.HwBinder");
        Class<?> hwInterface = Class.forName("android.os.IHwBinder");
        Class<?> parcel = Class.forName("android.os.HwParcel");
        Object hal = hwBinder.getMethod("getService", String.class, String.class)
                .invoke(null, INTERFACE, "default");
        Object request = parcel.getConstructor().newInstance();
        Object response = parcel.getConstructor().newInstance();
        try {
            parcel.getMethod("writeInterfaceToken", String.class).invoke(request, INTERFACE);
            if (reload) {
                parcel.getMethod("writeInt32", int.class).invoke(request, 0);
                parcel.getMethod("writeString", String.class)
                        .invoke(request, "/data/vendor_de/0/fpdata");
            }
            hwInterface.getMethod("transact", int.class, parcel, parcel, int.class)
                    .invoke(hal, reload ? 9 : 7, request, response, 0);
            parcel.getMethod("verifySuccess").invoke(response);
            System.out.println((reload ? "set_active_group_status=" : "enumerate_status=")
                    + parcel.getMethod("readInt32").invoke(response));
        } finally {
            parcel.getMethod("releaseTemporaryStorage").invoke(request);
            parcel.getMethod("release").invoke(response);
        }
    }
}

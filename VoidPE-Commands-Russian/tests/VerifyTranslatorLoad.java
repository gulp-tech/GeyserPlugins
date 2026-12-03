/** Verifies the real modified class against the JVM verifier, without starting a server. */
public final class VerifyTranslatorLoad {
    public static void main(String[] args) throws Exception {
        Class<?> translator = Class.forName("org.geysermc.geyser.translator.protocol.java.JavaCommandsTranslator", false, VerifyTranslatorLoad.class.getClassLoader());
        if (translator.getDeclaredMethods().length == 0) throw new AssertionError("No translator methods");
        System.out.println("Modified JavaCommandsTranslator passed JVM class verification");
    }
}

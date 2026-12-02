public class VerifyPluginClass {
    public static void main(String[] args) throws Exception {
        Class<?> c = Class.forName("com.voidpe.itemappearance.ItemAppearance", false, VerifyPluginClass.class.getClassLoader());
        if (!"org.bukkit.plugin.java.JavaPlugin".equals(c.getSuperclass().getName())) throw new AssertionError("wrong superclass");
        System.out.println("Plugin class loaded by JVM verifier (not a live server test).");
    }
}

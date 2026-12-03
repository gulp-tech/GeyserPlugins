import java.nio.file.Files;
import java.nio.file.Path;
import org.objectweb.asm.*;

/** Install the narrow Bukkit command guard only after Geyser is initialized. */
public final class PatchSpigotPlugin {
    public static void main(String[] args) throws Exception {
        ClassReader reader = new ClassReader(Files.readAllBytes(Path.of(args[0])));
        ClassWriter writer = new ClassWriter(reader, ClassWriter.COMPUTE_MAXS);
        int[] count = {0};
        reader.accept(new ClassVisitor(Opcodes.ASM9, writer) {
            @Override public MethodVisitor visitMethod(int access, String name, String descriptor, String signature, String[] exceptions) {
                MethodVisitor out = super.visitMethod(access, name, descriptor, signature, exceptions);
                if (!name.equals("onEnable") || !descriptor.equals("()V")) return out;
                return new MethodVisitor(Opcodes.ASM9, out) {
                    @Override public void visitFieldInsn(int opcode, String owner, String name, String desc) {
                        super.visitFieldInsn(opcode, owner, name, desc);
                        if (opcode == Opcodes.PUTFIELD && owner.equals("org/geysermc/geyser/platform/spigot/GeyserSpigotPlugin") && name.equals("commandRegistry") && desc.equals("Lorg/geysermc/geyser/command/CommandRegistry;")) {
                            super.visitVarInsn(Opcodes.ALOAD, 0);
                            super.visitMethodInsn(Opcodes.INVOKESTATIC, "ru/voidpe/geyser/description/DeluxeCommandGuard", "install", "(Lorg/bukkit/plugin/Plugin;)V", false);
                            count[0]++;
                        }
                    }
                };
            }
        }, 0);
        if (count[0] != 1) throw new IllegalStateException("Expected one guard registration point, got " + count[0]);
        Files.write(Path.of(args[1]), writer.toByteArray());
        System.out.println("Patched one Geyser-Spigot guard registration");
    }
}

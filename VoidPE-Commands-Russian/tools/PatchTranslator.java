import java.nio.file.Files;
import java.nio.file.Path;
import org.objectweb.asm.*;

/** Strictly patch one invocation in the uploaded Geyser build. */
public final class PatchTranslator {
    public static void main(String[] args) throws Exception {
        byte[] input = Files.readAllBytes(Path.of(args[0]));
        ClassReader reader = new ClassReader(input);
        ClassWriter writer = new ClassWriter(reader, ClassWriter.COMPUTE_MAXS);
        final int[] count = {0};
        reader.accept(new ClassVisitor(Opcodes.ASM9, writer) {
            @Override public MethodVisitor visitMethod(int access, String name, String descriptor,
                                                        String signature, String[] exceptions) {
                MethodVisitor out = super.visitMethod(access, name, descriptor, signature, exceptions);
                if (!name.equals("translate") || !descriptor.equals("(Lorg/geysermc/geyser/session/GeyserSession;Lorg/geysermc/mcprotocollib/protocol/packet/ingame/clientbound/ClientboundCommandsPacket;)V")) return out;
                return new MethodVisitor(Opcodes.ASM9, out) {
                    @Override public void visitMethodInsn(int opcode, String owner, String method, String desc, boolean itf) {
                        if (opcode == Opcodes.INVOKEVIRTUAL && owner.equals("org/geysermc/geyser/command/CommandRegistry") && method.equals("description") && desc.equals("(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;")) {
                            // Stack before: registry, command, locale. Preserve command in a new local.
                            super.visitVarInsn(Opcodes.ASTORE, 101);
                            super.visitVarInsn(Opcodes.ASTORE, 100);
                            super.visitVarInsn(Opcodes.ALOAD, 100);
                            super.visitVarInsn(Opcodes.ALOAD, 101);
                            super.visitMethodInsn(opcode, owner, method, desc, itf);
                            super.visitVarInsn(Opcodes.ALOAD, 100);
                            super.visitMethodInsn(Opcodes.INVOKESTATIC, "ru/voidpe/geyser/description/RussianCommandDescriptions", "translate", "(Ljava/lang/String;Ljava/lang/String;)Ljava/lang/String;", false);
                            count[0]++;
                        } else {
                            super.visitMethodInsn(opcode, owner, method, desc, itf);
                        }
                    }
                };
            }
        }, 0);
        if (count[0] != 1) throw new IllegalStateException("Expected exactly one translation point, got " + count[0]);
        Files.write(Path.of(args[1]), writer.toByteArray());
        System.out.println("Patched one command description lookup");
    }
}

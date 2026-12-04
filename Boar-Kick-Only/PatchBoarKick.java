import java.nio.file.*;
import java.util.jar.*;
import org.objectweb.asm.*;

/** Add one listener registration call at the end of GeyserBoar initialization. */
public final class PatchBoarKick {
    public static void main(String[] args) throws Exception {
        String target = "ac/boar/geyser/GeyserBoar";
        byte[] original;
        try (JarFile jar = new JarFile(args[0])) { original = jar.getInputStream(jar.getJarEntry(target+".class")).readAllBytes(); }
        ClassReader reader = new ClassReader(original);
        if (!reader.getClassName().equals(target)) throw new IllegalStateException("unexpected class");
        ClassWriter writer = new ClassWriter(reader, ClassWriter.COMPUTE_MAXS);
        int[] calls={0};
        reader.accept(new ClassVisitor(Opcodes.ASM9,writer) {
            @Override public MethodVisitor visitMethod(int access,String name,String desc,String sig,String[] exceptions) {
                MethodVisitor m=super.visitMethod(access,name,desc,sig,exceptions);
                if (!name.equals("onGeyserPostInitializeEvent") || !desc.equals("(Lorg/geysermc/geyser/api/event/lifecycle/GeyserPostInitializeEvent;)V")) return m;
                return new MethodVisitor(Opcodes.ASM9,m) {
                    @Override public void visitInsn(int opcode) {
                        if(opcode==Opcodes.RETURN) { super.visitMethodInsn(Opcodes.INVOKESTATIC,"ru/voidpe/boarkick/KickListener","install","()V",false);calls[0]++; }
                        super.visitInsn(opcode);
                    }
                };
            }
        },0);
        if(calls[0]!=1)throw new IllegalStateException("Unexpected init structure: "+calls[0]);
        Path p=Path.of(args[1],target+".class");Files.createDirectories(p.getParent());Files.write(p,writer.toByteArray());
    }
}

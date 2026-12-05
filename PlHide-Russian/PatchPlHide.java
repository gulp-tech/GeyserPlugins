import java.nio.file.*;
import java.util.jar.*;
import org.objectweb.asm.*;

/** Narrow instrumentation of the provided plugin; original code and premium check remain. */
public class PatchPlHide implements Opcodes {
    static final String OWNER="eu/nononitas/plhidepro/spigot/SpigotPlugin";
    static final String HOOK="ru/voidpe/plhide/Descriptions";
    public static void main(String[] args) throws Exception {
        try (JarFile jar = new JarFile(args[0])) {
            ClassReader reader = new ClassReader(jar.getInputStream(jar.getJarEntry(OWNER+".class")));
            ClassWriter writer = new ClassWriter(reader, ClassWriter.COMPUTE_MAXS);
            int[] counts = new int[4];
            reader.accept(new ClassVisitor(ASM9, writer) {
                @Override public MethodVisitor visitMethod(int access, String name, String desc, String sig, String[] exceptions) {
                    MethodVisitor delegate = super.visitMethod(access,name,desc,sig,exceptions);
                    int index = name.equals("onEnable") && desc.equals("()V") ? 0 : name.equals("onDisable") && desc.equals("()V") ? 1 : -1;
                    if(index < 0)return delegate;
                    counts[index]++;
                    return new MethodVisitor(ASM9,delegate) {
                        @Override public void visitInsn(int opcode) {
                            if(opcode==RETURN) {
                                counts[index+2]++;
                                super.visitVarInsn(ALOAD,0);
                                super.visitMethodInsn(INVOKESTATIC,HOOK,index==0?"install":"restore","(Lorg/bukkit/plugin/java/JavaPlugin;)V",false);
                            }
                            super.visitInsn(opcode);
                        }
                    };
                }
            },0);
            if(counts[0]!=1||counts[1]!=1||counts[2]!=1||counts[3]!=1)throw new IllegalStateException("unexpected lifecycle");
            Files.write(Path.of(args[1]),writer.toByteArray());
        }
    }
}

import java.nio.file.Files;
import java.nio.file.Path;
import org.objectweb.asm.ClassReader;
import org.objectweb.asm.Opcodes;
import org.objectweb.asm.tree.*;
import org.objectweb.asm.tree.analysis.*;

/** Dataflow-test the actual patched translator and assert a single, exact injection. */
public class CheckTranslator {
    public static void main(String[] args) throws Exception {
        ClassNode node = new ClassNode();
        new ClassReader(Files.readAllBytes(Path.of(args[0]))).accept(node, 0);
        int hooks = 0, registryCalls = 0, verified = 0;
        for (MethodNode m : node.methods) {
            if ((m.access & (Opcodes.ACC_ABSTRACT | Opcodes.ACC_NATIVE)) == 0) {
                new Analyzer<>(new BasicVerifier()).analyze(node.name, m);
                verified++;
            }
            for (AbstractInsnNode n : m.instructions) if (n instanceof MethodInsnNode call) {
                if (call.owner.equals("ru/voidpe/geyser/description/RussianCommandDescriptions")) {
                    if (!m.name.equals("translate") || !call.name.equals("translate") || call.getOpcode() != Opcodes.INVOKESTATIC) throw new AssertionError("Unexpected hook");
                    hooks++;
                }
                if (call.owner.equals("org/geysermc/geyser/command/CommandRegistry") && call.name.equals("description")) registryCalls++;
            }
        }
        if (hooks != 1 || registryCalls != 1) throw new AssertionError("Expected one hook, one registry lookup: " + hooks + ", " + registryCalls);
        System.out.println("Verified dataflow for " + verified + " translator methods and one hook");
    }
}

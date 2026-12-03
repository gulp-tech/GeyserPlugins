import java.nio.file.Files;
import java.nio.file.Path;
import org.objectweb.asm.ClassReader;
import org.objectweb.asm.Opcodes;
import org.objectweb.asm.tree.*;
import org.objectweb.asm.tree.analysis.*;

/** Dataflow and precise guard-hook checks against the real Geyser-Spigot entry class. */
public class CheckSpigotPlugin {
    public static void main(String[] args) throws Exception {
        ClassNode node = new ClassNode();
        new ClassReader(Files.readAllBytes(Path.of(args[0]))).accept(node, 0);
        int hooks = 0, verified = 0;
        for (MethodNode m : node.methods) {
            if ((m.access & (Opcodes.ACC_ABSTRACT | Opcodes.ACC_NATIVE)) == 0) {
                new Analyzer<>(new BasicVerifier()).analyze(node.name, m); verified++;
            }
            for (AbstractInsnNode n : m.instructions) if (n instanceof MethodInsnNode call && call.owner.equals("ru/voidpe/geyser/description/DeluxeCommandGuard")) {
                if (!m.name.equals("onEnable") || !call.name.equals("install") || call.getOpcode() != Opcodes.INVOKESTATIC) throw new AssertionError("Unexpected guard hook");
                AbstractInsnNode prev = n.getPrevious();
                if (!(prev instanceof VarInsnNode v) || v.getOpcode() != Opcodes.ALOAD || v.var != 0) throw new AssertionError("Expected plugin instance");
                AbstractInsnNode put = prev.getPrevious();
                if (!(put instanceof FieldInsnNode f) || f.getOpcode() != Opcodes.PUTFIELD || !f.name.equals("commandRegistry")) throw new AssertionError("Guard not installed after registry initialisation");
                hooks++;
            }
        }
        if (hooks != 1) throw new AssertionError("Expected one guard hook, got " + hooks);
        System.out.println("Verified dataflow for " + verified + " Geyser-Spigot methods and one guard hook");
    }
}

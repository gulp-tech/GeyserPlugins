// Adds the kick-policy registration immediately after Boar.init, in the known Boar build.
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.jar.JarFile;
import org.objectweb.asm.ClassReader;
import org.objectweb.asm.ClassWriter;
import org.objectweb.asm.Opcodes;
import org.objectweb.asm.tree.*;

public final class PatchKick implements Opcodes {
    public static void main(String[] args) throws Exception {
        if (args.length != 2) throw new IllegalArgumentException("PatchKick <base.jar> <output directory>");
        String owner = "ac/boar/geyser/GeyserBoar";
        ClassNode node = new ClassNode();
        try (JarFile jar = new JarFile(args[0]); InputStream in = jar.getInputStream(jar.getJarEntry(owner + ".class"))) {
            new ClassReader(in).accept(node, 0);
        }
        int count = 0;
        for (MethodNode method : node.methods) {
            if (!method.name.equals("onGeyserPostInitializeEvent")) continue;
            for (AbstractInsnNode n = method.instructions.getFirst(); n != null; n = n.getNext()) {
                if (!(n instanceof MethodInsnNode call) || !call.owner.equals("ac/boar/anticheat/Boar")
                        || !call.name.equals("init") || !call.desc.equals("(Lac/boar/anticheat/BoarPlatform;)V")) continue;
                InsnList ins = new InsnList();
                ins.add(new VarInsnNode(ALOAD, 0));
                ins.add(new FieldInsnNode(GETFIELD, owner, "platform", "Lac/boar/geyser/GeyserBoarPlatform;"));
                ins.add(new MethodInsnNode(INVOKESTATIC, "ru/voidpe/boar/KickBootstrap", "install", "(Lac/boar/anticheat/BoarPlatform;)V", false));
                method.instructions.insert(n, ins);
                count++;
            }
        }
        if (count != 1) throw new IllegalStateException("Expected exactly one Boar.init call, found " + count);
        ClassWriter writer = new ClassWriter(0);
        node.accept(writer);
        Path dest = Path.of(args[1]).resolve(owner + ".class");
        Files.createDirectories(dest.getParent());
        Files.write(dest, writer.toByteArray());
        System.out.println("Installed kick bootstrap call in GeyserBoar");
    }
}

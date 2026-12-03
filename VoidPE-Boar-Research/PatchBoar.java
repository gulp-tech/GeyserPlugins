// Applies the same changes as patches/ to the verified b5e60ee Boar distributable.
// Requires ASM core and tree at build time; ASM is NOT shipped in the output plugin.
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.jar.JarFile;
import org.objectweb.asm.ClassReader;
import org.objectweb.asm.ClassWriter;
import org.objectweb.asm.Opcodes;
import org.objectweb.asm.tree.*;

public final class PatchBoar implements Opcodes {
    static final String INVENTORY = "ac/boar/anticheat/packets/player/PlayerInventoryPackets";
    static final String CONFIG = "ac/boar/anticheat/config/Config";
    static final String LOADER = "ac/boar/anticheat/config/ConfigLoader";
    static final String PLAYER = "ac/boar/anticheat/player/BoarPlayer";
    static final String EVENT = "ac/boar/protocol/api/CloudburstPacketEvent";

    static AbstractInsnNode nextOp(AbstractInsnNode node) {
        do { node = node.getNext(); } while (node != null && node.getOpcode() < 0);
        return node;
    }
    static void require(boolean test, String why) {
        if (!test) throw new IllegalStateException(why);
    }
    static ClassNode read(JarFile jar, String name) throws Exception {
        var entry = jar.getJarEntry(name + ".class");
        require(entry != null, "missing " + name);
        try (InputStream in = jar.getInputStream(entry)) {
            ClassNode node = new ClassNode();
            new ClassReader(in).accept(node, 0);
            require(name.equals(node.name), "unexpected class " + node.name);
            return node;
        }
    }
    static void write(ClassNode node, Path output) throws Exception {
        ClassWriter writer = new ClassWriter(0); // retain all original frames; jumps target an existing frame
        node.accept(writer);
        Path path = output.resolve(node.name + ".class");
        Files.createDirectories(path.getParent());
        Files.write(path, writer.toByteArray());
    }
    static void inventory(ClassNode node) {
        int count = 0;
        for (MethodNode m : node.methods) {
            if (!m.name.equals("onPacketReceived") || !m.desc.equals("(L" + EVENT + ";)V")) continue;
            for (AbstractInsnNode n = m.instructions.getFirst(); n != null; n = n.getNext()) {
                if (!(n instanceof MethodInsnNode call) || !call.owner.equals("ac/boar/anticheat/compensated/CompensatedInventory") || !call.name.equals("switchHeldSlot") || !call.desc.equals("(I)Z")) continue;
                AbstractInsnNode jumpNode = nextOp(n);
                require(jumpNode instanceof JumpInsnNode && jumpNode.getOpcode() == IFNE, "hotbar branch differs");
                JumpInsnNode jump = (JumpInsnNode) jumpNode;
                AbstractInsnNode a = nextOp(jump), b = nextOp(a), c = nextOp(b);
                require(a instanceof VarInsnNode && a.getOpcode() == ALOAD && ((VarInsnNode)a).var == 1 && b.getOpcode() == ICONST_1 && c instanceof MethodInsnNode && ((MethodInsnNode)c).owner.equals(EVENT) && ((MethodInsnNode)c).name.equals("setCancelled") && ((MethodInsnNode)c).desc.equals("(Z)V"), "unexpected hotbar cancellation");
                InsnList extra = new InsnList();
                extra.add(new VarInsnNode(ALOAD, 2));
                extra.add(new MethodInsnNode(INVOKEVIRTUAL, PLAYER, "disableMitigations", "()Z", false));
                extra.add(new JumpInsnNode(IFNE, jump.label));
                m.instructions.insert(jump, extra);
                count++;
            }
        }
        require(count == 1, "expected one hotbar branch, got " + count);
    }
    static void config(ClassNode node) {
        int count = 0;
        for (MethodNode m : node.methods) {
            if (!m.name.equals("<init>") || !m.desc.equals("()V")) continue;
            for (AbstractInsnNode n : m.instructions) {
                if (n instanceof FieldInsnNode f && f.getOpcode() == PUTFIELD && f.name.equals("disableMitigations"))
                    throw new IllegalStateException("default already explicitly initialized");
            }
            for (AbstractInsnNode n = m.instructions.getFirst(); n != null; n = n.getNext()) {
                if (n instanceof MethodInsnNode call && call.getOpcode() == INVOKESPECIAL && call.owner.equals("java/lang/Object") && call.name.equals("<init>") && call.desc.equals("()V")) {
                    InsnList extra = new InsnList();
                    extra.add(new VarInsnNode(ALOAD, 0));
                    extra.add(new InsnNode(ICONST_1));
                    extra.add(new FieldInsnNode(PUTFIELD, CONFIG, "disableMitigations", "Z"));
                    m.instructions.insert(n, extra);
                    count++;
                }
            }
        }
        require(count == 1, "expected one config constructor, got " + count);
    }
    static void loader(ClassNode node) {
        int count = 0;
        for (MethodNode m : node.methods) {
            if (!m.name.equals("writeConfigFile")) continue;
            for (AbstractInsnNode n : m.instructions) {
                if (n instanceof LdcInsnNode ldc && "disable-mitigations: false".equals(ldc.cst)) {
                    ldc.cst = "disable-mitigations: true";
                    count++;
                }
            }
        }
        require(count == 1, "expected one config template literal, got " + count);
    }
    public static void main(String[] args) throws Exception {
        require(args.length == 2, "usage: PatchBoar <boar.jar> <output-class-directory>");
        Path output = Path.of(args[1]);
        try (JarFile jar = new JarFile(args[0])) {
            ClassNode inv = read(jar, INVENTORY), cfg = read(jar, CONFIG), load = read(jar, LOADER);
            inventory(inv); config(cfg); loader(load);
            write(inv, output); write(cfg, output); write(load, output);
        }
        System.out.println("Patched three classes");
    }
}

import java.nio.file.Files;
import java.nio.file.Path;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;

public final class PatchBossCleanup implements Opcodes {
    static final String TAG = "voidpe.lmboss.protected";
    public static void main(String[] args) throws Exception {
        ClassNode cls = new ClassNode();
        new ClassReader(Files.readAllBytes(Path.of(args[1]))).accept(cls, 0);
        if (args[0].equals("boss")) {
            if (!cls.name.equals("com/example/lmboss/Boss")) throw new IllegalStateException(cls.name);
            int matched = 0;
            for (MethodNode method : cls.methods) {
                if (!method.name.equals("setupBoss") || !method.desc.equals("(Ljava/util/List;)V")) continue;
                InsnList add = new InsnList();
                add.add(new VarInsnNode(ALOAD, 0));
                add.add(new FieldInsnNode(GETFIELD, cls.name, "entity", "Lorg/bukkit/entity/LivingEntity;"));
                add.add(new LdcInsnNode(TAG));
                add.add(new MethodInsnNode(INVOKEINTERFACE, "org/bukkit/entity/Entity", "addScoreboardTag", "(Ljava/lang/String;)Z", true));
                add.add(new InsnNode(POP));
                method.instructions.insert(add);
                matched++;
            }
            if (matched != 1) throw new IllegalStateException("Expected one boss setup, got " + matched);
        } else if (args[0].equals("cleaner")) {
            if (!cls.name.equals("com/svortex/timeclear/SvortexTimeClear")) throw new IllegalStateException(cls.name);
            for (String name : new String[]{"performCleanup", "countEntities"}) {
                int matched = 0;
                for (MethodNode method : cls.methods) {
                    if (!method.name.equals(name)) continue;
                    for (AbstractInsnNode node : method.instructions.toArray()) {
                        if (node instanceof TypeInsnNode && node.getOpcode() == INSTANCEOF
                                && ((TypeInsnNode) node).desc.equals("org/bukkit/entity/LivingEntity")) {
                            method.instructions.set(node, new MethodInsnNode(INVOKESTATIC,
                                "com/svortex/timeclear/BossProtection", "isUnprotectedLiving", "(Ljava/lang/Object;)Z", false));
                            matched++;
                        }
                    }
                }
                if (matched != 1) throw new IllegalStateException("Expected one living check in " + name + ", got " + matched);
            }
        } else throw new IllegalArgumentException(args[0]);
        ClassWriter writer = new ClassWriter(ClassWriter.COMPUTE_MAXS);
        cls.accept(writer);
        Files.write(Path.of(args[2]), writer.toByteArray());
    }
}

// Patch only the verified VoidAC Reach class: add an alert-only observer, leaving attack handling unchanged.
import java.nio.file.*;
import java.util.jar.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
public final class PatchHitbox implements Opcodes {
    public static void main(String[] a) throws Exception {
        if(a.length != 2) throw new IllegalArgumentException("input.jar output-dir");
        String owner="ac/boar/anticheat/check/impl/reach/Reach", monitor="ru/voidpe/boar/HitboxMonitor";
        ClassNode c=new ClassNode();
        try(JarFile j=new JarFile(a[0])) { new ClassReader(j.getInputStream(j.getJarEntry(owner+".class"))).accept(c,0); }
        if(!c.name.equals(owner) || c.fields.stream().anyMatch(f->f.name.equals("voidacHitbox"))) throw new IllegalStateException("unexpected class");
        c.fields.add(new FieldNode(ACC_PRIVATE | ACC_FINAL,"voidacHitbox","L"+monitor+";",null,null));
        int constructors=0, hooks=0;
        for(MethodNode m:c.methods) {
            if(m.name.equals("<init>") && m.desc.equals("(Lac/boar/anticheat/player/BoarPlayer;)V")) {
                for(AbstractInsnNode n:m.instructions.toArray()) if(n.getOpcode()==RETURN) {
                    InsnList x=new InsnList(); x.add(new VarInsnNode(ALOAD,0)); x.add(new TypeInsnNode(NEW,monitor)); x.add(new InsnNode(DUP)); x.add(new VarInsnNode(ALOAD,1));
                    x.add(new MethodInsnNode(INVOKESPECIAL,monitor,"<init>","(Lac/boar/anticheat/player/BoarPlayer;)V",false));
                    x.add(new FieldInsnNode(PUTFIELD,owner,"voidacHitbox","L"+monitor+";"));m.instructions.insertBefore(n,x); constructors++;
                }
            }
            if(m.name.equals("validatePending") && m.desc.equals("()V")) {
                for(AbstractInsnNode n:m.instructions.toArray()) if(n instanceof VarInsnNode v && v.getOpcode()==ISTORE && v.var==6) {
                    InsnList x=new InsnList(); x.add(new VarInsnNode(ALOAD,0));x.add(new FieldInsnNode(GETFIELD,owner,"voidacHitbox","L"+monitor+";"));
                    x.add(new VarInsnNode(FLOAD,5));x.add(new VarInsnNode(ILOAD,6));x.add(new MethodInsnNode(INVOKEVIRTUAL,monitor,"observe","(FZ)V",false));
                    m.instructions.insert(n,x);hooks++;
                }
            }
        }
        if(constructors!=1 || hooks!=1) throw new IllegalStateException("unexpected code shape: "+constructors+" "+hooks);
        ClassWriter w=new ClassWriter(ClassWriter.COMPUTE_MAXS);c.accept(w);
        Path p=Path.of(a[1],owner+".class");Files.createDirectories(p.getParent());Files.write(p,w.toByteArray());
        System.out.println("Inserted experimental hitbox observer into Reach");
    }
}

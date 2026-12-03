import java.nio.file.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
public class VerifyPatches implements Opcodes {
 static void check(boolean v,String msg){if(!v)throw new AssertionError(msg);}
 static ClassNode load(String p)throws Exception{ClassNode c=new ClassNode();new ClassReader(Files.readAllBytes(Path.of(p))).accept(c,0);return c;}
 public static void main(String[] args)throws Exception {
  ClassNode boss=load(args[0]); int found=0;
  for(MethodNode m:boss.methods) if(m.name.equals("setupBoss")&&m.desc.equals("(Ljava/util/List;)V")) {
   AbstractInsnNode n=m.instructions.getFirst();
   check(n.getOpcode()==ALOAD && ((VarInsnNode)n).var==0,"boss receiver"); n=n.getNext();
   check(n instanceof FieldInsnNode && ((FieldInsnNode)n).name.equals("entity"),"boss entity"); n=n.getNext();
   check(n instanceof LdcInsnNode && ((LdcInsnNode)n).cst.equals("voidpe.lmboss.protected"),"tag");n=n.getNext();
   check(n instanceof MethodInsnNode && ((MethodInsnNode)n).owner.equals("org/bukkit/entity/Entity") && ((MethodInsnNode)n).name.equals("addScoreboardTag"),"mark"); n=n.getNext();
   check(n.getOpcode()==POP,"discard mark result"); found++;
  } check(found==1,"boss setup");
  ClassNode cleaner=load(args[1]);
  for(String name:new String[]{"countEntities","performCleanup"}) {int calls=0;int leftovers=0;
   for(MethodNode m:cleaner.methods) if(m.name.equals(name))for(AbstractInsnNode n:m.instructions) {
    if(n instanceof MethodInsnNode && ((MethodInsnNode)n).owner.equals("com/svortex/timeclear/BossProtection") && ((MethodInsnNode)n).name.equals("isUnprotectedLiving"))calls++;
    if(n instanceof TypeInsnNode && n.getOpcode()==INSTANCEOF && ((TypeInsnNode)n).desc.equals("org/bukkit/entity/LivingEntity")) leftovers++;
   }check(calls==1 && leftovers==0,"cleaner patch "+name);
  }
  System.out.println("Actual patched bytecode: boss marking and both cleanup/count filters verified");
 }
}

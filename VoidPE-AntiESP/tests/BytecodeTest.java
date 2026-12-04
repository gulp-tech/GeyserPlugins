import java.util.*;
import java.util.jar.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import org.objectweb.asm.tree.analysis.*;
public class BytecodeTest {
 static void ok(boolean b,String s){if(!b)throw new AssertionError(s);}
 static ClassNode read(JarFile jar,String path)throws Exception {ClassNode c=new ClassNode();new ClassReader(jar.getInputStream(jar.getJarEntry(path+".class"))).accept(c,0);return c;}
 static MethodNode method(ClassNode c,String name){return c.methods.stream().filter(m->m.name.equals(name)).findFirst().orElseThrow();}
 static List<AbstractInsnNode> ops(MethodNode m){List<AbstractInsnNode> r=new ArrayList<>();for(var i:m.instructions)if(i.getOpcode()>=0)r.add(i);return r;}
 static String code(AbstractInsnNode i){
  if(i instanceof MethodInsnNode m)return i.getOpcode()+":"+m.owner+":"+m.name+":"+m.desc;
  if(i instanceof FieldInsnNode f)return i.getOpcode()+":"+f.owner+":"+f.name+":"+f.desc;
  if(i instanceof VarInsnNode v)return i.getOpcode()+":"+v.var;
  if(i instanceof LdcInsnNode l)return i.getOpcode()+":"+l.cst;
  if(i instanceof IntInsnNode n)return i.getOpcode()+":"+n.operand;
  if(i instanceof TypeInsnNode t)return i.getOpcode()+":"+t.desc;
  return Integer.toString(i.getOpcode());
 }
 public static void main(String[] args)throws Exception{
  String[] names={"games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsEntityViewController","games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController","games/cubi/raycastedantiesp/paper/EventListener"};
  try(JarFile orig=new JarFile(args[0]);JarFile patched=new JarFile(args[1])){
   for(int i=0;i<names.length;i++){
    String m=i==2?"onPlayerJoin":"onPacketSend";ClassNode a=read(orig,names[i]),b=read(patched,names[i]);
    MethodNode old=method(a,m), now=method(b,m);List<AbstractInsnNode>x=ops(old),y=ops(now);
    ok(y.size()==x.size()+6,"instruction count " + m);
    ok(y.get(3) instanceof MethodInsnNode gate && gate.owner.equals("ru/voidpe/antiesp/BedrockGate") && gate.name.equals(i==2?"loaded":"packet"),"missing guard");
    for(int k=0;k<x.size();k++)ok(code(x.get(k)).equals(code(y.get(k+6))),"changed upstream operation "+names[i]+" #"+k);
    new Analyzer<BasicValue>(new BasicVerifier()).analyze(b.name,now);
    System.out.println("Verified injected gate and preserved instructions: "+names[i]+"/"+m);
   }
   String[] owners={"games/cubi/raycastedantiesp/core/view/controller/PacketEntityViewController", "games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController"};
   String[] methods={"handleEntitySpawn0", "visibleIfNew"};
   for(int j=0;j<owners.length;j++){
    ClassNode oldClass=read(orig,owners[j]), newClass=read(patched,owners[j]);
    MethodNode old=method(oldClass,methods[j]), now=method(newClass,methods[j]);
    List<AbstractInsnNode> x=ops(old), y=ops(now); int changes=0, k=0;
    for(AbstractInsnNode op:x){
     if(op instanceof FieldInsnNode f && f.getOpcode()==Opcodes.GETFIELD && f.name.equals("hideOnSpawnDistanceSquared") && f.desc.equals("I")){
      ok(y.get(k++).getOpcode()==Opcodes.POP,"first-send pop");
      ok(y.get(k++).getOpcode()==Opcodes.ICONST_M1,"first-send negative cutoff"); changes++;
     } else ok(code(op).equals(code(y.get(k++))),"unexpected first-send operation in "+methods[j]);
    }
    ok(changes==1 && k==y.size(),"first-send edit count");
    new Analyzer<BasicValue>(new BasicVerifier()).analyze(newClass.name,now);
    System.out.println("Verified first-send cutoff and preserved instructions: "+owners[j]+"/"+methods[j]);
   }
  }
 }
}

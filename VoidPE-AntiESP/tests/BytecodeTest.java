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
  }
 }
}

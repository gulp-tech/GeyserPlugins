/* SPDX-License-Identifier: AGPL-3.0-only. */
import java.util.*;
import java.util.jar.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import org.objectweb.asm.tree.analysis.*;
public final class VerifyTilePatch {
 static void check(boolean ok,String msg){if(!ok)throw new AssertionError(msg);}
 static ClassNode read(JarFile j,String path)throws Exception{ClassNode c=new ClassNode();new ClassReader(j.getInputStream(j.getJarEntry(path+".class"))).accept(c,0);return c;}
 static List<AbstractInsnNode> ops(MethodNode m){List<AbstractInsnNode> x=new ArrayList<>(); for(var n:m.instructions)if(n.getOpcode()>=0)x.add(n);return x;}
 static String code(AbstractInsnNode n){
  if(n instanceof MethodInsnNode x)return n.getOpcode()+":"+x.owner+":"+x.name+":"+x.desc;
  if(n instanceof FieldInsnNode x)return n.getOpcode()+":"+x.owner+":"+x.name+":"+x.desc;
  if(n instanceof VarInsnNode x)return n.getOpcode()+":"+x.var;
  if(n instanceof LdcInsnNode x)return n.getOpcode()+":"+x.cst;
  if(n instanceof IntInsnNode x)return n.getOpcode()+":"+x.operand;
  if(n instanceof TypeInsnNode x)return n.getOpcode()+":"+x.desc;
  return Integer.toString(n.getOpcode());
 }
 public static void main(String[] a)throws Exception{
  String name="games/cubi/raycastedantiesp/core/engine/AsyncEngine";
  try(JarFile orig=new JarFile(a[0]);JarFile patched=new JarFile(a[1])){
   for(String unchanged:new String[]{"games/cubi/raycastedantiesp/core/view/controller/PacketEntityViewController.class","games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController.class"})
    check(Arrays.equals(orig.getInputStream(orig.getJarEntry(unchanged)).readAllBytes(),patched.getInputStream(patched.getJarEntry(unchanged)).readAllBytes()),"unexpected spawn/block change");
   ClassNode x=read(orig,name), y=read(patched,name);int redirects=0;
   for(MethodNode m:x.methods){
    MethodNode n=y.methods.stream().filter(t->t.name.equals(m.name)&&t.desc.equals(m.desc)).findFirst().orElseThrow();
    List<AbstractInsnNode> old=ops(m),now=ops(n);check(old.size()==now.size(),"method instruction count: "+m.name);
    for(int i=0;i<old.size();i++){
     AbstractInsnNode before=old.get(i),after=now.get(i);
     if(m.name.equals("lambda$checkTileEntities$3") && before instanceof MethodInsnNode call && call.owner.endsWith("/RaycastUtil") && call.name.equals("raycastUnrolledAccumulated")) {
      check(after instanceof MethodInsnNode rewritten && rewritten.owner.equals("ru/voidpe/antiesp/TileVisibilityRaycast") && rewritten.name.equals("visible") && rewritten.desc.equals(call.desc),"missing tile redirect");redirects++;
     } else check(code(before).equals(code(after)),"unexpected engine instruction: "+m.name+" #"+i);
    }
    if(m.name.equals("lambda$checkTileEntities$3"))new Analyzer<BasicValue>(new BasicVerifier()).analyze(y.name,n);
   }
   check(redirects==1,"redirect count");
   System.out.println("PASS: original spawn/block classes preserved, exactly one tile ray redirected, BasicVerifier OK");
  }
 }
}

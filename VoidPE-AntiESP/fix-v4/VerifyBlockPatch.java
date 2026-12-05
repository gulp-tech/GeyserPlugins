/* SPDX-License-Identifier: AGPL-3.0-only. */
import java.io.*;
import java.util.*;
import java.util.jar.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import org.objectweb.asm.tree.analysis.*;
import org.objectweb.asm.util.*;
public final class VerifyBlockPatch implements Opcodes {
 static final String C="games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController";
 static ClassNode load(JarFile j)throws Exception{ClassNode n=new ClassNode();new ClassReader(j.getInputStream(j.getJarEntry(C+".class"))).accept(n,0);return n;}
 static String trace(MethodNode m){Textifier t=new Textifier();m.accept(new TraceMethodVisitor(t));StringWriter s=new StringWriter();t.print(new PrintWriter(s));return s.toString();}
 static void expectVar(AbstractInsnNode n,int index){if(!(n instanceof VarInsnNode v) || v.getOpcode()!=ALOAD || v.var!=index)throw new IllegalStateException("unexpected variable");}
 static void expectCall(AbstractInsnNode n,int op,String owner,String name){if(!(n instanceof MethodInsnNode m)||m.getOpcode()!=op||!m.owner.equals(owner)||!m.name.equals(name))throw new IllegalStateException("unexpected call");}
 public static void main(String[] a)throws Exception{
  try(JarFile orig=new JarFile(a[0]);JarFile patched=new JarFile(a[1])){
   ClassNode left=load(orig), right=load(patched);
   if(left.methods.size()!=right.methods.size())throw new IllegalStateException("method count");int changed=0;
   for(int i=0;i<left.methods.size();i++){
    MethodNode x=left.methods.get(i), y=right.methods.get(i);
    if(!x.name.equals(y.name)||!x.desc.equals(y.desc))throw new IllegalStateException("method order");
    boolean single=x.name.equals("handleSingleBlockChange"), multi=x.name.equals("handleMultiBlockChange");
    if(single||multi){
     new Analyzer<BasicValue>(new BasicVerifier()).analyze(C,y);
     List<MethodInsnNode> hits=new ArrayList<>();for(AbstractInsnNode n:y.instructions)if(n instanceof MethodInsnNode m && m.owner.equals("ru/voidpe/antiesp/NearbyTileUpdate") && m.name.equals("allow"))hits.add(m);
     if(hits.size()!=1)throw new IllegalStateException("unexpected helper calls");AbstractInsnNode hook=hits.get(0), n=hook.getPrevious();
     if(single){expectVar(n,4);n=n.getPrevious();expectCall(n,INVOKEVIRTUAL,"games/cubi/raycastedantiesp/core/players/PlayerData","ownLocation");n=n.getPrevious();expectVar(n,3);n=n.getPrevious();expectVar(n,10);n=n.getPrevious();expectCall(n,INVOKEVIRTUAL,"games/cubi/raycastedantiesp/core/players/PlayerData","blockView");n=n.getPrevious();expectVar(n,3);}
     else{expectVar(n,3);n=n.getPrevious();expectVar(n,5);n=n.getPrevious();expectVar(n,7);n=n.getPrevious();expectVar(n,2);}
     expectCall(n.getPrevious(),INVOKEINTERFACE,"games/cubi/raycastedantiesp/core/view/BlockView","updateOrInsertTileEntity");
     AbstractInsnNode after=hook.getNext();while(n!=after){AbstractInsnNode next=n.getNext();y.instructions.remove(n);n=next;}y.maxStack=x.maxStack;changed++;
    }
    if(!trace(x).equals(trace(y)))throw new IllegalStateException("unexpected change in "+x.name);
   }
   if(changed!=2)throw new IllegalStateException("expected exactly 2 methods");
   System.out.println("PASS bytecode: two verified insertions; all remaining methods match v3");
  }
 }
}

/* SPDX-License-Identifier: AGPL-3.0-only. */
import java.io.*; import java.util.jar.*; import org.objectweb.asm.*; import org.objectweb.asm.tree.*; import org.objectweb.asm.tree.analysis.*; import org.objectweb.asm.util.*;
public final class VerifyEntityFlush implements Opcodes {
 static final String C="games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsEntityViewController";
 static ClassNode load(JarFile j)throws Exception {ClassNode n=new ClassNode();new ClassReader(j.getInputStream(j.getJarEntry(C+".class"))).accept(n,0);return n;}
 static String trace(MethodNode m){Textifier t=new Textifier();m.accept(new TraceMethodVisitor(t));StringWriter s=new StringWriter();t.print(new PrintWriter(s));return s.toString();}
 public static void main(String[] a)throws Exception{try(JarFile before=new JarFile(a[0]);JarFile after=new JarFile(a[1])){
  ClassNode x=load(before),y=load(after);if(x.methods.size()!=y.methods.size())throw new IllegalStateException("method count");int changed=0;
  for(int i=0;i<x.methods.size();i++){MethodNode old=x.methods.get(i),n=y.methods.get(i);if(!old.name.equals(n.name)||!old.desc.equals(n.desc))throw new IllegalStateException("methods reordered");
   if(n.name.equals("processPendingEntityTransitions")){new Analyzer<BasicValue>(new BasicVerifier()).analyze(C,n);int count=0;
    for(AbstractInsnNode it=n.instructions.getFirst();it!=null;it=it.getNext())if(it instanceof MethodInsnNode m && m.owner.equals("com/github/retrooper/packetevents/protocol/player/User") && m.name.equals("flushPackets") && m.desc.equals("()V")){
     if(m.getOpcode()!=INVOKEVIRTUAL || !(it.getPrevious() instanceof VarInsnNode v) || v.getOpcode()!=ALOAD || v.var!=2 || it.getNext().getOpcode()!=RETURN)throw new IllegalStateException("wrong injection");
     n.instructions.remove(it.getPrevious());n.instructions.remove(it);count++;break;
    }
    if(count!=1)throw new IllegalStateException("missing flush");n.maxStack=old.maxStack;changed++;
   }
   if(!trace(old).equals(trace(n)))throw new IllegalStateException("unexpected modification "+old.name);
  }if(changed!=1)throw new IllegalStateException("target count");System.out.println("PASS: one verified batch flush; remaining entity controller methods unchanged");
 }}
}

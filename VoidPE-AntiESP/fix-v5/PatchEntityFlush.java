/* RaycastedAntiESP adaptation, SPDX-License-Identifier: AGPL-3.0-only. */
import java.nio.file.*; import java.util.jar.*; import org.objectweb.asm.*;
public final class PatchEntityFlush implements Opcodes {
 static final String C="games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsEntityViewController";
 static final String D="(Lgames/cubi/raycastedantiesp/core/players/PlayerData;Lcom/github/retrooper/packetevents/protocol/player/User;)V";
 public static void main(String[] a)throws Exception{
  if(a.length!=2)throw new IllegalArgumentException("v4 jar output class");
  try(JarFile jar=new JarFile(a[0])){
   ClassReader r=new ClassReader(jar.getInputStream(jar.getJarEntry(C+".class")));ClassWriter w=new ClassWriter(r,ClassWriter.COMPUTE_MAXS);int[] matches={0,0};
   r.accept(new ClassVisitor(ASM9,w){
    @Override public MethodVisitor visitMethod(int acc,String name,String desc,String signature,String[] ex){
     MethodVisitor v=super.visitMethod(acc,name,desc,signature,ex);if(!name.equals("processPendingEntityTransitions")||!desc.equals(D))return v;matches[0]++;
     return new MethodVisitor(ASM9,v){@Override public void visitInsn(int op){if(op==RETURN){matches[1]++;super.visitVarInsn(ALOAD,2);super.visitMethodInsn(INVOKEVIRTUAL,"com/github/retrooper/packetevents/protocol/player/User","flushPackets","()V",false);}super.visitInsn(op);}};
    }
   },0);
   if(matches[0]!=1 || matches[1]!=1)throw new IllegalStateException("unexpected method/return count");Files.write(Path.of(a[1]),w.toByteArray());
  }
 }
}

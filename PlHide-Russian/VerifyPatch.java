import java.io.*;
import java.util.jar.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
import org.objectweb.asm.tree.analysis.*;
import org.objectweb.asm.util.*;
public class VerifyPatch implements Opcodes {
 static final String OWNER="eu/nononitas/plhidepro/spigot/SpigotPlugin",HOOK="ru/voidpe/plhide/Descriptions";
 static ClassNode load(JarFile j)throws Exception {ClassNode n=new ClassNode();new ClassReader(j.getInputStream(j.getJarEntry(OWNER+".class"))).accept(n,0);return n;}
 static String trace(MethodNode m){Textifier t=new Textifier();m.accept(new TraceMethodVisitor(t));StringWriter w=new StringWriter();t.print(new PrintWriter(w));return w.toString();}
 public static void main(String[] args)throws Exception {try(JarFile a=new JarFile(args[0]);JarFile b=new JarFile(args[1])){
  ClassNode x=load(a),y=load(b);if(x.methods.size()!=y.methods.size())throw new IllegalStateException("methods");int changed=0;
  for(int i=0;i<x.methods.size();i++){MethodNode o=x.methods.get(i),n=y.methods.get(i);if(!o.name.equals(n.name)||!o.desc.equals(n.desc))throw new IllegalStateException("method order");
   if((n.name.equals("onEnable")||n.name.equals("onDisable"))&&n.desc.equals("()V")){
    new Analyzer<BasicValue>(new BasicVerifier()).analyze(OWNER,n);String expected=n.name.equals("onEnable")?"install":"restore";int count=0;
    for(AbstractInsnNode p=n.instructions.getFirst();p!=null;p=p.getNext())if(p instanceof MethodInsnNode m&&m.owner.equals(HOOK)&&m.name.equals(expected)){
     if(m.getOpcode()!=INVOKESTATIC||!m.desc.equals("(Lorg/bukkit/plugin/java/JavaPlugin;)V")||!(p.getPrevious() instanceof VarInsnNode v)||v.getOpcode()!=ALOAD||v.var!=0||p.getNext().getOpcode()!=RETURN)throw new IllegalStateException("hook");
     n.instructions.remove(p.getPrevious());n.instructions.remove(p);count++;break;
    }
    if(count!=1)throw new IllegalStateException("hook count");n.maxStack=o.maxStack;changed++;
   }
   if(!trace(o).equals(trace(n)))throw new IllegalStateException("unexpected bytecode "+n.name);
  }
  if(changed!=2)throw new IllegalStateException("missing lifecycle");System.out.println("PASS original lifecycle unchanged except hooks; all other methods preserved");
 }}
}

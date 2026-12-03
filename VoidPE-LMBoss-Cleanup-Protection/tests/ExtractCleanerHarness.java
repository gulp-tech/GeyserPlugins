import java.nio.file.*;
import java.util.*;
import org.objectweb.asm.*;
import org.objectweb.asm.tree.*;
/** Keep the actual cleanup/count methods and fields; stub unrelated plugin lifecycle. */
public class ExtractCleanerHarness implements Opcodes {
 public static void main(String[] a)throws Exception{
  ClassNode c=new ClassNode(); new ClassReader(Files.readAllBytes(Path.of(a[0]))).accept(c,0);
  c.interfaces.clear();
  Set<String> keep=new HashSet<>(Arrays.asList("<init>","countEntities","performCleanup","colorize","lambda$performCleanup$0"));
  c.methods.removeIf(m -> !keep.contains(m.name));
  Set<String> fields=new HashSet<>();
  for (MethodNode m:c.methods) for (AbstractInsnNode n:m.instructions) if(n instanceof FieldInsnNode) {
   FieldInsnNode f=(FieldInsnNode)n; if(f.owner.equals(c.name)) fields.add(f.name);
  }
  c.fields.removeIf(f -> !fields.contains(f.name));
  MethodNode sound=new MethodNode(ACC_PRIVATE,"playSound","(Ljava/lang/String;)V",null,null);
  sound.instructions.add(new InsnNode(RETURN)); c.methods.add(sound);
  ClassWriter out=new ClassWriter(ClassWriter.COMPUTE_MAXS); c.accept(out);Files.write(Path.of(a[1]),out.toByteArray());
 }
}

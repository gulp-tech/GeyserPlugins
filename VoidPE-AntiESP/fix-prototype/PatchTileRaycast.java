/* SPDX-License-Identifier: AGPL-3.0-only. */
import java.nio.file.*;
import java.util.jar.*;
import org.objectweb.asm.*;

/** Rewire only the tile-visibility lambda of the previous Bedrock build. */
public final class PatchTileRaycast implements Opcodes {
    private static final String CLASS="games/cubi/raycastedantiesp/core/engine/AsyncEngine";
    private static final String RAY="games/cubi/raycastedantiesp/core/raycast/RaycastUtil";
    private static final String WRAPPER="ru/voidpe/antiesp/TileVisibilityRaycast";
    private static final String DESC="(IIIZFLgames/cubi/raycastedantiesp/core/view/BlockView;Lgames/cubi/locatables/api/Locatable;Lgames/cubi/locatables/api/Spatial;Lgames/cubi/raycastedantiesp/core/raycast/ParticleSpawner;)Z";
    public static void main(String[] args) throws Exception {
        if(args.length!=2) throw new IllegalArgumentException("old-jar output-class");
        try(JarFile jar=new JarFile(args[0])) {
            ClassReader reader=new ClassReader(jar.getInputStream(jar.getJarEntry(CLASS+".class")));
            ClassWriter writer=new ClassWriter(reader,ClassWriter.COMPUTE_MAXS);
            int[] changed={0};
            reader.accept(new ClassVisitor(ASM9,writer) {
                public MethodVisitor visitMethod(int access,String method,String desc,String sig,String[] exceptions) {
                    MethodVisitor base=super.visitMethod(access,method,desc,sig,exceptions);
                    if(!method.equals("lambda$checkTileEntities$3")) return base;
                    return new MethodVisitor(ASM9,base) {
                        @Override public void visitMethodInsn(int op,String owner,String name,String descriptor,boolean itf) {
                            if(op==INVOKESTATIC && owner.equals(RAY) && name.equals("raycastUnrolledAccumulated") && descriptor.equals(DESC)) {
                                changed[0]++;
                                super.visitMethodInsn(INVOKESTATIC,WRAPPER,"visible",descriptor,false);
                            } else super.visitMethodInsn(op,owner,name,descriptor,itf);
                        }
                    };
                }
            },0);
            if(changed[0]!=1) throw new IllegalStateException("unexpected raycast call count "+changed[0]);
            Path output=Path.of(args[1]);Files.createDirectories(output.getParent());Files.write(output,writer.toByteArray());
        }
    }
}

/* SPDX-License-Identifier: AGPL-3.0-only. */
import java.nio.file.*;
import java.util.jar.*;
import org.objectweb.asm.*;

public final class PatchBlockUpdates implements Opcodes {
    private static final String CLASS="games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController";
    private static final String VIEW="games/cubi/raycastedantiesp/core/view/BlockView";
    private static final String PLAYER="games/cubi/raycastedantiesp/core/players/PlayerData";
    private static final String UPDATE="(Ljava/util/UUID;Lgames/cubi/locatables/api/BlockSpatial;CZ)Lgames/cubi/raycastedantiesp/core/tracked/TrackedTileEntity;";
    private static final String ALLOW="(Lgames/cubi/raycastedantiesp/core/tracked/TrackedTileEntity;Lgames/cubi/raycastedantiesp/core/view/BlockView;Lgames/cubi/locatables/api/BlockSpatial;Lgames/cubi/locatables/api/Locatable;Ljava/util/UUID;)Lgames/cubi/raycastedantiesp/core/tracked/TrackedTileEntity;";
    public static void main(String[] args) throws Exception {
        if(args.length != 2) throw new IllegalArgumentException("base jar and output class required");
        try(JarFile jar = new JarFile(args[0])) {
            ClassReader r = new ClassReader(jar.getInputStream(jar.getJarEntry(CLASS+".class")));
            ClassWriter w = new ClassWriter(r,ClassWriter.COMPUTE_MAXS);
            int[] found = new int[2];
            r.accept(new ClassVisitor(ASM9,w) {
                @Override public MethodVisitor visitMethod(int access, String name, String desc, String signature, String[] exceptions) {
                    MethodVisitor mv=super.visitMethod(access,name,desc,signature,exceptions);
                    int which=name.equals("handleSingleBlockChange")?0:name.equals("handleMultiBlockChange")?1:-1;
                    if(which<0) return mv;
                    return new MethodVisitor(ASM9,mv) {
                        @Override public void visitMethodInsn(int opcode,String owner,String method,String descriptor,boolean itf) {
                            super.visitMethodInsn(opcode,owner,method,descriptor,itf);
                            if(opcode==INVOKEINTERFACE && owner.equals(VIEW) && method.equals("updateOrInsertTileEntity") && descriptor.equals(UPDATE)) {
                                found[which]++;
                                if(which==0) {
                                    super.visitVarInsn(ALOAD,3);super.visitMethodInsn(INVOKEVIRTUAL,PLAYER,"blockView","()L"+VIEW+";",false);
                                    super.visitVarInsn(ALOAD,10);
                                    super.visitVarInsn(ALOAD,3);super.visitMethodInsn(INVOKEVIRTUAL,PLAYER,"ownLocation","()Lgames/cubi/locatables/api/Locatable;",false);
                                    super.visitVarInsn(ALOAD,4);
                                } else {
                                    super.visitVarInsn(ALOAD,2);super.visitVarInsn(ALOAD,7);super.visitVarInsn(ALOAD,5);super.visitVarInsn(ALOAD,3);
                                }
                                super.visitMethodInsn(INVOKESTATIC,"ru/voidpe/antiesp/NearbyTileUpdate","allow",ALLOW,false);
                            }
                        }
                    };
                }
            },0);
            if(found[0]!=1 || found[1]!=1) throw new IllegalStateException("unexpected update counts "+found[0]+","+found[1]);
            Files.write(Path.of(args[1]),w.toByteArray());
        }
    }
}

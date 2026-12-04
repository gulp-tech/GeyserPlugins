/* VoidPE Bedrock-only adaptation of RaycastedAntiESP, AGPL-3.0-only. */
import java.nio.file.*;
import java.util.jar.*;
import org.objectweb.asm.*;

public class PatchAntiESP implements Opcodes {
    public static void main(String[] args) throws Exception {
        if(args.length!=2) throw new IllegalArgumentException("input.jar out-dir");
        String[] names={
            "games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsEntityViewController",
            "games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController",
            "games/cubi/raycastedantiesp/paper/EventListener"};
        try(JarFile jar=new JarFile(args[0])) {
            for(int i=0;i<names.length;i++) {
                boolean isEvent=i==2; String name=names[i]; byte[] bytes=jar.getInputStream(jar.getJarEntry(name+".class")).readAllBytes();
                ClassReader reader=new ClassReader(bytes);ClassWriter writer=new ClassWriter(reader,ClassWriter.COMPUTE_MAXS);int[] count={0};
                reader.accept(new ClassVisitor(ASM9,writer) {
                    public MethodVisitor visitMethod(int access,String m,String desc,String sig,String[] exceptions){
                        MethodVisitor out=super.visitMethod(access,m,desc,sig,exceptions);
                        String expected = isEvent ? "(Lio/papermc/paper/event/player/PlayerClientLoadedWorldEvent;)V" : "(Lcom/github/retrooper/packetevents/event/PacketSendEvent;)V";
                        if (!m.equals(isEvent ? "onPlayerJoin" : "onPacketSend") || !desc.equals(expected)) return out;
                        count[0]++;
                        return new MethodVisitor(ASM9,out){
                            public void visitCode(){
                                super.visitCode();
                                super.visitVarInsn(ALOAD,1);
                                if(isEvent) {
                                    super.visitMethodInsn(INVOKEVIRTUAL,"io/papermc/paper/event/player/PlayerClientLoadedWorldEvent","getPlayer","()Lorg/bukkit/entity/Player;",false);
                                    super.visitMethodInsn(INVOKEINTERFACE,"org/bukkit/entity/Player","getUniqueId","()Ljava/util/UUID;",true);
                                } else {
                                    super.visitMethodInsn(INVOKEVIRTUAL,"com/github/retrooper/packetevents/event/PacketSendEvent","getUser","()Lcom/github/retrooper/packetevents/protocol/player/User;",false);
                                    super.visitMethodInsn(INVOKEVIRTUAL,"com/github/retrooper/packetevents/protocol/player/User","getUUID","()Ljava/util/UUID;",false);
                                }
                                super.visitMethodInsn(INVOKESTATIC,"ru/voidpe/antiesp/BedrockGate",isEvent?"loaded":"packet","(Ljava/util/UUID;)Z",false);
                                Label proceed=new Label();super.visitJumpInsn(IFNE,proceed);super.visitInsn(RETURN);super.visitLabel(proceed);super.visitFrame(F_SAME,0,null,0,null);
                            }
                        };
                    }
                },0);
                if(count[0]!=1)throw new IllegalStateException(name+" hooks="+count[0]);
                Path dst=Path.of(args[1],name+".class");Files.createDirectories(dst.getParent());Files.write(dst,writer.toByteArray());
            }
            String notice="games/cubi/raycastedantiesp/paper/commands/Attribution";
            ClassReader r=new ClassReader(jar.getInputStream(jar.getJarEntry(notice+".class"))); ClassWriter w=new ClassWriter(r,0);int[] edits={0};
            r.accept(new ClassVisitor(ASM9,w){
                @Override public MethodVisitor visitMethod(int access,String name,String desc,String sig,String[] exceptions){
                    MethodVisitor out=super.visitMethod(access,name,desc,sig,exceptions);
                    if(!name.equals("sendAttributionMessage"))return out;
                    return new MethodVisitor(ASM9,out){@Override public void visitLdcInsn(Object value){
                        if(value instanceof String text && text.contains("The plugin is") && text.contains("Cubicake")){
                            value=text + "\n<yellow>VoidPE Bedrock-only modified test version. Full modified source: <click:open_url:'https://github.com/gulp-tech/GeyserPlugins/tree/arena%2F41da8305-geyserplugins/VoidPE-AntiESP'>https://github.com/gulp-tech/GeyserPlugins/tree/arena%2F41da8305-geyserplugins/VoidPE-AntiESP</click>";edits[0]++;
                        }
                        super.visitLdcInsn(value);
                    }};
                }
            },0);
            if(edits[0]!=1)throw new IllegalStateException("attribution edits="+edits[0]);
            Path dest=Path.of(args[1],notice+".class");Files.createDirectories(dest.getParent());Files.write(dest,w.toByteArray());
        }
    }
}

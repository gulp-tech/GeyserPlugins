// Localizes only verified strings in the known Boar kick-test build and changes its command root.
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.jar.JarFile;
import org.objectweb.asm.ClassReader;
import org.objectweb.asm.ClassWriter;
import org.objectweb.asm.Opcodes;
import org.objectweb.asm.tree.*;

public final class PatchVoidAC implements Opcodes {
    record Change(String method, String before, String after, boolean dynamic) {}
    static ClassNode read(JarFile jar, String name) throws Exception {
        var entry=jar.getJarEntry(name + ".class"); if(entry==null) throw new IllegalStateException("missing " + name);
        ClassNode n=new ClassNode(); try(InputStream in=jar.getInputStream(entry)){new ClassReader(in).accept(n,0);}
        if(!name.equals(n.name)) throw new IllegalStateException("unexpected class"); return n;
    }
    static void apply(ClassNode c, Change... changes) {
        for(Change change: changes) {
            int count=0;
            for(MethodNode m:c.methods) {
                if(!m.name.equals(change.method())) continue;
                for(AbstractInsnNode n:m.instructions) {
                    if(!change.dynamic() && n instanceof LdcInsnNode ldc && change.before().equals(ldc.cst)) {
                        ldc.cst=change.after(); count++;
                    } else if(change.dynamic() && n instanceof InvokeDynamicInsnNode indy && indy.name.equals("makeConcatWithConstants")) {
                        for(int i=0;i<indy.bsmArgs.length;i++) {
                            if(change.before().equals(indy.bsmArgs[i])) { indy.bsmArgs[i]=change.after(); count++; }
                        }
                    }
                }
            }
            if(count!=1) throw new IllegalStateException(c.name+"/"+change.method()+" expected once, found "+count);
        }
    }
    static Change text(String m,String before,String after){return new Change(m,before,after,false);}
    static Change indy(String m,String before,String after){return new Change(m,before,after,true);}
    static void write(ClassNode node,Path folder)throws Exception{
        ClassWriter w=new ClassWriter(0);node.accept(w);Path path=folder.resolve(node.name+".class");Files.createDirectories(path.getParent());Files.write(path,w.toByteArray());
    }
    public static void main(String[] args)throws Exception {
        if(args.length!=2) throw new IllegalArgumentException("PatchVoidAC <verified-kick.jar> <output directory>");
        Path out=Path.of(args[1]);
        try(JarFile jar=new JarFile(args[0])) {
            ClassNode g=read(jar,"ac/boar/geyser/GeyserBoar");
            apply(g,
                text("onDefineCommands","Reload the config for Boar.","Перезагрузить конфигурацию VoidAC."),
                text("onDefineCommands","Enable alert messages.","Включить или отключить оповещения."),
                text("onDefineCommands","Enable prediction debug message.","Включить отладку проверки движения."),
                indy("lambda$onDefineCommands$2","\u0001§cFailed to find player session.","\u0001§cИгрок Bedrock не найден."),
                indy("lambda$onDefineCommands$1","\u0001§fDisabled alerts.","\u0001§fОповещения выключены."),
                indy("lambda$onDefineCommands$1","\u0001§fEnabled alerts.","\u0001§fОповещения включены."),
                indy("lambda$onDefineCommands$0","\u0001§fReloaded config! New config: \u0001","\u0001§fКонфигурация перезагружена: \u0001"),
                indy("onGeyserPostInitializeEvent","\u0001 || yes that is the prefix","\u0001Расширение VoidAC запущено.")
            );
            for(MethodNode m:g.methods) if(m.name.equals("rootCommand") && m.desc.equals("()Ljava/lang/String;")) throw new IllegalStateException("rootCommand already present");
            MethodNode root=new MethodNode(ACC_PUBLIC,"rootCommand","()Ljava/lang/String;",null,null);
            root.instructions.add(new LdcInsnNode("voidac"));root.instructions.add(new InsnNode(ARETURN));root.maxStack=1;root.maxLocals=1;g.methods.add(root);write(g,out);

            ClassNode alert=read(jar,"ac/boar/anticheat/alert/AlertViolationListener");
            apply(alert,
                indy("onViolation","§3\u0001§7 failed§6 \u0001","§3\u0001§7 подозрение: §6\u0001"),
                text("onViolation"," §a(Experimental)"," §a(экспериментально)")
            );write(alert,out);
            ClassNode config=read(jar,"ac/boar/anticheat/config/Config");
            apply(config,text("<init>","&3Boar &7>&r ","&3VoidAC &7>&r "));write(config,out);
            ClassNode loader=read(jar,"ac/boar/anticheat/config/ConfigLoader");
            apply(loader,text("writeConfigFile","prefix: \"&3Boar &7>&r \"","prefix: \"&3VoidAC &7>&r \""));write(loader,out);
            for(String name:new String[]{"BadPacketA","BadPacketB"}) {
                ClassNode bad=read(jar,"ac/boar/anticheat/check/impl/badpackets/"+name);
                apply(bad,text("onPacketReceived","Invalid auth input packet!","Некорректный пакет движения."));write(bad,out);
            }
            ClassNode input=read(jar,"ac/boar/anticheat/packets/input/AuthInputPackets");
            apply(input,indy("onPacketReceived","Impossible tick id=\u0001","Некорректный номер тика: \u0001"));write(input,out);
            ClassNode player=read(jar,"ac/boar/anticheat/player/BoarPlayer");
            apply(player,indy("serverTick","\u0001 Timed out!","\u0001 Превышено время ожидания!"));write(player,out);
        }
        System.out.println("Localized verified messages, default prefix and root command");
    }
}

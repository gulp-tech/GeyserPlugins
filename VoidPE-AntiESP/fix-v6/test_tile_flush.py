#!/usr/bin/env python3
"""Real v5/v6 tile batch + actual PE User.flushPackets, stub transition handler, real Netty.
Usage: JAVA ECJ ASM NETTY PE_API V5 V6
"""
import pathlib,subprocess,sys,tempfile
java,ecj,asm,netty,pe,old,new=sys.argv[1:]
files={
'games/cubi/raycastedantiesp/core/view/BlockView.java': '''package games.cubi.raycastedantiesp.core.view; import games.cubi.raycastedantiesp.core.tracked.TrackedTileEntity; public interface BlockView {interface TransitionConsumer {void accept(BlockViewTransition.Type type,TrackedTileEntity tile,long token,int epoch);} void drainTransitions(TransitionConsumer c);}''',
'games/cubi/raycastedantiesp/core/view/BlockViewTransition.java': '''package games.cubi.raycastedantiesp.core.view;public class BlockViewTransition {public enum Type {SHOW,HIDE}}''',
'games/cubi/raycastedantiesp/core/tracked/TrackedTileEntity.java': '''package games.cubi.raycastedantiesp.core.tracked; public interface TrackedTileEntity {}''',
'games/cubi/raycastedantiesp/core/players/PlayerData.java': '''package games.cubi.raycastedantiesp.core.players; import games.cubi.raycastedantiesp.core.view.BlockView; public class PlayerData {public BlockView view;public BlockView blockView(){return view;}public int acquireWorldEpoch(){return 7;}}''',
'com/github/retrooper/packetevents/netty/channel/ChannelHelper.java': '''package com.github.retrooper.packetevents.netty.channel; import io.netty.channel.Channel; public class ChannelHelper {public static Object flush(Object c){return ((Channel)c).flush();}}''',
'com/github/retrooper/packetevents/protocol/player/User.java': '''package com.github.retrooper.packetevents.protocol.player;import io.netty.channel.Channel;public class User {private final Object channel;public User(Channel c){channel=c;}public void writePacketSilently(Object p){((Channel)channel).pipeline().context("pe-encoder").write(p);}public void flushPackets(){throw new AssertionError("unwoven");}}''',
'games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController.java': '''package games.cubi.raycastedantiesp.packetevents.viewcontrollers;
import games.cubi.raycastedantiesp.core.players.PlayerData;import games.cubi.raycastedantiesp.core.view.*;import games.cubi.raycastedantiesp.core.tracked.TrackedTileEntity;import com.github.retrooper.packetevents.protocol.player.User;
public class PacketEventsBlockViewController {
 public void processTileEntityTransitions(User u,PlayerData p){throw new AssertionError("unwoven");}
 private void lambda$processTileEntityTransitions$3(User u,BlockView v,int epoch,BlockViewTransition.Type t,TrackedTileEntity tile,long mode,int e){if(epoch!=7||e!=7||mode!=3)throw new AssertionError("transition data");u.writePacketSilently(t==BlockViewTransition.Type.SHOW?"block-real":"block-mask");if(t==BlockViewTransition.Type.SHOW)u.writePacketSilently("block-nbt");}
}''',
'TestWeaver.java': '''import java.nio.file.*;import java.util.jar.*;import org.objectweb.asm.*;import org.objectweb.asm.tree.*;
public class TestWeaver {static void graft(String jar,String root,String c,String method)throws Exception{Path p=Path.of(root,c+".class");ClassNode s=new ClassNode(),o=new ClassNode();new ClassReader(Files.readAllBytes(p)).accept(s,0);try(JarFile j=new JarFile(jar)){new ClassReader(j.getInputStream(j.getJarEntry(c+".class"))).accept(o,0);}MethodNode src=o.methods.stream().filter(x->x.name.equals(method)).findFirst().orElseThrow();MethodNode dst=s.methods.stream().filter(x->x.name.equals(method)&&x.desc.equals(src.desc)).findFirst().orElseThrow();src.access=(src.access&~(Opcodes.ACC_PRIVATE|Opcodes.ACC_PROTECTED))|Opcodes.ACC_PUBLIC;s.methods.set(s.methods.indexOf(dst),src);ClassWriter w=new ClassWriter(ClassWriter.COMPUTE_MAXS);s.accept(w);Files.write(p,w.toByteArray());}
public static void main(String[] a)throws Exception{graft(a[0],a[2],"games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController","processTileEntityTransitions");graft(a[1],a[2],"com/github/retrooper/packetevents/protocol/player/User","flushPackets");}}''',
'TestRun.java': '''import io.netty.channel.*;import io.netty.channel.embedded.EmbeddedChannel;import games.cubi.raycastedantiesp.core.players.PlayerData;import games.cubi.raycastedantiesp.core.view.*;import games.cubi.raycastedantiesp.packetevents.viewcontrollers.PacketEventsBlockViewController;import com.github.retrooper.packetevents.protocol.player.User;
public class TestRun {
 static void check(boolean b,String message){if(!b)throw new AssertionError(message);}
 static void run(boolean fixed,BlockViewTransition.Type t,boolean cancelled){EmbeddedChannel ch=new EmbeddedChannel();ch.pipeline().addLast("pe-encoder",new ChannelOutboundHandlerAdapter());User u=new User(ch);var c=new PacketEventsBlockViewController();var d=new PlayerData();d.view=consumer->consumer.accept(t,null,3,7);ChannelPromise p=ch.newPromise();p.addListener(f->c.processTileEntityTransitions(u,d));
 if(cancelled)p.trySuccess();else{ch.write("ordinary",p);ch.flush();check("ordinary".equals(ch.readOutbound()),"ordinary order");}
 Object first=ch.readOutbound();if(!fixed){check(first==null,"old unexpectedly flushed");ch.flush();first=ch.readOutbound();}
 check((t==BlockViewTransition.Type.SHOW?"block-real":"block-mask").equals(first),"block state delivery "+first);if(t==BlockViewTransition.Type.SHOW)check("block-nbt".equals(ch.readOutbound()),"nbt order");check(ch.readOutbound()==null,"extra packet");ch.finishAndReleaseAll();}
 public static void main(String[] a){boolean fixed=a[0].equals("fixed");for(boolean cancel:new boolean[]{true,false})for(var t:BlockViewTransition.Type.values())run(fixed,t,cancel);System.out.println("PASS "+a[0]+" actual block batch and PacketEvents flush method on Netty after-send queue (mock transitions)");}}
'''
}
with tempfile.TemporaryDirectory(prefix='tile-flush-') as temp:
 root=pathlib.Path(temp);src=root/'src';classes=root/'classes';classes.mkdir()
 for n,c in files.items():
  p=src/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(c)
 cp=asm+':'+netty
 subprocess.run([java,'-cp',ecj,'org.eclipse.jdt.internal.compiler.batch.Main','-21','-proc:none','-cp',cp,'-d',str(classes),*[str(p) for p in src.rglob('*.java')]],check=True)
 for label,jar in [('original',old),('fixed',new)]:
  subprocess.run([java,'-cp',str(classes)+':'+asm,'TestWeaver',jar,pe,str(classes)],check=True)
  subprocess.run([java,'-Xverify:all','-cp',str(classes)+':'+netty,'TestRun',label],check=True)

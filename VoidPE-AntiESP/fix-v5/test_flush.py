#!/usr/bin/env python3
"""Weave real v4/v5 entity batch and PacketEvents User.flushPackets into stubs.
Test after-send with an EmbeddedChannel using actual Netty; not an end-to-end server.
Usage: python test_flush.py JAVA ECJ ASM NETTY_CLASSPATH PE_API_JAR V4_JAR V5_JAR
"""
import pathlib,subprocess,sys,tempfile
java,ecj,asm,netty,pe,old,new=sys.argv[1:]
files={
'games/cubi/raycastedantiesp/core/view/EntityView.java': '''package games.cubi.raycastedantiesp.core.view; public interface EntityView {boolean hasPendingTransitions();}''',
'games/cubi/raycastedantiesp/core/players/PlayerData.java': '''package games.cubi.raycastedantiesp.core.players; import games.cubi.raycastedantiesp.core.view.EntityView; public class PlayerData {public EntityView mobs,players; public EntityView entityView(){return mobs;}public EntityView playerView(){return players;}}''',
'com/github/retrooper/packetevents/netty/channel/ChannelHelper.java': '''package com.github.retrooper.packetevents.netty.channel; import io.netty.channel.Channel; public class ChannelHelper { public static Object flush(Object channel){return ((Channel)channel).flush();}}''',
'com/github/retrooper/packetevents/protocol/player/User.java': '''package com.github.retrooper.packetevents.protocol.player; import io.netty.channel.Channel; public class User {private final Object channel; public User(Channel c){channel=c;} public void writePacketSilently(Object p){((Channel)channel).pipeline().context("pe-encoder").write(p);}public void flushPackets(){throw new AssertionError("unwoven");}}''',
'games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsEntityViewController.java': '''package games.cubi.raycastedantiesp.packetevents.viewcontrollers; import games.cubi.raycastedantiesp.core.players.PlayerData;import games.cubi.raycastedantiesp.core.view.EntityView;import com.github.retrooper.packetevents.protocol.player.User;
 public class PacketEventsEntityViewController { public static class View implements EntityView {public boolean pending;public String packet;public View(String packet,boolean pending){this.packet=packet;this.pending=pending;}public boolean hasPendingTransitions(){return pending;}} public Object cast(Object v){return v;}public void processEntityTransitions(PlayerData d,User u,EntityView view){View v=(View)view;u.writePacketSilently(v.packet);v.pending=false;} public void processPendingEntityTransitions(PlayerData data,User viewer){throw new AssertionError("unwoven");}}''',
'TestWeaver.java': '''import java.nio.file.*;import java.util.jar.*;import org.objectweb.asm.*;import org.objectweb.asm.tree.*;
public class TestWeaver {static void graft(String jar,String root,String c,String method)throws Exception{Path p=Path.of(root,c+".class");ClassNode s=new ClassNode(),o=new ClassNode();new ClassReader(Files.readAllBytes(p)).accept(s,0);try(JarFile j=new JarFile(jar)){new ClassReader(j.getInputStream(j.getJarEntry(c+".class"))).accept(o,0);}MethodNode src=o.methods.stream().filter(x->x.name.equals(method)).findFirst().orElseThrow();MethodNode dst=s.methods.stream().filter(x->x.name.equals(method)&&x.desc.equals(src.desc)).findFirst().orElseThrow();src.access=(src.access&~(Opcodes.ACC_PRIVATE|Opcodes.ACC_PROTECTED))|Opcodes.ACC_PUBLIC;s.methods.set(s.methods.indexOf(dst),src);ClassWriter w=new ClassWriter(ClassWriter.COMPUTE_MAXS);s.accept(w);Files.write(p,w.toByteArray());}
public static void main(String[] a)throws Exception{graft(a[0],a[2],"games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsEntityViewController","processPendingEntityTransitions");graft(a[1],a[2],"com/github/retrooper/packetevents/protocol/player/User","flushPackets");}}''',
'TestRun.java': '''import io.netty.channel.*;import io.netty.channel.embedded.EmbeddedChannel; import games.cubi.raycastedantiesp.core.players.PlayerData;import games.cubi.raycastedantiesp.packetevents.viewcontrollers.PacketEventsEntityViewController;import com.github.retrooper.packetevents.protocol.player.User;
public class TestRun {
 static void check(boolean v,String message){if(!v)throw new AssertionError(message);}
 static void run(boolean fixed,boolean mob,boolean player,boolean cancelled,String operation){
  EmbeddedChannel ch=new EmbeddedChannel();ch.pipeline().addLast("pe-encoder",new ChannelOutboundHandlerAdapter());User u=new User(ch);var c=new PacketEventsEntityViewController();var d=new PlayerData();d.mobs=new PacketEventsEntityViewController.View("mob-"+operation,mob);d.players=new PacketEventsEntityViewController.View("player-"+operation,player);
  // PacketEvents executes getTasksAfterSend from the ChannelPromise listener.
  ChannelPromise p=ch.newPromise();p.addListener(f->c.processPendingEntityTransitions(d,u));
  if(cancelled){p.trySuccess();}else{ch.write("ordinary-packet",p);ch.flush();check("ordinary-packet".equals(ch.readOutbound()),"base packet");}
  Object first=ch.readOutbound();
  if(fixed){check((!mob&&!player && first==null)||(mob&&("mob-"+operation).equals(first))||(!mob&&player&&("player-"+operation).equals(first)),"flush immediate first; cancel="+cancelled+" got "+first);if(mob&&player)check(("player-"+operation).equals(ch.readOutbound()),"player after mob");}
  else {check(first==null,"without explicit flush replay should remain queued");ch.flush();if(mob)check(("mob-"+operation).equals(ch.readOutbound()),"mob eventual");if(player)check(("player-"+operation).equals(ch.readOutbound()),"player eventual");}
  check(!d.mobs.hasPendingTransitions() && !d.players.hasPendingTransitions(),"drained");ch.finishAndReleaseAll();
 }
 public static void main(String[] a){boolean fixed=a[0].equals("fixed");for(String operation:new String[]{"spawn","destroy"})for(boolean cancelled:new boolean[]{true,false}){run(fixed,true,false,cancelled,operation);run(fixed,false,true,cancelled,operation);run(fixed,true,true,cancelled,operation);}System.out.println("PASS "+a[0]+" actual batch method and PacketEvents flush method on real Netty after-send queue");}
}'''
}
with tempfile.TemporaryDirectory(prefix='entity-flush-') as temp:
 root=pathlib.Path(temp);src=root/'src';classes=root/'classes';classes.mkdir()
 for n,c in files.items():
  p=src/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(c)
 cp=asm+':'+netty
 subprocess.run([java,'-cp',ecj,'org.eclipse.jdt.internal.compiler.batch.Main','-21','-proc:none','-cp',cp,'-d',str(classes),*[str(p) for p in src.rglob('*.java')]],check=True)
 for label,jar in [('original',old),('fixed',new)]:
  subprocess.run([java,'-cp',str(classes)+':'+asm,'TestWeaver',jar,pe,str(classes)],check=True)
  subprocess.run([java,'-Xverify:all','-cp',str(classes)+':'+netty,'TestRun',label],check=True)

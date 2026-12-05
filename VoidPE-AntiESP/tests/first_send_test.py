#!/usr/bin/env python3
"""Exercise the actual two JAR methods in a JVM against isolated dependency stubs.
Usage: python first_send_test.py JAVA ECJ_JAR ASM_CLASSPATH ORIGINAL_JAR PATCHED_JAR
This is not a Paper, PacketEvents, Floodgate or Geyser integration test.
"""
import pathlib, subprocess, sys, tempfile

java, ecj, asm, original, patched = sys.argv[1:6]
# "original" verifies that a later build preserves the original cutoff;
# the default "patched" verifies v2's stricter cutoff.
patched_mode = sys.argv[6] if len(sys.argv) > 6 else 'patched'
if patched_mode not in ('original', 'patched'):
    raise SystemExit('expected patched mode original or patched')
files = {
'games/cubi/locatables/api/Spatial.java': '''package games.cubi.locatables.api; public interface Spatial {}''',
'games/cubi/locatables/api/Locatable.java': '''package games.cubi.locatables.api; import java.util.UUID; public interface Locatable extends Spatial { UUID world(); double distanceSquared(Spatial s); }''',
'games/cubi/locatables/api/BlockSpatial.java': '''package games.cubi.locatables.api; public interface BlockSpatial extends Spatial { double distanceSquared(Spatial s); }''',
'games/cubi/logs/Logger.java': '''package games.cubi.logs; public class Logger { public static void error(Throwable t,int i,Class<?>... c) {} public static Object requireNonNull(Object o,String s,int i,Class<?>... c) { if(o==null)throw new NullPointerException(); return o; } }''',
'games/cubi/raycastedantiesp/core/config/raycast/RaycastConfig.java': '''package games.cubi.raycastedantiesp.core.config.raycast; public class RaycastConfig { public int hideOnSpawnDistanceSquared=576; public boolean active=true; public boolean enabled(){return active;} }''',
'games/cubi/raycastedantiesp/core/config/raycast/PlayerConfig.java': '''package games.cubi.raycastedantiesp.core.config.raycast; public class PlayerConfig extends RaycastConfig {}''',
'games/cubi/raycastedantiesp/core/config/raycast/EntityConfig.java': '''package games.cubi.raycastedantiesp.core.config.raycast; public class EntityConfig extends RaycastConfig {}''',
'games/cubi/raycastedantiesp/core/config/raycast/TileEntityConfig.java': '''package games.cubi.raycastedantiesp.core.config.raycast; public class TileEntityConfig extends RaycastConfig {}''',
'games/cubi/raycastedantiesp/core/tracked/TrackedEntity.java': '''package games.cubi.raycastedantiesp.core.tracked; public class TrackedEntity implements games.cubi.locatables.api.Spatial { public boolean visible=true,clientVisible=true; public TrackedEntity setVisible(boolean v){visible=v;return this;} public TrackedEntity setClientVisible(boolean v){clientVisible=v;return this;} }''',
'games/cubi/raycastedantiesp/core/tracked/NettyEntity.java': '''package games.cubi.raycastedantiesp.core.tracked; public class NettyEntity extends TrackedEntity {}''',
'games/cubi/raycastedantiesp/core/players/PlayerData.java': '''package games.cubi.raycastedantiesp.core.players; import java.util.UUID; import games.cubi.locatables.api.Locatable; public class PlayerData { public Locatable loc; public Locatable ownLocation(){return loc;} public UUID getPlayerUUID(){return new UUID(0,1);} }''',
'games/cubi/raycastedantiesp/core/view/controller/PacketEntityViewController.java': '''package games.cubi.raycastedantiesp.core.view.controller; import java.util.UUID; import games.cubi.raycastedantiesp.core.config.raycast.*; import games.cubi.raycastedantiesp.core.players.PlayerData; import games.cubi.raycastedantiesp.core.tracked.NettyEntity; public class PacketEntityViewController { public PlayerConfig playerConfig=new PlayerConfig(); public EntityConfig entityConfig=new EntityConfig(); public NettyEntity entity=new NettyEntity(); public int inserted; public NettyEntity processEntitySpawn(PlayerData p,Object packet,UUID w,int t){return entity;} public void insertEntityToPlayerView(NettyEntity e,PlayerData p,UUID w){inserted=1;} public void insertEntityToEntityView(NettyEntity e,PlayerData p,UUID w){inserted=2;} public boolean handleEntitySpawn0(Object p,boolean player,PlayerData d,UUID w,int t){throw new AssertionError("unwoven");} }''',
'games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController.java': '''package games.cubi.raycastedantiesp.packetevents.viewcontrollers; import java.util.UUID; import games.cubi.locatables.api.*; import games.cubi.raycastedantiesp.core.config.raycast.TileEntityConfig; public class PacketEventsBlockViewController { public TileEntityConfig tileEntityConfig=new TileEntityConfig(); public boolean visibleIfNew(BlockSpatial b,Locatable p,UUID w){throw new AssertionError("unwoven");} }''',
'FirstSendRun.java': r'''import java.util.UUID;
import games.cubi.locatables.api.*;
import games.cubi.raycastedantiesp.core.players.PlayerData;
import games.cubi.raycastedantiesp.core.view.controller.PacketEntityViewController;
import games.cubi.raycastedantiesp.packetevents.viewcontrollers.PacketEventsBlockViewController;
public class FirstSendRun {
 static void eq(boolean a,boolean b,String s){if(a!=b)throw new AssertionError(s+": "+a+" expected "+b);}
 public static void main(String[] args) {
  boolean patch=args[0].equals("patched"); UUID world=UUID.randomUUID();
  for(double d:new double[]{0,1,4,64,576,625}) {
   Locatable loc=new Locatable(){public UUID world(){return world;} public double distanceSquared(Spatial s){return d;}};
   BlockSpatial block=new BlockSpatial(){public double distanceSquared(Spatial s){return d;}};
   for(boolean player:new boolean[]{true,false}){
    PacketEntityViewController c=new PacketEntityViewController(); PlayerData p=new PlayerData();p.loc=loc;
    boolean hidden=c.handleEntitySpawn0(new Object(),player,p,world,0);
    eq(hidden,patch || d>576,"entity distance="+d+" player="+player);
    eq(c.entity.visible,!hidden,"entity desired state");eq(c.entity.clientVisible,!hidden,"entity client state");
    if(c.inserted!=(player?1:2))throw new AssertionError("not tracked");
    c=new PacketEntityViewController(); c.playerConfig.active=false; c.entityConfig.active=false;
    eq(c.handleEntitySpawn0(new Object(),player,p,world,0),false,"disabled check");
    c=new PacketEntityViewController(); c.playerConfig.active=true; c.entityConfig.active=false;
    boolean independentlyHidden=c.handleEntitySpawn0(new Object(),player,p,world,0);
    eq(independentlyHidden, player && (patch || d>576),"mob check disabled, player check unchanged");
    if (!player) eq(c.entity.clientVisible,true,"mob spawn kept client-visible");
   }
   PacketEventsBlockViewController b=new PacketEventsBlockViewController();
   eq(b.visibleIfNew(block,loc,world),!patch && d<=576,"block distance="+d);
   b.tileEntityConfig.active=false;eq(b.visibleIfNew(block,loc,world),false,"disabled block");
   b.tileEntityConfig.active=true;eq(b.visibleIfNew(block,null,world),false,"unknown viewer");
   eq(b.visibleIfNew(block,loc,UUID.randomUUID()),false,"different world");
  }
  PacketEntityViewController c=new PacketEntityViewController(); PlayerData p=new PlayerData();
  eq(c.handleEntitySpawn0(new Object(),true,p,null,0),false,"null world is still fail-open");
  eq(c.handleEntitySpawn0(new Object(),true,p,world,0),true,"unknown location withheld");
  System.out.println("PASS actual "+args[0]+" JAR methods: distance, state, disabled and missing-world cases");
 }
}''',
'TestWeaver.java': r'''import java.nio.file.*; import java.util.jar.*; import org.objectweb.asm.*; import org.objectweb.asm.tree.*;
public class TestWeaver {
 public static void main(String[] a)throws Exception {
  String[] names={"games/cubi/raycastedantiesp/core/view/controller/PacketEntityViewController", "games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController"};
  String[] methods={"handleEntitySpawn0","visibleIfNew"};
  try(JarFile jar=new JarFile(a[0])) { for(int i=0;i<names.length;i++){
   Path p=Path.of(a[1],names[i]+".class"); ClassNode stub=new ClassNode(), original=new ClassNode();
   new ClassReader(Files.readAllBytes(p)).accept(stub,0); new ClassReader(jar.getInputStream(jar.getJarEntry(names[i]+".class"))).accept(original,0);
   String m=methods[i]; MethodNode actual=original.methods.stream().filter(x->x.name.equals(m)).findFirst().orElseThrow();
   MethodNode target=stub.methods.stream().filter(x->x.name.equals(m)&&x.desc.equals(actual.desc)).findFirst().orElseThrow();
   actual.access=(actual.access & ~(Opcodes.ACC_PRIVATE|Opcodes.ACC_PROTECTED))|Opcodes.ACC_PUBLIC;
   stub.methods.set(stub.methods.indexOf(target),actual);ClassWriter out=new ClassWriter(ClassWriter.COMPUTE_MAXS);stub.accept(out);Files.write(p,out.toByteArray());
  }}
 }
}''',
}
with tempfile.TemporaryDirectory(prefix='first-send-test-') as tmp:
    root = pathlib.Path(tmp); src = root/'src'; classes = root/'classes'; classes.mkdir()
    for name, content in files.items():
        p=src/name; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(content)
    sources=[str(p) for p in src.rglob('*.java')]
    subprocess.run([java,'-cp',ecj,'org.eclipse.jdt.internal.compiler.batch.Main','-21','-proc:none','-cp',asm,'-d',str(classes),*sources],check=True)
    for label,jar in [('original',original),(patched_mode,patched)]:
        subprocess.run([java,'-cp',str(classes)+':'+asm,'TestWeaver',jar,str(classes)],check=True)
        subprocess.run([java,'-Xverify:all','-cp',str(classes),'FirstSendRun',label],check=True)

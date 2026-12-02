#!/usr/bin/env python3
"""Execute actual patched MenuListener in JVM against minimal Bukkit/Prism mocks.
Usage: test_dispatch.py <java> <ecj.jar> <patched.jar> <temp-output-dir>
This is not a Paper/Geyser/economy integration test.
"""
from pathlib import Path
from zipfile import ZipFile
import subprocess,sys
java,ecj,jar,tmp=sys.argv[1:];root=Path(tmp);src=root/'src';out=root/'classes';out.mkdir(parents=True,exist_ok=True)
files={
'org/bukkit/event/Listener.java':'package org.bukkit.event; public interface Listener {}',
'org/bukkit/inventory/InventoryHolder.java':'package org.bukkit.inventory; public interface InventoryHolder {}',
'org/bukkit/inventory/Inventory.java':'package org.bukkit.inventory; public interface Inventory { InventoryHolder getHolder(); int getSize(); }',
'org/bukkit/inventory/InventoryView.java':'package org.bukkit.inventory; public interface InventoryView { Inventory getTopInventory(); }',
'org/bukkit/inventory/PlayerInventory.java':'package org.bukkit.inventory; public interface PlayerInventory { ItemStack getItem(int n); ItemStack getItemInOffHand(); }',
'org/bukkit/inventory/ItemStack.java':'package org.bukkit.inventory; public class ItemStack {}',
'org/bukkit/entity/HumanEntity.java':'package org.bukkit.entity; public interface HumanEntity {}',
'org/bukkit/entity/Player.java':'package org.bukkit.entity; public interface Player extends HumanEntity { org.bukkit.inventory.PlayerInventory getInventory(); boolean hasPermission(String p); }',
'org/bukkit/event/inventory/ClickType.java':'package org.bukkit.event.inventory; public enum ClickType { LEFT, RIGHT, SHIFT_LEFT, DROP, CONTROL_DROP, MIDDLE, NUMBER_KEY, SWAP_OFFHAND }',
'org/bukkit/event/inventory/InventoryClickEvent.java':'''package org.bukkit.event.inventory; import org.bukkit.inventory.*; import org.bukkit.entity.*;
public class InventoryClickEvent { public InventoryView view; public HumanEntity human; public int slot; public ClickType click; public boolean cancelled;
public InventoryView getView(){return view;} public HumanEntity getWhoClicked(){return human;} public int getRawSlot(){return slot;}
public boolean isLeftClick(){return click==ClickType.LEFT || click==ClickType.SHIFT_LEFT;} public boolean isRightClick(){return click==ClickType.RIGHT;} public ClickType getClick(){return click;} public void setCancelled(boolean x){cancelled=x;}
public ItemStack getCursor(){return null;} public ItemStack getCurrentItem(){return null;} public boolean isShiftClick(){return false;} public int getHotbarButton(){return 0;} }''',
'org/bukkit/event/inventory/InventoryDragEvent.java':'package org.bukkit.event.inventory; import org.bukkit.inventory.*;import org.bukkit.entity.*;import java.util.*;public class InventoryDragEvent { public InventoryView getView(){return null;} public HumanEntity getWhoClicked(){return null;} public Set<Integer> getRawSlots(){return null;} public void setCancelled(boolean b){} public ItemStack getOldCursor(){return null;} }',
'org/bukkit/event/inventory/InventoryCloseEvent.java':'package org.bukkit.event.inventory; import org.bukkit.inventory.*; public class InventoryCloseEvent { public Inventory getInventory(){return null;} }',
'ru/musd348/prismec/config/Configs.java':'package ru.musd348.prismec.config; public class Configs { public Blacklist blacklist(){return new Blacklist();} public String message(String k){return k;} }',
'ru/musd348/prismec/config/Blacklist.java':'package ru.musd348.prismec.config; public class Blacklist { public boolean blocked(org.bukkit.inventory.ItemStack s){return false;} }',
'ru/musd348/prismec/util/Maps.java':'package ru.musd348.prismec.util; import java.util.*; public class Maps { public static Map of(){return Collections.emptyMap();} }',
'org/bukkit/command/CommandSender.java':'package org.bukkit.command; public interface CommandSender {}',
'ru/musd348/prismec/util/Texts.java':'package ru.musd348.prismec.util; import java.util.*;import org.bukkit.command.*;public class Texts { public static void send(CommandSender s,String t,Map m){} }',
'ru/musd348/prismec/PrismEnderChest.java':'package ru.musd348.prismec; import ru.musd348.prismec.menu.*; import ru.musd348.prismec.config.*; public class PrismEnderChest { public MenuService s=new MenuService(); public MenuService menus(){return s;} public Configs configs(){return new Configs();} }',
'ru/musd348/prismec/menu/EnderChestHolder.java':'package ru.musd348.prismec.menu; import org.bukkit.inventory.*; public class EnderChestHolder implements InventoryHolder { public int getUnlockedSlots(){return 27;} public int getMaxSlots(){return 54;} }',
'ru/musd348/prismec/menu/UpgradeCurrency.java':'package ru.musd348.prismec.menu; public enum UpgradeCurrency { EXPERIENCE, PLAYER_POINTS }',
'ru/musd348/prismec/menu/MenuService.java':'package ru.musd348.prismec.menu; import org.bukkit.entity.*; public class MenuService { public UpgradeCurrency last; public int count; public void attemptUpgrade(Player p,EnderChestHolder h,UpgradeCurrency c){last=c;count++;} public void scheduleSave(EnderChestHolder h){} public void save(EnderChestHolder h){} }',
'TestDispatch.java':'''import org.bukkit.event.inventory.*;import org.bukkit.entity.*;import org.bukkit.inventory.*;import ru.musd348.prismec.*;import ru.musd348.prismec.menu.*;
public class TestDispatch {
 public static void main(String[] a) {
  PrismEnderChest plugin=new PrismEnderChest(); MenuListener l=new MenuListener(plugin);EnderChestHolder holder=new EnderChestHolder();
  Inventory top=new Inventory(){public InventoryHolder getHolder(){return holder;} public int getSize(){return 54;}};
  Player player=new Player(){public PlayerInventory getInventory(){return null;}public boolean hasPermission(String p){return false;}};
  test(l,plugin,top,player,27,ClickType.LEFT,UpgradeCurrency.EXPERIENCE,true);
  test(l,plugin,top,player,27,ClickType.SHIFT_LEFT,null,true);
  test(l,plugin,top,player,27,ClickType.DROP,UpgradeCurrency.PLAYER_POINTS,true);
  test(l,plugin,top,player,27,ClickType.CONTROL_DROP,UpgradeCurrency.PLAYER_POINTS,true);
  test(l,plugin,top,player,27,ClickType.RIGHT,UpgradeCurrency.EXPERIENCE,true);
  test(l,plugin,top,player,27,ClickType.MIDDLE,null,true);
  test(l,plugin,top,player,28,ClickType.DROP,null,true);
  test(l,plugin,top,player,28,ClickType.LEFT,null,true);
  System.out.println("Actual MenuListener dispatched left/right=XP, drop=points; shift and later locked slots do not buy. Mock test only.");
 }
 static void test(MenuListener l,PrismEnderChest plugin,Inventory top,Player p,int slot,ClickType click,UpgradeCurrency expected,boolean cancel){
  plugin.s.count=0; plugin.s.last=null;InventoryClickEvent e=new InventoryClickEvent();e.view=()->top;e.human=p;e.slot=slot;e.click=click;l.onClick(e);
  if(e.cancelled!=cancel||plugin.s.last!=expected||plugin.s.count!=(expected==null?0:1))throw new AssertionError(click+" / "+slot+" got "+plugin.s.last);
 }
}'''
}
# Player implements CommandSender in the real API; verifier needs this relation.
files['org/bukkit/entity/Player.java']='package org.bukkit.entity; public interface Player extends HumanEntity,org.bukkit.command.CommandSender { org.bukkit.inventory.PlayerInventory getInventory(); boolean hasPermission(String p); }'
for name,text in files.items():p=src/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(text)
with ZipFile(jar) as z:
 for name in ['ru/musd348/prismec/menu/MenuListener.class','ru/musd348/prismec/menu/DropClick.class']:
  p=out/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(name))
cmd=[java,'-cp',ecj,'org.eclipse.jdt.internal.compiler.batch.Main','-21','-encoding','UTF-8','-classpath',str(out),'-d',str(out)]+[str(p) for p in src.rglob('*.java')]
subprocess.run(cmd,check=True);subprocess.run([java,'-Xverify:all','-cp',str(out),'TestDispatch'],check=True)

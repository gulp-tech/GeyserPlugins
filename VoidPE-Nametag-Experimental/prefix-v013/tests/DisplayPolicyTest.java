package ru.voidpe.nametag;
public class DisplayPolicyTest {
 public static void main(String[] args) {
  assert DisplayPolicy.near(25); assert !DisplayPolicy.near(25.0001); assert !DisplayPolicy.near(Double.NaN);
  assert DisplayPolicy.rank("knyaz", null).equals("Князь");
  assert DisplayPolicy.rank("my_new_rank", null).equals("my_new_rank");
  assert DisplayPolicy.rank("owner", "&cНачальник").equals("Начальник");
  assert DisplayPolicy.safe("§c\ue312Joe\n").equals("Joe");
  assert DisplayPolicy.prefix("&f\ue301&r ").equals("§f\ue301§r");
  assert DisplayPolicy.prefix("&#FF5555VIP").equals("§cVIP");
  assert DisplayPolicy.prefix("§x§f§f§5§5§5§5VIP").equals("§cVIP");
  assert DisplayPolicy.prefix("&f  ").equals("");
  assert DisplayPolicy.prefix("X\nY").equals("XY");
  String custom=DisplayPolicy.format("§f\ue301§r",true,"Name",20,"Android",10,true);
  assert custom.startsWith("§f\ue301§r§r\n§bName") && !custom.contains("»") && custom.contains("Android");
  String near=DisplayPolicy.format("Князь","zbhka",23.1,"Windows",33,true);
  String far=DisplayPolicy.format("Князь","zbhka",23.1,"Windows",33,false);
  assert near.contains("24 ❤") && near.contains("Windows") && near.contains("33");
  assert !far.contains("❤") && !far.contains("Windows") && !far.contains("33");
  System.out.println("Nametag formatting: threshold, health, ping, unknown ranks and glyph removal passed");
 }
}

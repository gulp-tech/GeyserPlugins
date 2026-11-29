import java.nio.file.*;
import java.lang.reflect.*;
import com.google.gson.*;
import org.geysermc.api.Geyser;
import org.geysermc.geyser.api.GeyserApi;
import org.geysermc.geyser.api.util.Identifier;
import org.geysermc.geyser.registry.mappings.definition.ItemDefinitionReaders;
import org.geysermc.geyser.api.item.custom.v2.component.java.JavaItemDataComponents;
import java.util.HashSet;
import java.util.Set;
public class ParseMappings {
 public static void main(String[] args) throws Exception {
  Geyser.set((GeyserApi)Proxy.newProxyInstance(GeyserApi.class.getClassLoader(),new Class[]{GeyserApi.class},(proxy,method,a)-> {
   if (!method.getName().equals("provider")) throw new UnsupportedOperationException(method.toString());
   Class<?> api=(Class<?>)a[0]; Object[] params=(Object[])a[1];String name=api.getName();String impl;
   if(name.equals("org.geysermc.geyser.api.util.Identifier")) {
    Class<?> key=Class.forName("org.geysermc.geyser.platform.spigot.shaded.net.kyori.adventure.key.Key");
    Object k=key.getMethod("key",String.class,String.class).invoke(null,params[0],params[1]);
    return Class.forName("org.geysermc.geyser.impl.IdentifierImpl").getConstructors()[0].newInstance(k);
   }
   if(name.equals("org.geysermc.geyser.api.item.custom.v2.component.ItemDataComponent")) impl="org.geysermc.geyser.item.custom.impl.ItemDataComponentImpl";
   else if(name.equals("org.geysermc.geyser.api.item.custom.v2.CustomItemDefinition$Builder")) impl="org.geysermc.geyser.item.custom.GeyserCustomItemDefinition$Builder";
   else if(name.equals("org.geysermc.geyser.api.item.custom.v2.CustomItemBedrockOptions$Builder")) impl="org.geysermc.geyser.item.custom.GeyserCustomItemBedrockOptions$Builder";
   else if(name.equals("org.geysermc.geyser.api.item.custom.v2.CustomItemIcons$Builder")) impl="org.geysermc.geyser.item.custom.GeyserCustomItemIcons$Builder";
   else throw new IllegalStateException(name);
   Constructor<?> ctor=Class.forName(impl).getDeclaredConstructors()[0];ctor.setAccessible(true);return ctor.newInstance(params);
  }));
  JsonObject root=JsonParser.parseString(Files.readString(Path.of(args[0]))).getAsJsonObject();
  JsonArray entries=root.getAsJsonObject("items").getAsJsonArray("minecraft:potion");
  Set<String> models=new HashSet<>(); Set<String> ids=new HashSet<>();
  for(JsonElement def:entries) {
   def.getAsJsonObject().remove("display_name");
   ItemDefinitionReaders.readDefinition(def,Identifier.of("minecraft:potion"),null,(key,value)->{
    if (!key.toString().equals("minecraft:potion")) throw new AssertionError(key);
    if (!models.add(value.model().toString())) throw new AssertionError("duplicate model");
    if (!ids.add(value.bedrockIdentifier().toString())) throw new AssertionError("duplicate id");
    if (!Integer.valueOf(64).equals(value.components().get(JavaItemDataComponents.MAX_STACK_SIZE))) throw new AssertionError("stack size");
   },"test");
  }
  if(models.size()!=5) throw new AssertionError("expected 5 models");
  System.out.println("Geyser 2.12.1 item definition reader accepted 5 models at 64. Mock API; no registration/client test.");
 }
}

package ru.voidpe.nametag;
import java.util.*;
import org.bukkit.Bukkit;
import org.bukkit.plugin.Plugin;
import org.geysermc.api.util.BedrockPlatform;
import org.geysermc.floodgate.api.FloodgateApi;
import org.geysermc.floodgate.util.DeviceOs;
import org.geysermc.geyser.session.GeyserSession;
import org.geysermc.geyser.session.auth.BedrockClientData;
public final class DeviceDetectorTest {
 static void eq(String actual,String expected){if(!actual.equals(expected))throw new AssertionError(actual+" != "+expected);}
 static class MockPlugin implements Plugin {public boolean isEnabled(){return true;}}
 public static void main(String[] args){
  String[][] values={
   {"GOOGLE","SM-S928B","Android"},{"ANDROID",null,"Android"},
   {"IOS","iPhone16,2","iPhone"},{"IOS","iPad14,3","iPad"},{"IOS","","iOS"},
   {"IOS","MacBook","iOS"},{"OSX","MacBookPro","macOS"},{"GOOGLE","iPhone16,2","Android"},
   {"UWP","Xbox Series X","Xbox"},{"UWP","XboxOne","Xbox"},{"UWP","Desktop","Windows"},
   {"WIN32","Xbox controller","Windows"},{"XBOX",null,"Xbox"},
   {"PS4",null,"PlayStation"},{"NX",null,"Nintendo Switch"},{"LINUX",null,"Linux"},
   {"AMAZON",null,"Amazon Fire"},{"WINDOWS_PHONE",null,"Windows Phone"},{"TVOS",null,"Apple TV"},
   {"GEARVR",null,"Gear VR"},{"HOLOLENS",null,"HoloLens"},{"DEDICATED",null,"Bedrock"},
   {"UNKNOWN","iPhone","Bedrock"},{null,null,"Bedrock"},{"NEW","untrusted","Bedrock"}
  };
  for(String[] v:values)eq(DeviceDetector.classify(v[0],v[1]),v[2]);
  eq(DeviceDetector.label(null),"Неизвестно");
  GeyserSession s=new GeyserSession();s.device=BedrockPlatform.IOS;s.clientData=new BedrockClientData();s.clientData.model="iPhone16,2";
  eq(DeviceDetector.label(s),"iPhone");s.clientData=null;eq(DeviceDetector.label(s),"iOS");s.device=BedrockPlatform.UNKNOWN;eq(DeviceDetector.label(s),"Bedrock");
  GeyserSession missing=new GeyserSession(){@Override public BedrockClientData getClientData(){throw new NoSuchMethodError("simulated");}};
  missing.device=BedrockPlatform.GOOGLE;eq(DeviceDetector.label(missing),"Android");
  GeyserSession invalid=new GeyserSession(){@Override public BedrockPlatform platform(){throw new IllegalStateException("simulated");}};
  eq(DeviceDetector.label(invalid),"Bedrock");
  MockPlugin plugin=new MockPlugin();Bukkit.manager=name->name.equals("floodgate")?plugin:null;
  FloodgateDevices fallback=new FloodgateDevices();UUID java=UUID.randomUUID(), bedrock=UUID.randomUUID();
  FloodgateApi.players.put(bedrock,()->DeviceOs.GOOGLE);
  eq(fallback.label(java),"Java");eq(fallback.label(bedrock),"Android");
  FloodgateApi.players.put(bedrock,null);eq(fallback.label(bedrock),"Bedrock");
  FloodgateApi.players.put(bedrock,()->DeviceOs.UNKNOWN);eq(fallback.label(bedrock),"Bedrock");
  Bukkit.manager=name->null;eq(new FloodgateDevices().label(java),"Неизвестно");
  System.out.println("Device detection: 24 cases, model fallback, Floodgate/Java/unknown passed");
 }
}

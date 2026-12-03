package ru.voidpe.geyser.commands;
import java.util.*;
import org.cloudburstmc.protocol.bedrock.data.command.*;
import org.geysermc.geyser.api.event.downstream.ServerDefineCommandsEvent;
public final class RealGeyserRecordTest {
    public static void main(String[] args) throws Exception {
        Class<?> type=Class.forName("org.geysermc.geyser.translator.protocol.java.JavaCommandsTranslator$BedrockCommandInfo");
        var constructor=type.getDeclaredConstructor(String.class,String.class,CommandOverloadData[].class); constructor.setAccessible(true);
        CommandParamData param=new CommandParamData(); param.setName("home"); param.setType(CommandParam.STRING);
        var overloads=new CommandOverloadData[] {new CommandOverloadData(false,new CommandParamData[]{param})};
        var info=(ServerDefineCommandsEvent.CommandInfo)constructor.newInstance("home", "Home", overloads);
        var cfg=new CommandConfig(true,1,100,100,8,2,1200,false);
        assert CommandGraph.attach(List.of(info),Map.of(),cfg,null).size()==1;
        assert param.getEnumData().isSoft();
        System.out.println("Real Geyser BedrockCommandInfo reflection and hook passed");
    }
}

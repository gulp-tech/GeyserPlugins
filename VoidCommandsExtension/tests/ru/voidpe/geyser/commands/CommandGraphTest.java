package ru.voidpe.geyser.commands;

import java.util.*;
import org.cloudburstmc.protocol.bedrock.data.command.*;
import org.geysermc.geyser.api.event.downstream.ServerDefineCommandsEvent;

public final class CommandGraphTest {
    static class Info implements ServerDefineCommandsEvent.CommandInfo {
        String name; CommandOverloadData[] params;
        Info(String n, CommandParamData... args) {name=n; params=new CommandOverloadData[]{new CommandOverloadData(false,args)};}
        public String name(){return name;} public String description(){return "";} public CommandOverloadData[] paramData(){return params;}
    }
    static CommandParamData param(CommandParam t){CommandParamData p=new CommandParamData();p.setName("argument");p.setType(t);return p;}
    public static void main(String[] args) {
        CommandParamData home=param(CommandParam.STRING), home2=param(CommandParam.STRING), target=param(CommandParam.TARGET), unknown=param(CommandParam.STRING), text=param(CommandParam.MESSAGE), warp=param(CommandParam.STRING);
        List<Info> infos=List.of(new Info("essentials:home",home,home2),new Info("tpa",target),new Info("deluxemenus",unknown),new Info("msg",text),new Info("warp",warp));
        CommandConfig cfg=new CommandConfig(true,4,1024,100,8,2,6000,false);
        List<DynamicParam> result=CommandGraph.attach(infos,Map.of(),cfg,null);
        assert result.size()==2 : result;
        assert home.getEnumData()!=null && home.getEnumData().isSoft();
        assert warp.getEnumData()!=null && warp.getEnumData().isSoft();
        assert home2.getEnumData()==null && target.getEnumData()==null && unknown.getEnumData()==null && text.getEnumData()==null;
        assert result.stream().anyMatch(x->x.completionLine(Map.of()).equals("essentials:home "));
        System.out.println("CommandGraphTest: first argument only, native targets and unknown commands unchanged");
    }
}

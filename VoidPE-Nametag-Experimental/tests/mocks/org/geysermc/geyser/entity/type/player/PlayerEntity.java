package org.geysermc.geyser.entity.type.player;
import org.cloudburstmc.protocol.bedrock.data.entity.EntityFlag;
public class PlayerEntity {
 public boolean valid=true, invisible; public int javaId; public long bedrockId; public String name="name";
 public boolean isValid(){return valid;} public int getEntityId(){return javaId;} public String getNametag(){return name;}
 public boolean getFlag(EntityFlag flag){return invisible && flag==EntityFlag.INVISIBLE;}
 public long geyserId(){return bedrockId;}
}

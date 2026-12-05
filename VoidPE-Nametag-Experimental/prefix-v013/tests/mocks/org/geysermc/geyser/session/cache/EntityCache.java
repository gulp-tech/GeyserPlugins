package org.geysermc.geyser.session.cache;
import java.util.*; import org.geysermc.geyser.entity.type.player.PlayerEntity;
public class EntityCache { public final Map<UUID,PlayerEntity> players=new HashMap<>(); public PlayerEntity getPlayerEntity(UUID id){return players.get(id);} }

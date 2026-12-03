package org.bukkit.entity;
import org.bukkit.Location; import java.util.UUID;
public interface Player {UUID getUniqueId(); int getEntityId(); String getName(); double getHealth(); int getPing(); Location getLocation(); boolean canSee(Player p);}

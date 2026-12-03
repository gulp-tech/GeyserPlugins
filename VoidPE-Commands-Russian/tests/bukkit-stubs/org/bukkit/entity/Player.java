package org.bukkit.entity;
public interface Player {
    boolean isOp();
    boolean hasPermission(String permission);
    boolean isPermissionSet(String permission);
    void sendMessage(String text);
}

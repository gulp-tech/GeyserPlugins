package org.bukkit.entity;
import java.util.Set;
public interface Entity { Set<String> getScoreboardTags(); boolean addScoreboardTag(String tag); void remove(); }

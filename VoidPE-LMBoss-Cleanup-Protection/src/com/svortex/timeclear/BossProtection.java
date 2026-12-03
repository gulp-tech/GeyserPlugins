package com.svortex.timeclear;

import org.bukkit.entity.LivingEntity;

/** Only applies to Svortex's mob removal and mob counting paths. */
public final class BossProtection {
    public static final String TAG = "voidpe.lmboss.protected";
    private BossProtection() {}
    public static boolean isUnprotectedLiving(Object entity) {
        return entity instanceof LivingEntity
                && !((LivingEntity) entity).getScoreboardTags().contains(TAG);
    }
}

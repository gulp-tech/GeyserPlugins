package ru.voidpe.boar;

import ac.boar.anticheat.Boar;
import ac.boar.anticheat.check.api.BaseCheck;
import ac.boar.anticheat.player.BoarPlayer;
import org.cloudburstmc.protocol.bedrock.data.GameType;
import org.cloudburstmc.protocol.bedrock.data.InputMode;

/** Independent experimental alert, never included in the kick policy. */
public final class HitboxMonitor {
    private final BoarPlayer player;
    private final BaseCheck check;
    private final HitboxWindow window = new HitboxWindow();
    public HitboxMonitor(BoarPlayer player) {
        this.player = player;
        this.check = new BaseCheck(player, "Hitbox", "A", true);
    }
    public void observe(float distance, boolean uncertain) {
        boolean eligible = !uncertain && player.inputMode == InputMode.MOUSE
                && (player.gameType == GameType.SURVIVAL || player.gameType == GameType.ADVENTURE)
                && !Boar.getConfig().disabledChecks().contains("Hitbox")
                && !Boar.getConfig().disabledChecks().contains("Hitbox-A");
        if (window.record(eligible, distance == Float.MAX_VALUE, System.nanoTime())) {
            check.fail("5 атак подряд не пересекли рассчитанный хитбокс; требуется проверка");
        }
    }
}

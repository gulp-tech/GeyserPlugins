package ru.voidpe.pnx.combat;

import java.util.*;

/** PNX dimensions can share a folder; unqualified names denote the overworld only. */
final class WorldRules {
    static boolean matches(Collection<String> entries, String folder, int dimension) {
        if (folder == null) return false;
        String qualified = folder + "@" + dimension;
        for (String entry : entries) {
            if (entry == null) continue;
            String name = entry.trim();
            if (name.equalsIgnoreCase(qualified) || (dimension == 0 && name.equalsIgnoreCase(folder))) return true;
        }
        return false;
    }
    private WorldRules() {}
}

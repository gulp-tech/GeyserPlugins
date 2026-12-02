package com.voidpe.itemappearance;

import java.util.Locale;

/** Only these explicitly identified plugin items may be assigned a model. */
public final class ModelDecision {
    private ModelDecision() {}
    public static int target(String material, Byte coreFlag, String keyType, String itemType, String talismanId, Integer current) {
        int target = 0;
        if ("PLAYER_HEAD".equals(material) && coreFlag != null && coreFlag.byteValue() == 1) {
            target = 731001;
        } else if ("TOTEM_OF_UNDYING".equals(material) && "talisman".equals(itemType) && talismanId != null) {
            switch (talismanId) {
                case "rock": target = 730001; break;
                case "krait": target = 730002; break;
                case "dionysus": target = 730003; break;
                case "pufferfish": target = 730004; break;
                case "cobra": target = 730005; break;
                case "aegis": target = 730006; break;
                case "rocket": target = 730007; break;
                default: break;
            }
        } else if ("TRIPWIRE_HOOK".equals(material) && keyType != null) {
            switch (keyType.toLowerCase(Locale.ROOT)) {
                case "talisman": target = 732001; break;
                case "resource": target = 732002; break;
                case "sphere": target = 732003; break;
                case "potion": target = 732004; break;
                default: break;
            }
        }
        // Preserve other plugins' assigned models. A matching model is a no-op.
        if (target == 0 || (current != null && current.intValue() != target)) return 0;
        return target;
    }
}

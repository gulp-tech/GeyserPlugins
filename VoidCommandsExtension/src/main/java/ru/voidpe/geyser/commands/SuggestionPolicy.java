package ru.voidpe.geyser.commands;

import java.util.Locale;
import java.util.Set;

/** Narrow, documented set of player-facing commands. Never adds commands to the graph. */
final class SuggestionPolicy {
    private static final Set<String> COMMANDS = Set.of(
            "home", "delhome", "warp", "tpa", "tpahere", "pay", "msg", "tell", "w", "r", "reply",
            "kit", "kits", "mail", "skin", "clan", "clans", "клан", "wcity", "wardencity", "warden");
    private SuggestionPolicy() { }
    static String root(String name) {
        String root = name.toLowerCase(Locale.ROOT);
        int colon = root.indexOf(':');
        return colon >= 0 ? root.substring(colon + 1) : root;
    }
    static boolean supports(String name) { return COMMANDS.contains(root(name)); }
    static boolean isPlayerTarget(String name) { return Set.of("tpa", "tpahere").contains(root(name)); }
    static boolean isHome(String name) { return Set.of("home", "delhome").contains(root(name)); }
    static boolean isClan(String name) { return Set.of("clan", "clans", "клан").contains(root(name)); }
}

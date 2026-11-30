/*
 * This file is part of ChatEx, distributed under GPL-2.0-or-later.
 * Copyright (C) 2026 ChatEx contributors.
 */
package de.jeter.chatex.utils;

/** Pure transformation for the optional Bedrock chat badge experiment.
 * Never modifies LuckPerms metadata, TAB, nametags or chat recipients.
 */
public final class VoidPEChatBadges {
    private static final String[] LABELS = {
        "OWNER", "ZAM.OWNER", "GL.ADMIN", "DEVELOPER", "ADMIN",
        "CURATOR.SOSTAVA", "CURATOR.MEDIA", "CT.MODERATOR", "MEDIA-SPECIAL", "MODERATOR",
        "HELPER", "BUILDER", "ML.HELPER", "GHOST", "TIKTOK", "YOUTUBE", "ROCKET", "MAGISTER",
        "MOON", "NEO", "PALADIN", "GUARDIAN", "METEOR", "STAR"
    };
    private VoidPEChatBadges() {}

    /** Replace exactly one configured %prefix with a marker and text fallback at the start.
     * Unknown, multiple or absent glyphs/prefix placeholders are left unchanged.
     */
    public static String overlayTemplate(String format, String prefix, boolean enabled) {
        if (!enabled || format == null || prefix == null || !format.contains("%prefix")) return format;
        if (format.indexOf("%prefix") != format.lastIndexOf("%prefix")) return format;
        int found = -1;
        for (int i = 0; i < prefix.length(); i++) {
            char c = prefix.charAt(i);
            if (c >= '\uE301' && c <= '\uE318') {
                if (found != -1) return format;
                found = c - '\uE301';
            }
        }
        if (found < 0) return format;
        char marker = (char) ('\uE401' + found);
        // A visible fallback helps Java clients and clients without our UI; marker is a PUA
        // character and may appear as a missing-glyph square without the Bedrock pack.
        return "\u00a7f" + marker + "[" + LABELS[found] + "]\u00a7r " + format.replace("%prefix", "");
    }

    /** The markers are reserved for the server; strip them from player messages to reduce spoofing. */
    public static String stripMarkers(String message) {
        if (message == null || message.isEmpty()) return message;
        StringBuilder result = new StringBuilder(message.length());
        for (int i = 0; i < message.length(); i++) {
            char c = message.charAt(i);
            if (c < '\uE401' || c > '\uE418') result.append(c);
        }
        return result.toString();
    }
}

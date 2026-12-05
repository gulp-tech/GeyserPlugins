package ru.voidpe.nametag;

import java.util.Locale;
import java.util.Map;

/** Pure formatting. No permissions, commands, or player state is modified. */
final class DisplayPolicy {
    private static final Map<String, String> GROUPS = Map.ofEntries(
        Map.entry("default", "Игрок"), Map.entry("owner", "Владелец"),
        Map.entry("zam.owner", "Зам. владельца"), Map.entry("gl.admin", "Главный админ"),
        Map.entry("developer", "Разработчик"), Map.entry("admin", "Админ"),
        Map.entry("curator.sostava", "Куратор состава"), Map.entry("curator.media", "Куратор медиа"),
        Map.entry("ct.moderator", "Ст. модератор"), Map.entry("moderator", "Модератор"),
        Map.entry("helper", "Хелпер"), Map.entry("ml.helper", "Мл. хелпер"),
        Map.entry("builder", "Строитель"), Map.entry("media-special", "Медиа"),
        Map.entry("tt", "TikTok"), Map.entry("yt", "YouTube"), Map.entry("ghost", "Ghost"),
        Map.entry("rocket", "Rocket"), Map.entry("magister", "Magister"), Map.entry("moon", "Moon"),
        Map.entry("neo", "Neo"), Map.entry("paladin", "Paladin"), Map.entry("guardian", "Guardian"),
        Map.entry("meteor", "Meteor"), Map.entry("star", "Star"),
        Map.entry("strannik", "Странник"), Map.entry("geroy", "Герой"), Map.entry("rycar", "Рыцарь"),
        Map.entry("baron", "Барон"), Map.entry("lord", "Лорд"), Map.entry("knyaz", "Князь"),
        Map.entry("imperator", "Император"), Map.entry("stazher", "Стажёр"), Map.entry("kurator", "Куратор")
    );
    static String rank(String group, String display) {
        String key = group == null ? "" : group.toLowerCase(Locale.ROOT);
        String text = safe(display);
        if (text.isBlank()) text = safe(GROUPS.getOrDefault(key, group));
        return text.isBlank() ? "Игрок" : text;
    }
    static String safe(String in) {
        if (in == null) return "";
        StringBuilder b = new StringBuilder();
        for (int i=0;i<in.length() && b.length()<40;i++) {
            char c=in.charAt(i);
            if ((c=='§' || c=='&') && i+1<in.length()) {
                if (in.charAt(i+1)=='#' && i+7<in.length() && in.substring(i+2,i+8).matches("[0-9a-fA-F]{6}")) i+=7;
                else i++;
                continue;
            }
            if (!Character.isISOControl(c) && Character.getType(c)!=Character.PRIVATE_USE && !Character.isSurrogate(c)) b.append(c);
        }
        return b.toString().trim();
    }
    // LuckPerms prefix is trusted for content, but keep it to one bounded line.
    // Retain private-use glyphs used by the already-installed Bedrock resource packs.
    static String prefix(String in) {
        if (in == null) return "";
        StringBuilder out = new StringBuilder();
        boolean visible = false;
        for (int i=0; i<in.length() && out.length()<256;) {
            char c=in.charAt(i);
            if ((c=='&' || c=='§') && i+1<in.length()) {
                char next=Character.toLowerCase(in.charAt(i+1));
                if (next=='#' && i+8<=in.length() && in.substring(i+2,i+8).matches("[0-9a-fA-F]{6}")) {
                    out.append(nearestColor(Integer.parseInt(in.substring(i+2,i+8),16))); i+=8; continue;
                }
                // Java's §x§R§R§G§G§B§B legacy hex sequence.
                if (next=='x' && i+14<=in.length()) {
                    StringBuilder hex=new StringBuilder(); boolean good=true;
                    for(int n=0;n<6;n++) { char marker=in.charAt(i+2+n*2), digit=in.charAt(i+3+n*2);
                        if ((marker!='§' && marker!='&') || Character.digit(digit,16)<0) {good=false;break;} hex.append(digit); }
                    if(good) { out.append(nearestColor(Integer.parseInt(hex.toString(),16)));i+=14;continue; }
                }
                if ("0123456789abcdefklmnor".indexOf(next)>=0) {out.append('§').append(next);i+=2;continue;}
            }
            int cp=in.codePointAt(i); i+=Character.charCount(cp);
            if (Character.isISOControl(cp) || Character.getType(cp)==Character.SURROGATE) continue;
            out.appendCodePoint(cp); if (!Character.isWhitespace(cp)) visible=true;
        }
        return visible ? out.toString().strip() : "";
    }
    private static String nearestColor(int rgb) {
        int[] colors={0x000000,0x0000aa,0x00aa00,0x00aaaa,0xaa0000,0xaa00aa,0xffaa00,0xaaaaaa,
                      0x555555,0x5555ff,0x55ff55,0x55ffff,0xff5555,0xff55ff,0xffff55,0xffffff};
        String codes="0123456789abcdef"; int best=0; long score=Long.MAX_VALUE;
        for(int i=0;i<colors.length;i++) {int c=colors[i];int r=((rgb>>16)&255)-((c>>16)&255),g=((rgb>>8)&255)-((c>>8)&255),b=(rgb&255)-(c&255);long d=(long)r*r+(long)g*g+(long)b*b;if(d<score){score=d;best=i;}}
        return "§"+codes.charAt(best);
    }
    static String rankColor(String rank) {
        return switch (safe(rank).toLowerCase(Locale.ROOT)) {
            case "князь", "knyaz", "admin", "админ", "владелец", "owner" -> "§c";
            case "лорд", "lord", "moon" -> "§b";
            case "герой", "geroy" -> "§a";
            case "magister", "neo" -> "§d";
            case "рыцарь", "rycar", "star" -> "§e";
            default -> "§6";
        };
    }
    static String format(String rank, String name, double health, String platform, int ping, boolean near) {
        return format(rank, false, name, health, platform, ping, near);
    }
    static String format(String rank, boolean isPrefix, String name, double health, String platform, int ping, boolean near) {
        StringBuilder b = isPrefix
            ? new StringBuilder(prefix(rank)).append("§r\n§b").append(safe(name))
            : new StringBuilder("§b» ").append(rankColor(rank)).append(safe(rank)).append(" §b«\n§b").append(safe(name));
        if (near) {
            int hp=(int)Math.ceil(Math.max(0, Math.min(2048, health)));
            b.append("\n§c").append(hp).append(" ❤\n§b").append(safe(platform)).append(" §f| §bПинг: ")
              .append(ping < 0 ? "—" : String.valueOf(Math.min(9999,ping)));
        }
        return b.toString();
    }
    static boolean near(double squaredDistance) { return Double.isFinite(squaredDistance) && squaredDistance<=25.0; }
}

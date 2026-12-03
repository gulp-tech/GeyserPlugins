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
    static String platform(String raw) {
        if(raw==null) return "Неизвестно";
        return switch(raw.toUpperCase(Locale.ROOT)) {
            case "GOOGLE", "ANDROID" -> "Android"; case "IOS" -> "iOS";
            case "WINDOWS", "WIN32", "UWP", "WINDOWS_PHONE" -> "Windows"; case "OSX", "MACOS" -> "macOS";
            case "XBOX" -> "Xbox"; case "PLAYSTATION", "PLAYSTATION_4", "PS4" -> "PlayStation";
            case "NINTENDO", "NX" -> "Switch"; case "AMAZON" -> "Fire"; case "JAVA" -> "Java";
            default -> "Bedrock";
        };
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
        StringBuilder b = new StringBuilder("§b» ").append(rankColor(rank)).append(safe(rank)).append(" §b«\n§b").append(safe(name));
        if (near) {
            int hp=(int)Math.ceil(Math.max(0, Math.min(2048, health)));
            b.append("\n§c").append(hp).append(" ❤\n§b").append(safe(platform)).append(" §f| §bПинг: ")
              .append(ping < 0 ? "—" : String.valueOf(Math.min(9999,ping)));
        }
        return b.toString();
    }
    static boolean near(double squaredDistance) { return Double.isFinite(squaredDistance) && squaredDistance<=25.0; }
}

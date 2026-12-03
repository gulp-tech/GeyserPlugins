import ru.voidpe.geyser.description.RussianCommandDescriptions;
public class TestDescriptions {
    private static void same(String expected, String result) {
        if (!expected.equals(result)) throw new AssertionError("Expected [" + expected + "] got [" + result + "]");
    }
    public static void main(String[] args) {
        same("§6Телепортироваться на спавн", RussianCommandDescriptions.translate("english", "spawn"));
        same("§6Телепортироваться домой", RussianCommandDescriptions.translate("english", "HOME"));
        same("§6Телепортироваться домой", RussianCommandDescriptions.translate("english", "essentials:home"));
        same("§6Скопировать выделение", RussianCommandDescriptions.translate("copy", "/copy"));
        same("§6Скопировать выделение", RussianCommandDescriptions.translate("copy", "worldedit:copy"));
        same("English unknown", RussianCommandDescriptions.translate("English unknown", "unknown_command"));
        same("§6Команда сервера", RussianCommandDescriptions.translate("", "unknown_command"));
        same("§6Команда сервера", RussianCommandDescriptions.translate("Registered MyCommand Command", "unknown_command"));
        same("§6Команда сервера", RussianCommandDescriptions.translate("DeluxeMenus main commands", "unknown_command"));
        same("§6Открыть аукцион", RussianCommandDescriptions.translate("Auction house", "auction"));
        same("§6Открыть меню кастомных блоков", RussianCommandDescriptions.translate("Registered MyCommand Command", "custom_blocks"));
        same("§6Управление меню сервера", RussianCommandDescriptions.translate("DeluxeMenus main commands", "dm"));
        System.out.println("Description mappings and unknown-command fallback passed");
    }
}

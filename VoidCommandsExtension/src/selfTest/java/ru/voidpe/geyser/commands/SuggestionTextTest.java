package ru.voidpe.geyser.commands;

import java.util.List;
import java.util.HashMap;
import java.util.Map;
import java.util.concurrent.atomic.AtomicInteger;

public final class SuggestionTextTest {
    public static void main(String[] args) {
        List<String> cleaned = SuggestionText.clean(List.of("  base  ", "base", "bad\nhome", "", "   ", "abc\0def"), 10);
        assert cleaned.equals(List.of("base")) : cleaned;
        assert SuggestionText.clean(List.of("a", "b", "c"), 2).equals(List.of("a", "b"));
        assert SuggestionText.clean(null, 10).isEmpty();
        assert !SuggestionText.enumName("a:b", 0, 0).equals(SuggestionText.enumName("a_b", 0, 0));
        assert SuggestionText.commandLine("home", List.of()).equals("home ");
        assert SuggestionText.commandLine("/copy", List.of()).equals("/copy ");
        assert SuggestionText.commandLine("home", List.of("my home")).equals("home \"my home\" ");
        assert SuggestionText.clean(List.of("x".repeat(100)), 1).isEmpty();
        assert SuggestionPolicy.supports("Essentials:Home");
        assert SuggestionPolicy.supports("tpa");
        assert !SuggestionPolicy.supports("sethome");
        assert !SuggestionPolicy.supports("deluxemenus");
        assert SuggestionPolicy.isHome("essentials:delhome");
        assert SuggestionPolicy.isPlayerTarget("tpa");
        Map<String, List<String>> cache = new HashMap<>(); AtomicInteger calls = new AtomicInteger();
        assert SuggestionText.cachedCompletion(cache, "home ", () -> {calls.incrementAndGet(); return List.of(" base ", "base", "spawn");}, 10).equals(List.of("base", "spawn"));
        assert SuggestionText.cachedCompletion(cache, "home ", () -> {calls.incrementAndGet(); return List.of("wrong");}, 10).equals(List.of("base", "spawn"));
        assert calls.get() == 1;
        assert SuggestionText.cachedCompletion(cache, "warp ", () -> {calls.incrementAndGet(); return null;}, 10).isEmpty();
        assert calls.get() == 2;
        try { SuggestionText.cachedCompletion(cache, "failed ", () -> {throw new IllegalStateException();}, 10); throw new AssertionError(); }
        catch (IllegalStateException expected) { }
        assert !cache.containsKey("failed ");
        System.out.println("SuggestionTextTest passed");
    }
}

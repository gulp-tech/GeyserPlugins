package de.jeter.chatex.utils;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;

class VoidPEChatBadgesTest {
    private static final String FMT = " L | %lmclan_name% | %prefix%displayname%suffix: %message";
    @Test void ownerAtFrontPreservesMessageAndClan() {
        String out=VoidPEChatBadges.overlayTemplate(FMT,"&f\uE301&r ",true);
        assertTrue(out.startsWith("\u00a7f\uE401[OWNER]\u00a7r "));
        assertTrue(out.contains(" L | %lmclan_name% | %displayname%suffix: %message"));
        assertFalse(out.contains("%prefix"));
    }
    @Test void everyRankGetsUniqueMarker() {
        for(int i=1;i<=24;i++) {
            String out=VoidPEChatBadges.overlayTemplate(FMT,"&f"+(char)(0xE300+i)+"&r ",true);
            assertTrue(out.contains(String.valueOf((char)(0xE400+i))));
        }
    }
    @Test void noPrefixUnknownAndDisabledAreUntouched() {
        assertEquals(FMT,VoidPEChatBadges.overlayTemplate(FMT,"",true));
        assertEquals(FMT,VoidPEChatBadges.overlayTemplate(FMT,"&fplain",true));
        assertEquals(FMT,VoidPEChatBadges.overlayTemplate(FMT,"\uE319",true));
        assertEquals(FMT,VoidPEChatBadges.overlayTemplate(FMT,"\uE301",false));
        assertEquals("hello %message",VoidPEChatBadges.overlayTemplate("hello %message","\uE301",true));
        assertEquals(FMT,VoidPEChatBadges.overlayTemplate(FMT,"\uE301\uE302",true));
        assertEquals("%prefix %prefix",VoidPEChatBadges.overlayTemplate("%prefix %prefix","\uE301",true));
    }
    @Test void reservedMarkersRemovedFromPlayerText() {
        assertEquals("a\uE301bc",VoidPEChatBadges.stripMarkers("a\uE301\uE401b\uE418c"));
    }
}

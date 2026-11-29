package ru.voidpe.pnx.music;

/** Pure scheduling and world-selection rules; actual sounds are sent only to the player. */
final class MusicPolicy {
    static int periodTicks(int trackSeconds, int pauseSeconds) {
        long track = Math.max(5L, trackSeconds);
        long pause = Math.max(0L, pauseSeconds);
        return (int) Math.min(Integer.MAX_VALUE, (track + pause) * 20L);
    }

    static boolean isWorld(String configured, String actual) {
        return configured != null && actual != null && configured.equalsIgnoreCase(actual);
    }

    static boolean isWorld(String configured, String folder, String name, int dimension) {
        if (configured == null) return false;
        String text = configured.trim();
        int sep = text.lastIndexOf('@');
        int requested = 0;
        if (sep >= 0) {
            try { requested = Integer.parseInt(text.substring(sep + 1)); }
            catch (NumberFormatException e) { return false; }
            text = text.substring(0, sep);
        }
        if (text.isEmpty() || requested < 0 || requested > 2 || dimension != requested) return false;
        return isWorld(text, folder) || isWorld(text, name);
    }

    static float boundedVolume(double volume) {
        return !Double.isFinite(volume) ? 1.0f : (float) Math.max(0.0, Math.min(1.0, volume));
    }

    static float boundedPitch(double pitch) {
        return !Double.isFinite(pitch) ? 1.0f : (float) Math.max(0.0, Math.min(Float.MAX_VALUE, pitch));
    }

    private MusicPolicy() {}
}

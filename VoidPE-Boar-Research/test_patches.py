#!/usr/bin/env python3
"""Apply patches to a disposable Boar source copy; exercise the hotbar branch with stubs.

Usage: python3 test_patches.py UPSTREAM_SOURCE JAVA ECJ_JAR
ECJ_JAR must contain org.eclipse.jdt.internal.compiler.batch.Main.
This is not a whole-project build or integration test.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent


def run(*args, **kwargs):
    subprocess.run([str(a) for a in args], check=True, **kwargs)


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    upstream, java, ecj = map(pathlib.Path, sys.argv[1:])
    upstream, java, ecj = upstream.resolve(), java.resolve(), ecj.resolve()
    with tempfile.TemporaryDirectory(prefix="boar-patch-test-") as temp:
        work = pathlib.Path(temp) / "source"
        shutil.copytree(upstream, work, ignore=shutil.ignore_patterns(".git", "build", ".gradle"))
        for name in ("0001-observe-hotbar.patch", "0002-observe-default.patch"):
            patch = HERE / "patches" / name
            run("git", "apply", "--check", patch, cwd=work)
            run("git", "apply", patch, cwd=work)

        config = (work / "common/src/main/java/ac/boar/anticheat/config/Config.java").read_text()
        loader = (work / "common/src/main/java/ac/boar/anticheat/config/ConfigLoader.java").read_text()
        config_yml = (work / "common/src/main/resources/config.yml").read_text()
        assert "private boolean disableMitigations = true;" in config
        assert "\ndisable-mitigations: true\n" in config_yml
        assert 's.replace("disable-mitigations: true", "disable-mitigations: " + config.disableMitigations())' in loader
        for value in ("true", "false"):
            saved = config_yml.replace("disable-mitigations: true", "disable-mitigations: " + value)
            assert "\ndisable-mitigations: " + value + "\n" in saved

        code = (work / "common/src/main/java/ac/boar/anticheat/packets/player/PlayerInventoryPackets.java").read_text()
        start = code.index("if (!inventory.switchHeldSlot(packet.getHotbarSlot())")
        end = code.index("\n                }", start) + len("\n                }")
        fragment = code[start:end]
        fixture = '''
public final class HotbarTest {
    static class Inventory {
        boolean valid; int calls;
        boolean switchHeldSlot(int slot) { calls++; return valid; }
    }
    static class Packet { int getHotbarSlot() { return 1; } }
    static class Player { boolean observing; boolean disableMitigations() { return observing; } }
    static class Event { boolean cancelled; void setCancelled(boolean flag) { cancelled = flag; } }
    static void runBranch(Inventory inventory, Packet packet, Player player, Event event) {
        BODY
    }
    public static void main(String[] args) {
        for (boolean observing : new boolean[]{false, true}) {
            for (boolean valid : new boolean[]{false, true}) {
                Inventory inventory = new Inventory(); inventory.valid = valid;
                Player player = new Player(); player.observing = observing;
                Event event = new Event();
                runBranch(inventory, new Packet(), player, event);
                if (inventory.calls != 1 || event.cancelled != (!valid && !observing))
                    throw new AssertionError("observing=" + observing + ", valid=" + valid);
            }
        }
        System.out.println("hotbar branch: 4 stub scenarios passed");
    }
}
'''.replace("BODY", fragment)
        classes = pathlib.Path(temp) / "classes"
        classes.mkdir()
        source = pathlib.Path(temp) / "HotbarTest.java"
        source.write_text(fixture)
        run(java, "-cp", ecj, "org.eclipse.jdt.internal.compiler.batch.Main", "-21", "-d", classes, source)
        run(java, "-cp", classes, "HotbarTest")
        print("patches applied; default and config-save source checks passed")
        print("Note: tests use stubs; no Boar JAR was built or tested.")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Create the localization/name-only VoidAC JAR from the verified kick-test build.
Usage: python3 package_voidac_jar.py kick.jar patched-class-dir localized-class-dir output.jar
"""
import hashlib
import pathlib
import sys
import zipfile

EXPECTED = "99fb751e9d7514bfa3880716e69e54f19757bf8d7f1ee53fffd5be28a0672ec2"
PATCHED = {
    "ac/boar/geyser/GeyserBoar.class",
    "ac/boar/anticheat/alert/AlertViolationListener.class",
    "ac/boar/anticheat/config/Config.class",
    "ac/boar/anticheat/config/ConfigLoader.class",
    "ac/boar/anticheat/check/impl/badpackets/BadPacketA.class",
    "ac/boar/anticheat/check/impl/badpackets/BadPacketB.class",
    "ac/boar/anticheat/packets/input/AuthInputPackets.class",
    "ac/boar/anticheat/player/BoarPlayer.class",
}
LOCALIZED = "ru/voidpe/boar/KickListener.class"


def replace_once(data, old, new):
    if data.count(old) != 1: raise ValueError("unexpected template: " + repr(old))
    return data.replace(old, new)


def main():
    if len(sys.argv) != 5: sys.exit(__doc__)
    source, patched, localized, output = map(pathlib.Path, sys.argv[1:])
    if source.resolve() == output.resolve(): raise ValueError("must not overwrite original")
    if hashlib.sha256(source.read_bytes()).hexdigest() != EXPECTED: raise ValueError("unknown input JAR")
    replacements = {n: (patched / n).read_bytes() for n in PATCHED}
    replacements[LOCALIZED] = (localized / LOCALIZED).read_bytes()
    if any(not v.startswith(b"\xca\xfe\xba\xbe") for v in replacements.values()): raise ValueError("not a Java class")
    with zipfile.ZipFile(source) as src:
        infos=src.infolist(); names=[i.filename for i in infos]
        if len(names)!=len(set(names)) or not set(replacements).issubset(names): raise ValueError("unexpected ZIP contents")
        if any(v==src.read(k) for k,v in replacements.items()): raise ValueError("expected class was not modified")
        config = replace_once(src.read("config.yml"), b'prefix: "&3Boar &7>&r "', b'prefix: "&3VoidAC &7>&r "')
        config = replace_once(config,
            b'# This allows detected actions to reach the server without Boar cancelling packets, correcting blocks, rewinding movement, or kicking players.',
            b'# VoidAC kick policy is independent and may kick even when disable-mitigations is true.')
        replacements["config.yml"] = config
        replacements["extension.yml"] = replace_once(src.read("extension.yml"), b"name: Boar\n", b"name: VoidAC\n")
        with zipfile.ZipFile(output,"w") as dst:
            dst.comment=src.comment
            for info in infos: dst.writestr(info, replacements[info.filename] if info.filename in replacements else src.read(info))
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(output) as dst:
        if dst.testzip() is not None: raise ValueError("bad CRC")
        changes={n for n in src.namelist() if src.read(n)!=dst.read(n)}
        if changes!=set(replacements) or set(src.namelist())!=set(dst.namelist()): raise ValueError("unexpected changes")
    print("Modified only", sorted(changes))
    print("SHA-256", hashlib.sha256(output.read_bytes()).hexdigest())

if __name__ == "__main__": main()

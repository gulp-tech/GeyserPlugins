#!/usr/bin/env python3
"""Package exact upstream Boar build with the bytecode patches produced by PatchBoar.

Usage: python3 package_test_jar.py upstream.jar patched-classes-dir output.jar
This script intentionally refuses unrecognized JARs or unexpected archive contents.
"""
import hashlib
import pathlib
import sys
import zipfile

UPSTREAM_SHA256 = "2be7cd65718334249454d8bb3688fdd395e1ba479464eef605fc330a670ae0b7"
CLASSES = {
    "ac/boar/anticheat/packets/player/PlayerInventoryPackets.class",
    "ac/boar/anticheat/config/Config.class",
    "ac/boar/anticheat/config/ConfigLoader.class",
}


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    original, patched, output = map(pathlib.Path, sys.argv[1:])
    if original.resolve() == output.resolve():
        raise ValueError("Output must not overwrite upstream")
    raw = original.read_bytes()
    if hashlib.sha256(raw).hexdigest() != UPSTREAM_SHA256:
        raise ValueError("Unknown upstream JAR SHA-256; do not patch a different build")
    with zipfile.ZipFile(original) as src:
        infos = src.infolist()
        names = [i.filename for i in infos]
        if len(names) != len(set(names)):
            raise ValueError("duplicate ZIP entries")
        if any(n.upper().startswith("META-INF/") and n.upper().endswith((".SF", ".RSA", ".DSA", ".EC")) for n in names):
            raise ValueError("signed archive must not be modified")
        if not CLASSES.issubset(names) or "config.yml" not in names:
            raise ValueError("unexpected archive contents")
        replacements = {name: (patched / name).read_bytes() for name in CLASSES}
        for name, new in replacements.items():
            if not new.startswith(b"\xca\xfe\xba\xbe") or new == src.read(name):
                raise ValueError("invalid or unchanged class: " + name)
        config = src.read("config.yml")
        before, after = b"\ndisable-mitigations: false\n", b"\ndisable-mitigations: true\n"
        if config.count(before) != 1:
            raise ValueError("unexpected original config")
        replacements["config.yml"] = config.replace(before, after)
        license_name = "META-INF/BOAR-MIT-LICENSE.txt"
        if license_name in names:
            raise ValueError("license destination already exists")
        license_data = pathlib.Path(__file__).with_name("BOAR-LICENSE.txt").read_bytes()
        if hashlib.sha256(license_data).hexdigest() != "83de71bed7af0b1687655f08a014cb1ee713b2f48473effb40f42374db9c9871":
            raise ValueError("unexpected upstream license")
        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, "w") as dst:
            dst.comment = src.comment
            for info in infos:
                dst.writestr(info, replacements[info.filename] if info.filename in replacements else src.read(info))
            dst.writestr(license_name, license_data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(original) as src, zipfile.ZipFile(output) as dst:
        if dst.testzip() is not None:
            raise ValueError("output archive CRC failure")
        changed = {n for n in src.namelist() if src.read(n) != dst.read(n)}
        added = set(dst.namelist()) - set(src.namelist())
        if changed != set(replacements) or added != {license_name}:
            raise ValueError("unexpected changes: " + repr((changed, added)))
    print("Changed only:", ", ".join(sorted(changed)), "and added", license_name)
    print("Output SHA-256:", hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()

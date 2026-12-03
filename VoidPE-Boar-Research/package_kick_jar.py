#!/usr/bin/env python3
"""Package the kick-policy build from the exact, verified observation test JAR.
Usage: python3 package_kick_jar.py observation.jar patched-class-dir kick-class-dir output.jar
"""
import hashlib
import pathlib
import sys
import zipfile

EXPECTED = "eb257649812fae82dcca57ed0860acc6cf064e69221d4d3c7be8d0384ffcbde7"
TARGET = "ac/boar/geyser/GeyserBoar.class"
NEW = {
    "ru/voidpe/boar/KickSettings.class",
    "ru/voidpe/boar/KickWindow.class",
    "ru/voidpe/boar/KickListener.class",
    "ru/voidpe/boar/KickListener$Scheduler.class",
    "ru/voidpe/boar/KickBootstrap.class",
}


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    original, patched, classes, output = map(pathlib.Path, sys.argv[1:])
    if original.resolve() == output.resolve(): raise ValueError("must not overwrite original")
    if hashlib.sha256(original.read_bytes()).hexdigest() != EXPECTED: raise ValueError("unknown base JAR")
    changed = (patched / TARGET).read_bytes()
    added = {name: (classes / name).read_bytes() for name in NEW}
    if not changed.startswith(b"\xca\xfe\xba\xbe") or any(not b.startswith(b"\xca\xfe\xba\xbe") for b in added.values()):
        raise ValueError("invalid class")
    with zipfile.ZipFile(original) as src:
        infos = src.infolist()
        names = [i.filename for i in infos]
        if len(names) != len(set(names)) or TARGET not in names or NEW.intersection(names): raise ValueError("unexpected input structure")
        if changed == src.read(TARGET): raise ValueError("unmodified class")
        with zipfile.ZipFile(output, "w") as dst:
            dst.comment = src.comment
            for info in infos:
                dst.writestr(info, changed if info.filename == TARGET else src.read(info))
            for name in sorted(added):
                info = zipfile.ZipInfo(name, (1980, 2, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                dst.writestr(info, added[name])
    with zipfile.ZipFile(original) as src, zipfile.ZipFile(output) as dst:
        if dst.testzip() is not None: raise ValueError("CRC failure")
        changed_names = {n for n in src.namelist() if src.read(n) != dst.read(n)}
        added_names = set(dst.namelist()) - set(src.namelist())
        if changed_names != {TARGET} or added_names != NEW: raise ValueError("unexpected changes")
    print("Replaced:", changed_names, "added:", sorted(added_names))
    print("SHA-256:", hashlib.sha256(output.read_bytes()).hexdigest())


if __name__ == "__main__": main()

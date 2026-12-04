#!/bin/sh
# Build a non-release probe from the earlier Bedrock test JAR and run JVM tests.
# Arguments: JAVA ECJ_JAR ASM_CLASSPATH OLD_BEDROCK_JAR OUTPUT_JAR
set -eu
[ "$#" -eq 5 ] || { echo 'Expected JAVA ECJ_JAR ASM_CLASSPATH OLD_BEDROCK_JAR OUTPUT_JAR' >&2; exit 2; }
java=$1; ecj=$2; asm=$3; old=$4; output=$5
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/tools" "$tmp/classes" "$tmp/test"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$asm" -d "$tmp/tools" "$root/fix-prototype/PatchTileRaycast.java" "$root/fix-prototype/VerifyTilePatch.java"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$old" -d "$tmp/classes" "$root/fix-prototype/src/ru/voidpe/antiesp/TileVisibilityRaycast.java" "$root/tests/RaycastRegressionTest.java"
"$java" -Xverify:all -cp "$tmp/classes:$old" RaycastRegressionTest
"$java" -cp "$tmp/tools:$asm" PatchTileRaycast "$old" "$tmp/AsyncEngine.class"
python3 - "$old" "$tmp/AsyncEngine.class" "$tmp/classes/ru/voidpe/antiesp/TileVisibilityRaycast.class" "$tmp/probe.jar" <<'PY'
import hashlib,pathlib,sys,zipfile
old,patched,helper,out=map(pathlib.Path,sys.argv[1:])
if hashlib.sha256(old.read_bytes()).hexdigest()!='76979110f3958d4bcb35e2cd370ca0a79288e381be4d6ba21ec567ca9cafea31': raise ValueError('unexpected base JAR')
engine='games/cubi/raycastedantiesp/core/engine/AsyncEngine.class'
extra='ru/voidpe/antiesp/TileVisibilityRaycast.class'
with zipfile.ZipFile(old) as a:
    if extra in a.namelist() or engine not in a.namelist(): raise ValueError('unexpected entries')
    with zipfile.ZipFile(out,'w') as b:
        b.comment=a.comment
        for i in a.infolist():
            data=patched.read_bytes() if i.filename==engine else a.read(i)
            if i.filename=='plugin.yml':
                before=b'version: 0.7.2-Paper-0.10.2-VoidPE-Bedrock-test\n'
                if data.count(before)!=1: raise ValueError('unexpected version')
                data=data.replace(before,b'version: 0.7.2-Paper-0.10.2-VoidPE-PROBE-NOT-FOR-USE\n')
            b.writestr(i,data)
        b.writestr(extra,helper.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(old) as a,zipfile.ZipFile(out) as b:
    changed={n for n in a.namelist() if a.read(n)!=b.read(n)}
    if b.testzip() or changed!={engine,'plugin.yml'} or set(b.namelist())-set(a.namelist())!={extra}:raise ValueError('unexpected package modifications')
PY
"$java" -Xverify:all -cp "$tmp/tools:$asm" VerifyTilePatch "$old" "$tmp/probe.jar"
# Run against the actual helper and upstream raycast classes inside the probe JAR.
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$tmp/probe.jar" -d "$tmp/test" "$root/tests/RaycastRegressionTest.java"
"$java" -Xverify:all -cp "$tmp/test:$tmp/probe.jar" RaycastRegressionTest
if [ -n "${FASTUTIL_JAR:-}" ]; then
    "$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$tmp/probe.jar:$FASTUTIL_JAR:$tmp/test" -d "$tmp/test" "$root/tests/TileTransitionRegressionTest.java" "$root/tests/EntityTransitionRegressionTest.java"
    "$java" -Xverify:all -cp "$tmp/test:$tmp/probe.jar:$FASTUTIL_JAR" TileTransitionRegressionTest
    "$java" -Xverify:all -cp "$tmp/test:$tmp/probe.jar:$FASTUTIL_JAR" EntityTransitionRegressionTest
else
    echo 'SKIPPED real block-view transition test: set FASTUTIL_JAR to a compatible fastutil JAR' >&2
fi
python3 - "$tmp/probe.jar" "$old" "$output" <<'PY'
import pathlib,shutil,sys
src,old,dst=map(pathlib.Path,sys.argv[1:])
if old.resolve()==dst.resolve(): raise ValueError('cannot overwrite old jar')
dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
print('Internal probe:',dst,'NOT integration-tested; do not install')
PY

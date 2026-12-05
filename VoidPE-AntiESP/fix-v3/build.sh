#!/bin/sh
# Build test v3, run JVM regressions, and write the candidate only if they pass.
# This does NOT run a Paper/Geyser integration test.
# Args: JAVA ECJ_JAR ASM_CLASSPATH FASTUTIL_JAR OLD_BEDROCK_JAR OUTPUT_JAR
set -eu
[ "$#" -eq 6 ] || { echo 'Expected JAVA ECJ_JAR ASM_CLASSPATH FASTUTIL_JAR OLD_BEDROCK_JAR OUTPUT_JAR' >&2; exit 2; }
java=$1; ecj=$2; asm=$3; fastutil=$4; old=$5; output=$6
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/tools" "$tmp/classes" "$tmp/test" "$tmp/stubs"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$asm" -d "$tmp/tools" "$root/fix-prototype/PatchTileRaycast.java" "$root/fix-prototype/VerifyTilePatch.java"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$old" -d "$tmp/classes" "$root/fix-prototype/src/ru/voidpe/antiesp/TileVisibilityRaycast.java"
"$java" -cp "$tmp/tools:$asm" PatchTileRaycast "$old" "$tmp/AsyncEngine.class"
python3 - "$old" "$tmp/AsyncEngine.class" "$tmp/classes/ru/voidpe/antiesp/TileVisibilityRaycast.class" "$tmp/candidate.jar" <<'PY'
import hashlib,pathlib,sys,zipfile
old,patched,helper,out=map(pathlib.Path,sys.argv[1:])
if hashlib.sha256(old.read_bytes()).hexdigest()!='76979110f3958d4bcb35e2cd370ca0a79288e381be4d6ba21ec567ca9cafea31': raise ValueError('unexpected base JAR')
engine='games/cubi/raycastedantiesp/core/engine/AsyncEngine.class'; extra='ru/voidpe/antiesp/TileVisibilityRaycast.class'
with zipfile.ZipFile(old) as a:
    names=a.namelist()
    if len(names)!=len(set(names)) or extra in names or engine not in names: raise ValueError('unexpected entries')
    with zipfile.ZipFile(out,'w') as b:
        b.comment=a.comment
        for info in a.infolist():
            data=patched.read_bytes() if info.filename==engine else a.read(info)
            if info.filename=='plugin.yml':
                before=b'version: 0.7.2-Paper-0.10.2-VoidPE-Bedrock-test\n'
                if data.count(before)!=1: raise ValueError('unexpected version')
                data=data.replace(before,b'version: 0.7.2-Paper-0.10.2-VoidPE-test-v3\n')
            b.writestr(info,data)
        b.writestr(extra,helper.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(old) as a,zipfile.ZipFile(out) as b:
    changed={n for n in a.namelist() if a.read(n)!=b.read(n)}
    if b.testzip() or changed!={engine,'plugin.yml'} or set(b.namelist())-set(a.namelist())!={extra} or set(a.namelist())-set(b.namelist()):
        raise ValueError('unexpected output')
PY
"$java" -Xverify:all -cp "$tmp/tools:$asm" VerifyTilePatch "$old" "$tmp/candidate.jar"
python3 "$root/tests/first_send_test.py" "$java" "$ecj" "$asm" "$old" "$tmp/candidate.jar" original
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$tmp/candidate.jar:$fastutil" -d "$tmp/test" "$root/tests/RaycastRegressionTest.java" "$root/tests/TileTransitionRegressionTest.java" "$root/tests/EntityTransitionRegressionTest.java"
"$java" -Xverify:all -cp "$tmp/test:$tmp/candidate.jar:$fastutil" RaycastRegressionTest
"$java" -Xverify:all -cp "$tmp/test:$tmp/candidate.jar:$fastutil" TileTransitionRegressionTest
"$java" -Xverify:all -cp "$tmp/test:$tmp/candidate.jar:$fastutil" EntityTransitionRegressionTest
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$tmp/candidate.jar" -d "$tmp/stubs" \
 "$root/tests/stubs/org/geysermc/floodgate/api/FloodgateApi.java" \
 "$root/tests/stubs/games/cubi/raycastedantiesp/core/players/PlayerData.java" \
 "$root/tests/stubs/games/cubi/raycastedantiesp/core/players/PlayerRegistry.java" \
 "$root/tests/BedrockGateTest.java"
"$java" -Xverify:all -cp "$tmp/stubs:$tmp/candidate.jar" BedrockGateTest
python3 - "$tmp/candidate.jar" "$old" "$output" <<'PY'
import hashlib,pathlib,shutil,sys
src,old,dst=map(pathlib.Path,sys.argv[1:])
if old.resolve()==dst.resolve():raise ValueError('refusing to overwrite base JAR')
dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
print('test v3 SHA-256:',hashlib.sha256(dst.read_bytes()).hexdigest())
PY

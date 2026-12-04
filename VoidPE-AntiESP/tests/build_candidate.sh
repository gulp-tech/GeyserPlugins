#!/bin/sh
# Build and unit-test a development candidate. NOT an integration test.
# Usage: sh tests/build_candidate.sh JAVA ECJ_JAR ASM_CLASSPATH ORIGINAL_JAR FLOODGATE_JAR OUTPUT_JAR
set -eu
[ "$#" -eq 6 ] || { echo 'expected JAVA ECJ_JAR ASM_CLASSPATH ORIGINAL_JAR FLOODGATE_JAR OUTPUT_JAR' >&2; exit 2; }
java=$1; ecj=$2; asm=$3; original=$4; floodgate=$5; output=$6
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/patcher" "$tmp/patched" "$tmp/gate" "$tmp/tests"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$asm" -d "$tmp/patcher" "$root/PatchAntiESP.java"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$original:$floodgate" -d "$tmp/gate" "$root/src/ru/voidpe/antiesp/BedrockGate.java"
"$java" -cp "$tmp/patcher:$asm" PatchAntiESP "$original" "$tmp/patched"
python3 "$root/package.py" "$original" "$tmp/patched" "$tmp/gate" "$tmp/candidate.jar"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$asm" -d "$tmp/tests" "$root/tests/BytecodeTest.java"
"$java" -Xverify:all -cp "$tmp/tests:$asm" BytecodeTest "$original" "$tmp/candidate.jar"
# Stub types are compiled only for the gate unit test and never packaged.
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$tmp/gate" -d "$tmp/tests" \
 "$root/tests/stubs/org/geysermc/floodgate/api/FloodgateApi.java" \
 "$root/tests/stubs/games/cubi/raycastedantiesp/core/players/PlayerData.java" \
 "$root/tests/stubs/games/cubi/raycastedantiesp/core/players/PlayerRegistry.java" \
 "$root/tests/BedrockGateTest.java"
"$java" -Xverify:all -cp "$tmp/tests:$tmp/gate" BedrockGateTest
python3 "$root/tests/first_send_test.py" "$java" "$ecj" "$asm" "$original" "$tmp/candidate.jar"
# Copy only after all checks succeed. Refuse to overwrite the original.
python3 - "$tmp/candidate.jar" "$original" "$output" <<'PY'
import pathlib, shutil, sys
candidate, original, output = map(pathlib.Path,sys.argv[1:])
if original.resolve() == output.resolve():
    raise SystemExit('refusing to overwrite original JAR')
output.parent.mkdir(parents=True, exist_ok=True)
shutil.copyfile(candidate,output)
print('Development candidate written to', output, '(not integration-tested)')
PY

#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
JAVA=${JAVA:-/tmp/voidcmd-build-jdk/jdk4py/java-runtime/bin/java}
ECJ=${ECJ_JAR:-/tmp/voidcmd-build-npm/package/jar/ctxo-jdt-analyzer-17.jar}
ASM=${ASM_DIR:-/tmp/voidcmd-build/asm}
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
mkdir -p "$T/classes" "$T/harness/com/svortex/timeclear"
"$JAVA" -cp "$ECJ" org.eclipse.jdt.internal.compiler.batch.Main -8 -d "$T/classes" $(find tests/stubs -name '*.java') tests/IntegrationTest.java
"$JAVA" -cp "$ECJ" org.eclipse.jdt.internal.compiler.batch.Main -17 -cp "$ASM" -d "$T/classes" tests/ExtractCleanerHarness.java tests/VerifyPatches.java
python3 tests/test_artifact.py
python3 - "$T" <<'PY'
import sys, zipfile
from pathlib import Path
t=Path(sys.argv[1])
with zipfile.ZipFile('SvortexTimeClear-1.2-protected-test.jar') as z:
 (t/'cleaner.class').write_bytes(z.read('com/svortex/timeclear/SvortexTimeClear.class'))
 (t/'harness/com/svortex/timeclear/BossProtection.class').write_bytes(z.read('com/svortex/timeclear/BossProtection.class'))
with zipfile.ZipFile('LMboss-1.3.0-protected-test.jar') as z:
 (t/'boss.class').write_bytes(z.read('com/example/lmboss/Boss.class'))
PY
"$JAVA" -Xverify:all -cp "$T/classes:$ASM" VerifyPatches "$T/boss.class" "$T/cleaner.class"
"$JAVA" -cp "$T/classes:$ASM" ExtractCleanerHarness "$T/cleaner.class" "$T/harness/com/svortex/timeclear/SvortexTimeClear.class"
"$JAVA" -Xverify:all -cp "$T/harness:$T/classes" IntegrationTest

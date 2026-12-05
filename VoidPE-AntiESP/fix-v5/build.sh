#!/bin/sh
# Build and run regression tests against the exact v4 release. No live server implied.
# JAVA ECJ_JAR ASM_CLASSPATH FASTUTIL_JAR NETTY_CLASSPATH PE_API_JAR V4_JAR OUTPUT_JAR
set -eu
[ "$#" -eq 8 ] || { echo 'Expected JAVA ECJ_JAR ASM_CLASSPATH FASTUTIL_JAR NETTY_CLASSPATH PE_API_JAR V4_JAR OUTPUT_JAR' >&2; exit 2; }
java=$1; ecj=$2; asm=$3; fastutil=$4; netty=$5; pe=$6; base=$7; output=$8
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/tools" "$tmp/tests"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$asm" -d "$tmp/tools" "$root/fix-v5/PatchEntityFlush.java" "$root/fix-v5/VerifyEntityFlush.java"
"$java" -cp "$tmp/tools:$asm" PatchEntityFlush "$base" "$tmp/controller.class"
python3 - "$base" "$tmp/controller.class" "$tmp/candidate.jar" <<'PY'
import hashlib,pathlib,sys,zipfile
base,patch,out=map(pathlib.Path,sys.argv[1:]); controller='games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsEntityViewController.class'
if hashlib.sha256(base.read_bytes()).hexdigest()!='8312f585492a815cb07aa980748da1e0f28900e3622767492bf1ecb28d789158': raise ValueError('unexpected v4 base')
with zipfile.ZipFile(base) as a, zipfile.ZipFile(out,'w') as b:
 if len(a.namelist())!=len(set(a.namelist())) or controller not in a.namelist(): raise ValueError('unexpected entries')
 b.comment=a.comment
 for info in a.infolist():
  data=patch.read_bytes() if info.filename==controller else a.read(info)
  if info.filename=='plugin.yml':
   old=b'version: 0.7.2-Paper-0.10.2-VoidPE-test-v4\n';new=b'version: 0.7.2-Paper-0.10.2-VoidPE-test-v5\n'
   if data.count(old)!=1: raise ValueError('unexpected version')
   data=data.replace(old,new)
  b.writestr(info,data)
with zipfile.ZipFile(base) as a,zipfile.ZipFile(out) as b:
 if b.testzip() or set(a.namelist())!=set(b.namelist()) or {n for n in a.namelist() if a.read(n)!=b.read(n)}!={controller,'plugin.yml'}: raise ValueError('unexpected output contents')
PY
"$java" -Xverify:all -cp "$tmp/tools:$asm" VerifyEntityFlush "$base" "$tmp/candidate.jar"
python3 "$root/fix-v5/test_flush.py" "$java" "$ecj" "$asm" "$netty" "$pe" "$base" "$tmp/candidate.jar"
python3 "$root/fix-v4/test_updates.py" "$java" "$ecj" "$asm" "$root/VoidPE-AntiESP-Bedrock-test-v3.jar" "$tmp/candidate.jar"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$tmp/candidate.jar:$fastutil" -d "$tmp/tests" "$root/tests/RaycastRegressionTest.java" "$root/tests/TileTransitionRegressionTest.java" "$root/tests/EntityTransitionRegressionTest.java" "$root/fix-v4/RealViewUpdateTest.java"
for test in RaycastRegressionTest TileTransitionRegressionTest EntityTransitionRegressionTest RealViewUpdateTest; do "$java" -Xverify:all -cp "$tmp/tests:$tmp/candidate.jar:$fastutil" "$test"; done
python3 "$root/tests/first_send_test.py" "$java" "$ecj" "$asm" "$base" "$tmp/candidate.jar" original
python3 - "$tmp/candidate.jar" "$base" "$output" <<'PY'
import hashlib,pathlib,shutil,sys
src,base,dst=map(pathlib.Path,sys.argv[1:])
if base.resolve()==dst.resolve(): raise ValueError('cannot overwrite base')
dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
print('test v5 SHA-256:',hashlib.sha256(dst.read_bytes()).hexdigest())
PY

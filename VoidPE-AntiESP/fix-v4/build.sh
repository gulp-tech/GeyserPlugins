#!/bin/sh
# Build test v4 on exactly test v3; Paper/Geyser integration is NOT tested.
# Args: JAVA ECJ_JAR ASM_CLASSPATH FASTUTIL_JAR V3_JAR OUTPUT_JAR
set -eu
[ "$#" -eq 6 ] || { echo 'Expected JAVA ECJ_JAR ASM_CLASSPATH FASTUTIL_JAR V3_JAR OUTPUT_JAR' >&2; exit 2; }
java=$1; ecj=$2; asm=$3; fastutil=$4; base=$5; output=$6
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/tools" "$tmp/classes" "$tmp/tests"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$asm" -d "$tmp/tools" "$root/fix-v4/PatchBlockUpdates.java" "$root/fix-v4/VerifyBlockPatch.java"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$base" -d "$tmp/classes" "$root/fix-v4/src/ru/voidpe/antiesp/NearbyTileUpdate.java"
"$java" -cp "$tmp/tools:$asm" PatchBlockUpdates "$base" "$tmp/BlockController.class"
python3 - "$base" "$tmp/BlockController.class" "$tmp/classes/ru/voidpe/antiesp/NearbyTileUpdate.class" "$tmp/candidate.jar" <<'PY'
import hashlib,pathlib,sys,zipfile
base,block,helper,out=map(pathlib.Path,sys.argv[1:])
if hashlib.sha256(base.read_bytes()).hexdigest()!='c15bcda0cdbdc90bab99e97431f2b2f639385523c747bfbc10ee30fba77b92a4': raise ValueError('unexpected v3 base')
controller='games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController.class'; extra='ru/voidpe/antiesp/NearbyTileUpdate.class'
with zipfile.ZipFile(base) as a:
 if len(set(a.namelist()))!=len(a.namelist()) or controller not in a.namelist() or extra in a.namelist(): raise ValueError('unexpected entries')
 with zipfile.ZipFile(out,'w') as b:
  b.comment=a.comment
  for info in a.infolist():
   data=block.read_bytes() if info.filename==controller else a.read(info)
   if info.filename=='plugin.yml':
    old=b'version: 0.7.2-Paper-0.10.2-VoidPE-test-v3\n';new=b'version: 0.7.2-Paper-0.10.2-VoidPE-test-v4\n'
    if data.count(old)!=1: raise ValueError('unexpected version')
    data=data.replace(old,new)
   b.writestr(info,data)
  b.writestr(extra,helper.read_bytes(),compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(base) as a,zipfile.ZipFile(out) as b:
 if b.testzip() or {n for n in a.namelist() if a.read(n)!=b.read(n)}!={controller,'plugin.yml'} or set(b.namelist())-set(a.namelist())!={extra} or set(a.namelist())-set(b.namelist()): raise ValueError('unexpected output contents')
PY
"$java" -Xverify:all -cp "$tmp/tools:$asm" VerifyBlockPatch "$base" "$tmp/candidate.jar"
python3 "$root/fix-v4/test_updates.py" "$java" "$ecj" "$asm" "$base" "$tmp/candidate.jar"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$tmp/candidate.jar:$fastutil" -d "$tmp/tests" "$root/tests/RaycastRegressionTest.java" "$root/tests/TileTransitionRegressionTest.java" "$root/tests/EntityTransitionRegressionTest.java" "$root/fix-v4/RealViewUpdateTest.java"
for test in RaycastRegressionTest TileTransitionRegressionTest EntityTransitionRegressionTest RealViewUpdateTest; do
 "$java" -Xverify:all -cp "$tmp/tests:$tmp/candidate.jar:$fastutil" "$test"
done
python3 "$root/tests/first_send_test.py" "$java" "$ecj" "$asm" "$base" "$tmp/candidate.jar" original
python3 - "$tmp/candidate.jar" "$base" "$output" <<'PY'
import hashlib,pathlib,shutil,sys
src,base,dst=map(pathlib.Path,sys.argv[1:])
if base.resolve()==dst.resolve(): raise ValueError('cannot overwrite base')
dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
print('test v4 SHA-256:',hashlib.sha256(dst.read_bytes()).hexdigest())
PY

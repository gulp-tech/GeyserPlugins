#!/bin/sh
# JAVA ECJ ASM FASTUTIL NETTY PE_API V5 OUTPUT; v3 and v4 required for regression tests.
set -eu
[ "$#" -eq 8 ] || { echo 'Expected JAVA ECJ ASM FASTUTIL NETTY PE_API V5 OUTPUT' >&2; exit 2; }
java=$1; ecj=$2; asm=$3; fastutil=$4; netty=$5; pe=$6; base=$7; output=$8
root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/tools" "$tmp/tests"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$asm" -d "$tmp/tools" "$root/fix-v6/PatchTileFlush.java" "$root/fix-v6/VerifyTileFlush.java"
"$java" -cp "$tmp/tools:$asm" PatchTileFlush "$base" "$tmp/controller.class"
python3 - "$base" "$tmp/controller.class" "$root/fix-v6/config-v6-test.yml" "$tmp/candidate.jar" <<'PY'
import hashlib,pathlib,sys,zipfile
base,patch,config,out=map(pathlib.Path,sys.argv[1:]); controller='games/cubi/raycastedantiesp/packetevents/viewcontrollers/PacketEventsBlockViewController.class'
if hashlib.sha256(base.read_bytes()).hexdigest()!='fdbd6d68547ae2124965a670a160532b51339e03d6f7e45c57edfcc9a8bb3790': raise ValueError('unexpected v5 base')
with zipfile.ZipFile(base) as a,zipfile.ZipFile(out,'w') as b:
 if len(a.namelist())!=len(set(a.namelist())) or controller not in a.namelist():raise ValueError('unexpected entries')
 orig=a.read('config.yml').decode().replace('\r\n','\n');target=config.read_text()
 start=orig.index('    tile-entity:\n');end=orig.index('    sound-effects:',start)
 expected=orig[:start]+orig[start:end].replace('max-occluding-count: 3','max-occluding-count: 0').replace('always-show-radius: 8','always-show-radius: 2').replace('visible-recheck-interval-ticks: -1','visible-recheck-interval-ticks: 5')+orig[end:]
 if target!=expected:raise ValueError('unexpected config change')
 b.comment=a.comment
 for info in a.infolist():
  data=patch.read_bytes() if info.filename==controller else a.read(info)
  if info.filename=='config.yml':data=target.encode()
  if info.filename=='plugin.yml':
   old=b'version: 0.7.2-Paper-0.10.2-VoidPE-test-v5\n';new=b'version: 0.7.2-Paper-0.10.2-VoidPE-test-v6\n'
   if data.count(old)!=1:raise ValueError('unexpected version')
   data=data.replace(old,new)
  b.writestr(info,data)
with zipfile.ZipFile(base) as a,zipfile.ZipFile(out) as b:
 if b.testzip() or set(a.namelist())!=set(b.namelist()) or {n for n in a.namelist() if a.read(n)!=b.read(n)}!={controller,'plugin.yml','config.yml'}:raise ValueError('unexpected output contents')
PY
"$java" -Xverify:all -cp "$tmp/tools:$asm" VerifyTileFlush "$base" "$tmp/candidate.jar"
python3 "$root/fix-v6/test_tile_flush.py" "$java" "$ecj" "$asm" "$netty" "$pe" "$base" "$tmp/candidate.jar"
python3 "$root/fix-v5/test_flush.py" "$java" "$ecj" "$asm" "$netty" "$pe" "$root/VoidPE-AntiESP-Bedrock-test-v4.jar" "$tmp/candidate.jar"
python3 "$root/fix-v4/test_updates.py" "$java" "$ecj" "$asm" "$root/VoidPE-AntiESP-Bedrock-test-v3.jar" "$tmp/candidate.jar"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$tmp/candidate.jar:$fastutil" -d "$tmp/tests" "$root/tests/RaycastRegressionTest.java" "$root/tests/TileTransitionRegressionTest.java" "$root/tests/EntityTransitionRegressionTest.java" "$root/fix-v4/RealViewUpdateTest.java"
for test in RaycastRegressionTest TileTransitionRegressionTest EntityTransitionRegressionTest RealViewUpdateTest; do "$java" -Xverify:all -cp "$tmp/tests:$tmp/candidate.jar:$fastutil" "$test"; done
python3 "$root/tests/first_send_test.py" "$java" "$ecj" "$asm" "$base" "$tmp/candidate.jar" original
python3 - "$tmp/candidate.jar" "$base" "$output" <<'PY'
import hashlib,pathlib,shutil,sys
src,base,dst=map(pathlib.Path,sys.argv[1:])
if base.resolve()==dst.resolve():raise ValueError('cannot overwrite base')
dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
print('test v6 SHA-256:',hashlib.sha256(dst.read_bytes()).hexdigest())
PY

#!/bin/sh
# JAVA ECJ ASM PAPER_API GEYSER_JAR ORIGINAL_JAR OUTPUT
set -eu
[ "$#" -eq 7 ] || { echo 'Expected JAVA ECJ ASM PAPER_API GEYSER_JAR ORIGINAL_JAR OUTPUT' >&2; exit 2; }
java=$1;ecj=$2;asm=$3;paper=$4;geyser=$5;base=$6;output=$7
root=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
tmp=$(mktemp -d);trap 'rm -rf "$tmp"' EXIT HUP INT TERM
mkdir -p "$tmp/tools" "$tmp/classes"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$paper" -d "$tmp/classes" "$root/src/ru/voidpe/plhide/Descriptions.java"
"$java" -cp "$ecj" org.eclipse.jdt.internal.compiler.batch.Main -21 -proc:none -cp "$asm" -d "$tmp/tools" "$root/PatchPlHide.java" "$root/VerifyPatch.java"
"$java" -cp "$tmp/tools:$asm" PatchPlHide "$base" "$tmp/SpigotPlugin.class"
python3 - "$base" "$tmp/SpigotPlugin.class" "$tmp/classes" "$root/command-descriptions.yml" "$tmp/candidate.jar" <<'PY'
import hashlib,pathlib,sys,zipfile
base,patch,classes,resource,out=map(pathlib.Path,sys.argv[1:]);target='eu/nononitas/plhidepro/spigot/SpigotPlugin.class'
if hashlib.sha256(base.read_bytes()).hexdigest()!='2f12295d04f0d29976797e2ade481b55ae80c0e9ccca87a05c817a8d6c136aef':raise ValueError('unexpected plugin')
add={p.relative_to(classes).as_posix():p.read_bytes() for p in classes.rglob('*.class')};add['command-descriptions.yml']=resource.read_bytes()
if set(add)!={'ru/voidpe/plhide/Descriptions.class','ru/voidpe/plhide/Descriptions$Change.class','command-descriptions.yml'}:raise ValueError('unexpected helpers')
with zipfile.ZipFile(base) as a,zipfile.ZipFile(out,'w') as b:
 names=a.namelist()
 if len(set(names))!=len(names) or target not in names or set(names)&set(add):raise ValueError('unexpected contents')
 b.comment=a.comment
 for info in a.infolist():b.writestr(info,patch.read_bytes() if info.filename==target else a.read(info))
 for name,data in add.items():b.writestr(name,data,compress_type=zipfile.ZIP_DEFLATED)
with zipfile.ZipFile(base) as a,zipfile.ZipFile(out) as b:
 if b.testzip() or set(b.namelist())!=set(a.namelist())|set(add) or {n for n in a.namelist() if a.read(n)!=b.read(n)}!={target}:raise ValueError('unexpected changes')
PY
"$java" -Xverify:all -cp "$tmp/tools:$asm" VerifyPatch "$base" "$tmp/candidate.jar"
python3 "$root/tests/run_test.py" "$java" "$ecj" "$asm" "$tmp/candidate.jar" "$geyser"
python3 - "$tmp/candidate.jar" "$base" "$output" <<'PY'
import hashlib,pathlib,shutil,sys
src,base,out=map(pathlib.Path,sys.argv[1:])
if base.resolve()==out.resolve():raise ValueError('cannot overwrite original')
out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,out);print('SHA-256:',hashlib.sha256(out.read_bytes()).hexdigest())
PY

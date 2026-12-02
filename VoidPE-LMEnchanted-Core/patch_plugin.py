#!/usr/bin/env python3
"""Patch the exact uploaded LMEnchanted JAR; no dependency other than Python stdlib.
Adds a tiny private wrapper to CoreManager. The wrapper calls the original
applyTexture and sets SkullMeta's legacy CustomModelData to 731001. No other
method, event handler, PDC, core material or resource is changed.
"""
import hashlib,io,struct,sys,zipfile
from pathlib import Path
U2=lambda x:struct.pack('>H',x)
U4=lambda x:struct.pack('>I',x)
u2=lambda b,p:struct.unpack_from('>H',b,p)[0]
u4=lambda b,p:struct.unpack_from('>I',b,p)[0]
SRC_SHA='de62df49464ecf0e0b4414c9db27a161c6c817009f243cd542e02c682c0195e4'
CLASS_SHA='dd85fc9f4b9ebaec086661ec0751d1af2226faafe4d50a1538604a1e2ff22343'
CLASS='com/lmenchanted/CoreManager.class'

def patch(b):
 assert hashlib.sha256(b).hexdigest()==CLASS_SHA,'unexpected CoreManager, refusing patch'
 assert b[:4]==b'\xca\xfe\xba\xbe';n=u2(b,8);p=10;i=1;utf={}
 while i<n:
  tag=b[p];p+=1
  if tag==1:
   size=u2(b,p);utf[i]=b[p+2:p+2+size].decode('utf-8');p+=2+size
  elif tag in (3,4,9,10,11,12,17,18):p+=4
  elif tag in (5,6):p+=8;i+=1
  elif tag in (7,8,16,19,20):p+=2
  elif tag==15:p+=3
  else:raise ValueError(('unknown constant pool tag',tag))
  i+=1
 cp_end=p;extra=[]
 def add(tag,payload):
  index=n+len(extra);extra.append(bytes([tag])+payload);return index
 def s(x):
  x=x.encode();return add(1,U2(len(x))+x)
 def cls(x):return add(7,U2(s(x)))
 def nat(name,desc):return add(12,U2(name)+U2(desc))
 def method(owner,name,desc,interface=False):
  owner=cls(owner);name=s(name);desc=s(desc);nt=nat(name,desc);return add(11 if interface else 10,U2(owner)+U2(nt))
 wrapper_name=s('applyTextureAndCustomModel');wrapper_desc=s('(Lorg/bukkit/inventory/meta/SkullMeta;)V')
 wrapper_owner=cls('com/lmenchanted/CoreManager');wrapper_nt=nat(wrapper_name,wrapper_desc);wrapper_ref=add(10,U2(wrapper_owner)+U2(wrapper_nt))
 num=add(3,U4(731001));valueof=method('java/lang/Integer','valueOf','(I)Ljava/lang/Integer;')
 setcmd=method('org/bukkit/inventory/meta/SkullMeta','setCustomModelData','(Ljava/lang/Integer;)V',True)
 code_name=next(k for k,v in utf.items() if v=='Code')
 p=cp_end+6;interfaces=u2(b,p);p+=2+2*interfaces
 fields=u2(b,p);p+=2
 def skip_member(pos):
  ac=u2(b,pos+6);pos+=8
  for _ in range(ac):pos+=6+u4(b,pos+2)
  return pos
 for _ in range(fields):p=skip_member(p)
 method_count_pos=p;count=u2(b,p);p+=2;patch_offset=None
 for _ in range(count):
  start=p;name=utf[u2(b,p+2)];ac=u2(b,p+6);q=p+8
  for _ in range(ac):
   attrname=utf[u2(b,q)];size=u4(b,q+2)
   if name=='createCore' and attrname=='Code':
    code_start=q+14;length=u4(b,q+10);code=b[code_start:code_start+length]
    assert code[111:114]==b'\xb6\x00\x68';patch_offset=code_start+112
   q+=6+size
  p=q
 methods_end=p;assert patch_offset is not None
 # Existing original method index 104 remains untouched. The wrapper preserves
 # its result then adds one item model discriminator to the same SkullMeta.
 bytecode=b'\x2a\x2b\xb6'+U2(104)+b'\x2b\x13'+U2(num)+b'\xb8'+U2(valueof)+b'\xb9'+U2(setcmd)+b'\x02\x00\xb1'
 body=U2(2)+U2(2)+U4(len(bytecode))+bytecode+U2(0)+U2(0)
 newmethod=U2(2)+U2(wrapper_name)+U2(wrapper_desc)+U2(1)+U2(code_name)+U4(len(body))+body
 tail=bytearray(b[cp_end:methods_end]);off=patch_offset-cp_end;tail[off:off+2]=U2(wrapper_ref)
 mc=method_count_pos-cp_end;tail[mc:mc+2]=U2(count+1)
 return b[:8]+U2(n+len(extra))+b[10:cp_end]+b''.join(extra)+tail+newmethod+b[methods_end:]

def main(src,dst):
 data=Path(src).read_bytes();assert hashlib.sha256(data).hexdigest()==SRC_SHA,'wrong source JAR, refusing patch'
 with zipfile.ZipFile(io.BytesIO(data)) as z,zipfile.ZipFile(dst,'w') as out:
  assert z.testzip() is None
  for info in z.infolist():
   data=z.read(info.filename)
   if info.filename==CLASS:data=patch(data)
   out.writestr(info,data)
 with zipfile.ZipFile(dst) as z:assert z.testzip() is None
 print('Patched:',dst)
if __name__=='__main__':
 if len(sys.argv)!=3:raise SystemExit('Usage: patch_plugin.py LMEnchanted-1.0.0.jar output.jar')
 main(*sys.argv[1:])

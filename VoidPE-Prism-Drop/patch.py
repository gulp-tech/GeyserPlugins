#!/usr/bin/env python3
"""Patch exactly the uploaded PrismEnderChest 2.0.0, without rewriting storage.
Usage: patch.py original.jar compiled/ru/musd348/prismec/menu/DropClick.class output.jar
Only the two click dispatches in MenuListener and the default menu lore change.
"""
import hashlib,io,struct,sys,zipfile
from pathlib import Path
U2=lambda n:struct.pack('>H',n)
u2=lambda b,i:struct.unpack_from('>H',b,i)[0]
u4=lambda b,i:struct.unpack_from('>I',b,i)[0]
SOURCE='49dee9a1e835f2128d75b86ed98ff30be002bb6b59fca39bbe64f088907b5714'
CLASS_SHA='a40bafd6e6f05a3c6664cf6cade6cb742027cfba8339e0073442f33d4d6ed55d'
CLASS='ru/musd348/prismec/menu/MenuListener.class';HELPER='ru/musd348/prismec/menu/DropClick.class';MENU='menu/enderchest.yml'
def replace_menu(data):
 text=data.decode('utf-8');assert text.count('ПКМ')==2 and text.count('ЛКМ')==2
 return text.replace('ПКМ','Q (выброс)').replace('ЛКМ','клик').encode('utf-8')
def patch(b):
 assert hashlib.sha256(b).hexdigest()==CLASS_SHA
 assert b[:4]==b'\xca\xfe\xba\xbe';n=u2(b,8);p=10;i=1;utf={}
 while i<n:
  tag=b[p];p+=1
  if tag==1:
   k=u2(b,p);utf[i]=b[p+2:p+2+k].decode('utf-8');p+=2+k
  elif tag in (3,4,9,10,11,12,17,18):p+=4
  elif tag in (5,6):p+=8;i+=1
  elif tag in (7,8,16,19,20):p+=2
  elif tag==15:p+=3
  else:raise ValueError(('unknown constant pool tag',tag))
  i+=1
 cp_end=p;extra=[]
 def add(tag,data):idx=n+len(extra);extra.append(bytes([tag])+data);return idx
 def utf8(s):d=s.encode();return add(1,U2(len(d))+d)
 owner=add(7,U2(utf8('ru/musd348/prismec/menu/DropClick')))
 desc=utf8('(Lorg/bukkit/event/inventory/InventoryClickEvent;)Z')
 def helper_method(name):
  name=utf8(name);nt=add(12,U2(name)+U2(desc));return add(10,U2(owner)+U2(nt))
 xp_ref=helper_method('isExperienceClick');drop_ref=helper_method('isDrop')
 p=cp_end+6;p+=2+2*u2(b,p);field_count=u2(b,p);p+=2
 def member_end(pos):
  count=u2(b,pos+6);pos+=8
  for _ in range(count):pos+=6+u4(b,pos+2)
  return pos
 for _ in range(field_count):p=member_end(p)
 count=u2(b,p);p+=2;offset=None
 for _ in range(count):
  method=utf[u2(b,p+2)];ac=u2(b,p+6);q=p+8
  for _ in range(ac):
   attr=utf[u2(b,q)];size=u4(b,q+2)
   if method=='onClick' and attr=='Code':
    start=q+14;length=u4(b,q+10);code=b[start:start+length]
    assert code[128:131]==b'\xb6\x00\x38' and code[154:157]==b'\xb6\x00\x4e';offset=start
   q+=6+size
  p=q
 assert offset is not None
 body=bytearray(b[cp_end:]);offset-=cp_end
 body[offset+128:offset+131]=b'\xb8'+U2(xp_ref)
 body[offset+154:offset+157]=b'\xb8'+U2(drop_ref)
 return b[:8]+U2(n+len(extra))+b[10:cp_end]+b''.join(extra)+body

def main(src,helper,out):
 raw=Path(src).read_bytes();assert hashlib.sha256(raw).hexdigest()==SOURCE,'wrong plugin version'
 helper=Path(helper).read_bytes();assert helper.startswith(b'\xca\xfe\xba\xbe')
 with zipfile.ZipFile(io.BytesIO(raw)) as z,zipfile.ZipFile(out,'w') as dst:
  assert z.testzip() is None and HELPER not in z.namelist()
  for entry in z.infolist():
   payload=z.read(entry.filename)
   if entry.filename==CLASS:payload=patch(payload)
   elif entry.filename==MENU:payload=replace_menu(payload)
   dst.writestr(entry,payload)
  dst.writestr(HELPER,helper,compress_type=zipfile.ZIP_DEFLATED)
 with zipfile.ZipFile(out) as z:assert z.testzip() is None
 print('Created',out)
if __name__=='__main__':
 if len(sys.argv)!=4:raise SystemExit(__doc__)
 main(*sys.argv[1:])

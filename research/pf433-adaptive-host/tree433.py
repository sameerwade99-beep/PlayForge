# Independent host PFA4 canonical reference, fixed synthetic fixture only.
import hashlib,struct
RGB=1280*720*3
H=lambda x:hashlib.sha256(x).digest()
P=lambda x:bytes([x])+b'PFA4'
def leaf(rgb,i):
 assert 0<=i<240
 x=i%20*64;y=i//20*64;h=min(64,720-y)
 packed=b''.join(rgb[((y+r)*1280+x)*3:((y+r)*1280+x+64)*3] for r in range(h))
 return H(P(0)+struct.pack('>5H',i,x,y,64,h)+packed)
def parent(i,t):
 depth=i.bit_length()-1;l=8-depth;idx=i-(1<<depth)
 return H(P(1)+struct.pack('>BH',l,idx)+t[i*2]+t[i*2+1])
def full(rgb):
 assert len(rgb)==RGB;t=[None]*512
 for i in range(256):t[256+i]=leaf(rgb,i) if i<240 else H(P(2)+struct.pack('>H',i))
 for i in range(255,0,-1):t[i]=parent(i,t)
 return t
def update(base,rgb,ids):
 if not ids:return base
 t=list(base);dirty=set();last=-1
 for i in ids:
  assert last<i<240;last=i;n=256+i;t[n]=leaf(rgb,i);assert t[n]!=base[n]
  p=n//2
  while p:dirty.add(p);p//=2
 for i in sorted(dirty,reverse=True):t[i]=parent(i,t)
 return t
def root(seq,kind,bt,bs,bd,content):
 assert seq>0 and kind in (0,1,2,3) and len(content)==len(bd)==32
 return H(P(3)+struct.pack('>4HQHHQ',1280,720,64,240,seq,kind,bt,bs)+bd+content)
def header(h,seq,base_seq,base_root,base_type):
 assert len(h)==136
 magic,ver,hs,actual,w,hh,n,bs,bsha,digest,kind,count,bt,reserved,flat=struct.unpack('!4sHHQHHIQ32s32sHHHH32s',h)
 assert (magic,ver,hs,actual,w,hh,bt,reserved)==(b'PFA4',4,136,seq,1280,720,base_type,0)
 assert bs==base_seq==seq-1 and bsha==(base_root if base_seq else bytes(32))
 assert kind in (0,1,2,3) and ((seq-1)%60!=0 or kind==0)
 if kind==0:assert n==RGB and count==0
 else:assert base_type in (1,2) and 0<=n<RGB and 0<=count<=240 and ((count==0)==(n==0))
 if kind>=2:assert flat==bytes(32)
 return n,bs,bsha,digest,kind,count,flat
def dirty_ids(a,b):
 ids=[]
 for i in range(240):
  x=i%20*64;y=i//20*64;h=min(64,720-y)
  if any(a[((y+r)*1280+x)*3:((y+r)*1280+x+64)*3]!=b[((y+r)*1280+x)*3:((y+r)*1280+x+64)*3] for r in range(h)):ids.append(i)
 return ids
def packed_size(ids):return sum(4+64*min(64,720-i//20*64)*3 for i in ids)
def mode(seq,ids,bt,streak):
 if (seq-1)%60==0 or packed_size(ids)>=RGB:return 0,0
 count=len(ids)
 if bt==2:return (2 if count<=95 else 1),0
 assert bt==1
 new=streak if count==0 else streak+1 if count<=16 else 0
 return (3,0) if new>=3 else (1,new)

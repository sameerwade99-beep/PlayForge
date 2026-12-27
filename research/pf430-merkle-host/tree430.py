# Independent host PFM3 canonical reference, fixed synthetic fixture only.
import hashlib,struct
RGB=1280*720*3
H=lambda x:hashlib.sha256(x).digest()
P=lambda x:bytes([x])+b'PFM3'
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
def root(t,seq,kind,flat):
 assert seq>0 and kind in (0,1) and len(flat)==32
 return H(P(3)+struct.pack('>4HQB',1280,720,64,240,seq,kind)+t[1]+flat)
def header(h,seq,base_seq,base_root):
 assert len(h)==136
 magic,ver,hs,actual,w,hh,n,bs,bsha,digest,kind,count,reserved,flat=struct.unpack('!4sHHQHHIQ32s32sHHI32s',h)
 assert (magic,ver,hs,actual,w,hh,reserved)==(b'PFM3',3,136,seq,1280,720,0)
 assert kind in (0,1) and ((seq-1)%60!=0 or kind==0)
 if kind==0:assert n==RGB and bs==0 and bsha==bytes(32) and count==0
 else:assert bs==base_seq==seq-1 and bsha==base_root and flat==bytes(32) and 0<=n<RGB and 0<=count<=240 and ((count==0)==(n==0))
 return n,bs,bsha,digest,kind,count,flat

import hashlib,struct,pathlib,json
P=pathlib.Path(__file__).parent
W,H,T,N=1280,720,64,240
ZERO=bytes(32)
def sh(*x):return hashlib.sha256(b''.join(x)).digest()
def b16(*x):return struct.pack('>'+'H'*len(x),*x)
def geom(i):
 x=i%20*T;y=i//20*T;return x,y,min(T,W-x),min(T,H-y)
def tile(b,i):
 x,y,w,h=geom(i);return b''.join(b[((y+r)*W+x)*3:((y+r)*W+x+w)*3] for r in range(h))
def tree(b):
 h=[None]*512
 for i in range(256):h[256+i]=sh(b'\0PFA4',b16(i,*geom(i)),tile(b,i)) if i<N else sh(b'\x02PFA4',b16(i))
 for i in range(255,0,-1):
  depth=i.bit_length()-1;h[i]=sh(b'\x01PFA4',bytes([8-depth]),b16(i-(1<<depth)),h[2*i],h[2*i+1])
 return h[1]
def change(old,ids):
 b=bytearray(old)
 for i in ids:
  x,y,w,h=geom(i)
  for r in range(h):
   at=((y+r)*W+x)*3
   for j in range(w*3):b[at+j]^=0xb7
 return bytes(b)
def packet(seq,k,bt,base,b,ids):
 flat=sh(b) if k<=1 else ZERO
 content=flat if k<=1 else tree(b)
 digest=sh(b'\x03PFA4',b16(W,H,T,N),struct.pack('>QHHQ',seq,k,bt,seq-1),base,content)
 data=b if k==0 else b''.join(b16(i,0)+tile(b,i) for i in ids)
 return struct.pack('>4sHHQHHIQ32s32sHHHH32s',b'PFA4',4,136,seq,W,H,len(data),seq-1,base,digest,k,len(ids) if k else 0,bt,0,flat)+data,digest
b=bytes((i*13+i//257)%256 for i in range(W*H*3));prev=ZERO;bt=0;out=[]
# static preserves sparse streak before first tree, invalidates on >95, re-entry after 3 fresh sparse.
spec=[(0,[]),(1,[0]),(1,[21]),(1,[]),(3,[239]),(2,[0]),(2,[21]),(2,[]),(2,list(range(95))),(1,list(range(96))),(1,[239]),(1,[1]),(3,[2]),(0,list(range(240)))]
spec += [(1,[])]*(60-len(spec))+[(0,[])]
for seq,(k,ids) in enumerate(spec,1):
 b=change(b,ids)
 frame,prev=packet(seq,k,bt,prev,b,ids)
 P.joinpath(f'frame{seq}.bin').write_bytes(frame)
 P.joinpath(f'frame{seq}.rgb.sha').write_text(sh(b).hex())
 out.append((seq,k,bt,prev.hex(),len(frame)-136));bt=1 if k<=1 else 2
P.joinpath('index.json').write_text(json.dumps(out))
print('independent Python frames',len(out),'key root',out[0][3],'rebuild root',out[4][3],'dense flat root',out[9][3],'periodic root',out[-1][3])

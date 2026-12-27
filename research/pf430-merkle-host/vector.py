import hashlib,struct,pathlib
P=pathlib.Path(__file__).parent
W,H,T,C,N=1280,720,64,20,240
def sh(*x):return hashlib.sha256(b''.join(x)).digest()
def b16(*x):return struct.pack('>'+'H'*len(x),*x)
def geom(i):
 x=i%C*T;y=i//C*T;return x,y,min(T,W-x),min(T,H-y)
def tile(b,i):
 x,y,w,h=geom(i);return b''.join(b[((y+r)*W+x)*3:((y+r)*W+x+w)*3] for r in range(h))
def root(b,seq,kind,flat):
 h=[None]*512
 for i in range(256):
  h[256+i]=sh(b'\0PFM3',b16(i,*geom(i)),tile(b,i)) if i<N else sh(b'\x02PFM3',b16(i))
 for i in range(255,0,-1):
  depth=i.bit_length()-1
  h[i]=sh(b'\x01PFM3',bytes([8-depth]),b16(i-(1<<depth)),h[i*2],h[i*2+1])
 return sh(b'\x03PFM3',b16(W,H,T,N),struct.pack(">QB",seq,kind),h[1],flat)
def frame(seq,base,full,kind,ids,body,magic=b'PFM3',vers=3):
 return struct.pack('>4sHHQHHIQ32s32sHHI',magic,vers,136,seq,W,H,len(body),seq-1 if kind else 0,base,full,kind,len(ids),0)+(sh(body) if kind==0 else bytes(32))+body
old=bytes((i*13+i//257)%256 for i in range(W*H*3))
new=bytearray(old)
ids=[0,21,239]
for i in ids:
 x,y,w,h=geom(i)
 for r in range(h):
  at=((y+r)*W+x)*3
  for j in range(w*3):new[at+j]^=0xb7
new=bytes(new)
a,b=root(old,1,0,sh(old)),root(new,2,1,bytes(32))
delta=b''.join(b16(i,0)+tile(new,i) for i in ids)
key=frame(1,bytes(32),a,0,[],old)
diff=frame(2,a,b,1,ids,delta)
static=frame(3,b,root(new,3,1,bytes(32)),1,[],b'')
for n,data in [('key.bin',key),('delta.bin',diff),('static.bin',static),('key.rgb',old),('delta.rgb',new)]:P.joinpath(n).write_bytes(data)
# Generate exact sequential static/periodic key validation; independently bind frame sequence.
prev=b
for seq in range(3,62):
 r=root(new,seq,1,bytes(32));P.joinpath(f'static-{seq}.bin').write_bytes(frame(seq,prev,r,1,[],b''))
 prev=r
print('canonical independent Python roots' ,a.hex(),b.hex(),'payload',len(delta),'fullRGB',len(old))

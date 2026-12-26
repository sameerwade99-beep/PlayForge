import struct
RGB=1280*720*3
ZERO=bytes(32)
def header427(h,mode,seq,base_seq,base_sha):
 assert mode in ('PFS2','PFP2') and len(h)==104
 magic,ver,hs,actual,w,height,n,bs,bsha,digest,kind,count,reserved=struct.unpack('!4sHHQHHIQ32s32sHHI',h)
 assert (magic,ver,hs,actual,w,height,reserved)==(mode.encode('ascii'),2,104,seq,1280,720,0)
 assert kind in (0,1)
 if mode=='PFP2':assert bsha==ZERO and digest==ZERO
 if kind==0:assert bs==0 and bsha==ZERO and count==0 and n==RGB
 else:
  assert base_seq>0 and bs==base_seq and bsha==base_sha
  assert 0<=n<RGB and 0<=count<=240 and ((count==0)==(n==0))
 return n,bs,bsha,digest,kind,count
def _tests():
 digest=bytes.fromhex('12'*32)
 def make(mode='PFP2',seq=1,n=RGB,base=0,bsha=ZERO,sha=ZERO,kind=0,count=0,w=1280,height=720,r=0,version=2,hs=104):
  return struct.pack('!4sHHQHHIQ32s32sHHI',mode.encode(),version,hs,seq,w,height,n,base,bsha,sha,kind,count,r)
 assert header427(make(),'PFP2',1,0,None)[0]==RGB
 assert header427(make(mode='PFS2',sha=digest),'PFS2',1,0,None)[0]==RGB
 assert header427(make(seq=2,n=0,base=1,kind=1),'PFP2',2,1,ZERO)[0]==0
 assert header427(make(mode='PFS2',seq=2,n=10,base=1,bsha=digest,sha=digest,kind=1,count=1),'PFS2',2,1,digest)[0]==10
 negatives=[(make(),'PFS2',1,0,None),(make(mode='PFS2',sha=digest),'PFP2',1,0,None),(make(sha=digest),'PFP2',1,0,None),(make(bsha=digest),'PFP2',1,0,None),(make(seq=2),'PFP2',1,0,None),(make(n=RGB+1),'PFP2',1,0,None),(make(w=1279),'PFP2',1,0,None),(make(height=719),'PFP2',1,0,None),(make(r=1),'PFP2',1,0,None),(make(version=1),'PFP2',1,0,None),(make(hs=103),'PFP2',1,0,None),(make(kind=2),'PFP2',1,0,None),(make(seq=2,n=0,base=0,kind=1),'PFP2',2,1,ZERO),(make(seq=2,n=1,base=1,kind=1,count=0),'PFP2',2,1,ZERO),(make(seq=2,n=4,base=1,kind=1,count=241),'PFP2',2,1,ZERO),(make(seq=2,n=RGB,base=1,kind=1,count=1),'PFP2',2,1,ZERO),(make(seq=2,n=0,base=1,kind=1,sha=digest),'PFP2',2,1,ZERO),(make()[:-1],'PFP2',1,0,None)]
 for args in negatives:
  try:header427(*args)
  except AssertionError:continue
  raise AssertionError('accepted malformed/cross mode')
 print('PF427_HOST_STRICT_HEADER_NEGATIVES_PASS count=%d'%len(negatives))
if __name__=='__main__':_tests()

#!/usr/bin/env python3
"""PF424 source-only exact PF423 Android dirty-region conversion draft.
No guest/protocol/digest/control/deadline changes; no build, commit or release."""
import hashlib,pathlib,sys
k,j,t=map(pathlib.Path,sys.argv[1:4]);assert len(sys.argv)==4
draft=pathlib.Path(__file__).resolve().parent
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def edit(p,sha,fn):
    s=p.read_text();assert hashlib.sha256(s.encode()).hexdigest()==sha,(p.name,hashlib.sha256(s.encode()).hexdigest())
    p.write_text(fn(s))
def delta(s):
    s=one(s,'    static final class Frame {','''    /** Immutable, bounded presentation metadata; no RGB/digest exposure. */
    static final class Region {
        final int x,y,width,height;
        private Region(int x,int y,int width,int height){
            this.x=x;this.y=y;this.width=width;this.height=height;
        }
    }
    static final class Update {
        final int convertedPixels;
        final boolean full,fallbackFull;
        private final Region[] regions;
        private Update(int convertedPixels,boolean full,boolean fallbackFull,Region[] regions){
            this.convertedPixels=convertedPixels;this.full=full;this.fallbackFull=fallbackFull;this.regions=regions;
        }
        int regionCount(){return regions.length;}
        Region region(int index){return regions[index];}
    }
    private static final Region[] FULL_REGION={new Region(0,0,WIDTH,HEIGHT)};
    private static final Update FULL_UPDATE=new Update(WIDTH*HEIGHT,true,false,FULL_REGION);
    private static final Update FULL_FALLBACK=new Update(WIDTH*HEIGHT,true,true,FULL_REGION);
    private static final Update EMPTY_UPDATE=new Update(0,false,false,new Region[0]);
    static final class Frame {''')
    s=one(s,'        private final byte[] rgb,digest;\n        private Frame(long sequence,byte[] rgb,byte[] digest,int wirePayload,int kind,int changedTiles){','''        private final byte[] rgb,digest;
        // Sorted tile IDs captured by the parser after bounds/order checks.
        // The array is private and never returned; the parser never mutates
        // it after constructing this fully digest-verified Frame.
        private final int[] dirtyIds;
        private Frame(long sequence,byte[] rgb,byte[] digest,int wirePayload,int kind,int changedTiles,int[] dirtyIds){''')
    s=one(s,'            this.kind=kind;this.changedTiles=changedTiles;','''            this.kind=kind;this.changedTiles=changedTiles;this.dirtyIds=dirtyIds;''')
    s=one(s,'        }\n    }\n    private void closeState(){','''        }
        /** Update only a worker-owned ARGB buffer known to contain the
         * immediately prior verified frame. Every reset/key/nonadjacent
         * base gets a full replay, including a verified static delta.
         * Runs merge adjacent dirty tiles only within the same tile row;
         * no clean pixels are converted on sparse deltas. Dense or highly
         * fragmented deltas use the proven complete conversion instead. */
        Update updateArgb(int[] out,long previousSequence,boolean reset){
            if(out.length!=WIDTH*HEIGHT)throw new IllegalArgumentException("Surface buffer size");
            if(reset||kind==KEY||previousSequence!=sequence-1||previousSequence<=0){
                copyArgb(out);return FULL_UPDATE;
            }
            if(dirtyIds.length==0)return EMPTY_UPDATE;
            Region[] regions=new Region[dirtyIds.length];int n=0,pixels=0;
            for(int i=0;i<dirtyIds.length;){
                int first=dirtyIds[i++],last=first;
                while(i<dirtyIds.length&&dirtyIds[i]==last+1&&dirtyIds[i]/COLS==first/COLS)last=dirtyIds[i++];
                int x=(first%COLS)*TILE,y=(first/COLS)*TILE;
                int right=Math.min(WIDTH,((last%COLS)+1)*TILE);
                int w=right-x,h=Math.min(TILE,HEIGHT-y);
                pixels+=w*h;regions[n++]=new Region(x,y,w,h);
            }
            if(pixels<=0||pixels>WIDTH*HEIGHT)throw new IllegalStateException("Dirty presentation bounds");
            // Conservative host-proven cost boundary. Many JNI bitmap calls
            // and dense writes are not useful; preserve exact full conversion.
            if(pixels>(WIDTH*HEIGHT)/3||n>64){
                copyArgb(out);return FULL_FALLBACK;
            }
            for(int i=0;i<n;i++){
                Region r=regions[i];
                for(int row=0;row<r.height;row++){
                    int start=(r.y+row)*WIDTH+r.x,end=start+r.width,p=start*3;
                    for(int dst=start;dst<end;dst++,p+=3)
                        out[dst]=0xff000000|((rgb[p]&255)<<16)|((rgb[p+1]&255)<<8)|(rgb[p+2]&255);
                }
            }
            return new Update(pixels,false,false,Arrays.copyOf(regions,n));
        }
    }
    private void closeState(){''')
    s=one(s,'            byte[] rgb;\n            if(kind==KEY){','''            byte[] rgb;
            int[] dirtyIds=new int[0];
            if(kind==KEY){''')
    s=one(s,'                    ByteBuffer packet=ByteBuffer.wrap(packed).order(ByteOrder.BIG_ENDIAN);\n                    int last=-1;','''                    ByteBuffer packet=ByteBuffer.wrap(packed).order(ByteOrder.BIG_ENDIAN);
                    dirtyIds=new int[count];int last=-1;''')
    s=one(s,'                        last=id;\n                        int x=','''                        last=id;dirtyIds[i]=id;
                        int x=''')
    s=one(s,'            pending=new Frame(seq,rgb,fullSha,payload,kind,count);','''            // Full digest is mandatory above before dirty metadata escapes.
            pending=new Frame(seq,rgb,fullSha,payload,kind,count,dirtyIds);''')
    return s
def screen(s):
    s=one(s,'    private data class Size(val w:Int,val h:Int)','''    private data class Size(val w:Int,val h:Int)
    // Each published object describes one valid Surface/geometry epoch.
    // Even identical dimensions on a newly created Surface need a full replay.
    private data class SurfaceEpoch424(val holder:SurfaceHolder,val geometry:Size)''')
    s=one(s,'    private val size=AtomicReference<Size?>(null)','''    private val size=AtomicReference<Size?>(null)
    private val epoch424=LiveEpoch424<SurfaceEpoch424>()
    private val readVerifyNs424=AtomicLong(0)
    private val timedReads424=AtomicLong(0)
    private val convertBitmapNs424=AtomicLong(0)
    private val convertedPixels424=AtomicLong(0)
    private val bitmapRegions424=AtomicLong(0)
    private val fullUpdates424=AtomicLong(0)
    private val fallbackFull424=AtomicLong(0)
    private val dirtyUpdates424=AtomicLong(0)
    private val staticSkipped424=AtomicLong(0)
    private val canvasNs424=AtomicLong(0)
    private val ackNs424=AtomicLong(0)
    private val ackCount424=AtomicLong(0)''')
    s=one(s,'                    override fun surfaceCreated(holder:SurfaceHolder){surface.set(holder)}','''                    override fun surfaceCreated(holder:SurfaceHolder){epoch424.clear();surface.set(holder)}''')
    s=one(s,'                        val valid=holder.surface.isValid&&w>0&&h>0','''                        epoch424.clear()
                        val valid=holder.surface.isValid&&w>0&&h>0''')
    s=one(s,'                        if(valid){surface.set(holder);size.set(Size(w,h));ready.countDown()}','''                        if(valid){
                            val geometry=Size(w,h);surface.set(holder);size.set(geometry)
                            epoch424.publish(SurfaceEpoch424(holder,geometry));ready.countDown()
                        }''')
    s=one(s,'                        runCatching{awake422.destroyed(holder)}','''                        epoch424.clear()
                        runCatching{awake422.destroyed(holder)}''')
    s=one(s,'                d.setContentView(root);d.setOnDismissListener{\n                    runCatching{awake422.clear()}','''                d.setContentView(root);d.setOnDismissListener{
                    epoch424.clear()
                    runCatching{awake422.clear()}''')
    s=one(s,'''    private fun paint(frame:LiveDelta415.Frame,bitmap:Bitmap,pixels:IntArray){
        val s=checkNotNull(surface.get()){ "Live surface lost" }
        val geometry=checkNotNull(size.get()){ "Live surface size unavailable" }
        check(s.surface.isValid)
        frame.copyArgb(pixels)
        bitmap.setPixels(pixels,0,LiveDelta415.WIDTH,0,0,LiveDelta415.WIDTH,LiveDelta415.HEIGHT)
        val canvas=s.lockHardwareCanvas()''','''    private fun requireEpoch424(epoch:SurfaceEpoch424){
        epoch424.requireCurrent(epoch){
            surface.get()===epoch.holder&&size.get()==epoch.geometry&&epoch.holder.surface.isValid
        }
    }
    private fun paint(frame:LiveDelta415.Frame,bitmap:Bitmap,pixels:IntArray,
                      previousBitmap:Long,reset:Boolean,epoch:SurfaceEpoch424){
        requireEpoch424(epoch)
        val s=epoch.holder;val geometry=epoch.geometry
        val convertStart=SystemClock.elapsedRealtimeNanos()
        val update=frame.updateArgb(pixels,previousBitmap,reset)
        check(update.regionCount()>0)
        for(i in 0 until update.regionCount()){
            val region=update.region(i)
            bitmap.setPixels(pixels,region.y*LiveDelta415.WIDTH+region.x,LiveDelta415.WIDTH,
                region.x,region.y,region.width,region.height)
        }
        convertBitmapNs424.addAndGet(SystemClock.elapsedRealtimeNanos()-convertStart)
        convertedPixels424.addAndGet(update.convertedPixels.toLong())
        bitmapRegions424.addAndGet(update.regionCount().toLong())
        if(update.full)fullUpdates424.incrementAndGet() else dirtyUpdates424.incrementAndGet()
        if(update.fallbackFull)fallbackFull424.incrementAndGet()
        requireEpoch424(epoch)
        val canvasStart=SystemClock.elapsedRealtimeNanos()
        val canvas=s.lockHardwareCanvas()''')
    s=one(s,'        check(s.surface.isValid&&surface.get()===s){"Live surface changed during presentation"}','''        requireEpoch424(epoch)
        canvasNs424.addAndGet(SystemClock.elapsedRealtimeNanos()-canvasStart)''')
    s=one(s,'                val pixels=IntArray(LiveDelta415.WIDTH*LiveDelta415.HEIGHT)\n                stage.set("WAIT_FIRST")','''                val pixels=IntArray(LiveDelta415.WIDTH*LiveDelta415.HEIGHT)
                var bitmapSeq424=0L
                var presentedEpoch424:SurfaceEpoch424?=null
                stage.set("WAIT_FIRST")''')
    s=one(s,'''                    val frame=parser.read(FrameInput(fd,minOf(bootDeadline,SystemClock.elapsedRealtime()+(if(first)900000L else 15000L)),guard))
                    val previous=displayed.get()
                    if(first||frame.kind==LiveDelta415.KEY||frame.changedTiles>0){
                        paint(frame,checkNotNull(bitmap),pixels);submitted.incrementAndGet()
                    }else check(surface.get()?.surface?.isValid==true&&previous>0){"Previous live surface unavailable"}''','''                    val readStart424=SystemClock.elapsedRealtimeNanos()
                    val frame=parser.read(FrameInput(fd,minOf(bootDeadline,SystemClock.elapsedRealtime()+(if(first)900000L else 15000L)),guard))
                    if(!first){
                        readVerifyNs424.addAndGet(SystemClock.elapsedRealtimeNanos()-readStart424)
                        timedReads424.incrementAndGet()
                    }
                    guard()
                    val previous=displayed.get()
                    val epoch=checkNotNull(epoch424.current()){"Live surface epoch unavailable"}
                    val reset=epoch424.needsFull(first,presentedEpoch424,epoch,bitmapSeq424,previous)
                    if(reset||frame.kind==LiveDelta415.KEY||frame.changedTiles>0){
                        paint(frame,checkNotNull(bitmap),pixels,bitmapSeq424,reset,epoch)
                        submitted.incrementAndGet();presentedEpoch424=epoch
                    }else{
                        requireEpoch424(epoch)
                        check(previous>0&&presentedEpoch424===epoch){"Previous live surface unavailable"}
                        staticSkipped424.incrementAndGet()
                    }
                    // Static verified RGB equals the prior buffer; only its
                    // logical sequence advances. Dirty/key copies were posted.
                    bitmapSeq424=frame.sequence''')
    s=one(s,'''                    parser.respond(responseOutput(fd,minOf(bootDeadline,SystemClock.elapsedRealtime()+5000L),guard),frame,op,
                        if(validTap)checkNotNull(tap).x else 0,if(validTap)checkNotNull(tap).y else 0)''','''                    val ackGuard424:()->Unit={guard();requireEpoch424(epoch)}
                    ackGuard424()
                    val ackStart424=SystemClock.elapsedRealtimeNanos()
                    parser.respond(responseOutput(fd,minOf(bootDeadline,SystemClock.elapsedRealtime()+5000L),ackGuard424),frame,op,
                        if(validTap)checkNotNull(tap).x else 0,if(validTap)checkNotNull(tap).y else 0)
                    ackNs424.addAndGet(SystemClock.elapsedRealtimeNanos()-ackStart424);ackCount424.incrementAndGet()''')
    s=one(s,'        " stop="+stopSent.get()+" eof="+clean.get()+" no_game_fps_claim=1"','''        " stop="+stopSent.get()+" eof="+clean.get()+" no_game_fps_claim=1"+
        "\\nPF424_ANDROID_LIVE_COSTS timed_reads="+timedReads424.get()+
        " read_verify_wait_us="+readVerifyNs424.get()/1000L+" convert_bitmap_us="+convertBitmapNs424.get()/1000L+
        " converted_pixels="+convertedPixels424.get()+" bitmap_regions="+bitmapRegions424.get()+
        " full_updates="+fullUpdates424.get()+" fallback_full="+fallbackFull424.get()+" dirty_updates="+dirtyUpdates424.get()+" static_skipped="+staticSkipped424.get()+
        " canvas_us="+canvasNs424.get()/1000L+" ack_us="+ackNs424.get()/1000L+" ack_count="+ackCount424.get()+
        " boot_first_read_excluded=1 no_game_fps_claim=1"''')
    s=one(s,'        activity.runOnUiThread{\n            runCatching{awake422.clear()}','''        activity.runOnUiThread{
            epoch424.clear()
            runCatching{awake422.clear()}''')
    s=one(s,'        pendingTap.set(null);runCatching{peer?.close()}','''        epoch424.clear()
        pendingTap.set(null);runCatching{peer?.close()}''')
    return s
edit(j/"LiveDelta415.java","2313c922ec1dd845cf8207fa9bb1de53a62111996dff800ee9a4df81d046c174",delta)
edit(k/"LiveScreen416.kt","f5e44fdd7d9bb49fc43deb604ba812a9266d7901c716e82290fca94faf406216",screen)
for name,target in [("LiveEpoch424.kt",k),("LiveEpoch424Test.kt",t) ]:
    f=target/name;assert not f.exists(),name;f.write_bytes((draft/name).read_bytes())
print("PF424_EXACT_PF423_DIRTY_TILE_ANDROID_SOURCE_OVERLAY_ONLY")

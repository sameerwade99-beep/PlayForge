package com.playforge.playforge

/** Admission and terminal evidence for the separate disposable user-only route.
 * Never changes a selected path, writes SAF source, or certifies persistent saves. */
internal object PrivateUser438 {
    private const val CAP=8388608L
    fun requireRootEntry(entry:String){
        check('/' !in entry&&entry.endsWith(".exe",ignoreCase=true)&&entry.matches(Regex("[A-Za-z0-9._-]{1,255}"))){"Private user requires a root-level ASCII EXE"}
    }
    fun requireScannedPath(path:String,isDir:Boolean){
        val head=path.substringBefore('/')
        if(head.equals("user",ignoreCase=true))
            check(path=="user"&&isDir){"Private user requires an absent or empty lowercase user folder; original left unchanged"}
    }
    fun rootCount(entry:String,files:List<String>):Int{
        requireRootEntry(entry)
        check(files.count{it==entry}==1)
        val names=linkedMapOf<String,String>()
        for(path in files){
            requireScannedPath(path,false)
            val head=path.substringBefore('/')
            check(head.matches(Regex("[A-Za-z0-9._-]{1,255}"))&&head!="."&&head!=".."){"Private user requires unambiguous ASCII root names"}
            val key=head.lowercase(java.util.Locale.ROOT)
            check(names.putIfAbsent(key,head).let{it==null||it==head})
            check(names.size<=128){"Private user supports at most 128 represented root entries"}
        }
        return names.size.also{check(it in 1..128)}
    }
    fun verify(raw:String,roots:Int){
        check(raw.length<=16*1024*1024&&roots in 1..128)
        val l=raw.lines().map{it.removeSuffix("\r")}
        fun one(prefix:String):Int{
            val ix=l.indices.filter{l[it].startsWith(prefix)}
            check(ix.size==1){"Missing/duplicate private user proof"}
            return ix.single()
        }
        val mounted=one("PF355_DIRECT_SOURCE_MOUNT_READY")
        val absent=one("PF438_SOURCE_USER_VIEW_ABSENT")
        val cap=one("PF438_PRIVATE_LOOP_CAP_OK")
        val ready=one("PF438_RO_PROJECTION_READY")
        val exec=one("PF416_SELECTED_WINE_EXEC_READY")
        val drained=one("PF315_GUEST_WINESERVER_DRAINED")
        val verified=one("PF438_PROJECTION_IDENTITIES_CAP_OK")
        val clean=one("PF438_PROJECTION_ALL_MOUNTS_AND_LOOP_CLEAN")
        val unmounted=one("PF355_DIRECT_SOURCE_UNMOUNTED")
        check(listOf(mounted,absent,cap,ready,exec,drained,verified,clean,unmounted).zipWithNext().all{(a,b)->a<b})
        for((i,s) in listOf(mounted to "PF355_DIRECT_SOURCE_MOUNT_READY",absent to "PF438_SOURCE_USER_VIEW_ABSENT",exec to "PF416_SELECTED_WINE_EXEC_READY",drained to "PF315_GUEST_WINESERVER_DRAINED",verified to "PF438_PROJECTION_IDENTITIES_CAP_OK",clean to "PF438_PROJECTION_ALL_MOUNTS_AND_LOOP_CLEAN",unmounted to "PF355_DIRECT_SOURCE_UNMOUNTED"))check(l[i]==s)
        val m=checkNotNull(Regex("PF438_PRIVATE_LOOP_CAP_OK backing=8388608 filesystem=([0-9]{1,7})").matchEntire(l[cap]))
        check(m.groupValues[1].toLong() in 1..CAP)
        check(l[ready]=="PF438_RO_PROJECTION_READY source_binds=$roots user_only_rw=1")
        check(l.none{it.startsWith("PF438_USER_PATH_COLLISION_REJECTED")||it.startsWith("PF438_ROOT_ENTRY_UNSUPPORTED")||it.startsWith("PF438_ROOT_NAMES_UNSUPPORTED")})
    }
}

package com.playforge.playforge

/** Additional exact direct-source evidence. The legacy evidence gate still runs first. */
internal object DirectSessionEvidence355 {
    private val ordered = listOf(
        "PF309_GAME_FILES_VERIFIED",
        "PF355_CONTROL_METADATA_ONLY",
        "PF355_DIRECT_SOURCE_MOUNT_READY",
        "PF355_DIRECT_ENTRY_READY",
        "PF315_GUEST_EXEC_BEGIN",
        "PF315_GUEST_WINESERVER_DRAINED",
        "PF355_DIRECT_SOURCE_UNMOUNTED",
        "PF315_GUEST_SESSION_COMPLETE"
    )
    fun requireSuccess(raw:String){
        val lines=raw.replace("\r","").replace(Regex("\\u001b\\[\\?25[lh]"),"").lines()
        val locations=ordered.map{marker ->
            check(lines.count{it==marker}==1){"Missing or duplicate direct-source evidence: $marker"}
            lines.indexOf(marker)
        }
        check(locations==locations.sorted()){"Direct-source evidence out of order"}
    }
}

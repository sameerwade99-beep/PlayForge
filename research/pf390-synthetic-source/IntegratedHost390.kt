package com.playforge.playforge
import java.io.File
/** Host-only synthetic metadata control: app-owned fixed PE, no selected
 * game enumeration, hashing or source handles. Transport is separate and
 * refuses every byte request. */
fun main(args:Array<String>) {
    require(args.size==2)
    val parent=File(args[0]).canonicalFile
    val fixture=File(args[1]).canonicalFile
    require(fixture.isFile && fixture.length()==DirectControl355.FIXTURE_BYTES)
    val alias="PF390-fixture.exe"
    val table=parent.resolve("manifest.tsv")
    check(table.createNewFile())
    table.writeText("1\t${DirectControl355.FIXTURE_BYTES}\t$alias\n")
    val proof=DirectControl355.pack(parent,table,alias,{fixture.inputStream()}) {
        check(parent.usableSpace>=1073741824L)
    }
    val cfg=parent.resolve("direct-config.cpio.gz")
    check(cfg.createNewFile())
    cfg.writeBytes(DirectConfig355.write(proof.bytes,proof.sha256,proof.sums.readText()))
    println("PF390_SYNTHETIC_ALIAS id=1 bytes=${DirectControl355.FIXTURE_BYTES} path=$alias")
    println("PF390_CONTROL_VOLUME_READY bytes=${proof.bytes} sha=${proof.sha256} selected_hdd_files=0 source_handles=0")
}

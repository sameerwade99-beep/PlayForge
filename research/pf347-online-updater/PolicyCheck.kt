package com.playforge.playforge

import java.net.URL
fun main() {
    val p=ApprovedUpdatePolicy
    val hash="a".repeat(64)
    check(p.valid(346,347,1210529288L,hash,"PlayForge-preview-347.apk"))
    check(p.valid(346,347,p.MAX_BYTES,hash,"PlayForge-preview-347.apk"))
    check(!p.valid(346,347,p.MAX_BYTES+1,hash,"PlayForge-preview-347.apk"))
    check(!p.valid(347,347,1210529288L,hash,"PlayForge-preview-347.apk"))
    check(!p.valid(346,347,1210529288L,"bad","PlayForge-preview-347.apk"))
    check(!p.valid(346,347,1210529288L,hash,"../PlayForge-preview-347.apk"))
    check(p.percent(1210529288L,1210529288L)==100)
    check(p.validNotes("Test\nNotes"))
    check(!p.validNotes("a".repeat(1025)))
    check(!p.validNotes("bad\u0000note"))
    check(p.allowedUrl(URL(p.BASE+"update.json")))
    check(!p.allowedUrl(URL("http://github.com/evil")))
    check(!p.allowedUrl(URL("https://github.com.evil.example/asset")))
    check(!p.allowedUrl(URL("https://user@github.com/asset")))
    println("PF347_UPDATER_POLICY_PASS: 14/14")
}

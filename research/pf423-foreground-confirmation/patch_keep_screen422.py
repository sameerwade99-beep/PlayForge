#!/usr/bin/env python3
"""Source-only reviewed PF421 overlay. No build, repository write or release.
Patch exact generated PF421 Kotlin files; display-only executable basename and
explicit route confirmation, foreground Surface keep-screen-on with teardown."""
import hashlib,pathlib,sys
root=pathlib.Path(sys.argv[1]);tests=pathlib.Path(sys.argv[2]);draft=pathlib.Path(__file__).resolve().parent
assert len(sys.argv)==3
def one(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def edit(n,pin,fn):
    p=root/n;s=p.read_text();assert hashlib.sha256(s.encode()).hexdigest()==pin,(n,hashlib.sha256(s.encode()).hexdigest())
    p.write_text(fn(s))
def screen(s):
    s=one(s,'    private var lastStatus=0L','''    private var lastStatus=0L
    // Main thread only; no Android wake lock or extra permission.
    private val awake422=LiveAwake422<SurfaceHolder>{holder,keep->holder.setKeepScreenOn(keep)}''')
    s=one(s,'                        if(holder.surface.isValid&&w>0&&h>0){surface.set(holder);size.set(Size(w,h));ready.countDown()}','''                        val valid=holder.surface.isValid&&w>0&&h>0
                        // SurfaceHolder's flag applies only while its Surface is displayed.
                        awake422.update(holder,valid&&!closed.get()&&!closingUi.get()&&!activity.isFinishing&&!activity.isDestroyed)
                        if(valid){surface.set(holder);size.set(Size(w,h));ready.countDown()}''')
    s=one(s,'                        surface.compareAndSet(holder,null);size.set(null);pendingTap.set(null)','''                        runCatching{awake422.destroyed(holder)}
                        surface.compareAndSet(holder,null);size.set(null);pendingTap.set(null)''')
    s=one(s,'                d.setContentView(root);d.setOnDismissListener{\n                    if(!closingUi.get()&&!closed.get())stopSession(LiveStopCause421.DIALOG_DISMISSED)','''                d.setContentView(root);d.setOnDismissListener{
                    runCatching{awake422.clear()}
                    if(!closingUi.get()&&!closed.get())stopSession(LiveStopCause421.DIALOG_DISMISSED)''')
    s=one(s,'        activity.runOnUiThread{dialog?.dismiss();dialog=null;status=null;stopButton=null}','''        activity.runOnUiThread{
            runCatching{awake422.clear()}
            runCatching{surface.get()?.setKeepScreenOn(false)}
            dialog?.dismiss();dialog=null;status=null;stopButton=null
        }''')
    return s
def library(s):
    # Limit all replacements to the exact launchDirectGame355 branch.
    a=s.index('                "launchDirectGame355" -> {')
    b=s.index('                "launchAcceleratedGame353", "testAccelerated353" -> {',a)
    pre,body,post=s[:a],s[a:b],s[b:]
    body=one(body,'                    check(row.getBoolean("folder")) {"Choose the full game folder for direct launch"}','''                    check(row.getBoolean("folder")) {"Choose the full game folder for direct launch"}
                    // Capture the exact persisted selection once, before confirmation.
                    // Only a safe display basename is shown; URI/path do not appear in reports.
                    val selectedEntry422=row.getString("path")
                    val selectedName422=SelectedLaunch422.basename(selectedEntry422)
                    val selectedUri422=Uri.parse(row.getString("uri"))
                    val selectedGrant422=Uri.parse(row.getString("grant"))''')
    body=one(body,'                        choices.addView(normal);choices.addView(original);choices.addView(zink);choices.addView(desktop);choices.addView(desktopGame);choices.addView(liveScreen);choices.check(normal.id)\n                        android.app.AlertDialog.Builder(activity)','''                        choices.addView(normal);choices.addView(original);choices.addView(zink);choices.addView(desktop);choices.addView(desktopGame);choices.addView(liveScreen);choices.check(normal.id)
                        val launchIds422=listOf(normal.id,original.id,zink.id,desktop.id,desktopGame.id,liveScreen.id)
                        fun mode422()=SelectedLaunch422.mode(choices.checkedRadioButtonId,launchIds422)
                        val commonText422="All three selected-game options verify the selected folder in place. Live Screen displays actual 720p guest pixels with bounded single taps and a Stop button; no gameplay FPS, keyboard/controller, sound or online certification. All graphics inventory options use a reviewed app-owned fixture only, without reading the selected folder or HDD. Offline reviewed direct profile: 8 vCPU, 4 GiB guest RAM, 1280x720 guest desktop. Saved per-game CPU/RAM/resolution settings are not applied to this direct path. Steam/Rockstar authentication and online play are not supported by this offline path. No source writes, validated game compatibility or FPS proof. Leaving the app or disconnecting storage stops the session. Only run trusted software."
                        val dialog422=android.app.AlertDialog.Builder(activity)''')
    body=one(body,'                            .setMessage("All three selected-game options verify the selected folder in place. Live Screen displays actual 720p guest pixels with bounded single taps and a Stop button; no gameplay FPS, keyboard/controller, sound or online certification. All graphics inventory options use a reviewed app-owned fixture only, without reading the selected folder or HDD. Offline reviewed direct profile: 8 vCPU, 4 GiB guest RAM, 1280x720 guest desktop. Saved per-game CPU/RAM/resolution settings are not applied to this direct path. Steam/Rockstar authentication and online play are not supported by this offline path. No source writes, validated game compatibility or FPS proof. Leaving the app or disconnecting storage stops the session. Only run trusted software.")','                            .setMessage(SelectedLaunch422.Mode.SELECTED_ORIGINAL.detail(selectedName422)+"\\n\\n"+commonText422)')
    body=one(body,'''                            .setPositiveButton("Run direct") { _,_ ->
                                val liveOnly416=choices.checkedRadioButtonId==liveScreen.id
                                val graphicsOnly=choices.checkedRadioButtonId!=normal.id && choices.checkedRadioButtonId!=desktopGame.id && !liveOnly416
                                val zinkOnly=choices.checkedRadioButtonId==zink.id
                                val desktopOnly=choices.checkedRadioButtonId==desktop.id || choices.checkedRadioButtonId==desktopGame.id || liveOnly416''','''                            .setPositiveButton(SelectedLaunch422.Mode.SELECTED_ORIGINAL.button()) { _,_ ->
                                val mode=mode422()
                                if(mode==null){accepted=true;busy=false;result.error("LIBRARY_ERROR","No reviewed launch option selected",null);return@setPositiveButton}
                                val liveOnly416=mode.liveOnly
                                val graphicsOnly=mode.graphicsOnly
                                val zinkOnly=mode.zinkOnly
                                val desktopOnly=mode.desktopOnly''')
    body=one(body,'                                    val grant=Uri.parse(row.getString("grant"))\n                                    check(checkGrant(grant)) {"Folder permission expired; add it again"}\n                                    val entry=row.getString("path")\n                                    val selected=Uri.parse(row.getString("uri"))','''                                    val grant=selectedGrant422
                                    check(checkGrant(grant)) {"Folder permission expired; add it again"}
                                    val entry=selectedEntry422
                                    val selected=selectedUri422''')
    body=one(body,'                            }.show()\n                    } catch(e:Exception) {','''                            }.show()
                        fun refreshConfirmation422(){
                            val mode=mode422()
                            val action=dialog422.getButton(android.app.AlertDialog.BUTTON_POSITIVE)
                            action.isEnabled=mode!=null
                            action.text=mode?.button()?:"Choose a launch option"
                            dialog422.setMessage((mode?.detail(selectedName422)?:"Choose a reviewed launch option")+"\\n\\n"+commonText422)
                        }
                        choices.setOnCheckedChangeListener{_,_->refreshConfirmation422()}
                        refreshConfirmation422()
                    } catch(e:Exception) {''')
    assert 'candidates.count{it.uri==selected&&it.path==entry}==1' in body
    assert 'runDirectGame355(grant,docs,entry,false,false,desktopOnly)' in body
    assert 'runDirectGame355(Uri.EMPTY,emptyList(),SyntheticFixture390.ENTRY,true,zinkOnly,desktopOnly)' in body
    assert 'choices.check(normal.id)' in body
    return pre+body+post
edit("LiveScreen416.kt","1599ade9fd2ababcb946c29b49be64727e6f953189bb04fa20f2b6467e8bd71f",screen)
edit("GameLibrary301.kt","cffc7e239a8b0563ff373572b5bc709366fadaad2e79db7241daeb4797de1453",library)
for name,target in [("SelectedLaunch422.kt",root),("SelectedLaunch422Test.kt",tests)]:
    p=target/name;assert not p.exists(),name;p.write_bytes((draft/name).read_bytes())
print("PF422_EXACT_PF421_FOREGROUND_KEEP_SCREEN_AND_SELECTED_EXECUTABLE_CONFIRMATION_SOURCE_OVERLAY")

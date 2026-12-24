"""Reconstruct Flutter-only signed PF352 source from exact archived final files and original producer snippets.
No native build, no signing or APK. Preserve all 32 previous test bodies."""
import ast,hashlib,json,pathlib,sys,textwrap
P=pathlib.Path
d=P(sys.argv[1])
workflow=(d/'old-workflow.yml').read_text()
restricted=(d/'restricted.sh').read_text()
vulkan=(d/'vulkan.sh').read_text()
library=(d/'library305.sh').read_text()
forward=(d/'forward.py').read_text()
def sha(b):return hashlib.sha256(b).hexdigest()
def block(s,a,b):
    assert s.count(a)==1,a
    start=s.index(a)+len(a);end=s.index(b,start)
    return s[start:end]
def one(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def write(path,s):
    p=P(path);p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
def yamlstrip(s):return ''.join(line[10:] if line.startswith('          ') else line for line in s.splitlines(keepends=True))
def execpart(s):exec(s,{"Path":P,"one":one})
# Exact source-only parts of original producer; never execute shell/native changes.
for name in ('lib/core/settings/app_settings_store.dart','test/app_settings_store_test.dart','test/quick_engine_diagnostics_test.dart'):
    write(name,yamlstrip(block(workflow,"          cat > "+name+" <<'DART'\n","\n          DART"))+"\n")
execpart('bridge=Path("lib/core/runtime/runtime_bridge.dart")'+block(restricted,'bridge=Path("lib/core/runtime/runtime_bridge.dart")','ui=Path("lib/features/runtime/presentation/runtime_tools_screen.dart")'))
execpart('p=Path("test/runtime_tools_screen_test.dart")'+block(restricted,'p=Path("test/runtime_tools_screen_test.dart")','\nPY'))
execpart(yamlstrip('          test=Path("test/runtime_tools_screen_test.dart")'+block(workflow,'          test=Path("test/runtime_tools_screen_test.dart")','\n          PY')))
execpart('test=Path("test/runtime_tools_screen_test.dart")'+block(vulkan,'test=Path("test/runtime_tools_screen_test.dart")','\nPY'))
execpart(yamlstrip('          p=Path("lib/main.dart")'+block(workflow,'          p=Path("lib/main.dart")','          p=Path("lib/features/settings/presentation/settings_screen.dart")')))
execpart(yamlstrip('          p=Path("lib/core/settings/app_settings_store.dart")'+block(workflow,'          p=Path("lib/core/settings/app_settings_store.dart")','          p=Path("lib/features/settings/presentation/settings_screen.dart")')))
execpart(yamlstrip('          p=Path("pubspec.yaml")'+block(workflow,'          p=Path("pubspec.yaml")','          p=Path("lib/features/home/presentation/home_screen.dart")')))
execpart(yamlstrip('          p=Path("test/widget_test.dart")'+block(workflow,'          p=Path("test/widget_test.dart")','          print("PLAYFORGE_BRANDING_152_EXACT_ASSETS_OK")')))
# Actual PF301 source producer replaces only the home navigation shell, preserving the branded dashboard.
execpart(yamlstrip('          p=Path("lib/features/home/presentation/home_screen.dart")'+block(workflow,'          p=Path("lib/features/home/presentation/home_screen.dart")','          p=Path("test/widget_test.dart")')))
source=d/'signed'
inventory=json.loads((source/'inventory.json').read_text())
for n in ('home_screen.dart','settings_screen.dart','engine_options_test.dart'):
    assert sha((source/'src301'/n).read_bytes())==inventory['src301/'+n],n
options=(d/'options301.py').read_text()
exec('home = Path(\'lib/features/home/presentation/home_screen.dart\')'+block(options,"home = Path('lib/features/home/presentation/home_screen.dart')","# Same guest, timings and frame checks"),{"Path":P,"once":one,"bundle":source/'src301'})
assert 'assets/branding/cover.png' in P('lib/features/home/presentation/home_screen.dart').read_text()
execpart(block(library,"python3 - <<'PYTEST'\n","\nPYTEST"))
# Extract the two exact literal source files from the authenticated PF192 producer.
tree=ast.parse(forward)
for variable,path in (('panel','lib/features/runtime/presentation/forward_control_192_panel.dart'),('test','test/forward_control_192_panel_test.dart')):
    calls=[x.value for x in tree.body if isinstance(x,ast.Expr) and isinstance(x.value,ast.Call) and isinstance(x.value.func,ast.Attribute) and isinstance(x.value.func.value,ast.Name) and x.value.func.value.id==variable and x.value.func.attr=='write_text']
    assert len(calls)==1
    write(path,ast.literal_eval(calls[0].args[0]))
source=d/'signed'
inventory=json.loads((source/'inventory.json').read_text())
mapping={
 "android338-source/runtime_tools_screen.dart":"lib/features/runtime/presentation/runtime_tools_screen.dart",
 "android340-unified-source/unified_diagnostics_340.dart":"lib/features/runtime/presentation/unified_diagnostics_340.dart",
 "android340-unified-source/unified_diagnostics_340_test.dart":"test/unified_diagnostics_340_test.dart",
 "android330-source/library_live_328.dart":"lib/features/library/presentation/library_live_328.dart",
 "android329-source/library_live_329_test.dart":"test/library_live_329_test.dart",
 "android317-source/game_library_screen.dart":"lib/features/library/presentation/game_library_screen.dart",
 "android317-source/game_library301_test.dart":"test/game_library301_test.dart",
 "src271/virgl271_test.dart":"test/virgl271_test.dart",
 "src274/virgl274_test.dart":"test/virgl274_test.dart",
 "src284/virgl284_test.dart":"test/virgl284_test.dart",
 "src301/engine_options_test.dart":"test/engine_options_test.dart",
 "src301/settings_screen.dart":"lib/features/settings/presentation/settings_screen.dart",
}
copied={"lib/features/home/presentation/home_screen.dart":sha(P("lib/features/home/presentation/home_screen.dart").read_bytes())}
for name,target in mapping.items():
    data=(source/name).read_bytes()
    assert sha(data)==inventory[name],name
    p=P(target);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    copied[target]=sha(data)
new=d/'new';old=d/'old'
for name in ('FixedSession315.kt','MainActivity.kt','GameLibrary301.kt','LibraryVirgl353.kt'):
    assert (old/name).read_bytes()==(new/name).read_bytes(),name
old_ui=(old/'game_library_screen.dart').read_text();new_ui=(new/'game_library_screen.dart').read_text()
# Only the new fixed card is repositioned, with the explicit title tap; old controls untouched.
assert 'PF353 Windows GPU window test' in old_ui and 'PF353 Windows GPU window test' in new_ui
assert new_ui.index("Test Wine session root")<new_ui.index("PF353 Windows GPU window test")
assert old_ui.index("Test Wine session root")>old_ui.index("PF353 Windows GPU window test")
assert "ValueKey('pf353-fixed-gpu-test')" in new_ui
p=P('lib/features/library/presentation/game_library_screen.dart')
assert sha(p.read_bytes())=="d8a464e48b46534d991a90e2b8103a5a1a516eadcfecf2ac0940758990e00b66"
p.write_text(new_ui)
copied[str(p)]=sha(p.read_bytes())
(d/'protected-dart-source.json').write_text(json.dumps(copied,indent=2))
expected={'app_settings_store_test.dart','widget_test.dart','quick_engine_diagnostics_test.dart','forward_control_192_panel_test.dart','runtime_tools_screen_test.dart','virgl274_test.dart','virgl271_test.dart','virgl284_test.dart','engine_options_test.dart','game_library301_test.dart','library_live_329_test.dart','unified_diagnostics_340_test.dart'}
assert {p.name for p in P("test").glob("*_test.dart")}==expected
print("PF353_FLUTTER_EXACT_PREVIOUS_12_TEST_FILES_AND_VIEWPORT_ONLY_SOURCE_DELTA_RECONSTRUCTED")

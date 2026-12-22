"""PF340: bounded, sequential diagnostics; exact, auditable UI-only delta."""
from pathlib import Path
import re

def transform_ui(s, sources):
    assert s.count("class _RuntimeToolsScreenState extends State<RuntimeToolsScreen> {") == 1
    assert s.count("_quickEnginePanel(),") == 1
    assert len(re.findall(r"bool get _busy\s*=>", s)) == 1
    assert "unified_diagnostics_340.dart" not in s
    s = "import 'unified_diagnostics_340.dart';\n" + s
    s = re.sub(r"bool get _busy\s*=>", "bool get _busy => _unified340Running ||", s, count=1)
    s = s.replace("_quickEnginePanel(),", "_unified340Panel(),\n          _quickEnginePanel(),")
    anchor = "class _RuntimeToolsScreenState extends State<RuntimeToolsScreen> {"
    return s.replace(anchor, anchor + "\n" + (sources / "panel.dart.inc").read_text())

def main():
    p = Path("lib/features/runtime/presentation/runtime_tools_screen.dart")
    sources = Path(__file__).resolve().parent
    target = p.parent / "unified_diagnostics_340.dart"
    test = Path("test/unified_diagnostics_340_test.dart")
    assert not target.exists() and not test.exists()
    s = transform_ui(p.read_text(), sources)
    target.write_bytes((sources / target.name).read_bytes())
    test.write_bytes((sources / test.name).read_bytes())
    p.write_text(s)
    print("PF340_UNIFIED_DIAGNOSTIC_UI_INTEGRATED")

if __name__ == "__main__":
    main()

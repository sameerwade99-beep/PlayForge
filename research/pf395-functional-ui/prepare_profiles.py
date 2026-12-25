#!/usr/bin/env python3
"""PF395 truthful profile UI patch, applied only after exact Home/About output."""
import argparse, hashlib, pathlib, subprocess, tempfile, json
INPUT="53601f00919434cc10dcc416b764f884b3db00e4a297cee658b4e03edebe0725"
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def one(s,a,b):
    if s.count(a)!=1:raise ValueError("unexpected source anchor "+a[:140])
    return s.replace(a,b,1)
def fmt(s,dart):
    with tempfile.TemporaryDirectory() as tmp:
        p=pathlib.Path(tmp)/"input.dart";p.write_text(s)
        subprocess.run([dart,"format",str(p)],check=True,capture_output=True)
        return p.read_text()
PROFILE_TEXT="""  bool _preparedProfileMatches(int cpu, int ram, String resolution) =>
      cpu == 8 && ram == 3072 && resolution == '1280x720';

  Widget _profileReadout(Map<String, dynamic> game) {
    final matches = _preparedProfileMatches(
      game['cpu'] as int, game['ram'] as int, game['resolution'] as String,
    );
    return Column(
      key: ValueKey('pf395-profile-readout-${game['id']}'),
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (game['folder'] == true)
          Text(t(
            'التشغيل المباشر (أي محرك متاح): 8 vCPU · RAM 4096 MiB · دقة 1280×720 ثابتة.',
            'Direct launch (any available backend): fixed 8 vCPU · 4096 MiB RAM · 1280×720 profile.',
          )),
        Text(t(
          'التشغيل من القرص المجهّز: 8 vCPU · RAM 3072 MiB · دقة 1280×720 مطلوبة.',
          'Prepared-disk launch: required 8 vCPU · 3072 MiB RAM · 1280×720 profile.',
        )),
        Text(matches
          ? t('القيم المحفوظة مطابقة للملف المطلوب؛ يلزم التحقق من القرص.', 'Saved values match the required profile; disk verification is still required.')
          : t('القيم المحفوظة لا تطابق الملف المطلوب. عدّلها من الإعدادات ثم أعد إنشاء قرص اللعبة.', 'Saved values do not match the required profile. Set the required profile in Settings, then recreate the game disk.')),
      ],
    );
  }

"""
DIALOG="""                  Text(t(
                    'القيم المحفوظة أدناه ليست إعدادات تشغيل فعلية قابلة للتخصيص. لا يستخدمها التشغيل المباشر؛ التشغيل المجهّز يتطلب الملف الثابت.',
                    'Saved values below are not freely configurable runtime settings. Direct launch ignores them; prepared launch requires the fixed profile.',
                  )),
                  const SizedBox(height: 8),
                  _profileReadout(game),
                  const SizedBox(height: 8),
                  Text(
                    '${t('القيم المحفوظة', 'Saved values')}: $cpu vCPU · $ram MiB · $resolution',
                    key: const ValueKey('pf395-saved-profile'),
                  ),
                  const SizedBox(height: 8),
                  OutlinedButton.icon(
                    key: const ValueKey('pf395-use-prepared-profile'),
                    onPressed: _preparedProfileMatches(cpu, ram, resolution)
                        ? null
                        : () => setDialogState(() {
                              cpu = 8;
                              ram = 3072;
                              resolution = '1280x720';
                            }),
                    icon: const Icon(Icons.check_circle_outline),
                    label: Text(t('استخدم ملف التشغيل المجهّز المطلوب', 'Use required prepared profile')),
                  ),
                  Text(t(
                    'يمكن طلب عاملَي تصيير أو أربعة في حوار التشغيل المجهّز. هذا طلب تشغيل فقط وليس قياس أداء.',
                    'Two or four render workers can be requested in the prepared launch dialog. This is a launch request, not a performance measurement.',
                  )),
"""
def prepare(src,dart):
    if sha(src)!=INPUT:raise ValueError("PF395 game library input hash mismatch")
    s=one(src,"  Future<void> _settings(Map<String, dynamic> game) async {",PROFILE_TEXT+"  Future<void> _settings(Map<String, dynamic> game) async {")
    start="                  Text(\n                    t(\n                      'يتم حفظ تفضيلات المحرك فقط. لن تطبق حتى يتم اعتماد تشغيل الألعاب الخارجية.',"
    end="                ],\n              ),\n            ),\n            actions: ["
    i=s.index(start);j=s.index(end,i)
    before=s[i:j]
    assert before.count("DropdownButtonFormField")==3
    s=s[:i]+DIALOG+s[j:]
    # Dialog readout follows pending edits; card readout follows actual saved values.
    s=one(s,"                  _profileReadout(game),","                  _profileReadout({...game, 'cpu':cpu, 'ram':ram, 'resolution':resolution}),")
    s=one(s,"                const SizedBox(height: 8),\n                Text(\n                  t(\n                    'التشغيل والتحكم الخارجي غير معتمدين بعد.',","                const SizedBox(height: 8),\n                _profileReadout(game),\n                const SizedBox(height: 8),\n                Text(\n                  t(\n                    'التشغيل والتحكم الخارجي غير معتمدين بعد.',")
    s=one(s,"                    TextButton.icon(\n                      onPressed: _busy\n                          ? null\n                          : () => _run(() => _settings(game)),","                    TextButton.icon(\n                      key: ValueKey('pf395-profile-settings-${game['id']}'),\n                      onPressed: _busy\n                          ? null\n                          : () => _run(() => _settings(game)),")
    return fmt(s,dart)
def main():
    p=argparse.ArgumentParser();p.add_argument("root",type=pathlib.Path);p.add_argument("--dart",required=True);p.add_argument("--apply",action="store_true");a=p.parse_args()
    path=a.root/"lib/features/library/presentation/game_library_screen.dart";before=path.read_text();after=prepare(before,a.dart)
    print(json.dumps({"before":sha(before),"after":sha(after)},indent=2))
    if a.apply:path.write_text(after);print("PF395_PROFILE_PATCH_APPLIED")
    else:print("PF395_PROFILE_PREFLIGHT_ONLY")
if __name__=="__main__":main()

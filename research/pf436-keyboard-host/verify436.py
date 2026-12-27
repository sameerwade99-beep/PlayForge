import pathlib,json,sys,re
d=pathlib.Path(sys.argv[1])/'evidence';lines=(d/'guest.log').read_text().splitlines()
j=json.loads((d/'frames.json').read_text());f=j['frames'];assert j['wire_mode']=='PFA4' and j['sender_digest_verified']
keys=[x for x in f if x['op']==3];taps=[x for x in f if x['op']==1];stops=[x for x in f if x['op']==2]
assert len(taps)==len(stops)==1 and len(keys)==98
assert taps[0]['seq']<keys[0]['seq']<=keys[-1]['seq']<stops[0]['seq']
assert [x['key_class'] for x in keys]==['printable']*96+['backspace','enter']
assert all(x.get('key_class') is None for x in f if x['op']!=3)
assert all('x' not in x and 'y' not in x and 'key_code' not in x for x in f)
def line(prefix):
 xs=[x for x in lines if x.startswith(prefix)];assert len(xs)==1,(prefix,len(xs));return xs[0]
mode=line('PF435_MODE_COUNTS ');stage=line('PF425_DIRTY_ROWS ')
order=['PF435_PRODUCTION_PFA4_ADAPTIVE_FRAME_BOUND','PF436_KEYBOARD_CONTROL_PFK2_ASCII_ONLY','PF416_GUEST_SCREEN_CAPTURE_READY size=1280x720','PF416_SELECTED_WINE_EXEC_READY','PF315_GUEST_PROCESS_EXIT=0',mode,'PF436_KEYBOARD_COUNTS keys=98 printable=96 backspace=1 enter=1',stage,'PF418_SHM_DETACHED_AND_REMOVED',line('PF416_GUEST_SCREEN_STREAM_DONE '),'PF418_ROOT_SHM_ID_GONE','PF416_GUEST_SCREEN_STREAM_CLEAN']
assert all(lines.count(x)==1 for x in order) and [lines.index(x) for x in order]==sorted(lines.index(x) for x in order)
app=['PF318_APP_LOG: PF415_WIN64_REAL_LEFT_CLICK','PF318_APP_LOG: PF436_WIN32_EDIT_FOCUS_READY','PF318_APP_LOG: PF436_WIN32_EDIT_EXACT_ASCII_BACKSPACE_ENTER_PASS chars=95','PF318_APP_LOG: PF417_BENCH_WARMUP_BEGIN','PF318_APP_LOG: PF417_BENCH_MEASURE_BEGIN']
assert all(lines.count(x)==1 for x in app) and [lines.index(x) for x in app]==sorted(lines.index(x) for x in app)
assert not any('PF436_KEYBOARD_EVENT_FAILED' in x or 'PF436_WIN32_EDIT_EXACT_INPUT_FAILED' in x or 'PF436_KEYBOARD_MAPPING_NOT_SAFE' in x for x in lines)
print('PF436_REAL_ASCII_95_BACKSPACE_ENTER_EDIT_AND_AUTHENTICATED_COUNTS_PASS')

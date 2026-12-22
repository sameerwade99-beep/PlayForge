"""Validate a bounded guest serial transcript, independent of Android host checks."""
import base64
import hashlib
import re
from pathlib import Path

def validate(log, reference):
    if len(log) > 8*1024*1024:
        raise ValueError('oversized transcript')
    lines = log.splitlines()
    required = ['PF250C_GLX_VIRGL_OK','PF342_FL93_START',
                'PF341_DEVICE requested=9300 returned=9300 HRESULT=0x00000000',
                'PF341_CLEAR_READBACK bytes=16384',
                'PF341_SHADER_MODELS vs_4_0_level_9_3 ps_4_0_level_9_3',
                'PF341_DRAW_COMPILER FXC','PF341_READBACK bytes=16384',
                'PF342_WINE_EXIT=0','PF342_FL93_FXC_READBACK_OK',
                'PF342_WINE_VIRGL_DRAW_OK','PF342_RGBA_BEGIN','PF342_RGBA_END',
                'PF342_GUEST_COMPLETE','PLAYFORGE_VM_WINE_FIXED_TESTS_OK']
    if any(lines.count(m)!=1 for m in required):
        raise ValueError("missing or repeated marker")
    order=[lines.index(m) for m in required]
    if order != sorted(order):
        raise ValueError("wrong marker order")
    stage=lines[order[1]:order[7]]
    renderers=[s for s in stage if 'GL_RENDERER:' in s]
    if not renderers or any(not re.search(r'trace:d3d:.*GL_RENDERER:.*virgl.*Adreno',s,re.I)
                            or re.search('llvmpipe|swrast|softpipe',s,re.I) for s in renderers):
        raise ValueError("renderer proof missing or ambiguous")
    if any(s.startswith(('PF341_STAGE_FAILED','PLAYFORGE_VM_WINE_FAILED')) for s in lines):
        raise ValueError("guest failure")
    for prefix in ('PF341_DEVICE ', 'PF341_DRAW_COMPILER ', 'PF342_WINE_EXIT='):
        if sum(s.startswith(prefix) for s in lines)!=1:
            raise ValueError("conflicting results")
    frame=base64.b64decode(''.join(lines[order[10]+1:order[11]]),validate=True)
    if len(frame)!=16384 or frame!=reference or hashlib.sha256(frame).hexdigest()!='1098d6c1ffe5069f7869f1b825ee662fd75895e60d5c28863985a46dc4e1a634':
        raise ValueError('pixel mismatch')
    return frame

if __name__=='__main__':
    import sys
    validate(Path(sys.argv[1]).read_text(),Path(sys.argv[2]).read_bytes())
    print("PF342_GUEST_TRANSCRIPT_MATCH_ONLY")

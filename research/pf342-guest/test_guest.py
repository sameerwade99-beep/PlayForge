import base64, os, unittest, zipfile
from pathlib import Path
from verify import validate
from build import checked

class Guest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with zipfile.ZipFile(Path(os.environ['PF342_INPUTS'])/'pf4restricted.zip') as z:
            cls.raw=z.read('9300.rgba')
            markers=[s for s in z.read('9300.log').decode().splitlines() if s.startswith("PF341_")]
        # A parser fixture only. No synthetic output is exported as a device result.
        cls.log='\n'.join(['PF250C_GLX_VIRGL_OK','PF342_FL93_START',
            'trace:d3d:fixture GL_RENDERER: virgl (Adreno (TM) 830)', *markers,
            'PF342_WINE_EXIT=0','PF342_FL93_FXC_READBACK_OK','PF342_WINE_VIRGL_DRAW_OK',
            'PF342_RGBA_BEGIN',base64.encodebytes(cls.raw).decode().rstrip(),
            'PF342_RGBA_END','PF342_GUEST_COMPLETE','PLAYFORGE_VM_WINE_FIXED_TESTS_OK'])

    def test_parser(self):
        self.assertEqual(validate(self.log.replace('\n','\r\n'),self.raw),self.raw)

    def test_failed_or_incomplete(self):
        for old,new in [('virgl','llvmpipe'),('Adreno','other'),('FXC','WINE'),
                        ('returned=9300','returned=a100'),('PF342_RGBA_END',''),
                        ('PF342_GUEST_COMPLETE','PF342_GUEST_COMPLETE\nPF342_GUEST_COMPLETE'),
                        ('PF342_WINE_EXIT=0','PF342_WINE_EXIT=1'),
                        ('PF342_FL93_START','PF342_FL93_START\nPF341_STAGE_FAILED unknown'),
                        ('PF342_WINE_VIRGL_DRAW_OK','PF255B_FEATURE_10_1_CONFIRMED')]:
            with self.subTest(old=old),self.assertRaises(ValueError):
                validate(self.log.replace(old,new),self.raw)

    def test_pixel_corruption(self):
        bad=bytes([self.raw[0]^1])+self.raw[1:]
        with self.assertRaises(ValueError):
            validate(self.log.replace(base64.encodebytes(self.raw).decode(),base64.encodebytes(bad).decode()),self.raw)

    def test_wrong_archive_pin(self):
        with self.assertRaises(ValueError):
            checked(b'tampered', '0'*64)

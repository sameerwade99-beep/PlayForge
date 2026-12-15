import unittest

from test_verify_runtime import fixture
from verify_runtime import HEADER, verify
from review_android import review, PREFIX


class Level93Tests(unittest.TestCase):
    def test_profile_isolation(self):
        lower = fixture().replace(HEADER, HEADER + '_FL93').replace('b000', '9300')
        self.assertEqual(verify(lower, 0, fl93=True)['backends']['HARDWARE']['feature_level_name'], '9_3')
        with self.assertRaises(ValueError):
            verify(lower, 0)
        with self.assertRaises(ValueError):
            verify(fixture(), 0, fl93=True)
        with self.assertRaises(ValueError):
            verify(lower.replace('9300', 'a100'), 0, fl93=True)
        with self.assertRaises(ValueError):
            verify(lower.replace('12288', '0'), 0, fl93=True)

    def test_265_device_excerpt(self):
        result = review(PREFIX + """FAILED
Diagnostic | PF249_D3D11_TRIANGLE_OK green_pixels=1352
Diagnostic | PF250C_GLX_VIRGL_OK
Diagnostic | PF255_FEATURE_REQUEST=b000 HRESULT=0x80004005 RETURNED=0000
Diagnostic | PF255_FEATURE_REQUEST=a100 HRESULT=0x80004005 RETURNED=0000
Diagnostic | PF255_FEATURE_REQUEST=a000 HRESULT=0x80004005 RETURNED=0000
Diagnostic | PF255_FEATURE_REQUEST=9300 HRESULT=0x00000000 RETURNED=9300
Diagnostic | PF255_FEATURE_REQUEST=9200 HRESULT=0x00000000 RETURNED=9200
Diagnostic | PF255_FEATURE_REQUEST=9100 HRESULT=0x00000000 RETURNED=9100
Diagnostic | PF249_FAILED D3D11CreateDevice(NULL,D3D_DRIVER_TYPE_HARDWARE,NULL,0,&wanted,1,D3D11_SDK_VERSION,&device,&level,&context) HRESULT=0x80004005""")
        self.assertEqual(result['status'], 'FAILED_255_REPORTED')
        self.assertEqual(result['feature_probes']['a100'], 'FAILED_0x80004005')
        self.assertEqual(result['feature_probes']['9300'], 'CREATED')
        self.assertIn('D3D11CreateDevice', result['draw_errors'][0])

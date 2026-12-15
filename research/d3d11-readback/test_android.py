import unittest
from review_android import BASE, PREFIX, STAGES, review

# Synthetic log. No device result is assumed.
LOG = '\n'.join([PREFIX + 'OK', 'Process exit: 0', 'Output complete: true',
                 'Stop reason:', 'Verified engine and guest assets: true',
                 'Original disk unchanged: true', 'Ordered proof: true',
                 'Independent pixels OK: true; green=1352; reference mismatches=0',
                 'PF251_ANDROID_QEMU_RENDERER=Adreno 740',
                 'PF251_ANDROID_QEMU_EGL_PIXEL_OK', 'PF251C_VIRGL_CALLBACK_INIT_RESULT=0',
                 'PF252A_ANDROID_GL_LIMITS test', *STAGES[:2],
                 'OpenGL renderer string: virgl (Adreno 740)', STAGES[2],
                 '0012:trace:d3d:init GL_RENDERER: "virgl (Adreno 740)".',
                 *[f'PF255_FEATURE_REQUEST={n}' for n in range(6)],
                 'PF249_D3D11_ADAPTER feature=a100 test', STAGES[3],
                 'PF249_D3D11_TRIANGLE_OK green_pixels=1352', *STAGES[4:]])


class AndroidReport(unittest.TestCase):
    def test_consistency(self):
        self.assertEqual(review(LOG)['status'], 'CONSISTENT_255_REPORT')

    def test_baseline(self):
        self.assertEqual(review(BASE + '\nvirtio_gpu_dri.so')['virgl'], 'UNVERIFIED')

    def test_mixed(self):
        self.assertEqual(review(BASE + '\n' + LOG)['status'], 'UNKNOWN_OR_MIXED')

    def test_failure(self):
        self.assertEqual(review(PREFIX + 'FAILED: timeout')['status'], 'FAILED_255_REPORTED')

    def test_incomplete_or_conflicting(self):
        for altered in (LOG[:-10], LOG.replace('a100', 'a000'), LOG.replace('1352', '1351'),
                        LOG.replace('Adreno', 'llvmpipe', 1), LOG + '\nKernel panic',
                        LOG + '\nProcess exit: 1', LOG.replace('trace:d3d:', 'info:'),
                        LOG.replace('PF255_FEATURE_REQUEST=2', ''), LOG + '\n' + STAGES[0]):
            with self.subTest(log=altered):
                self.assertEqual(review(altered)['status'], 'INCOMPLETE_OR_CONFLICTING')

    def test_device_failure_excerpt(self):
        excerpt = PREFIX + """FAILED
Process exit: 0
Output complete: true
Ordered proof: false
Wine renderer: [0130:trace:d3d:wined3d_adapter_init_gl_caps GL_RENDERER: "virgl (Adreno (TM) 830)".]
Independent pixels OK: false; green=0; reference mismatches=4096
RGBA SHA256: e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"""
        result = review(excerpt)
        self.assertTrue(result['empty_rgba_digest'])
        self.assertEqual(result['status'], 'FAILED_255_REPORTED')
        self.assertIn('Adreno', result['diagnostics'][0])

    def test_265_excerpt(self):
        result = review(PREFIX + """FAILED
Missing markers: [PF254_WINE_RGBA_BEGIN, PF254_WINE_RGBA_END]
Diagnostic | PF255_FEATURE_REQUEST=a100 HRESULT=0x00000000 RETURNED=a100
Diagnostic | PF255_FEATURE_REQUEST=b000 HRESULT=0x80004005 RETURNED=0000
Diagnostic | PF249_FAILED CreateTexture2D HRESULT=0x80070057
PF255_FEATURE_REQUEST=a100 HRESULT=0x00000000 RETURNED=a100""")
        self.assertEqual(result['feature_probes'], {'a100': 'CREATED', 'b000': 'FAILED_0x80004005'})
        self.assertEqual(len(result['draw_errors']), 1)
        self.assertNotIn('PF250C_DRM_READY', result['reported_missing'])
        self.assertIn('PF250C_DRM_READY', result['not_seen_in_excerpt'])

    def test_conflicting_probe(self):
        result = review(PREFIX + """FAILED
PF255_FEATURE_REQUEST=a100 HRESULT=0x00000000 RETURNED=a100
PF255_FEATURE_REQUEST=a100 HRESULT=0x80004005 RETURNED=0000""")
        self.assertEqual(result['feature_probes']['a100'], 'CONFLICT')
        self.assertNotIn('reported_missing', result)

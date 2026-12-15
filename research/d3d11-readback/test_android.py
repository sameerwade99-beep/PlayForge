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

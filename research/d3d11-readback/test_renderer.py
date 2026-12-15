import unittest

from test_verify_runtime import fixture
from verify_runtime import verify

LINE = '0024:trace:d3d:wined3d_adapter_gl_init GL_RENDERER: "virgl (Mesa)".'


class RendererTests(unittest.TestCase):
    def test_pass_without_trace(self):
        self.assertEqual(verify(fixture(), 0)['session_gl_renderer'], 'UNKNOWN')

    def test_unrelated_text(self):
        self.assertEqual(verify(fixture(), 0, 'GL_RENDERER: virgl')['session_gl_renderer'], 'UNKNOWN')

    def test_virgl_with_failed_hardware(self):
        report = verify(fixture(hardware='FAIL'), 1, LINE)
        self.assertEqual(report['session_gl_renderer'], 'VIRGL')
        self.assertEqual(report['backends']['HARDWARE']['result'], 'FAIL')
        self.assertEqual(report['physical_gpu_acceleration'], 'NOT_VERIFIED')

    def test_software(self):
        trace = LINE.replace('virgl', 'llvmpipe')
        self.assertEqual(verify(fixture(), 0, trace)['session_gl_renderer'], 'OTHER')

    def test_mixed(self):
        trace = LINE + '\n' + LINE.replace('virgl', 'llvmpipe')
        self.assertEqual(verify(fixture(), 0, trace)['session_gl_renderer'], 'MIXED')

    def test_impossible_readback(self):
        with self.assertRaises(ValueError):
            verify(fixture(hardware='FAIL').replace('RESULT=FAIL', 'MAP_FAILED=0x80004005\nRESULT=FAIL'), 1)

    def test_lower_feature_levels(self):
        for code, name in [('a000', '10_0'), ('a100', '10_1'), ('b000', '11_0')]:
            report = verify(fixture().replace('b000', code), 0, LINE)
            self.assertEqual(report['backends']['HARDWARE']['feature_level_name'], name)

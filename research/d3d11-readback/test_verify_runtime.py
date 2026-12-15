import unittest
from verify_runtime import verify, HEADER


def fixture(hardware='PASS', warp='PASS'):
    def block(name, result):
        evidence = 'DEVICE_HRESULT=0x00000000 FEATURE_LEVEL=0x0000b000\nPIXELS_CHECKED=12288 MISMATCHES=0' if result == 'PASS' else 'DEVICE_HRESULT=0x80004005 FEATURE_LEVEL=0x00000000'
        return f'BACKEND={name}_REQUEST\n{evidence}\nRESULT={result}'
    return '\n'.join([HEADER, block('HARDWARE', hardware), block('WARP', warp), f'SUMMARY HARDWARE={hardware} WARP={warp}'])


class TestReports(unittest.TestCase):
    def test_both_pass(self):
        self.assertEqual(verify(fixture(), 0)['physical_gpu_acceleration'], 'NOT_VERIFIED')
    def test_hardware_only(self):
        self.assertEqual(verify(fixture(warp='FAIL'), 2)['backends']['HARDWARE']['result'], 'PASS')
    def test_warp_only(self):
        self.assertEqual(verify(fixture(hardware='FAIL'), 1)['backends']['WARP']['result'], 'PASS')
    def test_both_fail(self):
        self.assertEqual(verify(fixture('FAIL', 'FAIL'), 3)['process_exit_code'], 3)
    def test_missing_readback(self):
        with self.assertRaises(ValueError): verify(fixture().replace('PIXELS_CHECKED=12288 MISMATCHES=0\n', '', 1), 0)
    def test_wrong_count(self):
        with self.assertRaises(ValueError): verify(fixture().replace('12288', '12287', 1), 0)
    def test_mismatch(self):
        with self.assertRaises(ValueError): verify(fixture().replace('MISMATCHES=0', 'MISMATCHES=1', 1), 0)
    def test_wrong_exit(self):
        with self.assertRaises(ValueError): verify(fixture(), 3)
    def test_truncated(self):
        with self.assertRaises(ValueError): verify(fixture().rsplit('\n', 1)[0], 0)
    def test_duplicate_header(self):
        with self.assertRaises(ValueError): verify(HEADER+'\n'+fixture(), 0)
    def test_bad_feature_level(self):
        with self.assertRaises(ValueError): verify(fixture().replace('0x0000b000', '0x00000000', 1), 0)
    def test_failure_hresult_on_pass(self):
        with self.assertRaises(ValueError): verify(fixture().replace('0x00000000', '0x80004005', 1), 0)


if __name__ == '__main__': unittest.main()

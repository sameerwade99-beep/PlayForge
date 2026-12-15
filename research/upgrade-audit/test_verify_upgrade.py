import unittest
from verify_upgrade import compare, parse_metadata


def fixture(version=264, package='com.playforge.playforge', cert='a'*64):
    return parse_metadata(f"package: name='{package}' versionCode='{version}' versionName='0.1.0'",
                          'Signer #1 certificate SHA-256 digest: ' + cert)


class UpgradeTests(unittest.TestCase):
    def test_increase(self):
        self.assertEqual(compare(fixture(), fixture(265))['upgrade_metadata'], 'PASS')
    def test_unchanged(self):
        self.assertIn('VERSION_CODE_NOT_INCREASED', compare(fixture(), fixture())['errors'])
    def test_downgrade(self):
        self.assertEqual(compare(fixture(), fixture(263))['upgrade_metadata'], 'FAIL')
    def test_package_change(self):
        self.assertIn('PACKAGE_CHANGED', compare(fixture(), fixture(265, 'org.other.app'))['errors'])
    def test_certificate_change(self):
        self.assertIn('SIGNING_CERTIFICATE_CHANGED', compare(fixture(), fixture(265, cert='b'*64))['errors'])
    def test_missing_signing(self):
        with self.assertRaises(ValueError): parse_metadata("package: name='com.playforge.playforge' versionCode='264'", '')
    def test_invalid_version(self):
        with self.assertRaises(ValueError): fixture('x')
    def test_case_insensitive_digest(self):
        self.assertEqual(compare(fixture(), fixture(265, cert='A'*64))['upgrade_metadata'], 'PASS')
    def test_device_evidence_not_claimed(self):
        self.assertEqual(compare(fixture(), fixture(265))['data_retention'], 'NOT_VERIFIED')


if __name__ == '__main__':
    unittest.main()

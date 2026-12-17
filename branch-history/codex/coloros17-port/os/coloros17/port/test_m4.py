"""Small negative tests for new offline build guards."""
import unittest
from unittest.mock import patch
import audit_apex
import m4
import m41

class Guards(unittest.TestCase):
    def test_unexpected_crypto_flags(self):
        data = (b'/dev/block/by-name/metadata /metadata ext4 defaults wait,first_stage_mount,formattable\n'
                b'/dev/block/by-name/userdata /data f2fs defaults latemount,wait,formattable,fileencryption=wrappedkey_v0\n')
        with self.assertRaisesRegex(ValueError,'/data'):
            m4.storage(data,True)

    def test_duplicate_metadata(self):
        with self.assertRaisesRegex(ValueError,'/metadata'):
            m4.storage(b'm /metadata ext4 defaults wait,first_stage_mount,formattable\n'*2,False)

    def test_new_kernel_matrix_requires_review(self):
        with patch('m4.cat', return_value=b'<manifest/>'):
            with self.assertRaisesRegex(ValueError,'vendor manifest'):
                m4.kernel_level(None,None)

    def test_unknown_prop_source(self):
        with self.assertRaisesRegex(ValueError,'system_ext props'):
            m41.adjust(b'persist.sys.oplus.nandswap=true\n')

    def test_truncated_classpath(self):
        with self.assertRaisesRegex(ValueError,'truncated'):
            list(audit_apex.fields(b'\x0a\x04abc'))

if __name__=='__main__':
    unittest.main()

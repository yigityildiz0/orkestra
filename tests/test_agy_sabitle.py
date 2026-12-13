"""ork agy-sabitle: imza ölçütü (Valid + Google LLC). Ağ ve model yok."""
import unittest

import _ortak  # noqa: F401  (sys.path ayarı)
from ork import kesif


class AgyImza(unittest.TestCase):
    def test_gecerli_google(self):
        self.assertTrue(kesif.agy_imza_gecerli("Valid", "CN=Google LLC, O=Google LLC, L=Mountain View"))

    def test_gecersiz_durum_ya_da_baska_imzalayan(self):
        self.assertFalse(kesif.agy_imza_gecerli("HashMismatch", "CN=Google LLC"))
        self.assertFalse(kesif.agy_imza_gecerli("Valid", "CN=Baska Firma"))
        self.assertFalse(kesif.agy_imza_gecerli("NotSigned", ""))


if __name__ == "__main__":
    unittest.main()

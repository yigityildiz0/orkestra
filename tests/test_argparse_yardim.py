"""argparse yardım dizgesindeki kaçışsız '%' (ör. "%50", "%LOCALAPPDATA%") Python 3.14'te add_argument anında
ValueError verir; `ork guncelle` o sürümle çöküyordu. Kaynağı AST ile tarar: ağ, süreç ve model yok."""
import ast
import unittest

import _ortak as O

# argparse'ın help dizgesini biçimlerken verdiği anahtarlar
ANAHTARLAR = {"prog": "", "default": "", "type": "", "choices": "", "metavar": "", "dest": "", "const": "",
              "nargs": "", "required": ""}


class YardimDizgeleri(unittest.TestCase):
    def test_help_dizgeleri_bicimlenir(self):
        bozuk = []
        for yol in sorted((O.KOK / "scripts").rglob("*.py")):
            for d in ast.walk(ast.parse(yol.read_text(encoding="utf-8"))):
                if not (isinstance(d, ast.Call) and getattr(d.func, "attr", "") == "add_argument"):
                    continue
                for k in d.keywords:
                    if k.arg == "help" and isinstance(k.value, ast.Constant) and isinstance(k.value.value, str):
                        try:
                            k.value.value % ANAHTARLAR
                        except (ValueError, TypeError, KeyError) as e:
                            bozuk.append(f"{yol.name}:{d.lineno}: {e}")
        self.assertEqual(bozuk, [], "help dizgesinde '%' için '%%' yaz")


if __name__ == "__main__":
    unittest.main()

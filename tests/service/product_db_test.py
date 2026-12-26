"""Offline barcode catalogue: TİTCK medicines and Open Food Facts products (product_db.py + the two builders)."""
import datetime as dt
import importlib.util
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'services' / 'ocr'))
import gs1  # noqa: E402
import product_db  # noqa: E402


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f'scripts/hardware/{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


drugs_builder = _load('build_drug_db')
products_builder = _load('build_product_db')

DRUGS = 'code\tname\tingredient\tatc\tprescription\n8699591090549\tCEFORIST 600 MG FILM KAPLI TABLET (7 TB)\tcefdinir\tJ01DD15\tNormal\n8699000000001\tUYKU 10 MG TABLET\tzolpidem\tN05CF02\tYeşil\n'
FOODS = 'code\tname\tbrand\tquantity\tallergens\ttraces\n8690000000012\tTam Buğday Bisküvi\tÖrnek\t200 g\ten:gluten,en:milk\ten:nuts,en:milk\n'


class Catalog(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        d = Path(self.tmp.name)
        (d / 'drugs.tsv').write_text(DRUGS, encoding='utf-8')
        (d / 'foods.tsv').write_text(FOODS, encoding='utf-8')
        self.catalog = product_db.Catalog.from_env(f'{d / "drugs.tsv"}, {d / "foods.tsv"}, {d / "yok.tsv"}')
        self.addCleanup(setattr, gs1, 'CATALOG', None)

    def test_keys_and_sentences(self):
        self.assertEqual(len(self.catalog), 3)
        self.assertEqual(product_db.ean13('08699591090549'), '8699591090549')  # İTS GTIN-14
        self.assertEqual(product_db.ean13('036000291452'), '0036000291452')   # UPC-A
        self.assertIsNone(product_db.ean13('12345'))
        self.assertEqual(self.catalog.sentence('08699591090549'),
                         'İlaç: CEFORIST 600 MG FILM KAPLI TABLET (7 TB). Etken madde: cefdinir.')
        self.assertIn('Bu ilaç yeşil reçeteli.', self.catalog.sentence('8699000000001'))
        food = self.catalog.sentence('8690000000012')
        self.assertTrue(food.startswith('Ürün: Tam Buğday Bisküvi, Örnek, 200 g. İçerdiği alerjenler: gluten, süt.'), food)
        self.assertIn('Eser miktarda olabilir: sert kabuklu yemiş.', food)
        self.assertIn('Open Food Facts', food)
        self.assertIsNone(self.catalog.sentence('8699999999999'))
        self.assertIsNone(product_db.Catalog.from_env(''))

    def test_codes_speak_the_name(self):
        gs1.CATALOG = self.catalog
        today = dt.date(2026, 12, 11)
        its = '(01)08699591090549(21)SN1(17)270331(10)A1'
        self.assertEqual(gs1.describe(its, today),
                         'İlaç takip karekodu. İlaç: CEFORIST 600 MG FILM KAPLI TABLET (7 TB). Etken madde: cefdinir. '
                         'Son kullanma tarihi 31.03.2027. Parti numarası: A 1.')
        self.assertTrue(gs1.describe(']E08690000000012').startswith('Ürün barkodu. Ürün: Tam Buğday Bisküvi'))
        self.assertEqual(gs1.describe(']E08690123456789'),
                         'Ürün barkodu: 8690 1234 5678 9. Ürün adı barkodda yazmaz.')  # not in the tables
        gs1.CATALOG = None
        self.assertTrue(gs1.describe(its, today).startswith('İlaç takip karekodu. Son kullanma'))


def xlsx(rows, extra_xml=b''):
    """A minimal xlsx with inline strings (enough for build_drug_db.read_rows)."""
    cells = []
    for r, row in enumerate(rows, start=1):
        cs = ''.join(f'<c r="{chr(65 + i)}{r}" t="inlineStr"><is><t>{v}</t></is></c>' for i, v in enumerate(row))
        cells.append(f'<row r="{r}">{cs}</row>')
    sheet = (b'<?xml version="1.0"?>' + extra_xml +
             ('<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
              + ''.join(cells) + '</sheetData></worksheet>').encode('utf-8'))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr('xl/worksheets/sheet1.xml', sheet)
    return buf.getvalue()


class Builders(unittest.TestCase):
    def test_drug_list_from_xlsx(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'l.xlsx'
            path.write_bytes(xlsx([['SKRS LİSTESİ'], ['İlaç Adı', 'Barkod', 'ATC Kodu', 'ATC Adı', 'Firma Adı', 'Reçete Türü'],
                                   ['PAROL 500 MG TABLET', '8699000000025', 'N02BE01', 'paracetamol', 'X', 'Normal'],
                                   ['KISA KOD', '123', 'A', 'b', 'X', 'Normal']]))
            self.assertEqual(drugs_builder.convert(path),
                             [('8699000000025', 'PAROL 500 MG TABLET', 'paracetamol', 'N02BE01', 'Normal')])
            evil = Path(tmp) / 'e.xlsx'
            evil.write_bytes(xlsx([['a']], b'<!DOCTYPE x [<!ENTITY a "aaaa">]>'))
            with self.assertRaises(ValueError):
                drugs_builder.convert(evil)

    def test_open_food_facts_filter(self):
        header = 'code\tproduct_name\tproduct_name_tr\tbrands\tquantity\tallergens_tags\ttraces_tags\tcountries_tags\n'
        lines = [header,
                 '8690000000012\tWheat biscuit\tTam Buğday Bisküvi\tÖrnek\t200 g\ten:gluten\t\ten:turkey\n',
                 '3017620422003\tNutella\t\tFerrero\t400 g\ten:milk,en:nuts\t\ten:france\n',
                 '4000000000000\tİthal Çay\t\tMarka\t100 g\t\t\ten:germany,en:turkey\n',
                 '8690000000026\t\t\tAdı yok\t\t\t\ten:turkey\n']
        out = io.StringIO()
        self.assertEqual(products_builder.convert(lines, out), (4, 2))
        rows = out.getvalue().splitlines()
        self.assertEqual(rows[0], 'code\tname\tbrand\tquantity\tallergens\ttraces')
        self.assertEqual(rows[1], '8690000000012\tTam Buğday Bisküvi\tÖrnek\t200 g\ten:gluten\t')
        self.assertTrue(rows[2].startswith('4000000000000\tİthal Çay'))


@unittest.skipUnless((ROOT / '.tools/datasets/titck/drugs-tr.tsv').is_file(), 'TİTCK listesi indirilmemiş')
class RealDrugList(unittest.TestCase):
    def test_a_real_medicine_box_code(self):
        catalog = product_db.Catalog([ROOT / '.tools/datasets/titck/drugs-tr.tsv'])
        self.assertGreater(len(catalog.drugs), 5000)
        self.assertTrue(catalog.sentence('08699591090549').startswith('İlaç: CEFORIST 600 MG'))


if __name__ == '__main__':
    unittest.main()

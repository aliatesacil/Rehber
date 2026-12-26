"""Offline barcode catalogue (REHBER_PRODUCT_DB): EAN/GTIN -> medicine or product name and allergens.

Two kinds of TSV, both built by scripts under scripts/hardware/ and kept outside git:
- medicines: `build_drug_db.py` from the TİTCK SKRS e-prescription list (code, name, ingredient, atc,
  prescription). The İTS DataMatrix GTIN-14 is this 13-digit barcode with a leading 0.
- food and other products: `build_product_db.py` from Open Food Facts (code, name, brand, quantity,
  allergens, traces). Crowd-sourced (ODbL): the sentence says where it came from.

Nothing is looked up online. A code that is not in the tables is simply "not known"; the caller
keeps speaking what the code itself carries (expiry date, lot).
"""
import csv
from pathlib import Path

ALLERGENS_TR = {
    'en:gluten': 'gluten', 'en:milk': 'süt', 'en:eggs': 'yumurta', 'en:nuts': 'sert kabuklu yemiş',
    'en:peanuts': 'yer fıstığı', 'en:soybeans': 'soya', 'en:fish': 'balık', 'en:crustaceans': 'kabuklu deniz ürünü',
    'en:molluscs': 'yumuşakça', 'en:sesame-seeds': 'susam', 'en:celery': 'kereviz', 'en:mustard': 'hardal',
    'en:lupin': 'acı bakla', 'en:sulphur-dioxide-and-sulphites': 'sülfit',
}
_RESTRICTED = {'Kırmızı': 'kırmızı reçeteli', 'Yeşil': 'yeşil reçeteli', 'Mor': 'mor reçeteli',
               'Turuncu': 'turuncu reçeteli'}


def ean13(code):
    """GTIN-14 with a leading 0, UPC-A or EAN-13 -> the 13-digit key; None for anything else."""
    digits = ''.join(ch for ch in str(code or '') if ch.isdigit())
    if len(digits) == 14 and digits[0] == '0':
        return digits[1:]
    if len(digits) == 12:
        return '0' + digits
    return digits if len(digits) in (8, 13) else None


def _allergen_words(tags):
    words = []
    for tag in str(tags or '').split(','):
        word = ALLERGENS_TR.get(tag.strip())
        if word and word not in words:
            words.append(word)
    return words


class Catalog:
    def __init__(self, paths=()):
        self.drugs, self.products = {}, {}
        for path in paths:
            self.load(path)

    @classmethod
    def from_env(cls, value):
        """REHBER_PRODUCT_DB: comma-separated TSV paths; missing files are skipped (None if nothing loaded)."""
        paths = [p.strip() for p in str(value or '').split(',') if p.strip() and Path(p.strip()).is_file()]
        catalog = cls(paths)
        return catalog if (catalog.drugs or catalog.products) else None

    def load(self, path):
        with open(path, encoding='utf-8', newline='') as f:
            reader = csv.DictReader(f, delimiter='\t')
            fields = set(reader.fieldnames or ())
            target = self.drugs if 'ingredient' in fields else self.products
            for row in reader:
                key = ean13(row.get('code'))
                if key and row.get('name'):
                    target[key] = row

    def __len__(self):
        return len(self.drugs) + len(self.products)

    def lookup(self, code):
        """('drug' | 'product', row) or None."""
        key = ean13(code)
        if key is None:
            return None
        if key in self.drugs:
            return 'drug', self.drugs[key]
        if key in self.products:
            return 'product', self.products[key]
        return None

    def sentence(self, code):
        """One short Turkish sentence about the item, or None when the code is not in the tables."""
        hit = self.lookup(code)
        if hit is None:
            return None
        kind, row = hit
        if kind == 'drug':
            out = f'İlaç: {row["name"]}.'
            if row.get('ingredient'):
                out += f' Etken madde: {row["ingredient"]}.'
            restricted = _RESTRICTED.get(row.get('prescription', ''))
            if restricted:
                out += f' Bu ilaç {restricted}.'
            return out
        extra = ', '.join(x for x in (row.get('brand', ''), row.get('quantity', '')) if x)
        out = f'Ürün: {row["name"]}' + (f', {extra}' if extra else '') + '.'
        allergens = _allergen_words(row.get('allergens'))
        traces = [w for w in _allergen_words(row.get('traces')) if w not in allergens]
        if allergens:
            out += ' İçerdiği alerjenler: ' + ', '.join(allergens) + '.'
        if traces:
            out += ' Eser miktarda olabilir: ' + ', '.join(traces) + '.'
        return out + ' Bilgi Open Food Facts kaydından; paketten de doğrulayın.'

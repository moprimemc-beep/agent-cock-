import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from leadgen.dedup import build_dedup_key, normalize_company_name


def test_normalize_strips_legal_suffix():
    assert normalize_company_name("Müller GmbH & Co. KG") == normalize_company_name("Müller")


def test_dedup_key_consistent():
    k1 = build_dedup_key("Müller Dachdecker GmbH", "München")
    k2 = build_dedup_key("müller dachdecker", "München")
    assert k1 == k2


if __name__ == "__main__":
    test_normalize_strips_legal_suffix()
    test_dedup_key_consistent()
    print("OK: test_dedup")

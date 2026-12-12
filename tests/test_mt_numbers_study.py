import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "mt_numbers_study"))
import mt_numbers_study as mt  # noqa: E402


def test_numbers_and_flags(tmp_path):
    assert not mt.flag("Fee 1,500 at 9", "فیس ۱٬۵۰۰، ۹ بجے")
    assert mt.flag("Room 12", "کمرہ ۱۳")
    assert mt.digit_script("कमरा १२") == "DEVANAGARI"
    pairs = [("Room 12 at 3", "Salle 12 à 3"), ("Gate 7", "Porte 7")]
    r = mt.analyse("fr", pairs, ["Salle 12 à 3", "Porte sept"], str(tmp_path))
    assert r["mt_flag_rate"] == 0.5 and r["ref_flag_rate"] == 0.0
    mt.figure({"languages": {"fr": r}}, str(tmp_path / "f.png"))
    assert os.path.exists(tmp_path / "audit_fr.csv")

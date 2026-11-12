"""Café name normalisation and matching shared by 02_cafes.py and 02c_merge_sp1.py.

Arabic and Latin spellings of the same café ('ستاربكس' / 'Starbucks', 'بيسك كافيه' / 'Basic Cafe') are
compared through a consonant skeleton. Names in the same script are compared directly, because the
skeleton drops vowels and would merge different brands such as "Barn's" and "Barnie's".
"""
import re

from rapidfuzz import fuzz

AR2LAT = str.maketrans({"ب": "b", "ت": "t", "ث": "s", "ج": "j", "ح": "h", "خ": "k", "د": "d", "ذ": "z", "ر": "r",
                        "ز": "z", "س": "s", "ش": "s", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "", "غ": "g",
                        "ف": "f", "ق": "k", "ك": "k", "ل": "l", "م": "m", "ن": "n", "ه": "h", "ة": "h", "و": "",
                        "ي": "", "ى": "", "ا": "", "أ": "", "إ": "", "آ": "", "ء": "", "ئ": "", "ؤ": ""})
LAT2SKEL = str.maketrans({"c": "k", "q": "k", "x": "ks", "p": "b", "v": "f", "a": "", "e": "", "i": "",
                          "o": "", "u": "", "y": "", "w": ""})
ARABIC = re.compile(r"[؀-ۿ]")
LATIN = re.compile(r"[a-z]")


def norm_name(s):
    s = str(s or "").lower()
    s = re.sub(r"[إأآا]", "ا", s)
    s = s.replace("ة", "ه").replace("ى", "ي")
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(r"\b(cafe|café|caffe|coffee|كافيه|كافي|كافية|كوفي|قهوة|قهوه|مقهى|مقهي|roastery|محمصة|محمصه)\b",
               " ", s)
    return re.sub(r"\s+", " ", s).strip()


def skeleton(s):
    """Consonant skeleton shared by Arabic and Latin spellings: 'بيسك' and 'Basic' both give 'bsk'."""
    s = norm_name(s)
    s = re.sub(r"[ً-ْ]", "", s).translate(AR2LAT).translate(LAT2SKEL)
    s = re.sub(r"(.)\1+", r"\1", s)          # 'starbucks' / 'ستاربكس' collapse doubled letters
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


def scripts(s):
    s = norm_name(s)
    return (bool(ARABIC.search(s)), bool(LATIN.search(s)))


def name_score(a, b):
    """0–100 similarity; the skeleton is used only when the two names are not in the same single script."""
    n1, n2 = norm_name(a), norm_name(b)
    if not n1 or not n2:
        return 0
    direct = fuzz.token_set_ratio(n1, n2)
    s1, s2 = scripts(a), scripts(b)
    if s1 == s2 and sum(s1) == 1:             # both purely Arabic or both purely Latin
        return direct
    k1, k2 = skeleton(a), skeleton(b)
    skel = fuzz.token_set_ratio(k1, k2) if len(k1) >= 2 and len(k2) >= 2 else 0
    return max(direct, skel)

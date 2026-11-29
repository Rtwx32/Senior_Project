"""Step 27 - detailed review topics (noise, parking, cleanliness, waiting, Wi-Fi, ...) beyond the 5 trained aspects.

The aspect model (19/20_nlp_*.py) can only output the 5 labels of its training data (Al-Dossari 2025): drinks, food,
service, seating, prices. Customers also write about noise, parking, cleanliness, waiting, Wi-Fi, music, air
conditioning, space, families, the view and smoking; those mentions were forced into "service" or "seating".

Method (team decision 2026-11-29: keywords + MARBERT, no new training):
  1. split each review into clauses (punctuation and contrast words: بس، لكن، ولكن، الا ان، مع ان ...)
  2. a Saudi-dialect lexicon per topic finds the topic in a clause (normalised like 19_nlp_jeddah.normalize)
  3. polarity of the mention:
       - a polar cue decides (مزعج = negative, هادي = positive), flipped by a negator just before it (مو مزعج)
       - a neutral topic word with an absence marker before it is negative (ما فيه مواقف, مافي واي فاي)
       - otherwise the saved MARBERT sentiment model (data/models/nlp_sentiment) on that clause decides
  4. a hand-check sample per topic (outputs/tables_v3/review_topics_check.csv) measures precision; topics whose
     precision is below 0.80 are kept out of the app.

Run from pilot/ (GPU optional):  python 27_review_topics.py            score + summary + check sample
                                 python 27_review_topics.py --precision read the filled check sheet, write precision
Outputs: data/interim/reviews_scored/jeddah_{real,demo}_topics.parquet (one row per topic mention),
         outputs/tables_v3/review_topics_summary.csv, review_topics_check.csv, review_topics_precision.csv
"""
import argparse
import importlib
import json
import os
import re

os.environ["PIPELINE_VERSION"] = "v3"

import numpy as np                                    # noqa: E402
import pandas as pd                                   # noqa: E402

from config import TAB                                # noqa: E402

m19 = importlib.import_module("19_nlp_jeddah")
normalize = m19.normalize

# --- lexicon (normalised spelling: ا for أإآ, ه for ة, ي for ى) -----------------------------------------------
# each topic: neutral words that name the topic, positive cues, negative cues (regex fragments, word-ish), and an
# optional `exclude` pattern: if it matches the clause, the topic is not counted there (other senses of a word).
# v2 (2026-11-29): the 5 trained aspects (drinks, food, service, prices, seating) are found the same way, per clause,
# because the aspect model gives a whole review one label ("سيئ" alone became "service"); music is merged into
# noise and space into seating. Rules are fixed on development checks (review_topics_check_dev*.csv) and measured on
# fresh samples that were not used to write them (review_topics_check*.csv).
_DRINK = (r"قهوه|القهوه|قهوتهم|قهوته|قهاوي|القهاوي|مشروب\w*|المشروبات|لاتيه|اللاتيه|كابتشينو|كابيتشينو|امريكانو|اسبريسو|"
          r"الاسبريسو|كورتادو|فلات ?وايت|v60|في ?ستين|دريب|ايس ?دريب|موكا|ماتشا|شاي|الشاي|الشاهي|عصير\w*|العصيرات|كرك|سبانش|"
          r"البن|المختصه|قهوه اليوم|موهيتو|سموذي|ميلك ?شيك|كولد ?برو")
_FOOD = (r"اكل|الاكل|اكلهم|حلا|الحلا|حلاهم|حلى|الحلي|حلي|كيك|كيكه|الكيك|تشيز ?كيك|كوكيز|كرواسون|الكرواسون|سان ?سباستيان|"
         r"فرنش ?توست|ساندو?تش\w*|ساندويش\w*|سندويش\w*|فطور|الفطور|بان ?كيك|تيراميسو|بسبوسه|دونات|براونيز|مافن|تارت|"
         r"الماكولات|ماكولات|وجبات|الوجبات|بيتزا|برجر|سلطه|المعجنات|معجنات|الاصناف")
_STAFF = (r"الخدمه|خدمه|خدمتهم|خدماتهم|تعامل\w*|التعامل|الموظف\w*|العاملين|العماله|الطاقم|طاقم العمل|الاستاف|الاستقبال|"
          r"الكاشير|الباريستا|البارستا|باريستا|الويتر\w*|المحاسب|اسلوب\w*")
_PRICE = r"سعر\w*|السعر|اسعار\w*|الاسعار"
_SEAT = r"جلسات|الجلسات|جلساتهم|جلسته|الجلسه|الكراسي|كراسي|الكنب|الطاولات|طاولات|مساحه|المساحه|مساحته"
_GOOD = r"لذيذ|ممتاز|رهيب|فنان|موزون|حلو|بطل|مضبوط|مزبوط|خيال|رائع|روعه|يجنن|طيب|جميل|خطير|مميز|طازج|لزيز|ابداع|مبدع|جيد|نظيف|مرتب"
_GOODPRE = r"اطلق|افضل|احلى|احلا|المتميزه|متميز|ولا اروع|اروع|اجمل|الذ"
_BAD = r"سيئ|سيء|سئ|عادي|ماي|مويه|حامض|محروق|مالها طعم|تعبان|خايس|اقل من عادي|ماصخ|مر |زباله|بايت|ناشف|قديم|اقلهم|غير موفق"

TOPICS = {
    # --- the 5 classic aspects, now clause-level ---
    "drinks": dict(ar="القهوة والمشروبات", en="Coffee & drinks",
                   neutral=[_DRINK],
                   pos=[rf"(?:{_DRINK}) (?:[^\sو]\S* ){{0,2}}و?(?:{_GOOD})\w*", rf"(?:{_GOODPRE}) (?:\S+ )?(?:{_DRINK})"],
                   neg=[rf"(?:{_DRINK}) (?:[^\sو]\S* ){{0,2}}و?(?:{_BAD})\w*", rf"(?:{_DRINK}) (?:[^\sو]\S* ){{0,2}}و?(?:بارد|بارده) (?:وهي|وهو|مع انها|مع انه)"],
                   exclude=r"(?<![\w])(?:محمصه|بن المحمصه)|(?:تيراميسو|التراميسو|التيراميسو|كيك\w*) (?:\S+ ){0,3}نكهه القهوه"),
    "food": dict(ar="الأكل والحلا", en="Food & desserts",
                 neutral=[_FOOD],
                 pos=[rf"(?:{_FOOD}) (?:[^\sو]\S* ){{0,2}}و?(?:{_GOOD})\w*", rf"(?:{_GOODPRE}) (?:\S+ )?(?:{_FOOD})"],
                 neg=[rf"(?:{_FOOD}) (?:[^\sو]\S* ){{0,2}}و?(?:{_BAD})\w*", rf"غير موفق\w* (?:\S+ )?(?:لل|ل)?(?:{_FOOD})", r"(?:خيارات|اصناف) (?:ال)?(?:حلا|اكل) (?:قليل|محدود)\w*"]),
    "service": dict(ar="الخدمة والتعامل", en="Service & staff",
                    neutral=[_STAFF],
                    pos=[r"بشوش\w*", r"خدوم\w*", r"متعاون\w*", r"محترم\w*", r"(?:قمه|منتهى) (?:في )?(?:ال)?(?:ذوق|احترام|اخلاق|تعامل)",
                         rf"(?:{_STAFF}) (?:[^\sو]\S* ){{0,2}}و?(?:ممتاز|راقي|رائع|حلو|جميل|لطيف|محترم|عسل|فوق|مميز|رهيب|سريع)\w*"],
                    neg=[r"قليل\w* (?:ال)?ادب", r"قله ادب", r"سوء (?:ال)?(?:تعامل|خدمه|الاستقبال)", r"ما ?(?:رحب|اهتم|عبرو|عبرنا)\w*",
                         rf"(?:{_STAFF}) (?:[^\sو]\S* ){{0,2}}و?(?:سيئ|سيء|سئ|زفت|تعبان|بارد|مايعرف|صفر)\w*",
                         r"غير لبق\w*", r"وقح\w*"],
                    exclude=r"(?<![\w])خدمه (?:ذاتيه|المواقف|السيارات)"),
    "prices": dict(ar="الأسعار", en="Prices",
                   neutral=[_PRICE],
                   pos=[rf"(?:{_PRICE}) (?:[^\sو]\S* ){{0,2}}و?(?:مناسب|معقول|حلو|ممتاز|طيب|رخيص|منافس|مقبول|جيد|بطل|متوسط|لا باس|كويس|تجنن|احلى|احلي)\w*",
                        r"(?:في|ب) ?متناول (?:ال)?(?:جميع|الكل|اليد)", r"رخيص\w*", r"يستاهل\w* (?:كل )?(?:ريال|السعر|الفلوس)"],
                   neg=[r"غالي\w*", r"غاليه", r"مبالغ\w*", r"فلكي\w*", r"مكلف\w*",
                        rf"(?:{_PRICE}) (?:[^\sو]\S* ){{0,2}}و?(?:مرتفع|غالي|عالي|نار|كثير)\w*",
                        r"ما ?(?:يستاهل|تستاهل) (?:\S+ )?(?:السعر|ريال|الفلوس|المبلغ)"]),
    "seating": dict(ar="الجلسات والمساحة", en="Seating & space",
                    neutral=[r"الكراسي", r"كراسي", r"الكنب"],
                    pos=[r"واسع", r"واسعه", r"فسيح\w*", r"شرح", r"(?:مساحه|مساحته) (?:\S+ )?كبير\w*",
                         rf"(?:{_SEAT}) (?:[^\sو]\S* ){{0,2}}و?(?:مريح|حلو|جميل|رايق|واسع|مرتب|كثير|متنوع|خاص|ممتاز|رائع|روعه)\w*"],
                    neg=[r"ضيق", r"ضيقه", r"المكان صغير", r"صغير مره", r"(?:مساحه|مساحته) صغير\w*", r"متلاصق\w*", r"لاصق\w* في بعض",
                         rf"(?:{_SEAT}) (?:[^\sو]\S* ){{0,2}}و?(?:قاسي|تعبان|قديم|ضيق|قليل|سيئ|سيء|متقارب)\w*"],
                    exclude=r"ضيق المواقف|خيارات (?:\S+ )?قليل|(?<![\w])هل |حجز|ازعاج|احس بضيق|بضيقه|ضيق\w* خلق|ضيقه صدر"),
    # --- detailed topics ---
    "noise": dict(ar="الهدوء والإزعاج", en="Quiet & noise",
                  neutral=[r"اصوات", r"موسيقى", r"موسيقي", r"الموسيقى", r"الموسيقي", r"اغاني", r"الاغاني", r"اغنيه", r"الاغنيه", r"دي ?جي"],
                  pos=[r"هادي", r"هاديه", r"هدوء", r"هادئ", r"هادئه", r"هاديء",
                       r"(?:موسيقى|موسيقي|اغاني|الموسيقى|الموسيقي|الاغاني) (?:\S+ )?(?:هادي|هاديه|هادئه|حلو\w*|رايق\w*|مناسب\w*)",
                       r"(?:وقف|يوقف|يطف)\S* (?:ال)?(?:اغاني|موسيقى|موسيقي|اغنيه) (?:\S+ )?(?:وقت|ل)"],
                  neg=[r"ازعاج", r"مزعج\w*", r"ضجه", r"ضجيج", r"صراخ", r"صياح", r"صوت\w* عالي\w*", r"اصوات عاليه", r"دوشه",
                       r"(?:الموسيقى|الموسيقي|الاغاني|الصوت|صوت الاغاني) (?:\S+ )?(?:عالي|مرتفع|مزعج|سامج)\w*",
                       r"(?:يخفض|تخفض|يخفضون|يبطل\w*|يرخ\w*|يقفل\w*|يسكر\w*) (?:\S+ )?(?:صوت )?(?:ال)?(?:اغاني|اغنيه|موسيقى|موسيقي)"],
                  exclude=r"(?:ريح|رائح|رايح|دخان|السجائر|السجاير|منظر|الوصول|الدخول)\S*(?: \S+){0,5} مزعج|تصاميم|تصميم|للنظر"),
    "wait": dict(ar="الانتظار والسرعة", en="Waiting & speed",
                 neutral=[],
                 pos=[r"سريع\w*", r"سرعه", r"بسرعه"],
                 neg=[r"انتظار", r"انتظرت\w*", r"انتظرنا", r"تاخير", r"تاخر\w*", r"يتاخر\w*", r"بطء", r"بطيء\w*", r"بطي",
                      r"ساعه (?:كامله )?(?:عشان|لين|حتى)", r"طول\w* (?:بالطلب|في الطلب|علينا)", r"\d+ ?دقيقه"],
                 exclude=r"(?:يبرد|تبرد|ماتبرد|يذوب|يخلص|تخلص)\S*(?: \S+){0,3} بسرعه|ننتظر (?:ال)?فرع|ننتظر (?:ال)?سياره|(?:مشيت|مشينا|سقت|سواقه|بالسياره) (?:\S+ )?\d+ ?دقيقه|(?:الاغاني|اغاني|الموسيقى|الموسيقي) (?:\S+ ){0,3}(?:ماهي |مو |مب )?سريع"),
    "clean": dict(ar="النظافة", en="Cleanliness",
                  neutral=[r"دورات المياه", r"دوره المياه", r"حمامات"],
                  pos=[r"نظيف\w*", r"نظافه"],
                  neg=[r"وسخ\w*", r"وساخه", r"قذر\w*", r"مغبر\w*", r"صراصير", r"حشرات", r"ذباب", r"ريحه (?:كريه|سيئ|مو حلو)\w*",
                       r"ينقص\w* (?:ال)?نظافه", r"يهتم\w* (?:\S+ )?(?:في|ب) ?(?:ال)?نظافه"],
                  exclude=r"شغل\w* نظيف|اغاني في دورات"),
    "crowd": dict(ar="الزحمة", en="Crowding",
                  neutral=[], pos=[],
                  neg=[r"زحمه", r"زحمته", r"زحام", r"مزدحم\w*", r"ما ?لقينا مكان", r"ما ?لقينا طاوله"],
                  exclude=r"(?:لو|ليت|اذا) (?:\S+ )?(?:المكان |المحل )?(?:كان )?زحم"),
    "parking": dict(ar="المواقف", en="Parking",
                    neutral=[r"موقف سيارات", r"مواقف", r"المواقف", r"باركنق", r"parking", r"فاليه", r"valet"],
                    pos=[r"مواقف (?:\S+ )?(?:كثير|متوفر|واسع|سهل|مجاني)\w*", r"(?:يوجد|توجد|فيه|في|عندهم) (?:\S+ )?مواقف",
                         r"خدمه (?:ال)?مواقف", r"(?:ال)?مواقف متوفر\w*"],
                    neg=[r"مواقف (?:قليل|صعب|زحم)\w*", r"(?:ال)?مواقف (?:قليل|صعب)\w*", r"صعوبه (?:في )?المواقف", r"ضيق المواقف",
                         r"(?:ما|لا) ?(?:فيه|في|يوجد|توجد) (?:\S+ )?مواقف", r"مافي(?:ه)? مواقف", r"عدم وجود مواقف", r"ازمه مواقف",
                         r"العيوب (?:\S+ )?المواقف"]),
    "wifi": dict(ar="الشغل والمذاكرة", en="Work & study",
                 neutral=[r"واي ?فاي", r"wifi", r"wi-fi", r"انترنت", r"الانترنت", r"النت", r"افياش", r"شواحن", r"شاحن", r"مذاكره",
                          r"للمذاكره", r"دراسه", r"لابتوب", r"اللابتوب", r"للشغل", r"للعمل"],
                 pos=[r"(?:النت|الانترنت|الواي ?فاي|شبكه النت) (?:\S+ )?(?:سريع|قوي|ممتاز|حلو)\w*",
                      r"(?:ينفع|يصلح|مناسب|مهيا|مريح|جو) (?:\S+ )?(?:لل|ل)?(?:مذاكره|شغل|عمل|دراسه)"],
                 neg=[r"(?:النت|الانترنت|الواي ?فاي) (?:\S+ )?(?:ضعيف|سيئ|بطيء|مقطوع|زباله|ما يشتغل)\w*",
                      r"(?:ما|لا) ?(?:فيه|في|يوجد) (?:نت|انترنت|واي ?فاي|افياش)", r"مافي (?:نت|انترنت|واي ?فاي|افياش)",
                      r"ينقصه (?:وجود )?(?:ال)?(?:نت|انترنت|واي ?فاي)", r"ما ?تقدر (?:\S+ )?(?:تذاكر|تركز)"],
                 exclude=r"جوال\S* و?(?:انترنت|نت)|للمذاكره والروقان والهدوء فقط"),
    "family": dict(ar="العائلات والأطفال", en="Families & kids",
                   neutral=[r"اطفال", r"الاطفال", r"بزارين", r"البزارين", r"عوائل", r"العوائل", r"عايلات", r"عائلي", r"عائله",
                            r"عايله", r"العايله", r"للعائلات", r"عائلات"],
                   pos=[r"مناسب\w* (?:لل|ل)(?:عوائل|عايلات|عائلات|عائله|عايله|اطفال)", r"قسم (?:لل|ل)?(?:عوائل|العوائل|عائلات|العائلات)",
                        r"مسموح (?:\S+ )?(?:الاطفال|اطفال)"],
                   neg=[r"ما ?يسمح\w* (?:\S+ )?(?:بالاطفال|للاطفال)", r"ممنوع (?:\S+ )?(?:الاطفال|اطفال)",
                        r"(?:ما ?تنفع|ما ?ينفع|ما ?يصلح|ما ?تصلح) (?:لل|ل)?(?:عوائل|العوائل|عايلات|عائلات|اطفال|الاطفال)",
                        r"رفض\w* (?:\S+ )?(?:عشان|بسبب) (?:ال)?اطفال", r"ما ?انصح (?:\S+ )?عائله", r"الغاء (?:ال)?قسم (?:ال)?(?:عوائل|عائلات)"],
                   exclude=r"(?<![\w])هل (?:\S+ )?(?:يستقبل|يسمح)|اداره (?:\S+ )?عائل|كعائل|كانهم عائل|عائله (?:اخرى|اخري|ثانيه)"),
    "view": dict(ar="الإطلالة والديكور", en="View & decor",
                 neutral=[r"اطلاله", r"الاطلاله", r"ديكور", r"الديكور", r"ديكوراته", r"تصميم المكان", r"على البحر"],
                 pos=[r"(?:الديكور|ديكور|ديكوراته|الاطلاله|اطلاله) (?:[^\sو]\S* ){0,2}و?(?:جميل|حلو|رائع|روعه|راقي|مريح|مميز|رهيب|يجنن)\w*",
                      r"خساره (?:\S+ )?و?(?:ال)?ديكور", r"(?:ال)?ديكور (?:بس|فقط)"],
                 neg=[r"(?:الديكور|ديكور|ديكوراته|الاطلاله|اطلاله) (?:[^\sو]\S* ){0,2}و?(?:سيئ|قديم|عادي|تعبان)\w*"]),
    "smoke": dict(ar="الشيشة والتدخين", en="Shisha & smoking",
                  neutral=[r"تدخين", r"التدخين", r"دخان", r"الدخان", r"شيشه", r"الشيشه", r"معسل", r"المعسل", r"معسلات", r"سجاير", r"سجائر"],
                  pos=[r"(?:ممنوع|بدون|غير مسموح|ما فيه|مافي) (?:ال)?(?:تدخين|دخان|شيشه)",
                       r"(?:الشيشه|شيشه|المعسل|معسل|معسلات|المعسلات) (?:[^\sو]\S* ){0,2}و?(?:ممتاز|حلو|رهيب|جميل|رائع|خطير|مضبوط|كويس)\w*"],
                  neg=[r"(?:ريح|رائح|رايح)(?:ه|ت|ة) (?:ال)?(?:دخان|شيشه|سجاير|سجائر|معسل|تدخين)", r"(?:ال)?دخان (?:\S+ )?(?:يكتم|قوي|كثير|مزعج|يعم)\w*",
                       r"يدخنون", r"(?:السماح|يسمح\w*) (?:\S+ )?(?:لل|بال)?(?:مدخنين|تدخين)", r"اعاده النظر في منطقه التدخين",
                       r"(?:الشيشه|شيشه|المعسل|معسل|معسلات) (?:[^\sو]\S* ){0,2}و?(?:سيئ|سيء|خايس|تعبان)\w*"]),
    "ac": dict(ar="التكييف والحرارة", en="Air conditioning",
               neutral=[r"تكييف", r"التكييف", r"مكيف\w*", r"التبريد", r"التهويه"],
               pos=[r"(?:التكييف|المكيف\w*) (?:\S+ )?(?:بارد|ممتاز|حلو|جيد|كويس)\w*", r"(?:جلسات|غرف|المكان|مكان|جو) (?:\S+ )?مكيف\w*"],
               neg=[r"المكان (?:\S+ )?(?:حار|حر)", r"حر مره", r"حراره (?:المكان|الجو)", r"خانق",
                    r"(?:التكييف|المكيف\w*|التهويه) (?:\S+ )?(?:ضعيف|خربان|ما يبرد|حار|سيئ)\w*", r"مكيف\w* خربان\w*",
                    r"(?:ما|لا) ?(?:فيه|في|يوجد) (?:تكييف|مكيف|تهويه)", r"ما ?(?:تبرد|يبرد)", r"لا يكفي", r"(?:زياده|تحتاج|يحتاج) (?:\S+ )?التهويه"]),
}
_NEG = r"(?:ما|مو|مب|مهو|ماهو|ماهي|مش|لا|ليس|ليست|غير|بدون|مافي|مافيه|ما فيه|ما في|لايوجد|لا يوجد|مايوجد|ما يوجد|عدم وجود|عدم)"
# a negator right before the cue (optionally one intensifier in between), as a whole word with an optional و/ف
NEGATORS = r"(?<![\w])[وف]?" + _NEG + r"(?:\s+(?:مره|مرا|اي|شي|كثير|جدا|حتى))?"
ABSENCE = (r"(?:(?<![\w])[وف]?(?:ما ?فيه|ما ?في|مافي|مافيه|ما ?يوجد|لا ?يوجد|بدون|ما ?عندهم|ينقصه وجود|ينقصه|يفتقد|تفتقد)"
           r"|ناقص\w*|قليل\w*|معدوم\w*|ضعيف\w*|صعب\w*)")
ABSENCE_POSITIVE = {"noise", "smoke"}     # "مافي اغاني" / "مافي دخان" is praise, not a lack
# a polar cue inside the match negated by a word in the middle ("الموسيقي مش مزعجه")
INNER_NEG = re.compile(r"(?<![\w])(?:مش|مو|مب|غير|ما) ")
# "needs improving" right before the item turns a positive cue into a complaint
NEEDS = re.compile(r"(?:يحتاج|تحتاج|يبغاله|يبغالها|يبغى له|ينقصه|ينقصها|محتاج|تحسين|تطوير|تغيير|تغير)\S*(?: \S+)?\s*$")
SPLIT = re.compile(r"[.!؟?،,;\n]+|\s(?:بس|لكن|ولكن|بينما|الا ان|مع ان|رغم ان|غير ان|اما)\s")


def compile_topic(t):
    # optional attached proclitic (و، ف، ب، ل، ك) so "والمكان مزعج" and "بالمواقف" still match
    w = lambda xs: re.compile(r"(?<![\w])(?:[وفبلك])?(?:" + "|".join(xs) + r")(?![\w])") if xs else None  # noqa: E731
    out = {k: w(t[k]) for k in ("neutral", "pos", "neg")}
    out["exclude"] = re.compile(t["exclude"]) if t.get("exclude") else None
    return out


PATTERNS = {k: compile_topic(v) for k, v in TOPICS.items()}


def clauses(text):
    return [c.strip() for c in SPLIT.split(normalize(text)) if len(c.strip()) >= 3]


def find(clause):
    """[(topic, cue polarity +1/-1/0 or None for 'ask MARBERT', matched text)] for one clause."""
    out = []
    for k, pats in PATTERNS.items():
        if pats["exclude"] is not None and pats["exclude"].search(clause):
            continue
        hit = None
        for sign, key in [(-1, "neg"), (1, "pos"), (0, "neutral")]:
            p = pats[key]
            m = p.search(clause) if p else None
            if m:
                hit = (sign, m)
                break
        if not hit:
            continue
        sign, m = hit
        before = clause[max(0, m.start() - 22):m.start()]
        absent = 1 if k in ABSENCE_POSITIVE else -1
        rest = m.group(0).split(" ", 1)[1] if " " in m.group(0) else ""      # the match after its first word
        if sign == 1 and NEEDS.search(before):
            sign = -1                                          # "يحتاج لتحسين الحلا" -> negative
        elif sign != 0 and (re.search(NEGATORS + r"\s*$", before) or INNER_NEG.search(rest)):
            sign = -sign                                       # "مو مزعج", "مافي زحمه", "الموسيقي مش مزعجه" -> positive
        elif sign == 0 and re.search(ABSENCE + r"\s*$", before):
            sign = absent                                      # "ما فيه مواقف" -> negative
        elif sign == 0 and re.search(r"^\s*" + ABSENCE, clause[m.end():m.end() + 14]):
            sign = absent                                      # "المواقف قليله" -> negative
        out.append((k, sign if sign != 0 else None, m.group(0)))
    return out


def mentions(df):
    rows = []
    for i, r in df.iterrows():
        for c in clauses(r.text):
            found = find(c)
            if any(sign is not None for _, sign, _ in found):
                found = [f for f in found if f[1] is not None]
            for topic, sign, cue in found:
                rows.append(dict(review=i, district=r.district, cafe=r.cafe, stars=r.stars, topic=topic,
                                 clause=c, cue=cue, lexicon_sign=sign))
    return pd.DataFrame(rows)


def add_polarity(m):
    """MARBERT sentiment for clauses where the lexicon gave no direction."""
    need = m.lexicon_sign.isna()
    if need.any():
        sent = importlib.import_module("26_rescore_demo_reviews").Saved(m19.MODELS / "nlp_sentiment")
        pred = sent.predict(m.loc[need, "clause"].tolist())
        m.loc[need, "marbert"] = pred
    m["polarity"] = np.where(m.lexicon_sign.notna(), m.lexicon_sign,
                             m.get("marbert", pd.Series(index=m.index, dtype=object)).map({"ايجابي": 1, "سلبي": -1, "محايد": 0}))
    m["polarity_source"] = np.where(m.lexicon_sign.notna(), "lexicon", "marbert")
    m["polarity"] = m.polarity.astype(int)
    # one mention per review and topic: the most negative clause wins (a complaint outweighs a passing praise)
    return m.sort_values("polarity").drop_duplicates(["review", "topic"]).sort_values(["review", "topic"])


def summary(m, n_reviews):
    g = m.groupby("topic").polarity
    s = pd.DataFrame({"mentions": g.size(), "positive": g.apply(lambda x: (x > 0).sum()),
                      "negative": g.apply(lambda x: (x < 0).sum()), "neutral": g.apply(lambda x: (x == 0).sum())})
    s["share_of_reviews"] = (s.mentions / n_reviews).round(4)
    s["share_negative"] = (s.negative / s.mentions).round(3)
    s.insert(0, "topic_ar", s.index.map(lambda k: TOPICS[k]["ar"]))
    return s.sort_values("mentions", ascending=False)


def check_sample(m, topics, per_topic, seed):
    """A sample to judge by hand; reviews already read in any earlier check sheet are left out."""
    seen = set()
    for f in TAB.glob("review_topics_check*.csv"):
        seen |= set(pd.read_csv(f, encoding="utf-8-sig").review)
    m = m[~m.review.isin(seen) & m.topic.isin(topics)]
    rng = np.random.default_rng(seed)
    parts = [g.iloc[rng.permutation(len(g))[:per_topic]] for _, g in m.groupby("topic")]
    s = pd.concat(parts)[["review", "topic", "clause", "cue", "polarity", "polarity_source"]].copy()
    s["topic_ok"] = ""          # 1 = the clause really is about this topic, 0 = not
    s["polarity_ok"] = ""       # 1 = the polarity (+1 / 0 / -1) is right, 0 = wrong (leave empty if topic_ok = 0)
    return s


def wilson(k, n, z=1.96):
    if n == 0:
        return (np.nan, np.nan)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(c - h, 3), round(c + h, 3))


def precision(name):
    """name: one sheet or several joined by commas (all fresh test rounds)."""
    s = pd.concat([pd.read_csv(TAB / f"review_topics_check_{n}.csv", encoding="utf-8-sig") for n in name.split(",")])
    s["topic_ok"] = pd.to_numeric(s.topic_ok, errors="coerce")
    s["polarity_ok"] = pd.to_numeric(s.polarity_ok, errors="coerce")
    s = s[s.topic_ok.notna()]
    rows = []
    for k, g in s.groupby("topic"):
        tok = g.topic_ok.astype(int)
        pol = g.loc[tok == 1, "polarity_ok"].dropna().astype(int)
        lo, hi = wilson(tok.sum(), len(tok))
        plo, phi = wilson(pol.sum(), len(pol))
        rows.append(dict(topic=k, topic_ar=TOPICS[k]["ar"], checked=len(tok), topic_precision=round(tok.mean(), 3),
                         ci_low=lo, ci_high=hi, polarity_accuracy=round(pol.mean(), 3) if len(pol) else np.nan,
                         pol_ci_low=plo, pol_ci_high=phi, shown_in_app=bool(tok.mean() >= 0.80),
                         note="few mentions left after the development sample" if len(tok) < 10 else ""))
    p = pd.DataFrame(rows).sort_values("topic_precision", ascending=False)
    p.to_csv(TAB / "review_topics_precision.csv", index=False, encoding="utf-8-sig")
    print(p.to_string(index=False))
    tot = s.topic_ok.astype(int)
    pol = s.loc[s.topic_ok == 1, "polarity_ok"].dropna()
    print(f"overall topic precision {tot.mean():.3f} (n={len(tot)}), polarity accuracy {pol.mean():.3f} (n={len(pol)})")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--precision", action="store_true")
    ap.add_argument("--sample", help="write a check sheet: name (e.g. dev2, test2)")
    ap.add_argument("--topics", default="all", help="comma-separated topic keys for --sample")
    ap.add_argument("--per-topic", type=int, default=20)
    ap.add_argument("--seed", type=int, default=11)
    a = ap.parse_args()
    if a.precision:
        return precision(a.sample or "test2,test3")
    for name, synthetic in [("real", False), ("demo", True)]:
        df = pd.read_parquet(m19.SCORED / f"jeddah_{name}_scored.parquet")
        m = add_polarity(mentions(df))
        m["is_synthetic"] = synthetic
        m.to_parquet(m19.SCORED / f"jeddah_{name}_topics.parquet")
        s = summary(m, len(df))
        print(f"\n{name}: {len(df):,} reviews, {m.review.nunique():,} with a detailed topic, {len(m):,} mentions")
        print(s.to_string())
        if not synthetic:
            s.to_csv(TAB / "review_topics_summary.csv", encoding="utf-8-sig")
            if a.sample:
                keys = list(TOPICS) if a.topics == "all" else a.topics.split(",")
                path = TAB / f"review_topics_check_{a.sample}.csv"
                check_sample(m, keys, a.per_topic, a.seed).to_csv(path, index=False, encoding="utf-8-sig")
                print(f"check sheet: {path}")
    json.dump({k: {"ar": v["ar"], "en": v["en"]} for k, v in TOPICS.items()},
              open(m19.SCORED / "topics.json", "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()

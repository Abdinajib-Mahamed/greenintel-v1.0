"""User-approved provisional farmer wording; independent of model and weather."""
import hashlib
import json
from tts_service import MODEL_REVISION

# Internal identifiers stay unchanged. Human terminology review is still pending.
PRIMARY_SOMALI = {'Blight': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Northern Leaf Blight.', 'Common Rust': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Common Rust.', 'Gray Leaf Spot': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Gray Leaf Spot.', 'Healthy': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan kama arkin wax cudur ah caleenta oo ka muuqda.'}

DETAILED_SOMALI = {'Blight': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Northern Leaf Blight. Si aad u yareyso dhibaatada, ka nadiifi beerta caleemaha iyo jirridaha galleyda ee ku haray. Xilliga xiga, isku day in aad dalag kale ku beddesho galleyda isla goobtaas. Haddii calaamaduhu sii bataan, la tasho qof aqoon u leh beeraha.', 'Common Rust': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Common Rust. Isticmaal nooc galley ah oo cudurkan u adkaysta haddii uu kuu heli karo. Beerta ka nadiifi caleemaha iyo jirridaha galleyda ee ku haray. Haddii calaamaduhu sii bataan, la tasho qof aqoon u leh beeraha.', 'Gray Leaf Spot': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Gray Leaf Spot. Isticmaal nooc galley ah oo cudurkan u adkaysta haddii uu kuu heli karo. Ka nadiifi beerta caleemaha iyo jirridaha galleyda ee ku haray, xilliga xigana isku day in aad dalag kale ku beddesho galleyda isla goobtaas. Haddii calaamaduhu sii bataan, la tasho qof aqoon u leh beeraha.', 'Healthy': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan kama arkin wax cudur ah caleenta oo ka muuqda. Sii wad inaad si joogto ah u eegto geedka, si habboon u waraabi, una ilaali nafaqada geedka.'}


def _narration(catalog, disease):
    if disease not in catalog:
        raise ValueError('Unsupported result')
    return catalog[disease]


def build_summary(disease):
    """Exact approved disease-only detailed wording; no technical disclaimer."""
    return _narration(DETAILED_SOMALI, disease)


def short_summary(disease):
    """Exact approved primary wording, keyed by unchanged model identifiers."""
    return _narration(PRIMARY_SOMALI, disease)


def common_narrations():
    return dict(PRIMARY_SOMALI)


def audio_key(saved, language, text, model_revision=MODEL_REVISION):
    payload = json.dumps([saved['identity'], saved['result_index'],
                          saved['probabilities'].tolist(), language, text, model_revision],
                         ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(payload.encode('utf-8')).hexdigest()

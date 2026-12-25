"""Exact user-approved wording contract; fixtures independent of implementation."""
import unittest
from speech_summary import short_summary, build_summary
from tts_clips import common_clip
from translations import translate

APPROVED = {'primary': {'Blight': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Northern Leaf Blight.', 'Common Rust': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Common Rust.', 'Gray Leaf Spot': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Gray Leaf Spot.', 'Healthy': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan kama arkin wax cudur ah caleenta oo ka muuqda.'}, 'detailed': {'Blight': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Northern Leaf Blight. Si aad u yareyso dhibaatada, ka nadiifi beerta caleemaha iyo jirridaha galleyda ee ku haray. Xilliga xiga, isku day in aad dalag kale ku beddesho galleyda isla goobtaas. Haddii calaamaduhu sii bataan, la tasho qof aqoon u leh beeraha.', 'Common Rust': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Common Rust. Isticmaal nooc galley ah oo cudurkan u adkaysta haddii uu kuu heli karo. Beerta ka nadiifi caleemaha iyo jirridaha galleyda ee ku haray. Haddii calaamaduhu sii bataan, la tasho qof aqoon u leh beeraha.', 'Gray Leaf Spot': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Gray Leaf Spot. Isticmaal nooc galley ah oo cudurkan u adkaysta haddii uu kuu heli karo. Ka nadiifi beerta caleemaha iyo jirridaha galleyda ee ku haray, xilliga xigana isku day in aad dalag kale ku beddesho galleyda isla goobtaas. Haddii calaamaduhu sii bataan, la tasho qof aqoon u leh beeraha.', 'Healthy': 'Waan ku salaamay. Natiijada GreenIntel: sawirkan kama arkin wax cudur ah caleenta oo ka muuqda. Sii wad inaad si joogto ah u eegto geedka, si habboon u waraabi, una ilaali nafaqada geedka.'}}

class FarmerVoiceTests(unittest.TestCase):
    def test_all_primary_exact(self):
        for disease, expected in APPROVED['primary'].items():
            self.assertEqual(short_summary(disease), expected)

    def test_all_detailed_exact(self):
        for disease, expected in APPROVED['detailed'].items():
            self.assertEqual(build_summary(disease), expected)

    def test_no_weather_technical_terms_or_old_disclaimers(self):
        forbidden = ['Natiijadu ma aha xaqiijin cudur', 'Dhibcaha moodeelku ma aha xaqiijin cudur',
                     'Ku xaqiiji natiijada kormeer beerta ah', 'Exserohilum turcicum', 'Puccinia sorghi',
                     'Cercospora zeae-maydis', 'NPK', 'IPM', 'Azoxystrobin', 'Propiconazole',
                     'mancozeb', 'pyraclostrobin', 'strobilurin', 'triazole', 'cimil', 'heerkul',
                     'roob', 'qoyaan', '24h', '48h', '72h', 'moodeel', 'confidence', '%']
        for disease in APPROVED['primary']:
            for text in (short_summary(disease), build_summary(disease)):
                for term in forbidden:
                    self.assertNotIn(term.lower(), text.lower())

    def test_each_result_has_correct_distinct_local_clip(self):
        import hashlib,json
        from tts_clips import CLIP_DIR
        manifest=json.loads((CLIP_DIR / 'manifest.json').read_text(encoding='utf-8'))
        hashes=[]
        for disease, text in APPROVED['primary'].items():
            audio=common_clip(short_summary(disease))
            self.assertIsNotNone(audio)
            self.assertEqual(manifest['clips'][disease]['text'], text)
            digest=hashlib.sha256(audio).hexdigest()
            self.assertEqual(digest,manifest['clips'][disease]['sha256'])
            hashes.append(digest)
        self.assertEqual(len(set(hashes)),4)
        self.assertIsNone(common_clip('Natiijadu ma aha xaqiijin cudur.'))

    def test_english_labels_remain_unchanged(self):
        for disease in APPROVED['primary']:
            self.assertEqual(translate(disease, 'English'), disease)

if __name__ == '__main__':
    unittest.main()

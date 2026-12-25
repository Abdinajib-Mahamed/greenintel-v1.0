# GreenIntel farmer-language review

Status: **PROVISIONAL — human review pending**. Updated 2026-10-14.

The user approved these messages for this experimental implementation. This does
not constitute validation by Somali farmers, agronomists or extension workers.
All final-approved-wording fields remain pending until that review is completed.
Meanings below describe the intended message, not independently validated advice.

| Current technical/original term | Current temporary farmer wording | Meaning | Needs farmer review? | Needs agronomist review? | Final approved wording | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| Northern Leaf Blight; internal Blight | calaamado u eg Northern Leaf Blight | Visible signs resembling the named condition | Yes | Yes | Pending | Original dataset folder explicitly identifies Northern Leaf Blight. English disease name retained; check pronunciation and comprehension. |
| Common Rust | calaamado u eg Common Rust | Visible signs resembling the named condition | Yes | Yes | Pending | English disease name retained. |
| Gray Leaf Spot | calaamado u eg Gray Leaf Spot | Visible signs resembling the named condition | Yes | Yes | Pending | English disease name retained. |
| Healthy | sawirkan kama arkin wax cudur ah caleenta oo ka muuqda | No visible disease noticed in this leaf image | Yes | Yes | Pending | Review whether farmers understand this as image-limited screening, not a guarantee of plant health. |
| Resistant varieties | nooc galley ah oo cudurka u adkaysta | A maize variety resistant to the disease | Yes | Yes | Pending | Exact narration uses “nooc galley ah oo cudurkan u adkaysta haddii uu kuu heli karo”. Review wording and local availability; do not silently correct the approved text. |
| Residue cleanup | caleemaha iyo jirridaha galleyda ee ku haray | Remaining maize leaves and stalks | Yes | Yes | Pending | Review practical meaning and local suitability. Gray Leaf Spot voice says cleanup; existing technical UI says bury residue. This difference needs agronomist review. |
| Crop rotation | dalag kale ku beddel galleyda | Grow another crop in place of maize | Yes | Yes | Pending | Narration specifies the next season and same location; no replacement crop is prescribed. |
| Fungicide | daawo fangas | Proposed farmer term for fungicide | Yes | Yes | Pending | Review-list candidate only; absent from both voice modes. No chemical selection or dosage is spoken. |
| Regular monitoring | kormeer joogto ah | Keep checking the plant | Yes | Yes | Pending | Healthy narration uses “Sii wad inaad si joogto ah u eegto geedka”. |
| Careful irrigation | waraabin habboon | Appropriate watering | Yes | Yes | Pending | Healthy narration uses “si habboon u waraabi”; no quantity or schedule is specified. |
| Balanced nutrition / former NPK reference | nafaqada geedka | Plant nutrition | Yes | Yes | Pending | Healthy narration uses “una ilaali nafaqada geedka”; no fertilizer formula or rate is spoken. |
| Diagnostic uncertainty | calaamado u eg | Signs resembling a condition | Yes | Yes | Pending | Replaces technical spoken disclaimers for disease results. Technical visual disclaimers remain unchanged. |
| Seek agricultural help | Haddii calaamaduhu sii bataan, la tasho qof aqoon u leh beeraha. | Consult someone knowledgeable about agriculture if signs increase | Yes | Yes | Pending | Review access to suitable local support. |

## Exact provisional primary messages

Internal `Blight`:

> Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Northern Leaf Blight.

Internal `Common Rust`:

> Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Common Rust.

Internal `Gray Leaf Spot`:

> Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Gray Leaf Spot.

Internal `Healthy`:

> Waan ku salaamay. Natiijada GreenIntel: sawirkan kama arkin wax cudur ah caleenta oo ka muuqda.

## Exact provisional detailed messages

Internal `Blight`:

> Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Northern Leaf Blight. Si aad u yareyso dhibaatada, ka nadiifi beerta caleemaha iyo jirridaha galleyda ee ku haray. Xilliga xiga, isku day in aad dalag kale ku beddesho galleyda isla goobtaas. Haddii calaamaduhu sii bataan, la tasho qof aqoon u leh beeraha.

Internal `Common Rust`:

> Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Common Rust. Isticmaal nooc galley ah oo cudurkan u adkaysta haddii uu kuu heli karo. Beerta ka nadiifi caleemaha iyo jirridaha galleyda ee ku haray. Haddii calaamaduhu sii bataan, la tasho qof aqoon u leh beeraha.

Internal `Gray Leaf Spot`:

> Waan ku salaamay. Natiijada GreenIntel: sawirkan waxaa ka muuqda calaamado u eg Gray Leaf Spot. Isticmaal nooc galley ah oo cudurkan u adkaysta haddii uu kuu heli karo. Ka nadiifi beerta caleemaha iyo jirridaha galleyda ee ku haray, xilliga xigana isku day in aad dalag kale ku beddesho galleyda isla goobtaas. Haddii calaamaduhu sii bataan, la tasho qof aqoon u leh beeraha.

Internal `Healthy`:

> Waan ku salaamay. Natiijada GreenIntel: sawirkan kama arkin wax cudur ah caleenta oo ka muuqda. Sii wad inaad si joogto ah u eegto geedka, si habboon u waraabi, una ilaali nafaqada geedka.

## Review boundaries

Weather remains visual-only. Model scores, pathogen/chemical names, NPK, IPM and
technical diagnostic disclaimers are absent from both voice modes. Existing English
content, technical UI guidance and model class identifiers are unchanged. The voice
catalog is separate from those technical descriptions. Detailed audio is generated
on demand; only the four primary disease-result clips were regenerated.

Review should record the reviewer, date, dialect/community, comprehension findings,
agronomic concerns and final approved text before changing this provisional status.

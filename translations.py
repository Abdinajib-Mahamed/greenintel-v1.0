"""Farmer-facing presentation only. English source text is the fallback key.

Never pass translated disease labels into inference, policy or weather rules.
Somali wording is experimental and still needs farmer/extension-worker review.
"""

LANGUAGES = ("English", "Soomaali")
WEATHER_UNAVAILABLE = "Live weather is unavailable. Maize screening still works, but weather-based disease favorability requires a connection to the weather service."

SOMALI = {
    'Inference model': 'Moodeelka baaritaanka',
    'Blight / Northern Leaf Blight': 'Qallaylka caleenta galleyda (Northern Leaf Blight)',
    'Stable v1.0': 'v1.0 deggan',
    'Experimental v1.2e': 'v1.2e tijaabo ah',
    'Experimental internal candidate — not farmer-ready. All results need confirmation.': 'Moodeel gudaha lagu tijaabinayo — weli diyaar uma aha beeralayda. Dhammaan natiijooyinka waxay u baahan yihiin xaqiijin.',
    'Reported internal grouped holdout: accuracy 86.07%, macro F1 0.8061; Healthy/NLB recall 100%, Rust 55.56%, GLS 72.22%. No external validation.': 'Qiimeynta gudaha ee kooxaha la kala saaray: saxnaan 86.07%, macro F1 0.8061; helitaanka Healthy/NLB 100%, Rust 55.56%, GLS 72.22%. Xaqiijin dibadeed ma jirto.',
    'Select Stable v1.0 to continue with the existing model. No automatic fallback was performed.': 'Dooro v1.0 deggan si aad ugu sii shaqayso moodeelkii hore. Moodeel kale si otomaatig ah looguma wareegin.',
    'Possible {disease} — confirmation recommended': 'Waxaa suuragal ah {disease} — xaqiijin ayaa lagu talinayaa',
    'Uncertain — needs confirmation. No unique hierarchical result.': 'Lama hubo — xaqiijin ayaa loo baahan yahay. Nidaamka heerarku ma soo saarin hal natiijo oo cad.',
    'Needs confirmation. Stage scores are not calibrated diagnostic confidence.': 'Xaqiijin ayaa loo baahan yahay. Dhibcaha heerarku ma aha kalsooni baaritaan oo la xaqiijiyey.',
    'Stage 1 Healthy score': 'Dhibcaha Healthy ee heerka 1',
    'Stage 2 conditional disease score': 'Dhibcaha cudurka ee heerka 2, marka cudur loo gudbiyo',
    'Stage 1 Diseased score: {score}%. Routing uses the supplied 0.5 boundary, not a validated confidence threshold.': 'Dhibcaha Diseased ee heerka 1: {score}%. Gudbintu waxay isticmaashaa xadka 0.5 ee la keenay, ma aha xad kalsooni oo la xaqiijiyey.',
    'Grad-CAM explains Stage 1 Healthy evidence.': 'Grad-CAM wuxuu sharxayaa caddaynta Healthy ee heerka 1.',
    'Grad-CAM explains the Stage 2 specialist only, not the Stage 1 routing decision.': 'Grad-CAM wuxuu sharxayaa takhasuslaha heerka 2 oo keliya, ma sharxayo go’aanka gudbinta heerka 1.',
    'Short uncertainty': 'Natiijadu ma aha xaqiijin cudur',
    'Short rotation action': 'Wareeg dalagyada',
    'Short monitoring action': 'Bixi kormeer joogto ah',
    '🔊 Listen to details': '🔊 Dhageyso Faahfaahinta',
    '🔊 Listen to the result': '🔊 Dhageyso Natiijada',
    'Experimental Somali voice · CC BY-NC 4.0 · Non-commercial use only.': 'Codka Soomaaliga oo tijaabo ah · CC BY-NC 4.0 · Adeegsi aan ganacsi ahayn oo keliya.',
    'Select Soomaali to hear the displayed Somali result.': 'Dooro Soomaali si aad u maqasho natiijada Soomaaliga ee muuqata.',
    'Somali audio is unavailable. The text result still works.': 'Codka Soomaaliga hadda lama heli karo. Natiijada qoraalka ah wali way shaqaynaysaa.',
    'Preparing Somali audio...': 'Codka Soomaaliga ayaa la diyaarinayaa...',
    "Home": "Bogga hore",
    "Navigate": "Dooro bogga",
    "Check a Maize Leaf": "Baar caleen galley ah",
    "Disease Guide": "Hagaha cudurrada",
    "About GreenIntel": "Ku saabsan GreenIntel",
    "Blight": "Qallaylka caleenta galleyda (Blight)",
    "Northern Corn Leaf Blight": "Qallaylka caleenta galleyda (Northern Corn Leaf Blight)",
    "Common Rust": "Miridhka caadiga ah (Common Rust)",
    "Gray Leaf Spot": "Baraha cawl ee caleenta (Gray Leaf Spot)",
    "Healthy": "Caafimaad qabta (Healthy)",
    "v1.0 · Maize screening & decision support": "v1.0 · Baaritaanka galleyda iyo taageerada go'aanka",
    "GreenIntel v1.0 · Maize screening & decision support for farmers · Contact details in About GreenIntel": "GreenIntel v1.0 · Baaritaanka galleyda iyo taageerada go'aanka beeralayda · Xiriirka ka eeg Ku saabsan GreenIntel",
    "AI-powered maize disease screening<br>and decision support for farmers.": "Baaritaanka cudurrada galleyda ee AI<br>iyo taageerada go'aanka beeralayda.",
    "Take or upload a maize leaf photo to receive an AI-based screening result,\npractical guidance, and weather-related disease context.": "Sawir ama soo geli caleen galley ah si aad u hesho natiijo baaritaan AI ah,\ntalooyin wax ku ool ah iyo macluumaad ku saabsan cimilada iyo cudurrada.",
    "GreenIntel provides AI-based screening and decision support. It does not replace professional agricultural diagnosis.": "GreenIntel wuxuu bixiyaa baaritaan AI ah iyo taageerada go'aanka. Ma beddelayo baaritaanka khabiirka beeraha.",
    "Designed for farmers, agricultural extension workers, cooperatives, and digital agriculture communities.": "Waxaa loogu talagalay beeralayda, la-taliyeyaasha beeraha, iskaashatooyinka iyo bulshooyinka beeraha dijitaalka ah.",
    "The problem": "Dhibaatada",
    "Maize diseases can be difficult to identify early, especially where timely access to agricultural expertise is limited. Delayed identification may make it harder for farmers to decide what action to take.": "Cudurrada galleyda way adkaan karaan in goor hore la garto, gaar ahaan meelaha ay ku yar yihiin khubarada beeraha. Dib u dhaca aqoonsigu wuxuu adkayn karaa go'aanka tallaabada beeralaygu qaadayo.",
    "Who GreenIntel is for": "Cidda loogu talagalay GreenIntel",
    "- **Smallholder maize farmers** — our primary users.\n- Somali and East African farming communities.\n- Agricultural extension workers.\n- Farmer cooperatives.\n- Students and researchers working in digital agriculture.": "- **Beeralayda galleyda ee beeraha yaryar** — isticmaalayaasheenna ugu muhiimsan.\n- Bulshooyinka beeralayda Soomaaliyeed iyo Bariga Afrika.\n- La-taliyeyaasha beeraha.\n- Iskaashatooyinka beeralayda.\n- Ardayda iyo cilmi-baarayaasha beeraha dijitaalka ah.",
    "What GreenIntel helps with": "Waxa GreenIntel kaa caawiyo",
    "Identify Possible Leaf Problems": "Ogow dhibaatooyinka caleenta ee suuragalka ah",
    "Upload or capture a maize leaf image and receive an AI-based screening result.": "Soo geli ama sawir caleen galley ah oo hel natiijo baaritaan AI ah.",
    "Understand the Result": "Faham natiijada",
    "See a simple explanation of the prediction and where the AI focused.": "Arag sharaxaad fudud oo saadaasha iyo meesha AI-gu diiradda saaray ah.",
    "Know What You Can Do": "Ogow waxa aad samayn karto",
    "Receive disease-specific guidance to support your next decision.": "Hel talooyin cudurka ku saabsan oo kaa taageera go'aanka xiga.",
    "Understand Weather Risk": "Faham khatarta cimilada",
    "See whether upcoming weather conditions may favor supported maize diseases.": "Arag haddii cimilada soo socota ay u roonaan karto cudurrada galleyda ee la taageero.",
    "How GreenIntel works": "Sida GreenIntel u shaqeeyo",
    "Upload or capture a maize leaf image": "Soo geli ama sawir caleen galley ah",
    "Confirm the image contains maize": "Xaqiiji in sawirku leeyahay galley",
    "Basic image-quality checks": "Hubinta aasaasiga ah ee tayada sawirka",
    "AI screens the maize leaf": "AI-gu wuxuu baaraa caleenta galleyda",
    "See the AI screening result and model score": "Arag natiijada baaritaanka AI iyo dhibcaha moodeelka",
    "See where the AI focused": "Arag meesha AI-gu diiradda saaray",
    "Read guidance on what you can do": "Akhri talooyinka waxa aad samayn karto",
    "Check weather and disease risk over the next 72 hours": "Eeg cimilada iyo khatarta cudurka 72-ka saacadood ee soo socda",
    "Current scope": "Waxa hadda la taageero",
    "**GreenIntel v1.0 supports maize leaf images:** Blight · Common Rust · Gray Leaf Spot · Healthy.": "**GreenIntel v1.0 wuxuu taageeraa sawirrada caleenta galleyda:** Qallaylka caleenta (Blight) · Miridhka (Common Rust) · Baraha cawl (Gray Leaf Spot) · Caafimaad qabta (Healthy).",
    "Other crops are not currently supported, and unseen diseases may be misclassified. Model scores are not diagnostic certainty. Results measured on a controlled image dataset may not reflect performance on farm photos.": "Dalagyada kale hadda lama taageero, cudurrada aan la baranna si khaldan ayaa loo kala saari karaa. Dhibcaha moodeelku ma aha xaqiijin cudur. Natiijooyinka xog sawirro la xakameeyey ma matali karaan waxqabadka sawirrada beerta.",
    "GreenIntel v1.0 is research-stage. You confirm that the image contains maize; automatic crop recognition is not yet available.": "GreenIntel v1.0 wuxuu ku jiraa heer cilmi-baaris. Adiga ayaa xaqiijinaya in sawirku galley yahay; aqoonsiga dalagga ee otomaatiga ah weli lama hayo.",
    "Upload or capture a clear, close-up maize leaf image for AI screening.": "Soo geli ama qaad sawir cad oo dhow oo caleen galley ah si AI-gu u baaro.",
    "GreenIntel v1.0 is designed for maize leaf images only. For best results, upload a clear, close image of a maize leaf. Other plants, people, objects, screenshots, and unsupported diseases are outside the supported scope.": "GreenIntel v1.0 waxaa loogu talagalay sawirrada caleenta galleyda oo keliya. Soo geli sawir cad oo dhow. Dhirta kale, dadka, walxaha, sawirrada shaashadda iyo cudurrada aan la taageerin kuma jiraan awooddiisa.",
    "Research prototype: model scores are not diagnostic certainty. Field images, non-maize images and unseen diseases may be misclassified.": "Tijaabo cilmi-baaris: dhibcaha moodeelku ma aha xaqiijin cudur. Sawirrada beerta, kuwa aan galleyda ahayn iyo cudurrada aan la baran si khaldan ayaa loo kala saari karaa.",
    "📤 Upload": "📤 Soo geli",
    "📷 Camera": "📷 Kaamirada",
    "Choose an Image:": "Dooro sawir:",
    "Capture a maize leaf image": "Sawir caleen galley ah",
    "Select your city for weather context": "Dooro magaaladaada si aad u hesho macluumaadka cimilada",
    "I confirm this image contains a maize leaf.": "Waxaan xaqiijinayaa in sawirkan uu ku jiro caleen galley ah.",
    "Please confirm this image contains a maize leaf before analysis.": "Fadlan xaqiiji in sawirku leeyahay caleen galley ah ka hor baaritaanka.",
    "Upload or capture a maize leaf image to begin.": "Soo geli ama sawir caleen galley ah si aad u bilowdo.",
    "Uploaded Image": "Sawirka la soo geliyey",
    "Predict": "Baar sawirka",
    "Analyzing the image...": "Sawirka ayaa la baarayaa...",
    "AI Screening Result": "Natiijada baaritaanka AI",
    "Model Score": "Dhibcaha moodeelka",
    "Model scores are not diagnostic certainty. Confirm findings with a field inspection.": "Dhibcaha moodeelku ma aha xaqiijin cudur. Ku xaqiiji natiijada kormeer beerta ah.",
    "### Where the AI Focused": "### Meesha AI-gu diiradda saaray",
    "Technical explanation: Grad-CAM": "Sharaxaad farsamo: Grad-CAM",
    "Highlighted regions show where the model focused most when making this prediction.": "Meelaha la iftiimiyey waxay muujinayaan halka moodeelku ugu fiirsaday saadaashan.",
    "Grad-CAM is an explainability aid, not proof that highlighted pixels are biologically diseased tissue. It is not a disease segmentation map.": "Grad-CAM waa qalab sharaxaad ah; ma caddaynayo in meelaha la iftiimiyey ay cudur qabaan. Ma aha khariidad kala soocaysa unugyada cudurka qaba.",
    "Generating attention map...": "Khariidadda diiradda ayaa la samaynayaa...",
    "Original image": "Sawirka asalka ah",
    "Attention for {disease}": "Diiradda {disease}",
    "Yellow to red: increasing relative positive attention. Unhighlighted areas retain their original appearance.": "Jaalle ilaa casaan: diiradda togan ayaa sii kordhaysa. Meelaha aan la iftiimin waxay hayaan muuqaalkoodii asalka ahaa.",
    "No positive Grad-CAM signal was found for this prediction; the overlay is unchanged. This does not establish leaf health.": "Saadaashan lagama helin calaamad togan oo Grad-CAM ah; sawirku isma beddelin. Tani ma xaqiijinayso caafimaadka caleenta.",
    "The attention map could not be generated for this image. Your prediction and recommendations are still available.": "Khariidadda diiradda sawirkan lama samayn karin. Saadaasha iyo talooyinku weli waa la heli karaa.",
    "### What You Can Do": "### Waxa aad samayn karto",
    "Prediction uncertain": "Saadaasha lama hubo",
    "Unable to make a reliable prediction. Please upload a clear, close image of a maize leaf.": "Saadaal lagu kalsoonaan karo lama samayn karo. Fadlan soo geli sawir cad oo dhow oo caleen galley ah.",
    "Image quality is too low for reliable analysis. Please upload a clearer, closer image of a maize leaf.": "Tayada sawirku aad bay ugu hooseysaa baaritaan lagu kalsoonaan karo. Fadlan soo geli sawir ka cad oo ka dhow oo caleen galley ah.",
    "Unreadable or corrupted image.": "Sawirku ma furmayo ama wuu dhaawacmay.",
    "Image width and height must each be at least 64 pixels.": "Ballaca iyo dhererka sawirku waa inay mid walba ugu yaraan 64 pixels noqdaan.",
    "Image is extremely dark.": "Sawirku aad buu u madow yahay.",
    "The GreenIntel model could not be loaded. Check that the supplied model and matching metadata are available.": "Moodeelka GreenIntel lama furin. Hubi in moodeelka iyo xogtiisa la socota ay diyaar yihiin.",
    "Trained model loaded: ": "Moodeelkii la tababaray waa la furay: ",
    "An error occurred during prediction: {error}": "Khalad ayaa dhacay intii saadaasha la samaynayey: {error}",
    "Explore the four supported maize leaf conditions and the guidance already used by GreenIntel.": "Baro afarta xaaladood ee caleenta galleyda ee la taageero iyo talooyinka GreenIntel isticmaalo.",
    "Reference guidance only — this page does not analyze an image or provide a diagnosis. The Healthy section describes guidance for that screening result.": "Talooyin tixraac ah oo keliya — boggani ma baarayo sawir mana xaqiijinayo cudur. Qaybta Caafimaad qabta waxay sharxaysaa talooyinka natiijadaas.",
    "AI-powered agricultural decision support · Research-stage v1.0": "Taageerada go'aanka beeraha ee AI · Heer cilmi-baaris v1.0",
    "Contact GreenIntel": "La xiriir GreenIntel",
    "Questions about using GreenIntel, agricultural collaboration, research, or technical development are welcome.": "Su'aalaha adeegsiga GreenIntel, iskaashiga beeraha, cilmi-baarista iyo horumarinta farsamada waa la soo dhawaynayaa.",
    "Live weather unavailable": "Xogta cimilada tooska ah lama heli karo",
    WEATHER_UNAVAILABLE: "Xogta cimilada tooska ah lama heli karo. Baaritaanka caleenta galleydu wuu sii shaqaynayaa, laakiin qiimeynta xaaladaha cimilada ee cudurka u roon waxay u baahan tahay isku-xir adeegga cimilada.",
    "Risk uncertain — forecast weather could not be assessed. Your image prediction, Grad-CAM and recommendations are unaffected. Check your connection and try Predict again.": "Khatarta lama hubo — saadaasha cimilada lama qiimeyn karin. Natiijada sawirka, Grad-CAM iyo talooyinku ma saameysna. Hubi xiriirka oo mar kale cusboonaysii cimilada.",
    "Risk uncertain — choose a listed city. Custom has no configured coordinates; device location is not used.": "Khatarta lama hubo — dooro magaalo liiska ku jirta. Custom ma laha isku-duwayaal la dejiyey; goobta qalabka lama isticmaalayo.",
    "Refresh weather": "Cusboonaysii cimilada",
    "Loading live city forecast...": "Saadaasha cimilada magaalada ayaa la soo qaadanayaa...",
    "#### Weather & Disease Risk": "#### Cimilada iyo khatarta cudurrada",
    "Next 24 hours": "24-ka saacadood ee soo socda",
    "24–48 hours": "24–48 saacadood",
    "48–72 hours": "48–72 saacadood",
    "Low": "Hoose",
    "Moderate": "Dhexdhexaad",
    "High": "Sare",
    "Risk uncertain": "Khatarta lama hubo",
    "{level} weather favorability": "Cimilo cudurka u roon: {level}",
    "Weather ({city})": "Cimilada ({city})",
    "unavailable": "lama heli karo",
    "incomplete": "aan dhammaystirnayn",
    " (partial data)": " (xog qayb ah)",
    "Live current conditions unavailable; hourly forecast is shown below.": "Xaaladda cimilada hadda lama heli karo; saadaasha saacadlaha ah ayaa hoos ku qoran.",
    "Current precipitation interval unavailable; see hourly forecast totals below.": "Muddada roobka hadda lama hayo; eeg wadarta saadaasha saacadlaha ah ee hoose.",
    "These Low/Moderate/High labels are transparent screening heuristics, not diagnostic certainty or a validated outbreak forecast. Low does not rule out disease.": "Heerarkan Hoose/Dhexdhexaad/Sare waa xeerar baaritaan oo la sharxay; ma aha xaqiijin cudur ama saadaal faafitaan oo la ansixiyey. Hoose kama saarayo jiritaanka cudurka.",
    "Forecast periods use full hourly intervals starting at the next whole hour. Temperature/RH samples approximate conditions during each hour.": "Muddada saadaashu waxay isticmaashaa saacado buuxa oo ka bilaabma saacadda buuxda ee xigta. Heerkulka/qoyaanka hawadu waxay qiyaasaan xaaladda saacad kasta.",
    "Leaf moisture is a proxy, NOT measured leaf wetness: for Northern Corn Leaf Blight, forecast rain >0 mm or RH >95%; for Common Rust, RH >95% is a dew/moisture proxy. Gray Leaf Spot uses high RH directly. Irrigation and actual leaf moisture are unknown.": "Qoyaanka caleentu waa qiyaas, MAAHA qoyaan caleen la cabbiray: Northern Corn Leaf Blight wuxuu adeegsadaa roob >0 mm ama RH >95%; Common Rust wuxuu adeegsadaa RH >95% oo ah qiyaasta sayaxa/qoyaanka. Gray Leaf Spot wuxuu si toos ah u adeegsadaa RH sare. Waraabka iyo qoyaanka dhabta ah ee caleenta lama yaqaan.",
    "Source: [Open-Meteo](https://open-meteo.com/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Weather-model estimates, not on-site measurements.": "Isha: [Open-Meteo](https://open-meteo.com/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Waa qiyaaso moodeel cimilo, ma aha cabbirro goobta laga qaaday.",
    "**No image disease prediction**": "**Ma jirto saadaal cudur oo sawir ah**",
    "**Image prediction: Healthy**": "**Saadaasha sawirka: Caafimaad qabta (Healthy)**",
    "General environmental pressure across the supported maize diseases. This is not evidence that disease is currently present.": "Xaaladaha deegaanka ee guud ee cudurrada galleyda la taageero. Tani ma caddaynayso inuu hadda cudur jiro.",
    "Preventive weather favorability across Northern Corn Leaf Blight, Common Rust and Gray Leaf Spot; not evidence that disease is currently present. The summary uses the highest disease level; incomplete evidence may leave it uncertain.": "Qiimeyn ka hortag ah oo cimilada u roon Northern Corn Leaf Blight, Common Rust iyo Gray Leaf Spot; ma caddaynayso inuu hadda cudur jiro. Soo koobiddu waxay isticmaashaa heerka ugu sarreeya; xog aan dhammaystirnayn waxay keeni kartaa hubanti la'aan.",
    "Consecutive sequences may include earlier hours of this forecast when they continue into this period. Past observed leaf wetness is not available.": "Saacadaha xiriirka ah waxaa ku jiri kara saacado hore oo saadaashan ah marka ay muddadan ku soo socdaan. Qoyaanka caleenta ee hore loo arkay lama hayo.",
    "How the screen works and agronomic references": "Sida baaritaanku u shaqeeyo iyo tixraacyada beeraha",
    "Reason: ": "Sababta: ",
}


GUIDANCE_EN = {
    "Blight": "Disease: **Northern corn leaf blight (Exserohilum turcicum)**.\n\n**Guidance:** Resistant varieties, crop rotation, residue cleanup, early fungicides (Azoxystrobin/Propiconazole).",
    "Common Rust": "Disease: **Common Rust (Puccinia sorghi)**.\n\n**Guidance:** Resistant varieties, foliar fungicides (mancozeb, pyraclostrobin, azoxystrobin+propiconazole), crop rotation, cleanup.",
    "Gray Leaf Spot": "Disease: **Gray Leaf Spot (Cercospora zeae-maydis)**.\n\n**Guidance:** Resistant varieties, crop rotation, bury residue, early strobilurin/triazole fungicides.",
    "Healthy": "The model predicted **Healthy**.\n\nMaintain regular monitoring, balanced NPK, careful irrigation, crop rotation, and IPM to prevent pests and disease.",
}


def translate(text, language="English", **values):
    """Keep English intact, including unknown keys; format only explicit values."""
    result = SOMALI.get(text, text) if language == "Soomaali" else text
    return result.format(**values) if values else result


SOMALI.update({
    "Image has extremely little sharp detail (severe blur or flat content).": "Sawirku aad buu u liitaa faahfaahinta cad (aad ayuu u qasan yahay ama faahfaahin ma leh).",
    "Temperature {temperature} · RH {humidity} · Precipitation total {total} · Highest hourly rain probability {chance}": "Heerkulka {temperature} · Qoyaanka hawada {humidity} · Wadarta roobka {total} · Suurtagalnimada roobka saacadlaha ah ee ugu sarreysa {chance}",
    "Current modeled conditions: {temperature} · RH {humidity}": "Xaaladaha hadda la qiyaasay: {temperature} · Qoyaanka hawada {humidity}",
    "Precipitation: {rain} (preceding {minutes} minutes)": "Roobka: {rain} ({minutes} daqiiqo ee hore)",
    "Current conditions time: {time} ({zone}).": "Waqtiga xaaladaha hadda: {time} ({zone}).",
    "Selected city coordinates: {lat}, {lon}. Retrieved: {time}. Cache: up to 10 minutes.": "Isku-duwayaasha magaalada la doortay: {lat}, {lon}. La soo qaaday: {time}. Kayd: ilaa 10 daqiiqo.",
    "**{icon} Environmental disease pressure: {level}** — next 24-hour window": "**{icon} Xaaladaha deegaanka ee cudurrada u roon: {level}** — 24-ka saacadood ee soo socda",
    "{period} — disease assessment and weather values": "{period} — qiimeynta cudurrada iyo xogta cimilada",
    "Unsupported disease definition.": "Qeexitaanka cudurkan lama taageero.",
    "A complete 24-hour sequence of required weather values is unavailable.": "Xogta cimilada ee loo baahan yahay oo dhammaystiran 24 saacadood lama heli karo.",
    "No hourly samples meet this disease’s combined temperature and moisture/humidity screen. This does not exclude disease.": "Ma jiraan saacado buuxinaya shuruudaha heerkulka iyo qoyaanka ee cudurkan. Tani kama saarayso jiritaanka cudurka.",
    "Favorable temperature and moisture/humidity conditions persist for {longest} consecutive forecast hours (screen requires {required}).": "Heerkul iyo qoyaan ku habboon cudurka ayaa jira {longest} saacadood oo xiriir ah (baaritaanku wuxuu u baahan yahay {required}).",
    "{count} favorable hourly samples, but the longest consecutive sequence is {longest} hours; the {required}-hour duration is not met.": "Waxaa jira {count} saacadood oo ku habboon, laakiin taxanaha ugu dheer waa {longest} saacadood; muddada {required} saacadood lama gaarin.",
    " Some forecast hours exceed 80°F (26.7°C), which suppresses common rust development; cooler episodes are assessed separately.": " Saacadaha qaar waxay ka sarreeyaan 80°F (26.7°C), taas oo yaraysa koboca miridhka caadiga ah; waqtiyada qabow si gaar ah ayaa loo qiimeeyaa.",
    "**Farmer Support** — Questions about using GreenIntel or understanding an AI screening result.\n\n**Agricultural Partnerships** — Collaboration with extension workers, farmer cooperatives, NGOs, and agricultural programs.\n\n**Research & Technical Collaboration** — Discussion around AI, digital agriculture, datasets, field validation, and future development.": "**Taageerada beeralayda** — Su'aalaha isticmaalka GreenIntel ama fahamka natiijada baaritaanka AI.\n\n**Iskaashiga beeraha** — Wada shaqaynta la-taliyeyaasha beeraha, iskaashatooyinka, hay'adaha samafalka iyo barnaamijyada beeraha.\n\n**Cilmi-baaris iyo iskaashi farsamo** — Wadahadalka AI, beeraha dijitaalka ah, xogta, xaqiijinta beerta iyo horumarka mustaqbalka.",
})


def weather_reason(risk, language="English"):
    """Translate an existing rule explanation without reassessing its result.

    Exact template matching deliberately falls back to English if the engine
    introduces a new reason; never infer a new assessment from a translated label.
    """
    suffix = " Some forecast hours exceed 80°F (26.7°C), which suppresses common rust development; cooler episodes are assessed separately."
    base = risk.reason.removesuffix(suffix)
    templates = (
        "Favorable temperature and moisture/humidity conditions persist for {longest} consecutive forecast hours (screen requires {required}).",
        "{count} favorable hourly samples, but the longest consecutive sequence is {longest} hours; the {required}-hour duration is not met.",
    )
    values = dict(longest=risk.longest_run, required=risk.required_run, count=risk.favorable_hours)
    rendered = translate(base, language)
    for template in templates:
        if template.format(**values) == base:
            rendered = translate(template, language, **values)
            break
    return rendered + (translate(suffix, language) if risk.reason.endswith(suffix) else "")


HOME_HERO = '\n<div class="gi-hero">\n<p class="gi-eyebrow">GREENINTEL · V1.0</p>\n<h1>AI-powered maize disease screening<br>and decision support for farmers.</h1>\n<p>Take or upload a maize leaf photo to receive an AI-based screening result,\npractical guidance, and weather-related disease context.</p>\n</div>\n'


ABOUT_TEXT = '\n## Why GreenIntel exists\nGreenIntel is an AI-powered agricultural decision-support system designed to help\nfarmers and agricultural communities screen maize leaf diseases and make more\ninformed crop-health decisions. It uses computer vision and deep learning to help\nidentify potential maize leaf problems earlier and support further inspection.\n\n**Smallholder maize farmers are our primary users.** GreenIntel is designed with\nSomali and East African farming communities in mind, where timely access to\nagricultural expertise and plant-disease support may be limited. It also supports\nagricultural extension workers, farmer cooperatives, and students and researchers\nworking in digital agriculture.\n\nThe goal is accessible, understandable, practical screening and guidance for farmer\ndecision-making. Local-language and voice access are part of the longer-term vision.\nSupporting productivity and food security is a motivation, not a measured outcome:\nGreenIntel has not demonstrated improvements in farmer income, productivity, food\nsecurity, or crop losses. The current implementation remains research-stage v1.0.\n\n## How GreenIntel works\nFarmers upload or capture a maize leaf photo and confirm that it contains maize.\nBasic image-quality checks run before classification. Results are accompanied by\nan attention map, disease-specific guidance, live weather, and a 72-hour screen\nfor weather conditions that may favor supported diseases.\n\n### The AI System\nBuilt with **Python, TensorFlow/Keras, and Streamlit**, GreenIntel uses **MobileNetV2**, a\nconvolutional neural network (CNN) architecture, with **ImageNet transfer learning**.\nThe disease classifier takes **256 × 256 RGB images** and predicts one of four\nsupported classes: **Blight, Common Rust, Gray Leaf Spot, or Healthy**.\nBlight refers to Northern Corn Leaf Blight in this model.\n\n### Training and Evaluation\nThe disease model was trained using maize images from **PlantVillage**.\nThe recorded result is **approximately 96.2% accuracy on the held-out PlantVillage test split**.\n**This does not represent validated real-world field accuracy.**\nThe evaluation uses an image-level split; similar leaves and backgrounds may occur\nacross splits. External field-image evaluation remains necessary.\n\n### Explainability\n**Grad-CAM** highlights image regions that influenced the model’s prediction.\nIt is an explainability aid, **not biological disease segmentation**. Highlighted\npixels are not proof of diseased tissue.\n\n### Weather-Aware Decision Support\n**Open-Meteo** supplies current modeled weather and a **72-hour forecast**.\nA separate weather module uses transparent, rule-based heuristics for\ndisease-favorability screening. It does not change the image classifier’s prediction.\nWeather-risk labels are **not outbreak forecasts**. Modeled weather is not on-site\nmeasurement, and leaf wetness is not directly measured; moisture proxies are used\nwhere required.\n\n### Current Limitations\n- Domain shift between PlantVillage and field images can affect predictions; external field accuracy is not yet fully validated.\n- Model confidence may be high even for incorrect predictions.\n- Generic pretrained maize validators produced false rejections; there is no validated automatic maize/non-maize gate yet.\n- Other crops and unseen diseases are unsupported.\n- Field-wide images may behave differently from close-up leaf images.\n- Weather values are model estimates; leaf moisture/wetness is approximated where required.\n\n### Future Work — not yet implemented\n- Somali/English language support and Somali voice assistance.\n- A dedicated CNN validator for **maize leaf / other plant / non-plant**.\n- External field-image validation and confidence calibration.\n- Out-of-distribution detection and model comparison experiments.\n- Additional crops and diseases only after maize is properly validated.\n'

SOMALI[ABOUT_TEXT] = """
## Sababta GreenIntel loo sameeyey
GreenIntel waa nidaam AI ah oo taageera go'aamada beeraha, kana caawiya beeralayda
iyo bulshooyinka beeraha baaritaanka cudurrada caleenta galleyda iyo go'aamada
caafimaadka dalagga. Wuxuu adeegsadaa aragga kombiyuutarka iyo barashada qotada dheer
si loo ogaado dhibaatooyinka suuragalka ah loona taageero kormeer dheeraad ah.

**Beeralayda galleyda ee beeraha yaryar ayaa ah isticmaalayaasheenna ugu muhiimsan.**
Waxaa loogu talagalay bulshooyinka Soomaaliyeed iyo Bariga Afrika oo helitaanka
khubarada beeraha iyo taageerada cudurrada dhirtu ku yar yihiin. Waxaa kaloo adeegsan
kara la-taliyeyaasha beeraha, iskaashatooyinka, ardayda iyo cilmi-baarayaasha.

Ujeeddadu waa baaritaan iyo talooyin la heli karo, la fahmi karo oo wax ku ool ah.
Helitaanka luqadda deegaanka iyo codku waxay qayb ka yihiin himilada mustaqbalka.
Wax-soo-saarka iyo sugnaanta cuntadu waa dhiirrigelin, ma aha natiijo la cabbiray:
GreenIntel weli ma muujin horumar ku yimid dakhliga beeralayda, wax-soo-saarka,
sugnaanta cuntada ama khasaaraha dalagga. Nidaamka aasaasiga ahi waa cilmi-baaris v1.0.

## Sida GreenIntel u shaqeeyo
Beeralaydu waxay soo geliyaan ama qaadaan sawir caleen galley ah oo xaqiijiyaan
inuu galley yahay. Tayada sawirka ayaa la hubiyaa ka hor kala saaridda. Natiijooyinka
waxaa la socda khariidadda diiradda, talooyinka cudurka, cimilada tooska ah marka
la heli karo iyo baaritaanka cimilada cudurrada u roon ee 72 saacadood.

### Nidaamka AI
Waxaa lagu dhisay **Python, TensorFlow/Keras iyo Streamlit**. Wuxuu adeegsadaa
**MobileNetV2**, shabakad CNN ah, iyo **ImageNet transfer learning**.
Wuxuu qaataa **sawirro RGB ah oo 256 × 256** wuxuuna saadaaliyaa mid ka mid ah
**Blight, Common Rust, Gray Leaf Spot ama Healthy**. Kuwani waa aqoonsiyada
farsamo ee aan la beddelin. Blight wuxuu halkan ka dhigan yahay Northern Corn Leaf Blight.

### Tababarka iyo qiimeynta
Moodeelka waxaa lagu tababaray sawirrada galleyda ee **PlantVillage**.
Natiijada la diiwaangeliyey waa **qiyaastii 96.2% saxnaan qaybta tijaabada PlantVillage**.
**Tani ma aha saxnaan beereed oo dunida dhabta ah lagu xaqiijiyey.**
Qaybintu waxay ku salaysnayd sawirro; caleemo iyo muuqaallo isku eg ayaa qaybo kala
duwan ku jiri kara. Qiimeynta sawirro beereed oo dibadda ah weli waa loo baahan yahay.

### Sharaxaadda natiijada
**Grad-CAM** wuxuu iftiimiyaa meelaha sawirka ee saameeyey saadaasha.
Waa qalab sharaxaad ah, **ma aha kala soocidda unugyada cudurka qaba**.
Meelaha la iftiimiyey ma caddaynayaan cudur.

### Taageerada go'aanka ee cimilada
**Open-Meteo** wuxuu bixiyaa qiyaasta cimilada hadda iyo **saadaal 72 saacadood ah**.
Qayb cimilo oo gaar ah ayaa adeegsata xeerar cad oo baara xaaladaha cudurrada u roon.
Ma beddesho saadaasha sawirka. Heerarka khatartu **ma aha saadaal faafitaan cudur**.
Xogtu waa qiyaas, ma aha cabbir goobta ah. Qoyaanka caleenta si toos ah looma cabbiro;
tilmaamo qiyaas ah ayaa la isticmaalaa marka loo baahdo.

### Xaddidaadaha hadda
- Kala duwanaanta PlantVillage iyo sawirrada beertu waxay saameyn kartaa saadaasha; saxnaanta beerta weli si buuxda looma xaqiijin.
- Dhibcaha moodeelku way sarreyn karaan xitaa marka saadaashu khaldan tahay.
- Hubiyeyaashii guud ee galleyda waxay keeneen diidmo khaldan; hubiye galley/aan-galley ah oo la ansixiyey weli ma jiro.
- Dalagyo kale iyo cudurro aan la baran lama taageero.
- Sawirrada beer dhan way ka duwanaan karaan sawirrada dhow ee caleenta.
- Cimiladu waa qiyaas moodeel; qoyaanka caleenta waa la qiyaasaa marka loo baahdo.

### Shaqooyinka mustaqbalka
- Taageerada codka Soomaaliga iyo horumarinta helitaanka luqadaha.
- CNN gaar ah oo kala saara **caleen galley / geed kale / aan geed ahayn**.
- Xaqiijinta sawirrada beerta iyo hagaajinta kalsoonida.
- Ogaanshaha sawirrada ka baxsan xogta tababarka iyo isbarbardhigga moodeellada.
- Dalagyo iyo cudurro kale kaddib xaqiijinta galleyda.
"""

SOMALI[HOME_HERO] = HOME_HERO
for _source in ("AI-powered maize disease screening<br>and decision support for farmers.", "Take or upload a maize leaf photo to receive an AI-based screening result,\npractical guidance, and weather-related disease context."):
    SOMALI[HOME_HERO] = SOMALI[HOME_HERO].replace(_source, SOMALI[_source])


LEGACY_GUIDANCE = {'Blight': 'Xanuunka: **Northern corn leaf blight (Exserohilum turcicum)**.\n\n**Talo:** Noocyo u adkaysta, wareeg dalagyada, nadiifi qashinka, fungicides (Azoxystrobin/Propiconazole) hore.', 'Common Rust': 'Xanuunka: **Common Rust (Puccinia sorghi)**.\n\n**Talo:** Noocyo u adkaysta, foliar fungicides (mancozeb, pyraclostrobin, azoxystrobin+propiconazole), wareeg dalagyada, nadiifin.', 'Gray Leaf Spot': 'Xanuunka: **Gray Leaf Spot (Cercospora zeae-maydis)**.\n\n**Talo:** Noocyo adkaysi leh, wareeg dalagyada, qari qashinka, fungicides strobilurin/triazole xilli hore.', 'Healthy': 'Model-ku wuxuu saadaaliyey **Healthy**.\n\nBixi kormeer joogto ah, NPK dheellitiran, waraabin xigmad leh, wareeg dalagyada, IPM ka hortag cayayaan & cudur.'}


WEATHER_REFERENCES = '- **High:** a consecutive favorable sequence meets the cited duration.\n- **Moderate:** some concurrent favorable samples, but duration is not met.\n- **Low:** no samples match the combined conditions in the assessed window.\n- **Risk uncertain:** required values or hours are missing.\n\n[CPN — Gray Leaf Spot](https://cropprotectionnetwork.org/encyclopedia/gray-leaf-spot-of-corn): 80s°F (26.7 to below 32.2°C), RH >90%, at least 12 consecutive hours.\n\n[CPN — Northern Corn Leaf Blight](https://cropprotectionnetwork.org/encyclopedia/northern-corn-leaf-blight-of-corn): 64–81°F (17.8–27.2°C), more than 6 hours of leaf wetness; this screen uses 7 hourly proxy samples.\n\n[UMN — Common Rust](https://extension.umn.edu/agriculture/crop-production/corn/common-rust-on-corn): 60–76°F (15.6–24.4°C), RH >95%, about 6 hours of leaf wetness; above 80°F suppresses development.\n\nThe category mapping, consecutive hourly interpretation and moisture proxies are documented implementation choices, not validated disease probabilities. Variety, crop stage, pathogen presence, residue and field microclimate are not modeled.'


# Existing advice only: English translation and original Somali guidance.
GUIDANCE = GUIDANCE_EN
SOMALI.update({GUIDANCE[key]: value for key, value in LEGACY_GUIDANCE.items()})

SOMALI[GUIDANCE['Blight']] = "Xanuunka: **Qallaylka caleenta galleyda (Northern corn leaf blight; Exserohilum turcicum)**.\n\n**Talo:** Noocyo u adkaysta, wareeg dalagyada, nadiifi qashinka, daawooyinka fangaska (Azoxystrobin/Propiconazole) xilli hore."
SOMALI[GUIDANCE['Common Rust']] = "Xanuunka: **Miridhka caadiga ah (Common Rust; Puccinia sorghi)**.\n\n**Talo:** Noocyo u adkaysta, daawooyinka fangaska ee caleenta (mancozeb, pyraclostrobin, azoxystrobin+propiconazole), wareeg dalagyada, nadiifin."
SOMALI[GUIDANCE['Gray Leaf Spot']] = "Xanuunka: **Baraha cawl ee caleenta (Gray Leaf Spot; Cercospora zeae-maydis)**.\n\n**Talo:** Noocyo adkaysi leh, wareeg dalagyada, qari qashinka, daawooyinka fangaska ee strobilurin/triazole xilli hore."
SOMALI[GUIDANCE['Healthy']] = "Moodeelku wuxuu saadaaliyey **Caafimaad qabta (Healthy)**.\n\nBixi kormeer joogto ah, NPK dheellitiran, waraabin xigmad leh, wareeg dalagyada, iyo maaraynta isku dhafan ee cayayaanka (IPM) si looga hortago cayayaan iyo cudur."

SOMALI[WEATHER_REFERENCES] = """
- **Sare:** saacado xiriir ah oo ku habboon ayaa gaaraya muddada la tixraacay.
- **Dhexdhexaad:** xaalado ku habboon ayaa wada jira saacadaha qaar, laakiin muddadu ma gaadhin shuruudda.
- **Hoose:** saacado buuxinaya shuruudaha isku jira kuma jiraan muddada la qiimeeyey.
- **Khatarta lama hubo:** xog ama saacado loo baahan yahay ayaa maqan.

[CPN — Gray Leaf Spot](https://cropprotectionnetwork.org/encyclopedia/gray-leaf-spot-of-corn):
80s°F (26.7 ilaa wax ka yar 32.2°C), RH >90%, ugu yaraan 12 saacadood oo xiriir ah.

[CPN — Northern Corn Leaf Blight](https://cropprotectionnetwork.org/encyclopedia/northern-corn-leaf-blight-of-corn):
64–81°F (17.8–27.2°C), qoyaan caleen oo ka badan 6 saacadood;
baaritaankani wuxuu isticmaalaa 7 qiyaasood oo saacadle ah.

[UMN — Common Rust](https://extension.umn.edu/agriculture/crop-production/corn/common-rust-on-corn):
60–76°F (15.6–24.4°C), RH >95%, qiyaastii 6 saacadood oo qoyaan caleen ah;
wax ka sarreeya 80°F wuxuu yareeyaa koboca.

Kala saaridda heerarka, fasiraadda saacadaha xiriirka ah iyo qiyaasta qoyaanku waa
doorashooyin hirgelin oo la diiwaangeliyey; ma aha suurtagalnimo cudur oo la xaqiijiyey.
Nooca galleyda, heerka koritaanka, jiritaanka jeermiska, haraaga dalagga iyo cimilada
yar ee beerta laguma darin moodeelka.
"""

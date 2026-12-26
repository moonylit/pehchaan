"""Ten invented papers. Every person, place name on a letterhead and number is made up.
truth: field -> list of groups; a field is right when every group has at least one word in Patram's answer."""
H = "hospital"; M = "missing"
CASES = [
 dict(id="H1", kind=H, lang="English, handwritten", font="Caveat", look="phone",
  rows=[("Name","Unknown"),("Sex / Age","Male, about 60 yrs"),("Found at","Platform 4, railway station"),("Date","12/11/2026"),("Marks on body","Old scar on right cheek. Tattoo 'Sita' on left hand"),("Clothes","White kurta, grey shawl"),("With patient","Steel kada, no phone"),("Condition","Awake. Cannot tell name or home")],
  truth=dict(sex=[["male"]],age=[["60"]],marks=[["scar"],["cheek"],["sita"],["hand"]],clothes=[["kurta"],["shawl"]],items=[["kada","bangle","bracelet"]])),
 dict(id="H2", kind=H, lang="Hindi, handwritten", font="Kalam", look="shadow",
  rows=[("नाम","अज्ञात"),("लिंग / उम्र","महिला, लगभग 45 वर्ष"),("कहाँ मिली","बस अड्डे के पास"),("तारीख","03/12/2026"),("शरीर पर निशान","माथे पर जले का निशान, दाहिने हाथ में छह उंगलियाँ"),("कपड़े","हरी साड़ी, लाल स्वेटर"),("साथ में","काँच की चूड़ियाँ"),("हालत","बोल नहीं पाती")],
  truth=dict(sex=[["female","woman"]],age=[["45"]],marks=[["burn"],["forehead"],["six","6","extra"],["right"]],clothes=[["green"],["sari","saree"],["red"],["sweater"]],items=[["bangle"]])),
 dict(id="H3", kind=H, lang="English, fast handwriting", font="Reenie", look="phone",
  rows=[("Name","Not known"),("Sex / Age","M / approx 17"),("Found at","Roadside near old bridge"),("Date","21/11/2026"),("Marks on body","Birthmark on neck, left ear cut"),("Clothes","Blue school shirt, black pant"),("With patient","Red thread on wrist"),("Condition","Deaf, does not speak")],
  truth=dict(sex=[["male"]],age=[["17"]],marks=[["birthmark","birth mark"],["neck"],["ear"],["left"]],clothes=[["blue"],["shirt"],["black"]],items=[["thread"]])),
 dict(id="H4", kind=H, lang="Hindi + English mixed, handwritten", font="Kalam", look="faded",
  rows=[("Name / नाम","Unknown"),("Sex / Age","Female, 70 yrs approx"),("Found at","मंदिर की सीढ़ियाँ"),("Date","29/11/2026"),("Marks / निशान","Tattoo of dots on chin, बाईं आँख में मोतियाबिंद"),("Clothes / कपड़े","सफेद साड़ी, brown shawl"),("With patient","Rudraksha माला"),("Condition","Memory loss")],
  truth=dict(sex=[["female","woman"]],age=[["70"]],marks=[["tattoo"],["chin"],["cataract"],["left"]],clothes=[["white"],["sari","saree"],["brown"],["shawl"]],items=[["rudraksh","mala","beads"]])),
 dict(id="H5", kind=H, lang="English, handwritten, stained", font="Caveat", look="stain",
  rows=[("Name","Unknown"),("Sex / Age","Male, 35 yrs"),("Found at","Highway dhaba"),("Date","08/12/2026"),("Marks on body","Two fingers missing on left hand"),("Clothes","Yellow T-shirt, jeans"),("With patient","Silver ring with blue stone"),("Condition","Head injury, confused")],
  truth=dict(sex=[["male"]],age=[["35"]],marks=[["two","2"],["finger"],["missing","absent","amputat"],["left"]],clothes=[["yellow"],["shirt"],["jeans"]],items=[["ring"]])),
 dict(id="M1", kind=M, lang="Hindi, printed", font="Deva", look="scan",
  rows=[("नाम","कमला देवी"),("लिंग / उम्र","महिला, 47 वर्ष"),("कहाँ से लापता","सोनपुर गाँव"),("तारीख","18/10/2026"),("पहचान के निशान","दाहिने हाथ में छह उंगलियाँ, माथे पर जलने का दाग"),("कपड़े","हरी साड़ी"),("अन्य","जन्म से बोल नहीं सकतीं")],
  truth=dict(name=[["kamla","kamala"]],sex=[["female","woman"]],age=[["47"]],marks=[["six","6","extra"],["right"],["burn"],["forehead"]],clothes=[["green"],["sari","saree"]])),
 dict(id="M2", kind=M, lang="Bengali, printed", font="Beng", look="scan",
  rows=[("নাম","সরলা দাসী"),("লিঙ্গ / বয়স","মহিলা, ৭২ বছর"),("কোথা থেকে নিখোঁজ","রতনপুর গ্রাম"),("তারিখ","০৫/১১/২০২৬"),("শনাক্তকরণ চিহ্ন","থুতনিতে উল্কি, বাঁ চোখে ছানি"),("পোশাক","সাদা শাড়ি"),("অন্যান্য","গলায় রুদ্রাক্ষের মালা, কিছু মনে রাখতে পারেন না")],
  truth=dict(name=[["sarala","sarla","shorola"]],sex=[["female","woman"]],age=[["72"]],marks=[["tattoo"],["chin"],["cataract"],["left"]],clothes=[["white"],["sari","saree"]])),
 dict(id="M3", kind=M, lang="Hindi, handwritten", font="Kalam", look="phone",
  rows=[("नाम","रामेश्वर प्रसाद"),("लिंग / उम्र","पुरुष, 62 वर्ष"),("कहाँ से लापता","बेलगाँव, बिहार"),("तारीख","28/10/2026"),("पहचान के निशान","दाएँ गाल पर पुराना घाव का निशान, बाएँ हाथ पर 'सीता' गुदा हुआ"),("कपड़े","सफेद कुर्ता"),("अन्य","हाथ में स्टील का कड़ा, भूलने की बीमारी")],
  truth=dict(name=[["rameshwar","rameswar"]],sex=[["male"]],age=[["62"]],marks=[["scar","wound"],["cheek"],["sita","seeta"],["left"]],clothes=[["white"],["kurta"]])),
 dict(id="M4", kind=M, lang="English, printed (a near-match on purpose)", font="Print", look="scan",
  rows=[("Name","Mahendra Lal"),("Sex / Age","Male, 61 years"),("Missing from","Devgarh"),("Date","02/11/2026"),("Identification marks","Scar on left cheek. Tattoo 'Om' on right hand"),("Clothes","White kurta, brown shawl"),("Other","Memory loss")],
  truth=dict(name=[["mahendra"]],sex=[["male"]],age=[["61"]],marks=[["scar"],["left"],["cheek"],["om"],["right"]],clothes=[["white"],["kurta"],["brown"]])),
 dict(id="M5", kind=M, lang="English, handwritten", font="Caveat", look="faded",
  rows=[("Name","Arif Khan"),("Sex / Age","Male, 16 years"),("Missing from","Navapur"),("Date","19/11/2026"),("Identification marks","Birthmark on neck. Left ear has a cut"),("Clothes","School uniform, blue shirt"),("Other","Deaf and mute since birth")],
  truth=dict(name=[["arif"]],sex=[["male"]],age=[["16"]],marks=[["birthmark","birth mark"],["neck"],["ear"],["left"]],clothes=[["blue"],["shirt"]])),
]
# Who is really who. H5 and M4 belong to nobody here; M4 is close to H1 but the sides and tattoo differ.
TRUE_PAIRS = {"H1": "M3", "H2": "M1", "H3": "M5", "H4": "M2", "H5": None}

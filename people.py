"""Invents people and writes them up the way a hospital and a family would: different languages, ages a little off,
clothes changed, a mark forgotten. split='dev' and split='test' use different wording, names and random seeds."""
import random, datetime
# mark: (en, hi, bn) with {s} for the side. Dev and test wording differ on purpose.
S = dict(left=("left", "बाएँ", "বাঁ"), right=("right", "दाएँ", "ডান"))
MK = dict(
 dev=[("Scar on {s} cheek","{s} गाल पर घाव का निशान","{s} গালে কাটা দাগ"),("Burn mark on {s} hand","{s} हाथ पर जले का निशान","{s} হাতে পোড়া দাগ"),("Mole on {s} cheek","{s} गाल पर तिल","{s} গালে তিল"),("Birthmark on {s} shoulder","{s} कंधे पर जन्म का निशान","{s} কাঁধে জন্মদাগ"),("Tattoo '{w}' on {s} hand","{s} हाथ पर '{w}' गुदा हुआ","{s} হাতে '{w}' উল্কি"),("Six fingers on {s} hand","{s} हाथ में छह उंगलियाँ","{s} হাতে ছয় আঙুল"),("Cataract in {s} eye","{s} आँख में मोतियाबिंद","{s} চোখে ছানি"),
  ("Old stitches near {s} eye","{s} आँख के पास टाँके का पुराना निशान","{s} চোখের কাছে সেলাইয়ের দাগ"),("{s} ear torn","{s} कान कटा हुआ","{s} কান ছেঁড়া"),("Burnt skin on {s} leg","{s} पैर की चमड़ी जली हुई","{s} পায়ে পোড়ার দাগ"),("'{w}' tattooed on {s} arm","{s} बाँह पर '{w}' नाम का गोदना","{s} হাতে '{w}' লেখা উল্কি"),("Big black mole on {s} side of chin","ठुड्डी के {s} तरफ बड़ा काला तिल","থুতনির {s} দিকে বড় কালো তিল"),("One finger missing, {s} hand","{s} हाथ की एक उंगली कटी हुई","{s} হাতের একটি আঙুল নেই"),("Wound scar on {s} knee","{s} घुटने पर चोट का निशान","{s} হাঁটুতে পুরনো ক্ষতের দাগ"),("White patches on {s} hand","{s} हाथ पर सफेद दाग","{s} হাতে শ্বেতী"),("Birth mark on {s} side of neck","गर्दन पर {s} ओर जन्म से निशान","ঘাড়ের {s} দিকে জন্মদাগ"),("Extra finger on {s} hand","{s} हाथ में छः उंगलियाँ","{s} হাতে ছয়টি আঙুল"),("Walks with a limp, {s} leg","{s} पैर से लंगड़ाकर चलते हैं","{s} পা খুঁড়িয়ে হাঁটেন"),("Cataract, {s} eye cloudy","{s} आँख में मोतियाबिंद","{s} চোখে ছানি পড়েছে")],
 test=[("Healed wound above {s} eye","{s} आँख के ऊपर घाव का निशान","{s} চোখের উপরে পুরনো ক্ষত"),("Hot oil burn, {s} arm","{s} बाजू तेल से जला हुआ","{s} বাহু গরম তেলে পোড়া"),("Tattoo on {s} wrist, name '{w}'","{s} कलाई पर '{w}' लिखा टैटू","{s} কবজিতে '{w}' নামের ট্যাটু"),
  ("Dark mole beside {s} ear","{s} कान के पास काला तिल","{s} কানের পাশে কালো তিল"),("Red birthmark on {s} cheek","{s} गाल पर जन्म से लाल निशान","{s} গালে লাল জন্মদাগ"),("{s} hand has 6 fingers","{s} हाथ में 6 उंगलियाँ","{s} হাতে ৬টি আঙুল"),("Top of a finger cut off on {s} hand","{s} हाथ की एक उंगली का सिरा कटा","{s} হাতের আঙুলের ডগা কাটা"),
  ("Cloudy {s} eye, cataract","मोतियाबिंद, {s} आँख","ছানি, {s} চোখ"),("Limps on {s} foot","{s} पाँव से लंगड़ाते हैं","{s} পায়ে খুঁড়িয়ে চলেন"),("Skin white in patches, {s} knee","{s} घुटने पर सफेद चकत्ते","{s} হাঁটুতে সাদা ছোপ"),("Surgery scar on {s} side of back","पीठ पर {s} तरफ ऑपरेशन का निशान","পিঠের {s} দিকে অপারেশনের দাগ"),("Hole torn in {s} ear lobe","{s} कान की लौ फटी हुई","{s} কানের লতি ছেঁড়া")])
WORD = dict(dev=[("Sita","सीता","সীতা"),("Om","ॐ","ওঁ"),("Raju","राजू","রাজু"),("Maa","माँ","মা"),("Geeta","गीता","গীতা"),("Mohan","मोहन","মোহন"),("Laxmi","लक्ष्मी","লক্ষ্মী"),("Shiva","शिव","শিব"),("Kamal","कमल","কমল"),("Rekha","रेखा","রেখা")], test=[("Radha","राधा","রাধা"),("Baba","बाबा","বাবা"),("Sunil","सुनील","সুনীল"),("Durga","दुर्गा","দুর্গা"),("Anita","अनीता","অনিতা"),("Hari","हरि","হরি"),("Munni","मुन्नी","মুন্নি")])
CL = dict(male=[("White kurta","सफेद कुर्ता","সাদা পাঞ্জাবি"),("Blue shirt","नीली शर्ट","নীল শার্ট"),("Check lungi","चेक लुंगी","চেক লুঙ্গি"),("Black pant","काली पैंट","কালো প্যান্ট"),("Brown sweater","भूरा स्वेटर","বাদামি সোয়েটার"),("White dhoti","सफेद धोती","সাদা ধুতি")],
 female=[("Red saree","लाल साड़ी","লাল শাড়ি"),("Green saree","हरी साड़ी","সবুজ শাড়ি"),("Yellow salwar","पीली सलवार","হলুদ সালোয়ার"),("White saree","सफेद साड़ी","সাদা শাড়ি"),("Blue shawl","नीली शॉल","নীল চাদর"),("Pink nightie","गुलाबी मैक्सी","গোলাপি ম্যাক্সি")])
IT = [("Silver ring","चाँदी की अंगूठी","রুপোর আংটি"),("Rudraksha mala","रुद्राक्ष की माला","রুদ্রাক্ষের মালা"),("Spectacles","चश्मा","চশমা"),("Black thread","काला धागा","কালো সুতো"),("Wrist watch","हाथ घड़ी","হাতঘড়ি"),("Steel kada","स्टील का कड़ा",None),("Amulet","ताबीज","তাবিজ")]
CO = [("Does not speak","बोल नहीं पाते","কথা বলতে পারেন না"),("Memory loss","भूलने की बीमारी","কিছু মনে রাখতে পারেন না"),("Cannot hear","सुन नहीं सकते","কানে শোনেন না"),("Mentally ill","मानसिक रोग","মানসিক রোগ")]
NM = dict(male=[("Suresh Yadav","सुरेश यादव","সুরেশ যাদব"),("Bimal Roy","बिमल राय","বিমল রায়"),("Imran Ali","इमरान अली","ইমরান আলি"),("Gopal Das","गोपाल दास","গোপাল দাস"),("Joseph Minz","जोसेफ मिंज","জোসেফ মিঞ্জ"),("Hari Om Verma","हरि ओम वर्मा","হরি ওম বর্মা")],
 female=[("Meena Kumari","मीना कुमारी","মীনা কুমারী"),("Fatima Bibi","फातिमा बीबी","ফতিমা বিবি"),("Lata Mondal","लता मंडल","লতা মণ্ডল"),("Shanti Devi","शांति देवी","শান্তি দেবী"),("Rita Soren","रीता सोरेन","রীতা সোরেন"),("Asha Paul","आशा पाल","আশা পাল")])
PL = [("Rampur","रामपुर","রামপুর"),("Near bus stand","बस अड्डे के पास","বাসস্ট্যান্ডের কাছে"),("Railway station","रेलवे स्टेशन","রেল স্টেশন"),("Devgaon","देवगाँव","দেবগাঁও"),("Lakshmipur","लक्ष्मीपुर","লক্ষ্মীপুর")]
HL = [("Name","नाम",None),("Sex / Age","लिंग / उम्र",None),("Found at","कहाँ मिले",None),("Date","तारीख",None),("Marks on body","शरीर पर निशान",None),("Clothes","कपड़े",None),("With patient","साथ में",None),("Condition","हालत",None)]
ML = [("Name","नाम","নাম"),("Sex / Age","लिंग / उम्र","লিঙ্গ / বয়স"),("Missing from","कहाँ से लापता","কোথা থেকে নিখোঁজ"),("Date","तारीख","তারিখ"),("Identification marks","पहचान के निशान","শনাক্তকরণ চিহ্ন"),("Clothes","कपड़े","পোশাক"),("Belongings","साथ में सामान","সঙ্গে জিনিস"),("Other","अन्य","অন্যান্য")]
SX = dict(male=("Male","पुरुष","পুরুষ"), female=("Female","महिला","মহিলা")); YR = ("yrs","वर्ष","বছর")
bn = lambda s: s.translate({ord(str(i)): "০১২৩৪৫৬৭৮৯"[i] for i in range(10)})

def person(r, split):
    sex = r.choice(["male", "female"]); ks = r.sample(range(len(MK[split])), r.choice([1, 2, 2, 3]))
    return dict(sex=sex, age=r.randint(9, 84), marks=[(k, r.choice(["left", "right"]), r.randrange(len(WORD[split]))) for k in ks], clothes=r.sample(range(6), 2), item=r.choice([None] + list(range(len(IT)))),
                cond=r.choice([None, None, 0, 1, 2, 3]), name=r.randrange(6), lost=datetime.date(2026, 9, 1) + datetime.timedelta(r.randrange(85)))
def write(p, kind, L, split, r):
    m = ", ".join((t := MK[split][k][L].format(s=S[s][L], w=WORD[split][w][L]))[:1].upper() + t[1:] for k, s, w in p["marks"])
    d = p["lost"] if kind == "missing" else p["lost"] + datetime.timedelta(r.randint(1, 30)); d = d.strftime("%d/%m/%Y"); age = str(p["age"])
    if L == 2: d, age = bn(d), bn(age)
    it = IT[p["item"]][L] if p["item"] is not None else None; no = ("None", "कुछ नहीं", "কিছু নেই")[L]
    v = [NM[p["sex"]][p["name"]][L] if kind == "missing" else ("Unknown", "अज्ञात")[L], f"{SX[p['sex']][L]}, {age} {YR[L]}", r.choice(PL)[L], d, m, ", ".join(CL[p["sex"]][c][L] for c in p["clothes"]), it or no, CO[p["cond"]][L] if p["cond"] is not None else no]
    return [(a[L], b) for a, b in zip(ML if kind == "missing" else HL, v)]
def make(split, seed, pairs=30, alone=10, traps=30, extra=20):
    r = random.Random(seed); papers = {}; truth = {}; rep = []; pats = []
    for i in range(pairs + alone):
        p = person(r, split); h = dict(p, age=max(5, p["age"] + r.randint(-4, 4)))                                    # staff guess the age
        if r.random() < .5: h["clothes"] = r.sample(range(6), 2)
        if r.random() < .4: h["item"] = None
        if len(p["marks"]) > 1 and r.random() < .25: h["marks"] = p["marks"][:-1]
        q = dict(p)
        if len(p["marks"]) > 1 and r.random() < .25: q["marks"] = p["marks"][1:]
        pats.append((h, i < pairs)); 
        if i < pairs: rep.append((q, i, "true"))
        if i < traps:                                                                                                  # same sort of person, but a side or a tattoo is different
            k, s, w = p["marks"][0]; o = "left" if s == "right" else "right"
            t = dict(p, age=max(5, p["age"] + r.randint(-3, 3)), marks=[(k, o, (w + 1) % len(WORD[split]))] + ([person(r, split)["marks"][0]] if r.random() < .5 else []), name=(p["name"] + 1) % 6)
            rep.append((t, None, "trap"))
    rep += [(person(r, split), None, "other") for _ in range(extra)]; r.shuffle(rep); ids = {}
    for n, (q, i, why) in enumerate(rep, 1):
        L = r.choice([0, 1, 1, 2, 2]); k = f"M{n:03}"; papers[k] = dict(kind="missing", lang=L, rows=write(q, "missing", L, split, r), why=why)
        if i is not None: ids[i] = k
    for i, (h, has) in enumerate(pats):
        L = r.choice([0, 0, 1]); k = f"H{i+1:03}"; papers[k] = dict(kind="hospital", lang=L, rows=write(h, "hospital", L, split, r), why="patient"); truth[k] = ids.get(i) if has else None
    return papers, truth

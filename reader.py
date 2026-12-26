"""Step 2 of Pehchaan. Patram copies the page in its own language; this file turns that copy into comparable facts.
It never looks at the image, so everything it knows came from Patram."""
import html, re, unicodedata
from difflib import SequenceMatcher

# concept -> words in English, Hindi, Bengali. A phrase counts when all its words are in the same clause.
W = lambda s: [p.strip() for p in s.split("|")]
MARKS = dict(
 burn=W("burn|burnt|burned|जले|जलने|जला|जली|जलन|झुलसा|পোড়া|পুড়ে|পোড়ার"), scar=W("scar|wound|stitch|stitches|घाव|चोट|टांके|ক্ষত|কাটা দাগ|আঘাতের|সেলাই"),
 tattoo=W("tattoo|tattooed|गुदा|गोदना|गुदना|टैटू|उल्की|উল্কি|ট্যাটু"), birthmark=W("birthmark|birth mark|जन्मचिह्न|जन्म का निशान|जन्म से निशान|जन्मजात निशान|জন্মদাগ|জন্মচিহ্ন|জড়ুল"),
 mole=W("mole|तिल|मस्सा|তিল|আঁচিল"), cataract=W("cataract|मोतियाबिंद|ছানি"), extra_finger=W("six fingers|6 fingers|extra finger|sixth finger|छह उंगलियां|छः उंगलियां|छह उंगली|छठी उंगली|ছয় আঙুল|ছয়টি আঙুল|ছয়টা আঙুল|6 उंगलियां"),
 missing_finger=W("finger missing|fingers missing|missing finger|finger amputated|finger cut|उंगली नहीं|उंगलियां नहीं|उंगली कटी|उंगलियां कटी|আঙুল নেই|আঙুল কাটা"),
 missing_tooth=W("tooth missing|teeth missing|missing tooth|दांत नहीं|दांत टूटा|दांत टूटे|দাঁত নেই|দাঁত ভাঙা"), white_patch=W("white patch|white patches|vitiligo|सफेद दाग|শ্বেতী|সাদা দাগ"),
 limp=W("limp|limps|लंगड़ा|लंगड़ाकर|लंगड़ाती|খুঁড়িয়ে|খোঁড়া"), cut=W("cut|torn|कटा|कटी|कटे|কাটা|ছেঁড়া"))
PARTS = dict(cheek=W("cheek|गाल|গাল"), forehead=W("forehead|माथे|माथा|ललाट|কপাল"), chin=W("chin|ठोड़ी|ठुड्डी|থুতনি|চিবুক"), neck=W("neck|throat|गर्दन|गले|गला|গলা|ঘাড়"),
 wrist=W("wrist|कलाई|কবজি|কব্জি"), arm=W("arm|forearm|elbow|बांह|बाजू|कोहनी|বাহু|কনুই"), hand=W("hand|palm|हाथ|हथेली|হাত"), finger=W("finger|fingers|उंगली|उंगलियां|আঙুল"), ear=W("ear|कान|কান"), eye=W("eye|आंख|চোখ"),
 knee=W("knee|घुटने|घुटना|হাঁটু"), foot=W("foot|leg|ankle|पैर|पांव|টাখনু|পা|পায়ে|পায়ের"), back=W("back|पीठ|পিঠ"), chest=W("chest|छाती|सीने|বুক"), shoulder=W("shoulder|कंधे|कंधा|কাঁধ"), nose=W("nose|नाक|নাক"), lip=W("lip|होंठ|ঠোঁট"))
SIDES = dict(left=W("left|lt|बाएं|बायें|बाईं|बायां|बांया|बाई|বাঁ|বাম|বাঁদিকে"), right=W("right|rt|दाएं|दायें|दाईं|दायां|दाहिने|दाहिनी|दाहिना|दाई|ডান|ডানদিকে"))
COLOURS = dict(white=W("white|सफेद|সাদা"), black=W("black|काला|काली|काले|কালো"), red=W("red|लाल|লাল"), green=W("green|हरा|हरी|हरे|সবুজ"), blue=W("blue|नीला|नीली|नीले|নীল"), yellow=W("yellow|पीला|पीली|पीले|হলুদ"),
 brown=W("brown|भूरा|भूरी|भूरे|বাদামি|খয়েরি"), grey=W("grey|gray|स्लेटी|धूसर|ধূসর|ছাই"), pink=W("pink|गुलाबी|গোলাপি"), orange=W("orange|saffron|नारंगी|केसरिया|কমলা|গেরুয়া"), purple=W("purple|बैंगनी|বেগুনি"))
CLOTHES = dict(saree=W("sari|saree|साड़ी|শাড়ি"), kurta=W("kurta|कुर्ता|कुर्ती|পাঞ্জাবি|কুর্তা"), shirt=W("shirt|शर्ट|कमीज|শার্ট|জামা"), tshirt=W("t-shirt|tshirt|टी-शर्ट|टीशर्ट|টি-শার্ট"), trousers=W("pant|pants|trousers|पैंट|पतलून|প্যান্ট"),
 jeans=W("jeans|जींस|জিন্স"), dhoti=W("dhoti|धोती|ধুতি"), lungi=W("lungi|लुंगी|লুঙ্গি"), pyjama=W("pyjama|pajama|पायजामा|पाजामा|পায়জামা"), salwar=W("salwar|सलवार|সালোয়ার"), shawl=W("shawl|शॉल|शाल|চাদর|শাল"),
 sweater=W("sweater|स्वेटर|সোয়েটার"), jacket=W("jacket|जैकेट|জ্যাকেট"), dupatta=W("dupatta|दुपट्टा|ওড়না"), nightgown=W("nightie|maxi|मैक्सी|নাইটি|ম্যাক্সি"))
ITEMS = dict(kada=W("kada|कड़ा"), bangles=W("bangle|bangles|चूड़ियां|चूड़ी|চুড়ি|শাঁখা"), ring=W("ring|अंगूठी|আংটি"), rudraksha=W("rudraksha|रुद्राक्ष|রুদ্রাক্ষ"), thread=W("thread|धागा|कलावा|সুতো|ধাগা"), watch=W("watch|घड़ी|ঘড়ি"),
 locket=W("locket|लॉकेट|লকেট"), glasses=W("spectacles|glasses|चश्मा|চশমা"), stick=W("walking stick|stick|लाठी|छड़ी|লাঠি"), anklet=W("anklet|anklets|पायल|নূপুর"), nosepin=W("nose pin|nosepin|नथ|নাকছাবি"), cross=W("cross|क्रॉस|ক্রুশ"), amulet=W("amulet|tabiz|taweez|ताबीज|তাবিজ"))
CONDITION = dict(mute=W("mute|does not speak|cannot speak|बोल नहीं|गूंगा|गूंगी|কথা বলতে পারেন না|বোবা"), deaf=W("deaf|cannot hear|बहरा|बहरी|सुन नहीं|কানে শোনেন না|বধির"), memory=W("memory loss|memory|dementia|alzheimer|forgets|भूलने|याददाश्त|भूल जाते|भूल जाती|মনে রাখতে|স্মৃতি|ভুলে যান"),
 mental=W("mental illness|mentally ill|मानसिक|মানসিক"))
SEX = dict(female=W("female|woman|girl|f|महिला|स्त्री|लड़की|মহিলা|মেয়ে|নারী"), male=W("male|man|boy|m|पुरुष|लड़का|आदमी|পুরুষ|ছেলে"))
LABELS = dict(name=W("name|नाम|নাম"), sexage=W("sex|age|gender|लिंग|उम्र|आयु|লিঙ্গ|বয়স"), marks=W("marks|identification|निशान|পहचान|पहचान|চিহ্ন|শনাক্তকরণ"), clothes=W("clothes|clothing|wearing|कपड़े|पहनावा|পোশাক"),
 items=W("with patient|belongings|items|साथ में|सामान|সঙ্গে"), date=W("date|तारीख|दिनांक|তারিখ"), other=W("condition|other|remarks|हालत|अन्य|অন্যান্য|অবস্থা"), place=W("found at|missing from|found|missing|कहां|कहाँ|স্থান|কোথা|কোথায়"))
NO = {"no", "not", "without", "none", "नहीं", "बिना", "নেই", "ছাড়া"}
DIG = {ord(c): str(i % 10) for i, c in enumerate("०१२३४५६७८९০১২৩৪৫৬৭৮৯")}

def fold(s):
    """One spelling for letters that readers and writers mix up: nasal dots, nukta, long and short i/u."""
    s = unicodedata.normalize("NFD", unicodedata.normalize("NFC", str(s)).lower().translate(DIG))
    for a, b in (("\u093c", ""), ("\u09bc", ""), ("\u0901", "\u0902"), ("\u0981", ""), ("\u200d", ""), ("\u200c", ""), ("ी", "ि"), ("ू", "ु"), ("ঈ", "ই"), ("ী", "ি"), ("ূ", "ু"), ("ये", "ए"), ("यी", "ई")): s = s.replace(a, b)
    return s
def tokens(s): return [t for t in re.split(r"[\s,.;:।|/()\[\]\"“”‘’'!?*]+", fold(s)) if t]
indic = lambda t: any("\u0900" <= c <= "\u09ff" for c in t)
def same(tok, word):
    if tok == word: return True
    if indic(word):
        if len(word) >= 3 and tok.startswith(word) and len(tok) - len(word) <= 3: return True          # case endings
        return min(len(tok), len(word)) >= 5 and SequenceMatcher(None, tok, word).ratio() >= 0.8       # one misread letter
    return len(word) >= 5 and len(tok) >= 5 and tok[0] == word[0] and SequenceMatcher(None, tok, word).ratio() >= 0.88
_P = {}
def phrase(p):
    if p not in _P: _P[p] = tokens(p)
    return _P[p]
def find(toks, table):
    return [k for k, ps in table.items() if any(all(any(same(t, w) for t in toks) for w in phrase(p)) for p in ps)]
def clauses(s): return [c.strip() for c in re.split(r"[,.;।]|\band\b|\sऔर\s|\sतथा\s|\sএবং\s|\sও\s", str(s)) if c.strip()]

DEV = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह", "k k g g n c c j j n t t d d n t t d d n p p b b m y r l v s s s h".split()))
BEN = dict(zip("কখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহ", "k k g g n c c j j n t t d d n t t d d n p p b b m y r l s s s h".split()))
def skeleton(w):
    """Consonants only, so Sita, सीता and সীতা all become 'st'."""
    w = unicodedata.normalize("NFD", w.lower()); o = "".join(DEV.get(c) or BEN.get(c) or (c if "a" <= c <= "z" else "") for c in w)
    if any("a" <= c <= "z" for c in w):
        for a, b in (("sh", "s"), ("ch", "c"), ("th", "t"), ("dh", "d"), ("kh", "k"), ("gh", "g"), ("bh", "b"), ("ph", "p"), ("w", "v"), ("f", "p"), ("z", "j"), ("q", "k")): o = o.replace(a, b)
        o = re.sub(r"[aeiou]", "", o)
    return re.sub(r"(.)\1+", r"\1", o)

def rows(copy):
    """Label and value pairs from Patram's copied table (or from 'label: value' lines)."""
    r = [[re.sub(r"<[^>]+>", " ", html.unescape(c)).strip() for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr, re.S)] for tr in re.findall(r"<tr[^>]*>(.*?)(?:</tr>|$)", copy, re.S)]
    r = [(x[0], " ".join(x[1:])) for x in r if len(x) >= 2]
    return r or [tuple(p.strip() for p in l.split(":", 1)) for l in copy.splitlines() if ":" in l]

def get_marks(text, unclear=None):
    """Body marks. Phrases that name no mark we know go into 'unclear', so a misread word is never held against anyone."""
    out = []
    for c in clauses(text):
        t = tokens(c); kinds = find(t, MARKS); q = re.search(r"['‘’\"“”]([^'‘’\"“”]{1,20})['‘’\"“”]", c)
        if q and find(t, PARTS) and not kinds: kinds = ["tattoo"]          # a quoted word written on the body
        if not kinds:                                                      # "one finger missing, left hand": the place belongs to the mark before it
            p, d = find(t, PARTS), find(t, SIDES)
            if out and (p or d) and not find(t, ITEMS) and (out[-1]["side"] is None or out[-1]["part"] is None):
                out[-1]["part"] = out[-1]["part"] or (p[0] if p else None); out[-1]["side"] = out[-1]["side"] or (d[0] if len(d) == 1 else None); out[-1]["quote"] += ", " + c
            elif unclear is not None: unclear.append(c)
            continue
        for special in ("extra_finger", "missing_finger", "missing_tooth", "white_patch", "birthmark"):
            if special in kinds: kinds = [special]
        if "burn" in kinds or "tattoo" in kinds: kinds = [k for k in kinds if k not in ("scar", "cut")]
        if "scar" in kinds: kinds = [k for k in kinds if k != "cut"]
        parts = find(t, PARTS); parts = [p for p in parts if not (p == "finger" and "finger" in kinds[0])] or parts; sides = find(t, SIDES)
        out.append(dict(kind=kinds[0], part=parts[0] if parts else None, side=sides[0] if len(sides) == 1 else None, word=q.group(1) if q and kinds[0] == "tattoo" else None, quote=c))
    return out

def get_clothes(text):
    out = []
    for c in clauses(text):
        t = tokens(c); g = find(t, CLOTHES)
        if "tshirt" in g: g = ["tshirt"]
        col = find(t, COLOURS); out += [dict(garment=x, colour=col[0] if col else None, quote=c) for x in g]
    return out

def get_date(s):
    m = re.search(r"(\d{1,2})[-/.\s]+(\d{1,2})[-/.\s]+(\d{4})", str(s).translate(DIG))
    try:
        import datetime; return datetime.date(int(m[3]), int(m[2]), int(m[1])) if m else None
    except ValueError: return None

def from_json(d):
    """The one-step way, for comparison: Patram's own JSON fields put through the same steps."""
    g = lambda k: ", ".join(map(str, d[k])) if isinstance(d.get(k), list) else str(d.get(k, ""))
    return read("".join(f"<tr><td>{a}</td><td>{html.escape(b)}</td></tr>" for a, b in (("Name", g("name")), ("Sex / Age", g("sex") + ", " + g("age")), ("Date", g("date")), ("Marks", g("marks")), ("Clothes", g("clothes")), ("With patient", g("items")), ("Other", g("condition")))))

def read(copy):
    """Patram's copy of one page -> facts, each with the words on the page it came from."""
    f = {k: "" for k in LABELS}
    for a, b in rows(copy):
        k = find(tokens(a), LABELS)
        if k: f[k[0]] = (f[k[0]] + ", " + b).strip(", ")
    unclear = []; get_marks(f["marks"], unclear)
    t = tokens(f["sexage"]); sex = find(t, SEX); age = [int(n) for x in t for n in re.findall(r"\d+", x) if 0 < int(n) < 115]
    things = ", ".join(x for x in (f["items"], f["marks"], f["other"]) if x)
    items = [dict(item=i, quote=c) for c in clauses(things) if not NO & set(tokens(c)) for i in find(tokens(c), ITEMS)]
    return dict(name=f["name"], sex=sex[0] if sex else None, age=age[0] if age else None, date=get_date(f["date"]), place=f["place"], marks=get_marks(f["marks"]) + get_marks(f["other"]), unclear=unclear, clothes=get_clothes(f["clothes"]),
                items=items, condition=[dict(what=w, quote=f["other"]) for w in find(tokens(f["other"] + " " + f["marks"]), CONDITION)], raw=f)

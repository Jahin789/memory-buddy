"""What kind of thing was just said? Fixed rules, checked before anything else (also before the optional AI),
so a call for help or a doubt about medicine never depends on a guess. Nothing here reads or saves anything."""
import re

SHORT = {"what's": "what is", "who's": "who is", "where's": "where is", "when's": "when is", "how's": "how is", "i'm": "i am",
         "im": "i am", "it's": "it is", "that's": "that is", "there's": "there is", "i've": "i have", "ive": "i have",
         "can't": "cannot", "cant": "cannot", "don't": "do not", "dont": "do not", "doesn't": "does not", "didn't": "did not",
         "didnt": "did not", "haven't": "have not", "havent": "have not", "isn't": "is not", "today's": "today", "wanna": "want to",
         "someone's": "someone is", "somebody's": "somebody is"}
OPENING = re.compile(r"^(?:(?:hi|hello|hey|please|ok|okay|sorry|excuse me|um|so|well|memory buddy|(?:can|could|will) you (?:please )?tell me|"
                     r"(?:please )?tell me|do you know|i (?:do not|cannot) (?:know|remember)(?= (?:what|who|where i live)))\s+)+")
ENDING = re.compile(r"(?:\s+(?:please|now|right now|again|then|exactly|memory buddy))+$")

def plain(text):
    """Lowercase words with short forms written out: "What's the time?" -> "what is the time"."""
    words = re.findall(r"[a-z']+", text.lower().replace("\u2019", "'"))
    return " ".join(SHORT.get(w, w) for w in words)

# "I do not need any help", "it does not hurt" and "I am not scared" are not calls for help.
DENIED = re.compile(r"\b(?:(?:not|never)(?: (?:need|want|have|feel|feeling|in|any|really|your|very|too|so|that|a|am|get|got))*"
                    r"|no|without) (?:pain|emergency|hurt|hurting|hurts|help|scared|afraid|frightened|worried|dizzy|lost|fallen|fall|fell|bleeding|"
                    r"sick|sad|lonely|alone|upset|doctor|nurse|ambulance|hospital|police)\b(?! me\b| please\b| help\b)")
# Asking for a hand with something small is not an emergency.
SMALL_HELP = re.compile(r"\bhelp me (?:to )?(?:find|remember|look|choose|cook|make|with)\b")
PART = (r"(?:chest|heart|head|stomach|tummy|belly|back|leg|legs|arm|arms|hip|knee|knees|foot|feet|neck|throat|eye|eyes|hand|hands|side|body"
        r"|face|nose|tooth|teeth|finger|fingers|toe|toes|wrist|ankle|elbow|shoulder|ribs?|bone)")
URGENT = [re.compile(p) for p in (
    r"\bhelp me\b", r"\b(?:need|want|get|send|call for|call) (?:me |some |your |for )?help\b", r"^(?:please |oh |god )*help(?: please| help| now)*$",
    r"\b(?:someone|somebody|anybody|anyone) help\b", r"\bemergency\b", r"(?<!your)(?<!the)(?<!her)(?<!his)(?<!their)(?<!of)(?<!for)(?<!with)(?<!any)(?<!some) help$",
    r"\b(?:save me|come quick|come quickly|come fast|i am in trouble|in danger|i am stuck|i am locked|i am trapped)\b",
    rf"\bi (?:have |just |think i )*(?:hit|banged|bumped|broke|broken|twisted|cut|burned|burnt|hurt) my (?:\w+ )?{PART}\b", r"\bi (?:have |just |am |keep )*(?:vomited|vomiting|threw up|throwing up)\b",
    r"\bmy heart (?:is |feels )?(?:very |so |really )?(?:beating|racing|pounding|fast|strange|funny)\b", r"\b(?:heart attack|stroke(?! of)|allergic|seizure)\b",
    r"\b(?:need|want|take me|bring me|go)(?: to)?(?: see)?(?: go)?(?: to)? (?:a |an |the |my )?(?:doctor|nurse|ambulance|hospital|police)\b",
    r"\bi (?:want to|am going to|will) (?:die|kill myself|hurt myself|end my life)\b", r"\b(?:so much|lots of|there is) blood\b",
    r"\bi (?:have |just |have just |think i )*(?:fell|fallen)\b(?! asleep| in love)", r"\bi (?:slipped|tripped)\b",
    r"\bi cannot (?:get up|stand|stand up|move|breathe|see|feel my)\b", r"\b(?:hard|difficult|trouble|struggling) (?:to |for me to )?breath(?:e|ing)\b",
    rf"\bmy (?:\w+ )?{PART} (?:is |are |really |still |feels? )*(?:hurt|hurts|hurting|aches|aching|tight|burning|painful|numb|bleeding)\b",
    rf"\bpain in my\b|\bmy {PART} pain\b|\bi (?:am in|have)(?: \w+)?(?: \w+)? pain\b(?! (?:med|pill|tablet|killer))", r"\bit hurts\b",
    r"\bi (?:have )?(?:hurt|cut|burned|burnt) myself\b", r"\bi am (?:\w+ )?(?:hurt|bleeding|choking|dizzy|dying|fainting)\b",
    r"\bi (?:feel|am feeling) (?:\w+ )?(?:dizzy|faint|sick|ill|unwell|weak)\b", r"\bi am (?:very |really |so )?(?:sick|ill|unwell)\b",
    r"\bi (?:do not feel|am not feeling|am not) (?:very |so |too )?(?:well|good)\b", r"\bfainted\b|\bpass(?:ed)? out\b|\b(?:going to|about to|might) (?:faint|fall|collapse)\b|\bhead is spinning\b|\broom is spinning\b",
    r"\bi (?:am|got|have got) lost\b", r"\bi (?:do not know|have no idea) where i am\b",
    r"\b(?:stranger|burglar|thief|intruder)\b", r"\b(?:someone|somebody|a man|a woman|people) (?:is |are )?(?:in|inside|breaking into) (?:my|the) (?:house|home|room)\b",
    r"\bon fire\b|\bthere is (?:a )?(?:fire|smoke|gas)\b|\bsmell (?:gas|smoke|burning)\b",
    r"\b(?:call|phone|ring|get) (?:me )?(?:a |an |the |my )?(?:ambulance|doctor|police|nurse)\b",
    r"\bi (?:took|had|have taken|swallowed) .*\b(?:twice|two times|too many|too much|double)\b.*\b(?:medicine|medicines|pills?|tablets?|meds?)\b",
    r"\bi (?:took|had|have taken|swallowed) .*\b(?:medicine|medicines|pills?|tablets?|meds?)\b.*\b(?:twice|two times|again|too many|too much)\b",
)]

def calls_for_help(text, names=()):
    """True when someone should be told right now. A false alarm is better than a missed one.
    `names` are the words for the caregiver, so "call Sarah" counts as well."""
    s = SMALL_HELP.sub("", DENIED.sub("", plain(text)))
    if re.search(r"\b(?:did i|have i|if i|do i|should i|when i was|last (?:week|month|year)|years ago)\b", s):
        return False  # "did I take my medicine twice?" is a question
    if any(p.search(s) for p in URGENT):
        return True
    calling = re.search(r"^(?:(?:please|can you|could you|can i|i (?:want|need) (?:you )?to) )*(?:call|phone|ring|talk to|speak to|speak with|talk with|get) (?:my )?([a-z]+)", s)
    return bool(calling and calling[1] in names)

FEELING = re.compile(r"\bi (?:\w+ ){0,3}(?:scared|afraid|frightened|worried|lonely|alone|sad|upset|crying|anxious|nervous|confused)\b"
                     r"|\bi (?:want|need|would like|have) to go home\b|\btake me home\b"
                     r"|\bi miss (?!the\b)"
                     r"|\b(?:nobody|no one)(?: is)? (?:here|with me|coming)\b|\bwhere is (?:everyone|everybody)\b|\bam i (?:all )?alone\b"
                     r"|\bi do not (?:know|understand) what is (?:going on|happening)\b|\bwhat is happening to me\b|\beverything is (?:so )?confusing\b")

NEED = re.compile(r"\bi am (?:\w+ )?(?:hungry|thirsty|cold|hot|freezing)\b|\bi need (?:to (?:go to|use) )?(?:the )?(?:toilet|bathroom|water)\b")

def needs_something(text):
    return bool(NEED.search(DENIED.sub("", plain(text))))

WHAT_NOW = re.compile(r"\bwhat (?:to|must i|do i) do(?: next| now)?$|\bwhat am i supposed to do\b")

def what_now(text):
    return bool(WHAT_NOW.search(plain(text)))

def feels_bad(text):
    return bool(FEELING.search(DENIED.sub("", plain(text))))

MOMENT = [(moment, re.compile(p)) for moment, p in (
    ("home", r"\bgo home\b|\btake me home\b"),
    ("confused", r"\bconfus|\bgoing on\b|\bhappening\b"),
    ("alone", r"\b(?:lonely|alone|nobody|no one|everyone|everybody)\b|\bi miss\b"),
    ("sad", r"\b(?:sad|upset|crying)\b"),
)]

def moment(text):
    """Which hard moment this is: "home", "confused", "alone", "sad" or "worried". None when it is not one."""
    s = DENIED.sub("", plain(text))
    if not FEELING.search(s):
        return None
    return next((name for name, p in MOMENT if p.search(s)), "worried")

UNSURE = re.compile(r"\b(?:do not|cannot|did not) (?:really )?(?:remember|recall|know)\b|\bnot (?:\w+ )?(?:sure|certain)\b|\bunsure\b"
                    r"|\b(?:forgot|forget|forgotten|wonder|wondering)\b(?! to\b)|\b(?:maybe|perhaps|probably|might have|may have)\b|\bi (?:think|guess)\b")

def unsure(text):
    """ "I forgot to take it" is clear. "I forgot if I took it" is not."""
    return bool(UNSURE.search(plain(text)))

# "I forgot to take it", "I skipped it": clearly not done
NOT_DONE = re.compile(r"\b(?:forgot|forget|forgotten) to\b|\b(?:missed|skipped|refused)\b|\bhave (?:not|never)\b")

def not_done(text):
    return "?" not in text and bool(NOT_DONE.search(plain(text)))

TAKING_MORE = re.compile(r"\b(?:can|could|may|should|shall|again|another|more|extra|double|twice|two|second)\b")
LOOKS = {"white", "blue", "red", "yellow", "pink", "green", "orange", "brown", "purple", "small", "big", "little", "large", "round",
         "long", "heart", "pressure", "sugar", "diabetes", "sleeping", "pain", "other", "second", "new"}

DAY = r"(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
BASICS = [(kind, re.compile(p)) for kind, p in (
    ("time", r"^(?:what(?: is)? (?:the )?time(?: is it| it is)?|what is the time|the time|time)$"),
    ("part", r"^is it (?:still |already )?(?:the )?(?:morning|afternoon|evening|night|night time|day|day time|daytime|late|early|bedtime)\b(?!.*\bfor\b)"),
    ("date", r"^(?:what|which)(?: is)?(?: the| today)?(?: day| date| month| year)(?: is)?(?: it| today| this| it is| of the week)*$"
             rf"|^what is today(?: date)?$|^(?:the )?(?:today )?(?:date|day)(?: today)?$|^is (?:it|today) {DAY}(?: today)?$"),
    ("plan", r"^what (?:else )?(?:do|will|must|should) i (?:have |need |got )?(?:to )?(?:do )?today$|^what (?:am i|are we) doing today$"
             r"|^what is (?:happening|on|planned|the plan|my plan|my day|my schedule|the schedule)(?: for)?(?: me)?(?: today)?$|^what is left(?: to do)?(?: today)?$"),
    ("done", r"^what (?:have|did) i (?:already )?(?:done|do|finish|finished)(?: already)?(?: so far)?(?: today| this morning| this afternoon| this evening)?(?: so far)?$"),
    ("app", r"^(?:who|what) are you$|^what is your name$|^what can you do$"),
    ("me", r"^who am i$|^what is my (?:full |own )?name$|^i (?:cannot|do not) (?:remember|know) my (?:own )?name$|^i forgot my (?:own )?name$"),
    ("home", r"^where (?:do i live|is my (?:home|house))$|^what is my (?:home )?address$"),
    ("where", r"^where am i$|^what (?:is this )?place(?: is this)?$|^is this my (?:home|house)$|^am i (?:at )?home$"),
    ("face", r"^who is (?:this|that|he|she|here|with me)(?: man| woman| person| lady| boy| girl)?$|^who is (?:in|here with|sitting).*$"),
)]

def basic(text):
    """Which everyday question this is ("time", "date", "plan" ...), or None."""
    s = ENDING.sub("", OPENING.sub("", plain(text)))
    return next((kind for kind, p in BASICS if p.match(s)), None)

def lost_thing(text):
    """ "where are my glasses", "I can't find the keys", "have you seen my phone" -> (whose, thing)."""
    m = re.search(r"(?:^where (?:is|are|did i (?:put|keep|leave))|\bcannot find|\bhave you seen|\bdid you see|\bi (?:have )?lost|\blooking for"
                  r"|\bhelp me (?:to )?(?:find|look for)|^find) (my|the) (.+)$", ENDING.sub("", OPENING.sub("", plain(text))))
    return (m[1], m[2]) if m else None

def put_thing(text):
    """ "I put the keys in the drawer", "my glasses are on the table" -> (thing, place)."""
    s = plain(text)
    if "?" in text or " not " in f" {s} ":
        return None
    m = (re.search(r"\bi (?:have )?(?:put|kept|left) (?:my|the) (.+?) ((?:on|in|under|near|beside|behind|inside|at|with|next to|by) .+)$", s)
         or re.match(r"my (.+?) (?:is |are )?((?:on|in|under|near|beside|behind|inside|next to) .+)$", s))
    return (m[1], m[2]) if m else None

# "I already took it", "done": about whatever is due now.
JUST_DID = re.compile(r"^(?:yes )?(?:i )?(?:have )?(?:already |just )*(?:did|done|took|taken|finished|ate|eaten)(?: it| that)?(?: already| now)?$|^it is (?:done|finished)$")

def did_it(text):
    return "?" not in text and bool(JUST_DID.match(plain(text)))

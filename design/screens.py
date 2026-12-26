"""Every screen, once. build.py turns this into the wireframes, the copy sheets and the mock-ups.

Element types, person:    kick (small label) h (headline) p (body) kind (kindness line)
                          ring (idle listen now yes open two look pause) cam photo btn btn2 sp (stretch)
Element types, caregiver: h1 h2 text day row quote field alert btn btn2
Status: built = exists in the app today, only the look changes. gap = drawn because the brief asks for it,
        but the product cannot do it yet.
"""
S = []
def add(id, name, status, purpose, els, primary, secondary, motion, ref, a11y, tint="", note=""):
    S.append(dict(id=id, name=name, status=status, purpose=purpose, els=els, primary=primary, secondary=secondary,
                  motion=motion, ref=ref, a11y=a11y, tint=tint, note=note))
NONE = "None. The screen appears at once."
FADE = "The ring and words fade in together over 300 ms. Nothing slides."

add("P1", "Onboarding: consent", "gap", "Ask Rahman, in his own words, whether Sarah may see what he says.",
    [("sp",), ("ring", "two"), ("h", "Sarah would like to help you remember your day."),
     ("p", "When you tell me something, she can see it too."), ("sp",), ("btn", "That's fine"), ("btn2", "Ask Sarah first")],
    "That's fine", "Ask Sarah first", NONE, "Apple Health, Health Sharing", "Read aloud on arrival. Neither choice is preselected.",
    note="Today consent is only a caregiver checkbox in Memory Lens. Nothing asks the person.")
add("P2", "Onboarding: how to speak", "gap", "Teach the one gesture the product needs.",
    [("sp",), ("h", "Tap the circle and talk to me."), ("ring", "idle"), ("p", "You could say, “I had my lunch.”"), ("sp",),
     ("btn2", "Hear this again")],
    "The ring", "Hear this again", NONE, "Numo, voice entry", "The ring is labelled “Talk to me”. The example is read aloud.")
add("P3", "Home", "built", "Say what is next, and be ready to listen.",
    [("kick", "Saturday, 26 December, 2:50 PM"), ("h", "Good afternoon."), ("p", "Next is Asr prayer, at 4:20."), ("sp",),
     ("ring", "idle"), ("kind", "Tap and talk to me"), ("sp",), ("btn2", "My people"), ("btn2", "I need help")],
    "The ring", "My people, I need help", NONE, "Opal, Breathe In",
    "Reading order: date, greeting, next, ring, help. Help keeps the same place on every visit.",
    note="The one screen with more than one door. Help must always be reachable, so it stays, without red.")
add("P4", "Listening", "built", "Show that he is being heard, and that there is no hurry.",
    [("sp",), ("h", "I'm listening."), ("ring", "listen"), ("kind", "Take your time."), ("sp",), ("btn", "I've finished")],
    "I've finished", "None", "The outer ring breathes, 1.2 s a cycle. Still when reduced motion is on.",
    "Google, Listening", "Announces “I'm listening” once. Tapping the ring also finishes.")
add("P5", "Statement captured", "built", "Repeat his words back before anything is written down.",
    [("sp",), ("kick", "I heard"), ("h", "“I had my lunch.”"), ("p", "Shall I write down that you've had lunch?"), ("sp",),
     ("btn", "Yes, please"), ("btn2", "I'm not sure")],
    "Yes, please", "I'm not sure", FADE, "BitePal, one question", "The question is spoken after the quote.",
    note="The question exists today. Showing the exact words he said is a small copy change.")
add("P6", "Camera: who is with me?", "built", "Help him point the camera at one face.",
    [("h", "Who is with me?"), ("cam", "ready"), ("kind", "Ask them to look this way."), ("sp",), ("btn", "Look now"), ("btn2", "Go back")],
    "Look now", "Go back", "The four corners change to a full frame in 200 ms once a photo is taken.", "Noom, face frame",
    "Corners are decoration and hidden from screen readers. The line below them is read.",
    note="The brief describes a pillbox photo. Memory Buddy's camera recognises family, so the frame is drawn for a face.")
add("P7", "Looking", "built", "Hold a quiet moment while the record is read.",
    [("sp",), ("ring", "look"), ("h", "Let me look."), ("kind", "This takes a moment."), ("sp",)],
    "None. It moves on by itself", "None", "None. Shown only as long as the check really takes.", "Finch, Inhale",
    "Announces “Let me look” once. After 10 seconds it says “I couldn't look just now. Let's try again together.” It never claims nothing is written down unless it really looked.")
add("P8", "Answer: confirmed", "built", "Give back what he already told us.",
    [("sp",), ("ring", "yes"), ("kick", "Your morning medicine"), ("h", "Yes. You told me at 8:10 this morning."),
     ("kind", "It's written down for you."), ("sp",), ("btn", "Thank you")],
    "Thank you", "None", FADE, "Acorns, done", "Spoken: “Yes. You told me at 8:10 this morning.” Focus lands on the headline.", tint="yes",
    note="Says “you told me”, never “you took it”. The app has his word, not proof.")
add("P9", "Answer: not written down", "built", "Tell him the truth, and give him one easy next step.",
    [("sp",), ("ring", "open"), ("kick", "Your afternoon medicine"), ("h", "I don't have that written down."),
     ("p", "Let's ask Sarah before you take any."), ("sp",), ("btn", "Ask Sarah"), ("btn2", "Go back")],
    "Ask Sarah", "Go back", FADE, "Opal, Breathe In", "Spoken in full. The ring is described as “not written down”.", tint="open",
    note="THE FEATURE. This is the one screenshot.")
add("P10", "Answer: Sarah has been asked", "built", "Let him stop carrying the question.",
    [("sp",), ("ring", "two"), ("h", "I've asked Sarah."), ("p", "Please wait for her before you take any."),
     ("kind", "You're not on your own with this."), ("sp",), ("btn", "All right"), ("btn2", "Call Sarah")],
    "All right", "Call Sarah", "P9 crossfades to P10 over 300 ms. One ring becomes two.", "Apple Health, Health Sharing",
    "Announced politely. “Call Sarah” is a phone link.", tint="two",
    note="Only shown when the message really went out (notify() returned True). Otherwise P10b.")
add("P10b", "Sarah could not be reached", "built", "Stay honest when the message did not go out.",
    [("sp",), ("ring", "open"), ("h", "I couldn't reach Sarah just now."), ("p", "Let's call her instead."), ("sp",),
     ("btn", "Call Sarah"), ("btn2", "Go back")],
    "Call Sarah", "Go back", FADE, "Oura, quiet retry", "“Call Sarah” is a phone link, shown when CARETAKER_PHONE is set.", tint="open")
add("P11", "Sharing is paused", "gap", "Leave him in charge of who sees his day.",
    [("sp",), ("ring", "pause"), ("h", "Sharing is paused."), ("p", "Sarah won't see what you tell me."),
     ("kind", "If you ask for help, I'll still tell her."), ("sp",), ("btn", "Start sharing again"), ("btn2", "Keep it paused")],
    "Start sharing again", "Keep it paused", NONE, "Apple Health, Health Sharing", "Paused is said in words and drawn as two bars.",
    note="Pausing does not exist in the product yet.")
add("P12", "The photo wasn't clear", "built", "Try again without blame.",
    [("h", "I couldn't see a face clearly."), ("cam", "unclear"), ("p", "Let's try again together."), ("sp",),
     ("btn", "Take another photo"), ("btn2", "Go back")],
    "Take another photo", "Go back", FADE, "Oura, quiet retry", "Spoken once. Focus lands on “Take another photo”.")
add("P13", "Reminder", "built", "Say what it is time for, and ask one question.",
    [("sp",), ("ring", "now"), ("h", "It's time for your afternoon medicine."), ("p", "Have you taken it already?"), ("sp",),
     ("btn", "Yes, I have"), ("btn2", "I'm not sure")],
    "Yes, I have", "I'm not sure (goes to P9)", FADE, "Finch, one task", "Spoken once when it is due. No pill picture.")
add("P14", "I need help", "built", "Tell him help has been told, and how to reach her now.",
    [("sp",), ("ring", "two"), ("h", "I've told Sarah you need help."), ("p", "If you can't wait, call her now."), ("sp",),
     ("btn", "Call Sarah"), ("btn2", "Go back")],
    "Call Sarah", "Go back", FADE, "inDrive, one big call button", "Announced at once. If not sent, P10b is shown.", tint="two")
add("P15", "My people", "built", "One face he loves at a time.",
    [("photo", "daughter"), ("h", "Sarah"), ("p", "Your daughter. She visits on Fridays, and you drink tea together."), ("sp",),
     ("btn", "Hear her voice"), ("btn2", "Next person")],
    "Hear her voice", "Next person", NONE, "GroupMe, one person", "Photo is described as “Sarah, your daughter”.",
    note="Today this is a grid of four cards with tabs.")
add("P16", "Practice", "built", "A gentle way to spend time with familiar names.",
    [("photo", "daughter"), ("h", "Who is this?"), ("btn2", "Ayesha"), ("btn2", "Sarah"), ("btn2", "Help me remember")],
    "Choose a name", "Help me remember", "None. The reply “This is Sarah, your daughter” appears at once.", "GroupMe, one person",
    "The photo is described as “someone in your family” until he answers.",
    note="Two names, not three, so the photo and every choice fit on one screen.")

add("C1", "Open the caregiver side", "built", "Let Sarah in, and tell her at once if alerts are not working.",
    [("h1", "Your father's day, in one place"), ("text", "Enter the PIN you chose when you set this up."), ("alert", "Alerts aren't reaching this phone yet", "Set them up before you rely on them."),
     ("field", "PIN", "••••"), ("btn", "Open")],
    "Open", "None", NONE, "Pi, reminders", "PIN field has a visible label. The alert is read first.",
    note="Pairing does not exist. A PIN does, so this draws the PIN.")
add("C2", "Glance", "built", "Answer “is he all right?” before she has put her bag down.",
    [("h1", "Nothing needs you right now."), ("text", "Your father last spoke to me at 1:12 PM."),
     ("day", ["yes", "yes", "yes", "later", "later"]), ("h2", "What he told me"), ("row", "yes", "Lunch", "Told me at 1:12 PM", ""),
     ("row", "yes", "Morning medicine", "Told me at 8:10 AM", ""), ("row", "yes", "Breakfast", "Told me at 7:45 AM", ""),
     ("btn2", "See the whole day")],
    "See the whole day", "Open a row", NONE, "Apple Health, Medications",
    "The headline is the first thing read. Each ring in the day strip has a spoken label.",
    note="Says “nothing needs you”, not “he is fine”. The app cannot know he is fine.")
add("C3", "One moment, with its evidence", "built", "Show why the app said what it said.",
    [("h1", "Afternoon medicine"), ("text", "Due at 2:45 PM"), ("quote", "“Did I take my afternoon medicine?”", "He asked at 2:50 PM"),
     ("row", "open", "I said it isn't written down", "2:50 PM", ""), ("row", "two", "I asked you", "2:50 PM", ""),
     ("text", "This shows what he said. It can't show whether he took it."), ("btn", "Mark as seen")],
    "Mark as seen", "None", NONE, "Asana, inbox", "Read in time order: his words, the reply, the message.",
    note="“Mark as seen” and storing his exact words do not exist yet. The times and messages do. There is no photo evidence.")
add("C4", "Answer trail", "built", "The day in order, in his words.",
    [("h1", "Today, in order"), ("row", "two", "Asked about afternoon medicine", "2:50 PM", "Needs you"), ("row", "yes", "Lunch", "Told me at 1:12 PM", ""),
     ("row", "open", "Looked for his glasses", "11:30 AM", ""), ("row", "yes", "Morning medicine", "Told me at 8:10 AM", ""),
     ("row", "yes", "Breakfast", "Told me at 7:45 AM", ""), ("btn2", "Back to today")],
    "Open a row", "Back to today", NONE, "ClickUp, dated list", "A list, newest first. Ring meaning is spoken before the title.")
add("C5", "Needs you", "built", "Put the one thing that matters above everything else.",
    [("h1", "One thing needs you."), ("alert", "He isn't sure about his afternoon medicine", "Asked at 2:50 PM. He is waiting for you before he takes any."),
     ("btn", "See what he said"), ("h2", "Already seen"), ("row", "open", "Looked for his glasses", "11:30 AM", ""),
     ("btn2", "Back to today")],
    "See what he said", "Back to today", NONE, "Aboard, notifications", "The amber card has a flag shape and the words “Needs you”.")
add("C6", "His people", "built", "Keep the faces and voices he sees up to date.",
    [("h1", "His people"), ("row", "photo", "Sarah", "Daughter. Recognised on 26 December", ""), ("row", "photo2", "Ahmed", "Son. Still practising", ""),
     ("text", "Practice notes are only for you. He never sees them."), ("btn", "Add a person")],
    "Add a person", "Open a person", NONE, "Amazon, family members", "Each row reads name, relation, then practice.",
    note="The brief asks for a trust estimate. None exists, and a score on a person breaks P1, so it is left out.")
add("C7", "This week", "gap", "Show a pattern worth a kind conversation, not a grade.",
    [("h1", "This week"), ("text", "Medicine, as he told me"), ("day", ["yes", "yes", "open", "yes", "yes", "open", "later"]),
     ("h2", "He asked most about"), ("row", "open", "Afternoon medicine", "On 2 days", ""), ("row", "open", "His glasses", "On 3 days", ""),
     ("btn2", "Back to today")],
    "Back to today", "None", NONE, "Apple Health, Medications", "The strip is also given as a sentence: “told me on 4 of 6 days”.",
    note="The product sends a daily summary at 9 PM. A weekly one does not exist.")
add("C8", "Schedule and sharing", "built", "Change his day and see what is shared.",
    [("h1", "Schedule and sharing"), ("row", "yes", "Alerts to this phone", "Working", ""), ("h2", "Every day"),
     ("row", "none", "Morning medicine", "8:00 AM", ""), ("row", "none", "Lunch", "1:00 PM", ""), ("row", "none", "Afternoon medicine", "2:45 PM", ""),
     ("btn", "Add to his day"), ("btn2", "Pause sharing")],
    "Add to his day", "Pause sharing", NONE, "GoodRx, daily reminders", "Remove sits inside a task, never beside another remove.",
    note="Pause sharing is a gap, see P11.")

# Memory Buddy design system

Made by `design/build.py` from `screens.py` and this template, so wireframes, copy, tokens and mock-ups always agree. Open `index.html` to see every screen. Run `node design/check.js` to measure it.

**Status:** this is a design. The app does not look like this yet.

## Stage 0. The project

| Field | Answer |
|---|---|
| Project | Memory Buddy, with Memory Lens |
| In one line | A voice companion that helps a person with early dementia know what they have done today, what is next and who is beside them |
| **The feature that must shine** | **It never guesses.** Asked "Did I take my medicine?", it answers only from what he told it. If nothing is written down it says so, and asks his daughter |
| Primary user | Rahman, 74, retired engineer, early dementia. Proud, private, tired by late afternoon. Can tap and talk. Loses the thread if a screen asks two things |
| Secondary user | Sarah, 41, his daughter, a teacher. Checks her phone for ten seconds between lessons |
| Core claim | You will always get a true answer, even when the true answer is "that isn't written down" |
| Emotional target | **Dignified** and **not alone** |

Rahman and Sarah are made up, using the names of the app's sample profiles. I filled these fields from the code. Correct any that are off, because everything below follows from them.

### Where the brief and the product disagree

| Brief | What I did |
|---|---|
| Pillbox photo and photo evidence | The product has neither. Its camera recognises faces. P6 and P12 are drawn for faces, and C3 shows words and times as evidence |
| Pairing, pause sharing, weekly summary, mark as seen | Not in the product. C1 draws the PIN that exists. The rest are drawn and marked GAP or noted |
| Trust estimate on the person's profile | Left out. It does not exist, and scoring a person breaks P1 |
| Amber rings on the person's screens (components 3 and 10), but amber only for caregivers (3.2) | The second rule wins, or amber has two meanings. An unclear photo or voice uses the open ring: "I don't have that" |
| Nothing longer than 400 ms, but a 1.2 s listening pulse | The pulse is the single exception |
| Hold the checking screen 2 to 3 seconds | Shown only as long as the check takes. Pretending to think is a small lie in a product about honesty |
| "If it reads in black and white, remove the color" and "survive grayscale" | Shape carries the meaning. Color stays because it lets a returning user know the answer before reading |
| One action per screen, with Help always there | Home has a ring and two quiet buttons. It is the only exception besides Practice, which needs its choices |

## Stage 2. Mobbin research

### 2.1 Queries

Twelve were run. The last three are for the next round.

| Query | Covers | Expect | Steal | Reject |
|---|---|---|---|---|
| health app onboarding asking one question with large text | Onboarding, accessibility | One question a page | Question first, answers under it | Progress bars, long lists |
| voice assistant screen with large microphone button | Voice, onboarding | A big round mic | State said in words: "Listening" | Red mic, settings icons |
| meditation app breathing exercise screen with a single circle | Calm, voice | One circle, one line | Shape in the centre, one phrase below | Photos, gradients |
| camera screen with face positioning frame and guidance text | Camera | Corners and a hint | Four corners, one sentence | Red banners |
| gentle message screen when the app could not understand | Uncertainty, trust | Short line and retry | Two short lines, one button | Sad faces, "went wrong" |
| full screen confirmation that a task is done | Confirmation, calm | A tick in a circle | Tick, line, one button | "All done!" and confetti |
| health sharing summary of a family member | Trust, caregiver | Who sees what | Plain promise of control | Dense legal lists |
| caregiver dashboard with daily tasks and recent alerts | Caregiver, density | Cards and a feed | Newest first, time under title | Sidebars, many widgets |
| medication reminder app today schedule | Health decisions | A day list | Time, name, one action | Pill photos |
| single reminder asking to mark as taken or skipped | Health decisions, confirmation | Two or three choices | One task in focus | "Missed" with an X |
| emergency SOS help with call button | Trust, camera-free help | A call button | Full-width call at the bottom | Red |
| family members with large profile photos | Caregiver, accessibility | Avatars in rows | One large face | Small grids |
| *next:* accessibility settings with text size preview | Accessibility | Slider and sample | Live sample text | Buried settings |
| *next:* pause sharing location with a contact | Trust | A clear off state | Naming who can see | Guilt wording |
| *next:* sleep app wind-down screen | Calm | Low contrast night look | Few words | Contrast under 7:1 |

### 2.2 Reference board

| Ref | Why | Borrow | Do not |
|---|---|---|---|
| [Opal, Breathe In](https://mobbin.com/screens/b7a85dff-8e86-4211-9dec-73f5bf2ac492) | One ring and two words can be a whole screen | Ring in the centre, headline under it | The photo behind it |
| [Finch, Inhale](https://mobbin.com/screens/170f6c9c-3e74-4f2f-b29c-58290c4002d7) | Flat color can hold calm | Whole screen in one tint | Progress bar |
| [Google, Listening](https://mobbin.com/screens/b1ede01b-db3f-432e-8df6-2c659f1e96eb) | The state is said, not only drawn | "Listening" as headline | Three controls below |
| [Numo, voice entry](https://mobbin.com/screens/ddaea3b8-2101-403f-83ce-70453789ed4f) | A mic can be the biggest thing | Size, hint beside it | Hold to speak, hard for unsteady hands |
| [Noom, face frame](https://mobbin.com/screens/af0cc09d-ef8a-4220-b387-12ba8215015a) | Corners guide without a rule book | Four corners, one line | Small white text on black |
| [Acorns, done](https://mobbin.com/screens/248f8366-2a56-4560-80f9-2ba121cd2732) | A finished state with one button | Order: mark, line, detail, button | The same green on mark and button |
| [Oura, quiet retry](https://mobbin.com/screens/9dbf6e35-9643-449f-9d0f-c89cc6248a49) | Trouble can be quiet | Two short lines, one button | "Can't load": it talks about the machine |
| [Apple Health, Health Sharing](https://mobbin.com/screens/290f7ae3-8d10-4e07-94a5-69ea92384e15) | Two figures say "together". Promises control | The pair idea, "you can stop" | Three grey paragraphs |
| [Apple Health, Medications](https://mobbin.com/screens/19cc770b-a386-48a5-9d6b-7a46a8c98685) | A row of circles is a week | The day strip | Partly filled circles |
| [Aboard, notifications](https://mobbin.com/screens/cb9fecf9-7bac-4677-9510-0125393cce8a) | Time under each line | Row structure | Five things at once |

Smaller debts: BitePal (one question), inDrive (call button), GroupMe (one person), Pi, Asana, ClickUp, GoodRx and Amazon (caregiver lists).

### 2.3 The three it is built from

1. **Opal** contributes the layout: a ring, a sentence, silence around them.
2. **Google Listening** contributes the state pattern: the headline says what is happening.
3. **Apple Health Sharing** contributes trust: two linked figures, and control stays with the person who shares.

## Stage 3. Color

### 3.1 and 3.2 Six colors, one meaning each

| Token | Light | Dark | Its only meaning |
|---|---|---|---|
| `--primary` | `#4a2545` | `#e3bfdd` | You can press this |
| `--live` | `#872c70` | `#efa9d8` | Happening right now: listening, or a task that is due |
| `--yes` | `#36551a` | `#b9d99a` | Written down: he told me |
| `--open` | `#3a4a82` | `#b9c6f3` | Not written down |
| `--two` | `#0e5561` | `#93d3de` | Sarah has been asked or told |
| `--attention` | `#f2b33d` | `#f2b33d` | Needs Sarah (caregiver screens only) |

- **primary, aubergine.** Identity and every button. Not green, because green must be free to mean "written down". Not blue, because blue means "not written down".
- **live, orchid (secondary).** Only the listening ring and a task that is due.
- **yes, neem-leaf green (CONFIRMED).** Leaned toward olive so it cannot be mistaken for the teal of "asked". Only for something he told the app. Never for buttons, success messages or "he is fine".
- **open, dusk blue (DECLINED).** The color after sunset, quiet and not a caution. Amber here would say he did something bad.
- **two, river teal (ESCALATED).** Cool and steady. Only after a message to Sarah really went out.
- **attention, marigold.** Sarah's screens only. Always with a flag or the words "Needs you".

**Forbidden:** any hue from 345 to 15 degrees with real saturation, including `#b3261e`, `#c0392b`, `#a33835`, `#e53935` and `#ff3b30`. The first three are in the app today. Rahman should never be alarmed by his own day. `build.py` stops if a token enters that range.

### 3.3 The feature color: Dusk

| Part | Value |
|---|---|
| Primary | `#3a4a82`, the open ring |
| Accent | `#4a2545`, the one button |
| Field | `#e2e7f6`, the entire screen |
| Glow | None. A glow would suggest something is loading |
| Appears on | P9, and P10b in the same family |
| Feels different because | Every resting screen is peach. This one turns fully to dusk, and holds the largest ring in the product |

### 3.4 Two modes

| Role | Person, light / dark | Caregiver, light / dark |
|---|---|---|
| bg | `#fff4e8` / `#211820` | `#f1f4f8` / `#111820` |
| card | `#fffcf8` / `#2e2430` | `#ffffff` / `#1b2530` |
| line | `#e8d5c1` / `#54424f` | `#ccd5e0` / `#3a4757` |
| ink | `#2e1f2b` / `#fbefe4` | `#17212e` / `#eef3f8` |
| soft | `#544350` / `#dccbd3` | `#414d5e` / `#c3cedb` |

**The hue shift:** Rahman's neutrals are peach, Sarah's are slate. `soft` is secondary and muted text; nothing is lighter than that.

### 3.5 Measured contrast

Lowest pair: 7.4:1 in light, 8.6:1 in dark. The build stops below 7.

| Pair | Light | Dark |
|---|---|---|
| Person ink text on bg | 14.4 | 15.3 |
| Person ink text on card | 15.2 | 13.2 |
| Person soft text on bg | 8.4 | 11.1 |
| Person soft text on card | 8.9 | 9.6 |
| Caregiver ink text on bg | 14.7 | 16.0 |
| Caregiver ink text on card | 16.2 | 13.9 |
| Caregiver soft text on bg | 7.8 | 11.2 |
| Caregiver soft text on card | 8.6 | 9.7 |
| Person ink text on yes tint | 13.1 | 12.0 |
| Person soft text on yes tint | 7.7 | 8.8 |
| Person ink text on open tint | 12.6 | 12.6 |
| Person soft text on open tint | 7.4 | 9.2 |
| Person ink text on two tint | 12.8 | 11.8 |
| Person soft text on two tint | 7.5 | 8.6 |
| Button text on primary | 12.5 | 10.5 |
| Primary text on person card | 12.5 | 9.0 |
| Primary text on caregiver card | 12.8 | 9.4 |
| Dark text on attention | 8.7 | 8.7 |

## Stage 4. Type

| | Rahman | Sarah |
|---|---|---|
| Family | Hind Siliguri | Anek Bangla |
| Why | Open, hand-shaped letters at large sizes, and Bangla from the same hand | Narrower letters fit a longer line without going under 14px |
| Sizes (px) | headline 36, button 26, body 24, small label and kindness line 22 | h1 28, h2 20, body 16, caption 15, micro 14 |
| Line height | headline 1.25, body and kindness 1.6, button 1.25 | h1 1.2, body 1.5 |
| Weights | 400, 600 | 400, 600, 700 |
| Letter spacing | -0.01em on headlines, 0 elsewhere | 0 |
| Line length | 18 to 30 characters | 30 to 45 characters |
| Density | one question | up to 6 rows before scrolling |

**Bangla.** Both families include it, so nothing falls back mid-sentence. Person: `"Hind Siliguri", system-ui, sans-serif`. Caregiver: `"Anek Bangla", system-ui, sans-serif`. For Bangla text add `lang="bn"`, 2pt (about 3px) and 0.1 line height: `:lang(bn){font-size:1.12em;line-height:1.7}`. Banglish uses the Latin sizes.

## Stage 5. Layout

- **Scale:** 4, 8, 12, 16, 24, 32, 48, 64, 96.
- **Defaults:** screen edge 24 (person) and 16 (caregiver). Card padding 12 by 16. Gap between elements 16 and 12. Section gap 24. Button padding 12 by 20.
- **Targets:** person 72px, caregiver 48px. Gaps 16 and 12. A remove action is never beside another.
- **Person:** full width, content up to 390px. The eye lands on the ring, then the sentence. The action is **full width at the bottom**: closest to the thumb, and in the same place every time, so hands learn it. The answer is in the centre. The kindness line sits right under it, never bold.
- **Caregiver:** one column on a phone, two on desktop. Each row reads status, what, when. One main action per screen. The glance sentence is always first.

| Width | Rahman | Sarah |
|---|---|---|
| Phone | One thing, full screen | One column, 16px edges |
| Tablet, from 700px | Same column, centred, 480px at most, ring grows by a quarter | Two columns: what needs her, then the day |
| Desktop, from 1100px | Same as tablet. Never spread out | Needs you and glance on the left at 400px, trail on the right, 1100px at most |

## Stage 6. Components

| Component | Spec |
|---|---|
| **1. Primary button** | Full width, at least 72px. `primary` fill, 26px at 600. Radius 24. A 2px lower edge. Pressed: scale 0.98 in 100 ms, edge gone. Disabled: do not show it |
| **2. Secondary button** | Same size. Card fill, 2px `primary` outline, `primary` text, no edge |
| **3. Voice ring** | 176px `primary` disc with a mic in the centre of Home. Listening: 132px `live` ring whose outer line fades from 35% to 100% and back, 1.2 s each way. Not heard: the open ring and "I didn't catch that. Let's try again." Label: "Talk to me" |
| **4. Answer card** | See below |
| **5. Camera frame** | Four corners, 54px long, 6px thick, warm white, full opacity. One line under the picture at 22px. Photo taken: corners join into a full frame in 200 ms. Unclear: the picture softens and the words change. "Take another photo" is the primary button |
| **6. Evidence view** | Stacked in time order, because Sarah asks "what happened, then what?". His words at 20px in quotes, then what the app said, then what it sent. Clock times ("2:50 PM"), never "2 min ago", so a screenshot stays true. No photo exists |
| **7. Caregiver row** | At least 64px, whole row tappable. Ring 34px, title 16px at 600, time 15px. Attention adds the words "Needs you" |
| **8. Onboarding** | One sentence, one ring, two buttons, read aloud. Consent names Sarah, never "a caregiver" or "data". Pause: P11 |
| **9. Empty day** | Rahman sees P3 with "Nothing is planned just now. I'm here if you want to talk." Sarah sees "Your father hasn't told me anything yet today." and "Add to his day" |
| **10. Unclear** | "I couldn't see a face clearly." "Let's try again together." One retry button. No amber, no X |

### Answer card, in full

- **Size:** the entire screen. It is never a toast or a pop-up.
- **One state at a time:** `yes`, `open` or `two`, as a full-screen tint with one ring.
- **Ring:** full and linked 176px. **Open 208px, the largest object in the product.**
- **Order:** ring, what he asked about (22px, soft), answer (36px at 600), what to do (24px), kindness line (22px, soft), action.
- **The open ring has its gap at the top, centred, and never moves.** An off-centre gap looks like a loading spinner and would tell him to wait.
- **Appear:** fade in over 300 ms. `open` to `two` is a crossfade.
- **Screen reader:** focus moves to the answer. The ring reads "Not written down", "Written down" or "Sarah has been asked".
- **Voice:** spoken once. Tapping the ring says it again.

## Stage 7. Motion

| What | Value |
|---|---|
| Default | 250 ms, `cubic-bezier(.2,.8,.2,1)` |
| Answer | 300 ms fade |
| Listening ring | 1200 ms each way, opacity only |
| Photo taken | 200 ms, corners join, no white flash |
| Between his screens | None. Instant |

Never: bounce, shake, confetti, parallax, auto-play video, or anything that moves beside the answer.

## Stage 8. Accessibility as design

| Decision | If it breaks | Fallback |
|---|---|---|
| 7:1 contrast everywhere | He cannot read it in evening light | The build stops |
| Focus outline 4px, offset 4px | Switch and keyboard users are lost | Browser outline stays on |
| Labels say the purpose: "Talk to me" | He hears "button" | Visible text is the label |
| Reading order equals visual order | The action is read before the answer | One column, no reordering |
| 200% text | Words are cut | Screens grow and scroll. Headlines stop growing at 15.5% of screen width so no word breaks |
| Reduced motion | The pulse unsettles him | Still ring, same words |
| 72px and 48px targets | A tremor hits the neighbour | 16px gaps |
| One way forward from every dead end | He is stuck | "Go back" always leads Home |
| Shape as well as color | Color-blind users guess | Full, open and linked rings, always with words |

## Stage 9. Screens

`(#)` full ring, `( )` open ring, `(()` linked rings, `:.:` later, `|>` flag, `[=== ===]` primary button.

### Person

### SCREEN P1: Onboarding: consent

- **USER:** person
- **STATUS:** GAP. The product cannot do this yet. Do not build the screen before the feature.
- **PURPOSE:** Ask Rahman, in his own words, whether Sarah may see what he says.
- **LAYOUT:** One centred column, 24px from the edges. Ring and answer in the middle, actions full width at the bottom.
- **COLOR:** peach surface; two (Sarah asked); primary on buttons
- **TYPE:** headline 36; body 24; button 26
- **COMPONENTS USED:** Ring, Primary button, Secondary button
- **PRIMARY ACTION:** That's fine
- **SECONDARY ACTION:** Ask Sarah first
- **MOTION:** None. The screen appears at once.
- **COPY:** Sarah would like to help you remember your day. / When you tell me something, she can see it too. / That's fine / Ask Sarah first
- **MOBBIN REFERENCE:** Apple Health, Health Sharing
- **ACCESSIBILITY NOTES:** Read aloud on arrival. Neither choice is preselected.
- **NOTE:** Today consent is only a caregiver checkbox in Memory Lens. Nothing asks the person.

```text
+----------------------------------------+
|                                        |
|                                        |
|                                        |
|                                        |
|               .---.---.                |
|              (   ( )   )               |
|               '---'---'                |
|      Sarah would like to help you      |
|           remember your day.           |
|    When you tell me something, she     |
|            can see it too.             |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===        That's fine         ===]  |
|  [         Ask Sarah first          ]  |
+----------------------------------------+
```

### SCREEN P2: Onboarding: how to speak

- **USER:** person
- **STATUS:** GAP. The product cannot do this yet. Do not build the screen before the feature.
- **PURPOSE:** Teach the one gesture the product needs.
- **LAYOUT:** One centred column, 24px from the edges. Ring and answer in the middle, actions full width at the bottom.
- **COLOR:** peach surface; primary (press here); primary on buttons
- **TYPE:** headline 36; body 24; button 26
- **COMPONENTS USED:** Ring, Secondary button
- **PRIMARY ACTION:** The ring
- **SECONDARY ACTION:** Hear this again
- **MOTION:** None. The screen appears at once.
- **COPY:** Tap the circle and talk to me. / You could say, “I had my lunch.” / Hear this again
- **MOBBIN REFERENCE:** Numo, voice entry
- **ACCESSIBILITY NOTES:** The ring is labelled “Talk to me”. The example is read aloud.

```text
+----------------------------------------+
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|     Tap the circle and talk to me.     |
|                .-----.                 |
|               /  mic  \                |
|               \       /                |
|                '-----'                 |
|    You could say, “I had my lunch.”    |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|  [         Hear this again          ]  |
+----------------------------------------+
```

### SCREEN P3: Home

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Say what is next, and be ready to listen.
- **LAYOUT:** One centred column, 24px from the edges. Ring and answer in the middle, actions full width at the bottom.
- **COLOR:** peach surface; primary (press here); primary on buttons
- **TYPE:** small label 22; headline 36; body 24; kindness 22; button 26
- **COMPONENTS USED:** Ring, Secondary button
- **PRIMARY ACTION:** The ring
- **SECONDARY ACTION:** My people, I need help
- **MOTION:** None. The screen appears at once.
- **COPY:** Saturday, 26 December, 2:50 PM / Good afternoon. / Next is Asr prayer, at 4:20. / Tap and talk to me / My people / I need help
- **MOBBIN REFERENCE:** Opal, Breathe In
- **ACCESSIBILITY NOTES:** Reading order: date, greeting, next, ring, help. Help keeps the same place on every visit.
- **NOTE:** The one screen with more than one door. Help must always be reachable, so it stays, without red.

```text
+----------------------------------------+
|     Saturday, 26 December, 2:50 PM     |
|            Good afternoon.             |
|      Next is Asr prayer, at 4:20.      |
|                                        |
|                                        |
|                                        |
|                                        |
|                .-----.                 |
|               /  mic  \                |
|               \       /                |
|                '-----'                 |
|           Tap and talk to me           |
|                                        |
|                                        |
|                                        |
|                                        |
|  [            My people             ]  |
|  [           I need help            ]  |
+----------------------------------------+
```

### SCREEN P4: Listening

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Show that he is being heard, and that there is no hurry.
- **LAYOUT:** One centred column, 24px from the edges. Ring and answer in the middle, actions full width at the bottom.
- **COLOR:** peach surface; live (now); primary on buttons
- **TYPE:** headline 36; kindness 22; button 26
- **COMPONENTS USED:** Ring, Primary button
- **PRIMARY ACTION:** I've finished
- **SECONDARY ACTION:** None
- **MOTION:** The outer ring breathes, 1.2 s a cycle. Still when reduced motion is on.
- **COPY:** I'm listening. / Take your time. / I've finished
- **MOBBIN REFERENCE:** Google, Listening
- **ACCESSIBILITY NOTES:** Announces “I'm listening” once. Tapping the ring also finishes.

```text
+----------------------------------------+
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|             I'm listening.             |
|               ( .---. )                |
|              ( ( ||| ) )               |
|               ( '---' )                |
|            Take your time.             |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===       I've finished        ===]  |
+----------------------------------------+
```

### SCREEN P5: Statement captured

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Repeat his words back before anything is written down.
- **LAYOUT:** One centred column, 24px from the edges. Picture above the words, actions full width at the bottom.
- **COLOR:** peach surface; primary on buttons
- **TYPE:** small label 22; headline 36; body 24; button 26
- **COMPONENTS USED:** Primary button, Secondary button
- **PRIMARY ACTION:** Yes, please
- **SECONDARY ACTION:** I'm not sure
- **MOTION:** The ring and words fade in together over 300 ms. Nothing slides.
- **COPY:** I heard / “I had my lunch.” / Shall I write down that you've had lunch? / Yes, please / I'm not sure
- **MOBBIN REFERENCE:** BitePal, one question
- **ACCESSIBILITY NOTES:** The question is spoken after the quote.
- **NOTE:** The question exists today. Showing the exact words he said is a small copy change.

```text
+----------------------------------------+
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                I heard                 |
|           “I had my lunch.”            |
|   Shall I write down that you've had   |
|                 lunch?                 |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===        Yes, please         ===]  |
|  [           I'm not sure           ]  |
+----------------------------------------+
```

### SCREEN P6: Camera: who is with me?

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Help him point the camera at one face.
- **LAYOUT:** One centred column, 24px from the edges. Picture above the words, actions full width at the bottom.
- **COLOR:** peach surface; primary on buttons
- **TYPE:** headline 36; kindness 22; button 26
- **COMPONENTS USED:** Primary button, Secondary button, Camera overlay
- **PRIMARY ACTION:** Look now
- **SECONDARY ACTION:** Go back
- **MOTION:** The four corners change to a full frame in 200 ms once a photo is taken.
- **COPY:** Who is with me? / Ask them to look this way. / Look now / Go back
- **MOBBIN REFERENCE:** Noom, face frame
- **ACCESSIBILITY NOTES:** Corners are decoration and hidden from screen readers. The line below them is read.
- **NOTE:** The brief describes a pillbox photo. Memory Buddy's camera recognises family, so the frame is drawn for a face.

```text
+----------------------------------------+
|            Who is with me?             |
|             __          __             |
|            |              |            |
|             one face here              |
|            |__          __|            |
|       Ask them to look this way.       |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===          Look now          ===]  |
|  [             Go back              ]  |
+----------------------------------------+
```

### SCREEN P7: Looking

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Hold a quiet moment while the record is read.
- **LAYOUT:** One centred column, 24px from the edges. Ring and answer in the middle, actions full width at the bottom.
- **COLOR:** peach surface
- **TYPE:** headline 36; kindness 22
- **COMPONENTS USED:** Ring
- **PRIMARY ACTION:** None. It moves on by itself
- **SECONDARY ACTION:** None
- **MOTION:** None. Shown only as long as the check really takes.
- **COPY:** Let me look. / This takes a moment.
- **MOBBIN REFERENCE:** Finch, Inhale
- **ACCESSIBILITY NOTES:** Announces “Let me look” once. After 10 seconds it says “I couldn't look just now. Let's try again together.” It never claims nothing is written down unless it really looked.

```text
+----------------------------------------+
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                 .---.                  |
|                ( ... )                 |
|                 '---'                  |
|              Let me look.              |
|          This takes a moment.          |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
+----------------------------------------+
```

### SCREEN P8: Answer: confirmed

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Give back what he already told us.
- **LAYOUT:** One centred column, 24px from the edges. Ring and answer in the middle, actions full width at the bottom.
- **COLOR:** whole screen in the yes tint; yes (written down); primary on buttons
- **TYPE:** small label 22; headline 36; kindness 22; button 26
- **COMPONENTS USED:** Answer card, Primary button
- **PRIMARY ACTION:** Thank you
- **SECONDARY ACTION:** None
- **MOTION:** The ring and words fade in together over 300 ms. Nothing slides.
- **COPY:** Your morning medicine / Yes. You told me at 8:10 this morning. / It's written down for you. / Thank you
- **MOBBIN REFERENCE:** Acorns, done
- **ACCESSIBILITY NOTES:** Spoken: “Yes. You told me at 8:10 this morning.” Focus lands on the headline.
- **NOTE:** Says “you told me”, never “you took it”. The app has his word, not proof.

```text
+----------------------------------------+
|                                        |
|                                        |
|                                        |
|                                        |
|                .-----.                 |
|               /#######\                |
|               \## v ##/                |
|                '-----'                 |
|         Your morning medicine          |
|     Yes. You told me at 8:10 this      |
|                morning.                |
|       It's written down for you.       |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===         Thank you          ===]  |
+----------------------------------------+
```

### SCREEN P9: Answer: not written down

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Tell him the truth, and give him one easy next step.
- **LAYOUT:** One centred column, 24px from the edges. Ring and answer in the middle, actions full width at the bottom.
- **COLOR:** whole screen in the open tint; open (not written down); primary on buttons
- **TYPE:** small label 22; headline 36; body 24; button 26
- **COMPONENTS USED:** Answer card, Primary button, Secondary button
- **PRIMARY ACTION:** Ask Sarah
- **SECONDARY ACTION:** Go back
- **MOTION:** The ring and words fade in together over 300 ms. Nothing slides.
- **COPY:** Your afternoon medicine / I don't have that written down. / Let's ask Sarah before you take any. / Ask Sarah / Go back
- **MOBBIN REFERENCE:** Opal, Breathe In
- **ACCESSIBILITY NOTES:** Spoken in full. The ring is described as “not written down”.
- **NOTE:** THE FEATURE. This is the one screenshot.

```text
+----------------------------------------+
|                                        |
|                                        |
|                                        |
|                                        |
|                .     .                 |
|               /       \                |
|               \       /                |
|                '-----'                 |
|        Your afternoon medicine         |
|    I don't have that written down.     |
|    Let's ask Sarah before you take     |
|                  any.                  |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===         Ask Sarah          ===]  |
|  [             Go back              ]  |
+----------------------------------------+
```

### SCREEN P10: Answer: Sarah has been asked

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Let him stop carrying the question.
- **LAYOUT:** One centred column, 24px from the edges. Ring and answer in the middle, actions full width at the bottom.
- **COLOR:** whole screen in the two tint; two (Sarah asked); primary on buttons
- **TYPE:** headline 36; body 24; kindness 22; button 26
- **COMPONENTS USED:** Answer card, Primary button, Secondary button
- **PRIMARY ACTION:** All right
- **SECONDARY ACTION:** Call Sarah
- **MOTION:** P9 crossfades to P10 over 300 ms. One ring becomes two.
- **COPY:** I've asked Sarah. / Please wait for her before you take any. / You're not on your own with this. / All right / Call Sarah
- **MOBBIN REFERENCE:** Apple Health, Health Sharing
- **ACCESSIBILITY NOTES:** Announced politely. “Call Sarah” is a phone link.
- **NOTE:** Only shown when the message really went out (notify() returned True). Otherwise P10b.

```text
+----------------------------------------+
|                                        |
|                                        |
|                                        |
|                                        |
|               .---.---.                |
|              (   ( )   )               |
|               '---'---'                |
|           I've asked Sarah.            |
|     Please wait for her before you     |
|               take any.                |
|   You're not on your own with this.    |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===         All right          ===]  |
|  [            Call Sarah            ]  |
+----------------------------------------+
```

### SCREEN P10b: Sarah could not be reached

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Stay honest when the message did not go out.
- **LAYOUT:** One centred column, 24px from the edges. Ring and answer in the middle, actions full width at the bottom.
- **COLOR:** whole screen in the open tint; open (not written down); primary on buttons
- **TYPE:** headline 36; body 24; button 26
- **COMPONENTS USED:** Answer card, Primary button, Secondary button
- **PRIMARY ACTION:** Call Sarah
- **SECONDARY ACTION:** Go back
- **MOTION:** The ring and words fade in together over 300 ms. Nothing slides.
- **COPY:** I couldn't reach Sarah just now. / Let's call her instead. / Call Sarah / Go back
- **MOBBIN REFERENCE:** Oura, quiet retry
- **ACCESSIBILITY NOTES:** “Call Sarah” is a phone link, shown when CARETAKER_PHONE is set.

```text
+----------------------------------------+
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                .     .                 |
|               /       \                |
|               \       /                |
|                '-----'                 |
|    I couldn't reach Sarah just now.    |
|        Let's call her instead.         |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===         Call Sarah         ===]  |
|  [             Go back              ]  |
+----------------------------------------+
```

### SCREEN P11: Sharing is paused

- **USER:** person
- **STATUS:** GAP. The product cannot do this yet. Do not build the screen before the feature.
- **PURPOSE:** Leave him in charge of who sees his day.
- **LAYOUT:** One centred column, 24px from the edges. Ring and answer in the middle, actions full width at the bottom.
- **COLOR:** peach surface; primary on buttons
- **TYPE:** headline 36; body 24; kindness 22; button 26
- **COMPONENTS USED:** Ring, Primary button, Secondary button
- **PRIMARY ACTION:** Start sharing again
- **SECONDARY ACTION:** Keep it paused
- **MOTION:** None. The screen appears at once.
- **COPY:** Sharing is paused. / Sarah won't see what you tell me. / If you ask for help, I'll still tell her. / Start sharing again / Keep it paused
- **MOBBIN REFERENCE:** Apple Health, Health Sharing
- **ACCESSIBILITY NOTES:** Paused is said in words and drawn as two bars.
- **NOTE:** Pausing does not exist in the product yet.

```text
+----------------------------------------+
|                                        |
|                                        |
|                                        |
|                                        |
|                 .---.                  |
|                ( | | )                 |
|                 '---'                  |
|           Sharing is paused.           |
|   Sarah won't see what you tell me.    |
|    If you ask for help, I'll still     |
|               tell her.                |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===    Start sharing again     ===]  |
|  [          Keep it paused          ]  |
+----------------------------------------+
```

### SCREEN P12: The photo wasn't clear

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Try again without blame.
- **LAYOUT:** One centred column, 24px from the edges. Picture above the words, actions full width at the bottom.
- **COLOR:** peach surface; primary on buttons
- **TYPE:** headline 36; body 24; button 26
- **COMPONENTS USED:** Primary button, Secondary button, Camera overlay
- **PRIMARY ACTION:** Take another photo
- **SECONDARY ACTION:** Go back
- **MOTION:** The ring and words fade in together over 300 ms. Nothing slides.
- **COPY:** I couldn't see a face clearly. / Let's try again together. / Take another photo / Go back
- **MOBBIN REFERENCE:** Oura, quiet retry
- **ACCESSIBILITY NOTES:** Spoken once. Focus lands on “Take another photo”.

```text
+----------------------------------------+
|     I couldn't see a face clearly.     |
|             __          __             |
|            |              |            |
|          soft, blurred photo           |
|            |__          __|            |
|       Let's try again together.        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===     Take another photo     ===]  |
|  [             Go back              ]  |
+----------------------------------------+
```

### SCREEN P13: Reminder

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Say what it is time for, and ask one question.
- **LAYOUT:** One centred column, 24px from the edges. Ring and answer in the middle, actions full width at the bottom.
- **COLOR:** peach surface; live (now); primary on buttons
- **TYPE:** headline 36; body 24; button 26
- **COMPONENTS USED:** Ring, Primary button, Secondary button
- **PRIMARY ACTION:** Yes, I have
- **SECONDARY ACTION:** I'm not sure (goes to P9)
- **MOTION:** The ring and words fade in together over 300 ms. Nothing slides.
- **COPY:** It's time for your afternoon medicine. / Have you taken it already? / Yes, I have / I'm not sure
- **MOBBIN REFERENCE:** Finch, one task
- **ACCESSIBILITY NOTES:** Spoken once when it is due. No pill picture.

```text
+----------------------------------------+
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                 .---.                  |
|                (  o  )                 |
|                 '---'                  |
|      It's time for your afternoon      |
|               medicine.                |
|       Have you taken it already?       |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===        Yes, I have         ===]  |
|  [           I'm not sure           ]  |
+----------------------------------------+
```

### SCREEN P14: I need help

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Tell him help has been told, and how to reach her now.
- **LAYOUT:** One centred column, 24px from the edges. Ring and answer in the middle, actions full width at the bottom.
- **COLOR:** whole screen in the two tint; two (Sarah asked); primary on buttons
- **TYPE:** headline 36; body 24; button 26
- **COMPONENTS USED:** Answer card, Primary button, Secondary button
- **PRIMARY ACTION:** Call Sarah
- **SECONDARY ACTION:** Go back
- **MOTION:** The ring and words fade in together over 300 ms. Nothing slides.
- **COPY:** I've told Sarah you need help. / If you can't wait, call her now. / Call Sarah / Go back
- **MOBBIN REFERENCE:** inDrive, one big call button
- **ACCESSIBILITY NOTES:** Announced at once. If not sent, P10b is shown.

```text
+----------------------------------------+
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|               .---.---.                |
|              (   ( )   )               |
|               '---'---'                |
|     I've told Sarah you need help.     |
|    If you can't wait, call her now.    |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===         Call Sarah         ===]  |
|  [             Go back              ]  |
+----------------------------------------+
```

### SCREEN P15: My people

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** One face he loves at a time.
- **LAYOUT:** One centred column, 24px from the edges. Picture above the words, actions full width at the bottom.
- **COLOR:** peach surface; primary on buttons
- **TYPE:** headline 36; body 24; button 26
- **COMPONENTS USED:** Primary button, Secondary button, Portrait
- **PRIMARY ACTION:** Hear her voice
- **SECONDARY ACTION:** Next person
- **MOTION:** None. The screen appears at once.
- **COPY:** Sarah / Your daughter. She visits on Fridays, and you drink tea together. / Hear her voice / Next person
- **MOBBIN REFERENCE:** GroupMe, one person
- **ACCESSIBILITY NOTES:** Photo is described as “Sarah, your daughter”.
- **NOTE:** Today this is a grid of four cards with tabs.

```text
+----------------------------------------+
|             __          __             |
|            |              |            |
|             photo of Sarah             |
|            |__          __|            |
|                 Sarah                  |
|      Your daughter. She visits on      |
|       Fridays, and you drink tea       |
|               together.                |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
|  [===       Hear her voice       ===]  |
|  [           Next person            ]  |
+----------------------------------------+
```

### SCREEN P16: Practice

- **USER:** person
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** A gentle way to spend time with familiar names.
- **LAYOUT:** One centred column, 24px from the edges. Picture above the words, actions full width at the bottom.
- **COLOR:** peach surface; primary on buttons
- **TYPE:** headline 36; button 26
- **COMPONENTS USED:** Secondary button, Portrait
- **PRIMARY ACTION:** Choose a name
- **SECONDARY ACTION:** Help me remember
- **MOTION:** None. The reply “This is Sarah, your daughter” appears at once.
- **COPY:** Who is this? / Ayesha / Sarah / Help me remember
- **MOBBIN REFERENCE:** GroupMe, one person
- **ACCESSIBILITY NOTES:** The photo is described as “someone in your family” until he answers.
- **NOTE:** Two names, not three, so the photo and every choice fit on one screen.

```text
+----------------------------------------+
|             __          __             |
|            |              |            |
|             photo of Sarah             |
|            |__          __|            |
|              Who is this?              |
|  [              Ayesha              ]  |
|  [              Sarah               ]  |
|  [         Help me remember         ]  |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
+----------------------------------------+
```

### Caregiver

### SCREEN C1: Open the caregiver side

- **USER:** caregiver
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Let Sarah in, and tell her at once if alerts are not working.
- **LAYOUT:** One left-aligned column, 16px from the edges. Headline first, then what needs her, the evidence, then the action.
- **COLOR:** slate surface; attention (needs Sarah); primary on buttons
- **TYPE:** h1 28; body 16; body 16, caption 15; button 26
- **COMPONENTS USED:** Primary button, Needs-you card, Field
- **PRIMARY ACTION:** Open
- **SECONDARY ACTION:** None
- **MOTION:** None. The screen appears at once.
- **COPY:** Your father's day, in one place / Enter the PIN you chose when you set this up. / Alerts aren't reaching this phone yet / Set them up before you rely on them. / PIN / •••• / Open
- **MOBBIN REFERENCE:** Pi, reminders
- **ACCESSIBILITY NOTES:** PIN field has a visible label. The alert is read first.
- **NOTE:** Pairing does not exist. A PIN does, so this draws the PIN.

```text
+----------------------------------------+
|  Your father's day, in one place       |
|  Enter the PIN you chose when you set  |
|  this up.                              |
|  |> Alerts aren't reaching this phone  |
|  yet                                   |
|     Set them up before you rely on     |
|  them.                                 |
|  PIN: [ •••• ]                         |
|  [===            Open            ===]  |
|                                        |
|                                        |
|                                        |
|                                        |
+----------------------------------------+
```

### SCREEN C2: Glance

- **USER:** caregiver
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Answer “is he all right?” before she has put her bag down.
- **LAYOUT:** One left-aligned column, 16px from the edges. Headline first, then the evidence, then the action.
- **COLOR:** slate surface; yes (written down); primary on buttons
- **TYPE:** h1 28; body 16; micro 14; h2 20; body 16, caption 15; button 26
- **COMPONENTS USED:** Secondary button, Caregiver row, Day strip
- **PRIMARY ACTION:** See the whole day
- **SECONDARY ACTION:** Open a row
- **MOTION:** None. The screen appears at once.
- **COPY:** Nothing needs you right now. / Your father last spoke to me at 1:12 PM. / What he told me / Lunch / Told me at 1:12 PM / Morning medicine / Told me at 8:10 AM / Breakfast / Told me at 7:45 AM / See the whole day
- **MOBBIN REFERENCE:** Apple Health, Medications
- **ACCESSIBILITY NOTES:** The headline is the first thing read. Each ring in the day strip has a spoken label.
- **NOTE:** Says “nothing needs you”, not “he is fine”. The app cannot know he is fine.

```text
+----------------------------------------+
|  Nothing needs you right now.          |
|  Your father last spoke to me at 1:12  |
|  PM.                                   |
|  (#) (#) (#) :.: :.:                   |
|  What he told me                       |
|  (#) Lunch                             |
|      Told me at 1:12 PM                |
|  (#) Morning medicine                  |
|      Told me at 8:10 AM                |
|  (#) Breakfast                         |
|      Told me at 7:45 AM                |
|  [        See the whole day         ]  |
|                                        |
+----------------------------------------+
```

### SCREEN C3: One moment, with its evidence

- **USER:** caregiver
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Show why the app said what it said.
- **LAYOUT:** One left-aligned column, 16px from the edges. Headline first, then the evidence, then the action.
- **COLOR:** slate surface; open (not written down); two (Sarah asked); primary on buttons
- **TYPE:** h1 28; body 16; h2 20, caption 15; body 16, caption 15; button 26
- **COMPONENTS USED:** Primary button, Caregiver row, Evidence quote
- **PRIMARY ACTION:** Mark as seen
- **SECONDARY ACTION:** None
- **MOTION:** None. The screen appears at once.
- **COPY:** Afternoon medicine / Due at 2:45 PM / “Did I take my afternoon medicine?” / He asked at 2:50 PM / I said it isn't written down / 2:50 PM / I asked you / 2:50 PM / This shows what he said. It can't show whether he took it. / Mark as seen
- **MOBBIN REFERENCE:** Asana, inbox
- **ACCESSIBILITY NOTES:** Read in time order: his words, the reply, the message.
- **NOTE:** “Mark as seen” and storing his exact words do not exist yet. The times and messages do. There is no photo evidence.

```text
+----------------------------------------+
|  Afternoon medicine                    |
|  Due at 2:45 PM                        |
|  | “Did I take my afternoon            |
|  medicine?”                            |
|  | He asked at 2:50 PM                 |
|  (  I said it isn't written down       |
|      2:50 PM                           |
|  (() I asked you                       |
|      2:50 PM                           |
|  This shows what he said. It can't     |
|  show whether he took it.              |
|  [===        Mark as seen        ===]  |
|                                        |
+----------------------------------------+
```

### SCREEN C4: Answer trail

- **USER:** caregiver
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** The day in order, in his words.
- **LAYOUT:** One left-aligned column, 16px from the edges. Headline first, then the evidence, then the action.
- **COLOR:** slate surface; yes (written down); open (not written down); two (Sarah asked); primary on buttons
- **TYPE:** h1 28; body 16, caption 15; button 26
- **COMPONENTS USED:** Secondary button, Caregiver row
- **PRIMARY ACTION:** Open a row
- **SECONDARY ACTION:** Back to today
- **MOTION:** None. The screen appears at once.
- **COPY:** Today, in order / Asked about afternoon medicine / 2:50 PM / Needs you / Lunch / Told me at 1:12 PM / Looked for his glasses / 11:30 AM / Morning medicine / Told me at 8:10 AM / Breakfast / Told me at 7:45 AM / Back to today
- **MOBBIN REFERENCE:** ClickUp, dated list
- **ACCESSIBILITY NOTES:** A list, newest first. Ring meaning is spoken before the title.

```text
+----------------------------------------+
|  Today, in order                       |
|  (() Asked about afternoon medicine    |
|      2:50 PM                           |
|  (#) Lunch                             |
|      Told me at 1:12 PM                |
|  (  Looked for his glasses             |
|      11:30 AM                          |
|  (#) Morning medicine                  |
|      Told me at 8:10 AM                |
|  (#) Breakfast                         |
|      Told me at 7:45 AM                |
|  [          Back to today           ]  |
|                                        |
+----------------------------------------+
```

### SCREEN C5: Needs you

- **USER:** caregiver
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Put the one thing that matters above everything else.
- **LAYOUT:** One left-aligned column, 16px from the edges. Headline first, then what needs her, the evidence, then the action.
- **COLOR:** slate surface; open (not written down); attention (needs Sarah); primary on buttons
- **TYPE:** h1 28; body 16, caption 15; button 26; h2 20
- **COMPONENTS USED:** Primary button, Secondary button, Caregiver row, Needs-you card
- **PRIMARY ACTION:** See what he said
- **SECONDARY ACTION:** Back to today
- **MOTION:** None. The screen appears at once.
- **COPY:** One thing needs you. / He isn't sure about his afternoon medicine / Asked at 2:50 PM. He is waiting for you before he takes any. / See what he said / Already seen / Looked for his glasses / 11:30 AM / Back to today
- **MOBBIN REFERENCE:** Aboard, notifications
- **ACCESSIBILITY NOTES:** The amber card has a flag shape and the words “Needs you”.

```text
+----------------------------------------+
|  One thing needs you.                  |
|  |> He isn't sure about his afternoon  |
|  medicine                              |
|     Asked at 2:50 PM. He is waiting    |
|  for you before he takes any.          |
|  [===      See what he said      ===]  |
|  Already seen                          |
|  (  Looked for his glasses             |
|      11:30 AM                          |
|  [          Back to today           ]  |
|                                        |
|                                        |
|                                        |
+----------------------------------------+
```

### SCREEN C6: His people

- **USER:** caregiver
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Keep the faces and voices he sees up to date.
- **LAYOUT:** One left-aligned column, 16px from the edges. Headline first, then the evidence, then the action.
- **COLOR:** slate surface; primary on buttons
- **TYPE:** h1 28; body 16, caption 15; body 16; button 26
- **COMPONENTS USED:** Primary button, Caregiver row
- **PRIMARY ACTION:** Add a person
- **SECONDARY ACTION:** Open a person
- **MOTION:** None. The screen appears at once.
- **COPY:** His people / Sarah / Daughter. Recognised on 26 December / Ahmed / Son. Still practising / Practice notes are only for you. He never sees them. / Add a person
- **MOBBIN REFERENCE:** Amazon, family members
- **ACCESSIBILITY NOTES:** Each row reads name, relation, then practice.
- **NOTE:** The brief asks for a trust estimate. None exists, and a score on a person breaks P1, so it is left out.

```text
+----------------------------------------+
|  His people                            |
|  [@] Sarah                             |
|      Daughter. Recognised on 26 Decembe|
|  [@] Ahmed                             |
|      Son. Still practising             |
|  Practice notes are only for you. He   |
|  never sees them.                      |
|  [===        Add a person        ===]  |
|                                        |
|                                        |
|                                        |
|                                        |
|                                        |
+----------------------------------------+
```

### SCREEN C7: This week

- **USER:** caregiver
- **STATUS:** GAP. The product cannot do this yet. Do not build the screen before the feature.
- **PURPOSE:** Show a pattern worth a kind conversation, not a grade.
- **LAYOUT:** One left-aligned column, 16px from the edges. Headline first, then the evidence, then the action.
- **COLOR:** slate surface; yes (written down); open (not written down); primary on buttons
- **TYPE:** h1 28; body 16; micro 14; h2 20; body 16, caption 15; button 26
- **COMPONENTS USED:** Secondary button, Caregiver row, Day strip
- **PRIMARY ACTION:** Back to today
- **SECONDARY ACTION:** None
- **MOTION:** None. The screen appears at once.
- **COPY:** This week / Medicine, as he told me / He asked most about / Afternoon medicine / On 2 days / His glasses / On 3 days / Back to today
- **MOBBIN REFERENCE:** Apple Health, Medications
- **ACCESSIBILITY NOTES:** The strip is also given as a sentence: “told me on 4 of 6 days”.
- **NOTE:** The product sends a daily summary at 9 PM. A weekly one does not exist.

```text
+----------------------------------------+
|  This week                             |
|  Medicine, as he told me               |
|  (#) (#) (   (#) (#) (   :.:           |
|  He asked most about                   |
|  (  Afternoon medicine                 |
|      On 2 days                         |
|  (  His glasses                        |
|      On 3 days                         |
|  [          Back to today           ]  |
|                                        |
|                                        |
|                                        |
|                                        |
+----------------------------------------+
```

### SCREEN C8: Schedule and sharing

- **USER:** caregiver
- **STATUS:** In the product today. Only the look changes.
- **PURPOSE:** Change his day and see what is shared.
- **LAYOUT:** One left-aligned column, 16px from the edges. Headline first, then the evidence, then the action.
- **COLOR:** slate surface; yes (written down); primary on buttons
- **TYPE:** h1 28; body 16, caption 15; h2 20; button 26
- **COMPONENTS USED:** Primary button, Secondary button, Caregiver row
- **PRIMARY ACTION:** Add to his day
- **SECONDARY ACTION:** Pause sharing
- **MOTION:** None. The screen appears at once.
- **COPY:** Schedule and sharing / Alerts to this phone / Working / Every day / Morning medicine / 8:00 AM / Lunch / 1:00 PM / Afternoon medicine / 2:45 PM / Add to his day / Pause sharing
- **MOBBIN REFERENCE:** GoodRx, daily reminders
- **ACCESSIBILITY NOTES:** Remove sits inside a task, never beside another remove.
- **NOTE:** Pause sharing is a gap, see P11.

```text
+----------------------------------------+
|  Schedule and sharing                  |
|  (#) Alerts to this phone              |
|      Working                           |
|  Every day                             |
|      Morning medicine                  |
|      8:00 AM                           |
|      Lunch                             |
|      1:00 PM                           |
|      Afternoon medicine                |
|      2:45 PM                           |
|  [===       Add to his day       ===]  |
|  [          Pause sharing           ]  |
|                                        |
+----------------------------------------+
```

## Stage 10. The feature that must shine

- **It never guesses.** It lives on **P9**.
- **Different from everything else on the screen:** the open ring, the only shape in the product with something left out.
- **Color:** Dusk, over the entire screen.
- **Motion:** one 300 ms fade, then stillness. Then P9 becomes P10 when Sarah has been told.
- **The sentence:** "I don't have that written down."
- **Not on the screen:** a clock, a logo, a menu, the schedule, a pill picture, the word "sorry", or any hint that he should have known.
- **The 15 seconds:** *0 s* Rahman taps the ring and asks, "Did I take my afternoon medicine?" *4 s* The peach screen turns to dusk. An open ring. A calm voice: "I don't have that written down. Let's ask Sarah before you take any." *9 s* He taps Ask Sarah. The open ring becomes two linked rings: "I've asked Sarah." *12 s* Sarah's phone: "One thing needs you." Nobody guessed.

## Stage 11. Validation

Measured by `build.py` and `check.js` on the mock-ups, not on the live app.

| # | Question | Answer |
|---|---|---|
| 1 | Dignity on every screen | Yes. No pills, scores or blame. The build rejects "forgot", "missed", "wrong", "patient" and "!" on his screens |
| 2 | One thing per screen | **Two exceptions.** Home keeps Help and My people. Practice needs its choices. Hiding Help would be worse |
| 3 | Body text 22px or more | Yes. Smallest is 22 |
| 4 | Targets 48px or more | Yes. Smallest is 72 (Sarah: 48) |
| 5 | Red absent | Yes, checked by hue. **The live app still has a red Help button and red recording ring** |
| 6 | Answer most prominent | Yes. Largest ring and text, and the full tint |
| 7 | Two products, one family | Yes. Peach, centred and spoken, against slate, left aligned and dense |
| 8 | Every motion shows a state | Yes. Answer fade, listening ring, photo taken, button press |
| 9 | One meaning per color | Yes. See 3.1 |
| 10 | Feature gets most space | Yes. 208px ring and a full-screen tint |
| 11 | AAA contrast | Yes. 7.4:1 at the lowest |
| 12 | Shape as well as color | Yes. Full, open, linked, dotted, two bars, flag |
| 13 | Survives grayscale | Yes, by looking at a grayscale render. The three tints look alike, and the rings and words still tell them apart |
| 14 | Survives 200% text | Yes, on a 390px phone. Screens become taller and scroll |
| 15 | Would a caregiver cry with relief | **Not known.** The screen gives a true answer in one line. Only a real caregiver can say what they feel. Show C2 to three before building further |

No one with dementia has tried these screens. The ring's meaning is the first thing to test: show P8, P9 and P10 without words and ask what each says.

## Stage 12. Handoff

### Tokens

Also in `tokens.css`. Radius: button 24, card 16, picture 32. Two shadows only: the button's lower edge and the caregiver card.

```css
/* Made by design/build.py */
:root{
  --primary:#4a2545;--live:#872c70;--yes:#36551a;--open:#3a4a82;--two:#0e5561;--attention:#f2b33d;--yes-tint:#e6eeda;--open-tint:#e2e7f6;--two-tint:#d9ecef;--live-tint:#f6e3f0;--p-bg:#fff4e8;--p-card:#fffcf8;--p-line:#e8d5c1;--p-ink:#2e1f2b;--p-soft:#544350;--c-bg:#f1f4f8;--c-card:#ffffff;--c-line:#ccd5e0;--c-ink:#17212e;--c-soft:#414d5e;--on-primary:#fffcf8;
  --p-font:"Hind Siliguri",system-ui,sans-serif;--c-font:"Anek Bangla",system-ui,sans-serif;
  --p-headline:min(2.25rem,15.5vw);--p-body:1.5rem;--p-kind:1.375rem;--p-button:1.625rem;
  --c-h1:1.75rem;--c-h2:1.25rem;--c-body:1rem;--c-caption:.9375rem;--c-micro:.875rem;
  --s1:4px;--s2:8px;--s3:12px;--s4:16px;--s5:24px;--s6:32px;--s7:48px;--s8:64px;--s9:96px;
  --p-target:72px;--c-target:48px;--r-button:24px;--r-card:16px;--r-frame:32px;
  --shadow-press:0 2px 0 #2e1f2b40;--shadow-card:0 1px 3px #17212e24;
  --fast:200ms;--base:250ms;--answer:300ms;--breath:1200ms;--ease:cubic-bezier(.2,.8,.2,1);
}
@media(prefers-color-scheme:dark){:root:not([data-theme=light]){
  --primary:#e3bfdd;--live:#efa9d8;--yes:#b9d99a;--open:#b9c6f3;--two:#93d3de;--attention:#f2b33d;--yes-tint:#27311d;--open-tint:#232944;--two-tint:#17333a;--live-tint:#3a2134;--p-bg:#211820;--p-card:#2e2430;--p-line:#54424f;--p-ink:#fbefe4;--p-soft:#dccbd3;--c-bg:#111820;--c-card:#1b2530;--c-line:#3a4757;--c-ink:#eef3f8;--c-soft:#c3cedb;--on-primary:#211820;
}}
:root[data-theme=dark]{
  --primary:#e3bfdd;--live:#efa9d8;--yes:#b9d99a;--open:#b9c6f3;--two:#93d3de;--attention:#f2b33d;--yes-tint:#27311d;--open-tint:#232944;--two-tint:#17333a;--live-tint:#3a2134;--p-bg:#211820;--p-card:#2e2430;--p-line:#54424f;--p-ink:#fbefe4;--p-soft:#dccbd3;--c-bg:#111820;--c-card:#1b2530;--c-line:#3a4757;--c-ink:#eef3f8;--c-soft:#c3cedb;--on-primary:#211820;
}
```

### Build order

1. Tokens, fonts and the ring.
2. **P9**, then P8, P10 and P10b.
3. P3 and P4.
4. C5 and C2.
5. P13, P14, P5.
6. C3, C4.
7. P15, P16, P6, P12, P7.
8. C1, C6, C8.

**Cut if time runs short:** C6 and C8 can keep today's layout. Then dark mode, then P7.

**Wait for a feature:** P1, P2, P11, C7, "Mark as seen", storing his exact words, and Sarah's reply back to P10.

### What changes in the app

| Today | Becomes |
|---|---|
| Red Help button and red recording ring | `primary` outline, `live` ring |
| Pill, plate and moon icons on his screens | The ring |
| Green for buttons and for "done" | Aubergine for buttons, green only for "written down" |
| Home scrolls past the mic to the whole day's list | One screen: what is next, the ring, help. **The full list moves to Sarah's side. Decide this one with a family** |
| Typing box on Home | Offered only after he was not heard twice |
| Answers in a card under the mic | A full screen: P8, P9 or P10 |
| Memory Lens tabs and four-card grid | One person at a time |
| Practice offers three names | Two names and help |
| Buttons called "Caregiver" in his top bar | A small text link on Home, outside the reading flow. It is not drawn on P3 |

**Streamlit:** screens become a `screen` value in `st.session_state`, with one function each. `st.audio_input` can be recolored and resized but not animated by sound level, so the listening ring's bars stay still. The app says "your daughter" by default; the name comes from `CARETAKER_NAME`. It does not store his name or pronoun, so keep "your father" and "he" out of the code until it does.

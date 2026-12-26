# Team tasks for ForgeHacks build week

**Start coding after Sun 20 Dec, 12:00 PM ET (11:00 PM Bangladesh time).** The rules say the project must be mainly built during the hackathon. Anything built before then has to be declared as existing work.

Two features, both add-ons to **Memory Lens** (the `memory-lens` folder). Each one is owned by **one person**.

| Feature | Owner | Files you change |
| --- | --- | --- |
| A. Family voice messages | _(name)_ | `memory-lens/dist/index.html`, `memory-lens/dist/app.js` |
| B. "Who is this?" practice quiz | _(name)_ | new file `memory-lens/dist/practice.js`, plus a small part of `index.html` and `style.css` |

Feature B goes in its own new file, so the two owners don't edit the same code at the same time. If you do need to touch the other person's file, tell them first.

## How to work (both features)

1. Before you start, get the latest code from GitHub (download it, or pull it in VS Code).
2. Run Memory Lens: open a terminal in the `memory-lens` folder, run `py run.py`, and open http://127.0.0.1:8000 in Chrome.
3. Give your AI tool **one step at a time** from your feature below. Don't paste the whole feature at once.
4. After each step, test it in the browser yourself. Only then move to the next step.
5. When a step works, upload or commit **only the files you changed**, with a clear message like `Voice messages: record button in caregiver form`.
6. Never commit `buddy.db`, API keys or real family photos.

---

## Feature A: Family voice messages

**What it does:** the caregiver records a short message in a family member's own voice ("Hi Abbu, it's Sarah. I visit you every Friday."). When Memory Lens recognises Sarah, or the patient opens Sarah's card, they can hear **Sarah's real voice** instead of the robot voice.

**Why it matters:** hearing a familiar voice is much more comforting and recognisable than text-to-speech. It's also the most powerful moment for the demo video.

### Steps

1. **Record button in the caregiver form.** In the "Add a family member" form, add a "Voice message (optional)" section with **Record**, **Stop** and **Play back** buttons. Use the browser's `MediaRecorder` with `getUserMedia({audio:true})`. Stop recording automatically at **30 seconds**. Also allow uploading an audio file (`<input type="file" accept="audio/*">`) as an alternative.
2. **Save it with the profile.** Convert the recording to a data URL and save it as a new field `voice` on the profile object, which is saved to `localStorage` by the existing `persist()` function. When editing a profile without recording again, keep the old voice (the same way photos are kept). Add a "Remove voice message" button.
3. **Play it.** In the match result (inside `match()`) and in the profile dialog (`detail()`), if the profile has `voice`, show a big button **"Hear [name]'s message"** that plays it with an `<audio>` element or `new Audio(p.voice)`. If there's no voice, keep the existing "Listen to their details" button, which uses `speak()`.
4. **Consent text.** Change the consent checkbox text to: "I have permission to register and store this person's photos and voice on this device."
5. **Storage warning.** `localStorage` only holds about 5 MB in total. If saving fails, the existing `persist()` already shows an alert. Make sure the message says the voice message may be too long, and suggest re-recording a shorter one.

### Done when

- [ ] A caregiver can record, play back, save, replace and remove a voice message for a person.
- [ ] After a page reload, the voice message is still there.
- [ ] A recognised person with a voice message shows "Hear [name]'s message", and it plays.
- [ ] A person without one still works exactly as before.
- [ ] Recording stops by itself at 30 seconds.
- [ ] The sample profiles still work.

### Prompt to start with (step 1)

> In memory-lens/dist/index.html and memory-lens/dist/app.js, add an optional voice message recorder to the "Add a family member" form. Use MediaRecorder with getUserMedia audio. Show Record, Stop and Play back buttons, and stop automatically after 30 seconds. Don't change anything else yet. Explain what you changed.

---

## Feature B: "Who is this?" practice quiz

**What it does:** a gentle daily practice that shows the photo of a registered family member and asks "Who is this?" with 2 or 3 big name buttons. It uses **spaced retrieval**, a researched memory technique for dementia: people the patient recognises are asked less often, and people they struggle with come back sooner.

**Important design rules for dementia care:**

- **Never say "wrong".** If they pick the wrong name, say warmly: "This is Sarah, your daughter. Let's remember her together." Then show the memory text (and play her voice message, once Feature A exists).
- **Short sessions:** at most 6 questions, then end with "Well done. You can practise again later."
- **Big buttons, one question per screen**, no timers and no scores.
- Only start if there are **at least 2 people** registered. Otherwise show: "Ask your caregiver to add family members first."

### Steps

1. **New tab.** Add a third tab "Practice" next to "My people" and "Who is this?". It shows a new `<section id="practice" hidden>`. Make the existing `show()` function in app.js handle the new view. That's the only change to app.js.
2. **New file `practice.js`.** Load it in `index.html` after `app.js`. It reads the same `profiles` list (the global variable from app.js). Show one person's photo (big) and 2 to 3 name buttons: the correct name plus 1 to 2 other registered names, in random order.
3. **Answer handling.** If correct, say "Yes, that's Sarah, your daughter." in a warm style and read it aloud with the existing `speak()`-style speech. If wrong, use the gentle message from the design rules. Then a big **Next** button.
4. **Spaced retrieval.** Store per person, in `localStorage` key `memory-lens-practice`: `{interval, due}`. If correct, double the interval (start at 1 day, max 30 days). If wrong, reset to show again in this session after 2 other questions, and set the interval to 1 day. Each session, pick people whose `due` time has passed first.
5. **Caregiver summary.** In Caregiver settings, add a small "Practice progress" list: each person's name and "last recognised: [date]" or "still practising".

### Done when

- [ ] The Practice tab works with the 4 sample profiles.
- [ ] Wrong answers never show the word "wrong", "incorrect" or a red cross.
- [ ] A session ends after at most 6 questions.
- [ ] Someone answered wrongly comes back later in the same session.
- [ ] After a reload, the practice history is remembered.
- [ ] With fewer than 2 profiles, the friendly "ask your caregiver" message shows.

### Prompt to start with (step 1)

> In memory-lens/dist, add a third tab called "Practice" next to "My people" and "Who is this?". It should show a new empty section with id "practice". Update the show() function in app.js to handle it. Don't build the quiz yet. Explain what you changed.

---

## What we tell the judges

Write down what you built and on which day. The submission has to say what was added during the hackathon, so keep a short log here:

| Date | Who | What was added |
| --- | --- | --- |
| 25 Dec | Rukayea | New look for the Memory Buddy screens (`app.py`) |
| 26 Dec | Jahin, with Claude Code | Memory Buddy: fixed wrong answers and repeated alerts, Gemini backup models, test sentences (`core.py`, `watcher.py`, `test_sentences.py`) |
| 26 Dec | Jahin, with Claude Code | Memory Lens: family voice messages (`voice.js`) |
| 26 Dec | Jahin, with Claude Code | Memory Lens: "Who is this?" practice with spaced repetition (`practice.js`) |
| 26 Dec | coconacodes, with Claude Code | New look and design system, Memory Lens inside Memory Buddy, confirm and undo, answers and reminders in the family's voice |
| 26 Dec | coconacodes, with Claude Code | Private family links, spoken calls for help, "Message for me" in the person's own voice |
| 26 Dec | Jahin, with Claude Code | "Help me get home" and the Patterns tab |
| 26 Dec | coconacodes, with Claude Code | "What do they mean" model: our own sentences, training, locked tests and model card (`ai/`, `meaning.py`), and "Their own words" |

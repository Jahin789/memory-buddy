# The "what do they mean" model

People with dementia often don't say what they feel. They say "my stomach is all in knots" or "I must get back, mum is waiting".
Fixed rules know the plain sentences and miss most of the others. This model reads the ones the rules did not understand.

## What it is
- **The base:** all-MiniLM-L6-v2 (sentence-transformers, Apache 2.0), a pre-trained reader of sentences. Its first four layers are used as they are.
- **Our part:** we trained its last two layers again for this one job, three times, and average the three. `train.py` does this without a graphics card.
  It gives seven chances that add up to 1: needing help, wanting to go home, worried, alone, sad, confused, none.
- Everything is one 35 MB file with 8-bit numbers, `encoder.onnx`. The limits are in `head.json`.
- It runs inside the app in about 3 thousandths of a second per sentence on our test machine. The sentence is not sent to an outside AI service for this.

## What it may do
It may only make the app **ask one question**, such as "Are you feeling worried?".
- The fixed rules are asked first. The model cannot cancel a call for help, change a medicine answer, mark a task or alert anyone.
- Yes: the same kind answer, or their own recorded message, as if they had said it plainly. The words are remembered as theirs; the family can remove them.
- No: nothing is sent about the feeling, and the same sentence is not asked about again that day. If it was a question, it goes to the family like any other question.
- "Do you need someone right now?" without an answer for 2 minutes: the family is told. No answer can mean they can't answer. The check runs once a minute.

`test_sentences.py` replaces the model with the worst one possible, which sees the same hard moment in every sentence, and checks that all of this still holds.

## Their own words
Every family has some: "I need to see the blue door" can mean "I want to go home". The family teaches it once, under Family > Their own words.
The encoder then also finds it when it is said differently. If the new sentence is more likely a call for help, that comes first.

## Training
- 1,096 sentences we wrote (`sentences.json`, "train"): 708 hard moments and 388 ordinary ones that sound similar ("the news was sad").
- 1,500 requests from MASSIVE (Amazon, CC BY 4.0) and 1,100 calm comments from GoEmotions (Google Research, CC BY 4.0) as ordinary talk. `train.py` downloads them.
- The limits are chosen by a fixed rule, not by eye: it asks from 0.32, the lowest limit where at most 1 in 100 everyday requests to a voice assistant gets a question.
- Calibration error 0.021 when each sentence is scored by a model that never saw it (0 is perfect): the percentages mean roughly what they say on sentences like these.

## Results
Run `python ai/evaluate.py`. It uses the app's own code. "Rules alone" is the app without the model.

**Third locked set: 120 sentences, written before version 2 was started and scored once, when it was finished.** We made it harder than the first two.

| | Rules alone | Version 1 | Version 2 (now) |
| --- | --- | --- | --- |
| Hard sentences where it finds the right moment | 5 of 80 (6%) | 41 of 80 (51%) | **50 of 80 (63%)** |
| Hard sentences noticed at all | 10 of 80 (13%) | 53 of 80 (66%) | **61 of 80 (76%)** |
| Calls for help noticed | 5 of 20 | 17 of 20 | **17 of 20** |
| Tricky ordinary sentences left alone | 39 of 40 | 35 of 40 | **38 of 40** |

On text other people wrote:

| | Rules alone | Version 1 | Version 2 (now) |
| --- | --- | --- | --- |
| 2,944 requests to a voice assistant (MASSIVE test): reacts | 12 | 113 (3.8%) | 68 (2.3%) |
| 1,174 calm comments (GoEmotions, not used in training): reacts | 9 | 98 (8.3%) | 61 (5.2%) |
| 296 comments that readers labelled sad, worried or confused: notices | 82 (28%) | 163 (55%) | 153 (52%) |

Version 2 asks far fewer questions that are not needed, and notices slightly fewer of those labelled comments.

Taught words: 10 test phrases, each said 4 other ways: 39 of 40 found. Ordinary requests mistaken for a taught phrase: 0.4 in 1,000.

The second locked set was the test for version 1, which scored 66 of 85 on it when it was first opened. Version 2 scores 74 of 85, but we used the first two sets to choose
between versions, so they are not a fair test any more.

## What it gets wrong
- **It still misses calls for help: 3 of 20 here.** They were black smoke, someone else's tablets, and "it'd be easier if I wasn't around". So the "I need help" button
  stays on every screen. It is not an emergency service. We added fixed rules for these after scoring, as we did after the second set. The table and `results.json` keep
  the first score, so running the test now gives slightly higher numbers.
- **Worry and loneliness are its weakest moments: it noticed only half of each.** Very quiet ones get past it, such as "another Sunday and not a visitor".
- The same people wrote the training sentences and both locked sets. Real speech will be harder: the 52% on other people's comments is the more careful number.
- **No person with dementia and no caregiver has tested it.** English only. Speech recognition mistakes come before it and are not measured.
- It hears words, not tone of voice. It does not diagnose anything.

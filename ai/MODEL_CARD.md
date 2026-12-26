# The "what do they mean" model

People with dementia often don't say what they feel. They say "my stomach is all in knots" or "I must get back, mum is waiting".
Fixed rules know the plain sentences and miss most of the others. This model reads the ones the rules did not understand.

## What it is
- **Encoder:** `encoder.onnx`, the pre-trained all-MiniLM-L6-v2 (sentence-transformers, Apache 2.0), made smaller (8-bit, 23 MB). We did not train this part.
- **Our layer:** `head.json`, logistic regression trained by `train.py`. It gives seven chances that add up to 1: needing help, wanting to go home,
  worried, alone, sad, confused, none.
- It runs inside the app in about 2 thousandths of a second per sentence. The sentence is not sent to an outside AI service for this.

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
- 672 sentences we wrote (`sentences.json`, "train"), 457 of them hard moments and 215 ordinary ones that sound similar ("the news was sad").
- 1,500 requests from MASSIVE (Amazon, CC BY 4.0) and 1,100 calm comments from GoEmotions (Google Research, CC BY 4.0) as ordinary talk. `train.py` downloads them.
- The limits come from five-fold scores by a fixed rule, not by eye: ask from 0.53, the highest limit that still notices 9 in 10 hard training sentences.
- Calibration error 0.018 on those five-fold scores (0 is perfect): when it says 80%, it is right about 8 times in 10 on sentences like these.

## Results
Run `python ai/evaluate.py`. It uses the app's own code. "Rules alone" is the app without the model.

**Second locked set: 125 sentences, written before the last training round and scored only when everything was finished.**

| | Rules alone | With the model |
| --- | --- | --- |
| Hard sentences where it finds the right moment | 18 of 85 (21%) | **66 of 85 (78%)** |
| Hard sentences noticed at all | 19 of 85 (22%) | **73 of 85 (86%)** |
| Calls for help noticed | 9 of 25 | **23 of 25** |
| Tricky ordinary sentences left alone | 39 of 40 | 33 of 40 |

That last row is the price: more questions that were not needed. On text other people wrote:

| | Rules alone | With the model |
| --- | --- | --- |
| 2,944 requests to a voice assistant (MASSIVE test): reacts | 12 | 113 (3.8%) |
| 1,174 calm comments (GoEmotions, not used in training): reacts | 9 | 98 (8.3%) |
| 296 comments that readers labelled sad, worried or confused: notices | 82 (28%) | 163 (55%) |

Taught words: 10 test phrases, each said 4 other ways: 40 of 40 found. Ordinary requests mistaken for a taught phrase: 0.4 in 1,000.

The first locked set went from 16 to 77 of 95, but we looked at its mistakes while improving the model, so it is not a fair test any more.

## What it gets wrong
- **It still misses calls for help: 2 of 25 here.** So the "I need help" button stays on every screen. It is not an emergency service.
  The two were "I had two lots of tablets this morning" and water coming through the roof. Two more were taken for a feeling: keeling over and wheezing.
  We added fixed rules for these four after scoring. The table and `results.json` keep the first score, so running the test now gives slightly higher numbers.
- 7 of 40 tricky ordinary sentences got a question they didn't need.
- The same people wrote the training sentences and both locked sets. Real speech will be harder: the 55% on other people's comments is the more careful number.
- **No person with dementia and no caregiver has tested it.** English only. Speech recognition mistakes come before it and are not measured.
- It hears words, not tone of voice. It does not diagnose anything.

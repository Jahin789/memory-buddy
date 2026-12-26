"""Train the small layer on top of the sentence encoder, and choose its limits. Never reads the locked sentences.

    pip install "scikit-learn>=1.10" onnxruntime numpy
    python ai/train.py            # about a minute; writes ai/head.json

Our own sentences are in ai/sentences.json. Two public sets teach it what ordinary talk looks like; they are downloaded, not
copied into this repository: MASSIVE (Amazon, CC BY 4.0) and GoEmotions (Google Research, CC BY 4.0)."""
import csv, io, json, random, re, sys, tarfile, urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
AI = Path(__file__).parent
sys.path.insert(0, str(AI.parent))
import meaning

CACHE = AI / "cache"
MASSIVE = "https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.0.tar.gz"
EMOTIONS = "https://storage.googleapis.com/gresearch/goemotions/data/full_dataset/goemotions_{}.csv"

def fetch(url):
    CACHE.mkdir(exist_ok=True)
    path = CACHE / url.rsplit("/", 1)[1]
    if not path.exists():
        path.write_bytes(urllib.request.urlopen(url, timeout=120).read())
    return path

def assistant_talk():
    """What people really say to a voice assistant, by part: train, dev, test."""
    out = defaultdict(list)
    with tarfile.open(fetch(MASSIVE)) as t:
        for line in t.extractfile("1.0/data/en-US.jsonl"):
            r = json.loads(line)
            out[r["partition"]].append(r["utt"])
    return out

def human_labels():
    """Short first-person comments where at least two in three readers agreed on the feeling."""
    votes, words = defaultdict(list), {}
    for n in (1, 2, 3):
        for r in csv.DictReader(io.StringIO(fetch(EMOTIONS.format(n)).read_text(encoding="utf-8"))):
            if r["example_very_unclear"] != "True":
                votes[r["id"]].append(r)
                words[r["id"]] = r["text"]
    hard = ("sadness", "grief", "fear", "nervousness", "confusion", "disappointment", "remorse", "embarrassment", "annoyance",
            "anger", "disgust", "disapproval")
    out = defaultdict(set)
    for k, rows in votes.items():
        text = words[k]
        if len(rows) < 3 or not re.match(r"(?i)(i|i'm|my|im)\b", text) or not 3 <= len(text.split()) <= 14 or "[" in text:
            continue
        agree = lambda *names: sum(any(r[n] == "1" for n in names) for r in rows) >= 2 / 3 * len(rows)
        feeling = ("sad" if agree("sadness", "grief") else "worried" if agree("fear", "nervousness") else
                   "confused" if agree("confusion") else None if any(r[n] == "1" for r in rows for n in hard) else "calm")
        if feeling:
            out[feeling].add(text)
    return {k: sorted(v) for k, v in out.items()}

def vectors(sentences):
    with ThreadPoolExecutor(4) as pool:
        return np.array(list(pool.map(meaning.vector, sentences)))

def split():
    """The public sentences used for training, for choosing limits, and for the final test. Never the same ones."""
    talk, people = assistant_talk(), human_labels()
    calm = people.pop("calm")
    random.Random(1).shuffle(calm)
    train = random.Random(1).sample(sorted(set(talk["train"])), 1500)
    limits = sorted(set(talk["dev"]) - set(talk["train"]))
    return {"train_talk": train, "train_calm": calm[:1100], "limits": limits,
            "test_talk": sorted(set(talk["test"]) - set(talk["train"]) - set(talk["dev"])), "test_calm": calm[1100:], "test_people": people}

def soft(z):
    e = np.exp(z - z.max(1, keepdims=True))
    return e / e.sum(1, keepdims=True)

def gap(p, right, weight):
    """Expected calibration error: when it says 80%, is it right 8 times in 10? 0 is perfect."""
    sure, total = p.max(1), 0
    for low in np.arange(0, 1, .1):
        m = (sure > low) & (sure <= low + .1)
        if m.any():
            total += weight[m].sum() / weight.sum() * abs(np.average(right[m], weights=weight[m]) - np.average(sure[m], weights=weight[m]))
    return total

def main():
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold
    own = json.loads((AI / "sentences.json").read_text(encoding="utf-8"))["train"]
    public = split()
    texts = [s for v in own.values() for s in v]
    ours = len(texts)
    y = np.array([k for k, v in own.items() for _ in v] + ["none"] * (len(public["train_talk"]) + len(public["train_calm"])))
    texts += public["train_talk"] + public["train_calm"]
    w = np.array([1.] * ours + [.25] * (len(texts) - ours))
    X, limits, names = vectors(texts), vectors(public["limits"]), sorted(own)
    yi = np.array([names.index(k) for k in y])
    fit = lambda rows, C: LogisticRegression(alpha=1 / C, max_iter=4000, class_weight="balanced").fit(X[rows], y[rows], sample_weight=w[rows])
    folds = list(StratifiedKFold(5, shuffle=True, random_state=0).split(X, y))
    best = None
    for C in (3, 10, 30):
        z = np.zeros((len(X), len(names)))
        for a, b in folds:
            z[b] = fit(a, C).decision_function(X[b])
        for t in np.linspace(.4, 2.5, 43):  # temperature: makes the percentages mean what they say
            loss = -(w * np.log(soft(z / t)[np.arange(len(X)), yi] + 1e-12)).sum() / w.sum()
            if best is None or loss < best[0]:
                best = loss, C, t, z
    _, C, t, z = best
    p, full = soft(z / t), fit(np.arange(len(X)), C)
    W, b = full.coef_ / t, full.intercept_ / t
    none, help_ = names.index("none"), names.index("help")
    hard, quiet = (np.arange(len(X)) < ours) & (y != "none"), y == "none"
    q = soft(limits @ W.T + b)
    print(f"C {C}, temperature {t:.2f}, calibration error {gap(p, p.argmax(1) == yi, w):.3f} (five-fold, each sentence scored by a model that never saw it)")
    # The limits, by rule and not by eye. Ask: the highest one that still notices 9 in 10 hard sentences.
    ask = max(v for v in np.arange(.3, .96, .01) if (1 - p[hard, none] >= v).mean() >= .9)
    # Help: the highest one where 95 in 100 of the calls for help we noticed are asked about as help, not as a feeling.
    noticed = (y == "help") & (1 - p[:, none] >= ask)
    help_limit = max(v for v in np.arange(.02, .5, .01) if (p[noticed, help_] >= v).mean() >= .95)
    # Same: from the first eight taught phrases, the lowest one where none is taken for another or for ordinary talk.
    taught = [t for t in json.loads((AI / "sentences.json").read_text(encoding="utf-8"))["taught"] if t["use"] == "choose threshold"]
    A, B = vectors([t["phrase"] for t in taught]), np.array([vectors(t["other_ways"]) for t in taught])
    same = min(v for v in np.arange(.4, .9, .01) if not (limits @ A.T >= v).any()
               and not any((B[i] @ A[j] >= v).any() for i in range(len(A)) for j in range(len(A)) if i != j))
    asked = 1 - q[:, none] >= ask
    print(f"asks from {ask:.2f}: notices {(1 - p[hard, none] >= ask).mean():.1%} of hard sentences, asks after {asked.mean():.1%} of assistant talk")
    print(f"help from {help_limit:.2f}; taught words count as the same from {same:.2f} alike")
    (AI / "head.json").write_text(json.dumps({"names": names, "ask": round(ask, 2), "help": round(help_limit, 2), "same": round(same, 2),
                                              "weights": W.round(4).tolist(), "bias": b.round(4).tolist()}))

if __name__ == "__main__":
    main()

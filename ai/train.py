"""Train our part of the model and choose its limits. Never reads the locked sentences.

    pip install torch onnx onnxscript onnxruntime numpy
    python ai/train.py            # writes ai/encoder.onnx and ai/head.json; needs no graphics card
    python ai/train.py --fast     # leaves out the five-fold check and keeps the last temperature

Our own sentences are in ai/sentences.json. Two public sets teach it what ordinary talk looks like; they are downloaded, not
copied into this repository: MASSIVE (Amazon, CC BY 4.0) and GoEmotions (Google Research, CC BY 4.0)."""
import copy, csv, io, json, random, re, sys, tarfile, urllib.request
from collections import defaultdict
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from torch import nn
AI = Path(__file__).parent
sys.path.insert(0, str(AI.parent))
import meaning

SENTENCES = json.loads((AI / "sentences.json").read_text(encoding="utf-8"))
OWN = SENTENCES["train"]
NAMES = sorted(OWN)
WORDS = {w: i for i, w in enumerate((AI / "vocab.txt").read_text(encoding="utf-8").split("\n"))}

CACHE = AI / "cache"
ENCODER = "https://chroma-onnx-models.s3.amazonaws.com/all-MiniLM-L6-v2/onnx.tar.gz"  # all-MiniLM-L6-v2, Apache 2.0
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

# ---------- the encoder, as torch layers, so its top can be trained ----------
KEEP, TOPS, EPOCHS, RATE = 4, 3, 4, 1.5e-4  # layers left as they are, how many tops are averaged, rounds, learning rate

def original():
    """The pre-trained all-MiniLM-L6-v2 in full precision, and its six layers."""
    import onnx
    from onnx import numpy_helper
    with tarfile.open(fetch(ENCODER)) as t:
        graph = onnx.load_from_string(t.extractfile("onnx/model.onnx").read()).graph
    W = {i.name: torch.tensor(numpy_helper.to_array(i).copy()) for i in graph.initializer}
    names = {n.name: n.input[1] for n in graph.node if n.op_type == "MatMul"}
    return W, [Layer(W, names, k).eval() for k in range(6)]

class Layer(nn.Module):
    def __init__(self, W, names, k):
        super().__init__()
        def dense(part):
            w = W[names[f"/encoder/layer.{k}/{part.replace('.', '/')}/MatMul"]]
            layer = nn.Linear(*w.shape)
            layer.weight.data, layer.bias.data = w.T.clone(), W[f"encoder.layer.{k}.{part}.bias"].clone()
            return layer
        def norm(part):
            layer = nn.LayerNorm(384, eps=1e-12)
            layer.weight.data, layer.bias.data = (W[f"encoder.layer.{k}.{part}.{x}"].clone() for x in ("weight", "bias"))
            return layer
        self.q, self.k, self.v = (dense(f"attention.self.{x}") for x in ("query", "key", "value"))
        self.out, self.up, self.down = dense("attention.output.dense"), dense("intermediate.dense"), dense("output.dense")
        self.norm1, self.norm2, self.drop = norm("attention.output.LayerNorm"), norm("output.LayerNorm"), nn.Dropout(.1)

    def forward(self, x, mask=None):
        heads = lambda t: t.view(t.shape[0], -1, 12, 32).transpose(1, 2)
        a = heads(self.q(x)) @ heads(self.k(x)).transpose(-1, -2) / 32 ** .5
        if mask is not None:
            a = a + (1 - mask)[:, None, None, :] * -1e4
        c = (self.drop(a.softmax(-1)) @ heads(self.v(x))).transpose(1, 2).flatten(2)
        x = self.norm1(x + self.drop(self.out(c)))
        return self.norm2(x + self.drop(self.down(F.gelu(self.up(x)))))

class Top(nn.Module):
    """A copy of the last two layers, and one layer that gives the seven chances."""
    def __init__(self, layers):
        super().__init__()
        self.layers, self.head, self.drop = nn.ModuleList(copy.deepcopy(layers[KEEP:])), nn.Linear(384, len(NAMES)), nn.Dropout(.1)

    def forward(self, x, mask=None):
        for layer in self.layers:
            x = layer(x, mask)
        x = x.mean(1) if mask is None else (x * mask[..., None]).sum(1) / mask.sum(1, keepdim=True)
        return self.head(self.drop(x))

class Whole(nn.Module):
    """What the app runs, one sentence at a time: the untouched encoder's vector, for their own words, and our chances."""
    def __init__(self, W, layers, tops, heat):
        super().__init__()
        word = W["embeddings.word_embeddings.weight"]
        self.size = nn.Parameter(word.abs().amax(1, keepdim=True) / 127, False)  # the word list as 8-bit numbers: 12 MB, not 47
        self.word = nn.Parameter((word / self.size).round().to(torch.int8), False)
        self.place = nn.Parameter(W["embeddings.position_embeddings.weight"], False)
        self.kind = nn.Parameter(W["embeddings.token_type_embeddings.weight"][0], False)
        self.norm = nn.LayerNorm(384, eps=1e-12)
        self.norm.weight.data, self.norm.bias.data = W["embeddings.LayerNorm.weight"], W["embeddings.LayerNorm.bias"]
        self.layers, self.tops, self.heat = nn.ModuleList(layers), nn.ModuleList(tops), heat

    def lower(self, ids):
        x = self.norm(self.word[ids] * self.size[ids] + self.place[torch.arange(ids.shape[1])] + self.kind)
        for layer in self.layers[:KEEP]:
            x = layer(x)
        return x

    def forward(self, ids):
        x = self.lower(ids)
        scores = sum(top(x) for top in self.tops) / len(self.tops) / self.heat
        for layer in self.layers[KEEP:]:
            x = layer(x)
        return x.mean(1)[0], scores.softmax(-1)[0]

def batch(lower, rows):
    longest = max(len(lower[i]) for i in rows)
    x, mask = torch.zeros(len(rows), longest, 384), torch.zeros(len(rows), longest)
    for r, i in enumerate(rows):
        x[r, :len(lower[i])], mask[r, :len(lower[i])] = lower[i], 1
    return x, mask

def fit(layers, lower, y, w, rows, seed):
    torch.manual_seed(seed)
    rng, top, rows = random.Random(seed), Top(layers).train(), list(rows)
    groups = [{"params": top.layers.parameters(), "lr": RATE}, {"params": top.head.parameters(), "lr": 2e-3}]
    step = torch.optim.AdamW(groups, weight_decay=.01)
    plan = torch.optim.lr_scheduler.OneCycleLR(step, [RATE, 2e-3], total_steps=EPOCHS * (len(rows) // 32 + 9), pct_start=.1)
    for _ in range(EPOCHS):
        rng.shuffle(rows)
        near = [sorted(rows[k:k + 256], key=lambda i: len(lower[i])) for k in range(0, len(rows), 256)]  # similar lengths together
        small = [part[k:k + 32] for part in near for k in range(0, len(part), 32)]
        rng.shuffle(small)
        for b in small:
            loss = F.cross_entropy(top(*batch(lower, b)), y[b], reduction="none", label_smoothing=.05)
            step.zero_grad()
            ((loss * w[b]).sum() / w[b].sum()).backward()
            nn.utils.clip_grad_norm_(top.parameters(), 1.)
            step.step()
            plan.step()
    return top.eval()

@torch.no_grad()
def scores(tops, lower):
    out, order = [None] * len(lower), sorted(range(len(lower)), key=lambda i: len(lower[i]))
    for k in range(0, len(order), 256):
        x = batch(lower, order[k:k + 256])
        for i, z in zip(order[k:k + 256], sum(t(*x) for t in tops) / len(tops)):
            out[i] = z
    return torch.stack(out).numpy()

def ids(text):
    return torch.tensor([meaning.pieces(meaning.said(text), WORDS)])

def data():
    """Our sentences first, then the public ones, with a weight for each so no moment counts more only for having more sentences."""
    public, texts = split(), [s for k in NAMES for s in OWN[k]]
    ours, plain = len(texts), public["train_talk"] + public["train_calm"]
    y = [n for n, k in enumerate(NAMES) for _ in OWN[k]] + [NAMES.index("none")] * len(plain)
    w = [(ours / 7 / len(OWN[NAMES[c]])) ** .5 for c in y[:ours]] + [.4] * len(plain)
    return texts + plain, torch.tensor(y), torch.tensor(w, dtype=torch.float), public["limits"]

def job(args):
    """Train one top in its own process, on all sentences or without one fifth of them."""
    fold, seed = args
    torch.set_num_threads(1)
    texts, y, w, _ = data()
    W, layers = original()
    whole = Whole(W, layers, [], 1)
    with torch.no_grad():
        lower = [whole.lower(ids(s))[0] for s in texts]
    rows = range(len(texts))
    top = fit(layers, lower, y, w, [i for i in rows if fold is None or i % 5 != fold], seed)
    return fold, top.state_dict(), None if fold is None else scores([top], [lower[i] for i in rows if i % 5 == fold])

def main():
    from multiprocessing import get_context
    from onnxruntime.quantization import QuantType, quantize_dynamic
    texts, y, w, limits = data()
    y, w, none, help_ = y.numpy(), w.numpy(), NAMES.index("none"), NAMES.index("help")
    folds = [] if "--fast" in sys.argv else range(5)
    with get_context("spawn").Pool(4) as pool:  # about 5 minutes on 4 processors, 1 with --fast
        done = pool.map(job, [(f, s) for f in [None, *folds] for s in range(TOPS)], chunksize=1)
    W, layers = original()
    tops = []
    for fold, weights, _ in done:
        if fold is None:
            top = Top(layers)
            top.load_state_dict(weights)
            tops.append(top.eval())
    if folds:  # every sentence scored by a model that never saw it
        z = np.zeros((len(texts), len(NAMES)))
        for fold, _, part in done:
            if fold is not None:
                z[np.arange(len(texts)) % 5 == fold] += part / TOPS
        loss = lambda t: -(w * np.log(soft(z / t)[np.arange(len(y)), y] + 1e-12)).sum() / w.sum()
        heat = min(np.linspace(.3, 2.5, 45), key=loss)  # makes the percentages mean what they say
        p = soft(z / heat)
        np.savez(CACHE / "folds.npz", p=p, y=y, w=w)
        print(f"temperature {heat:.2f}, calibration error {gap(p, p.argmax(1) == y, w):.3f}")
    else:
        heat = json.loads((AI / "head.json").read_text())["heat"]
    whole = Whole(W, layers, tops, heat).eval()
    torch.onnx.export(whole, (ids("hello there"),), str(CACHE / "full.onnx"), input_names=["ids"], output_names=["vector", "chances"],
                      dynamic_shapes=({1: torch.export.Dim("length", min=2, max=64)},), external_data=False)
    quantize_dynamic(CACHE / "full.onnx", AI / "encoder.onnx", weight_type=QuantType.QInt8)
    limit(p if folds else None, y, w, limits, heat)

def limit(p, y, w, limits, heat):
    """The limits, by rule and not by eye, on the small model the app really runs."""
    old = json.loads((AI / "head.json").read_text()) if (AI / "head.json").exists() else {}
    save = lambda **k: (AI / "head.json").write_text(json.dumps({"names": NAMES, "heat": round(float(heat), 3), **k}, indent=1))
    save(ask=.5, help=.25, same=.55)
    meaning.forget()
    none, help_ = NAMES.index("none"), NAMES.index("help")
    q = np.array([[c[k] for k in NAMES] for c in map(meaning.chances, limits)])
    # Ask: the lowest limit where at most 1 in 100 everyday requests to a voice assistant gets a question.
    ask = min(v for v in np.arange(.2, .97, .01) if (1 - q[:, none] >= v).mean() <= .01)
    helps = old.get("help", .25)
    if p is not None:
        # Help: the highest limit where 93 in 100 of the calls for help we noticed are asked about as help, not as a feeling.
        noticed = (y == help_) & (1 - p[:, none] >= ask)
        helps = max(v for v in np.arange(.02, .5, .01) if (p[noticed, help_] >= v).mean() >= .93)
        ours = np.arange(len(y)) < sum(map(len, OWN.values()))
        hard, quiet = ours & (y != none), ours & (y == none)
        print(f"five-fold: notices {(1 - p[hard, none] >= ask).mean():.1%} of our hard sentences, asks after {(1 - p[quiet, none] >= ask).mean():.1%} of our tricky ordinary ones")
    # Same: from the first eight taught phrases, the lowest one where none is taken for another or for ordinary talk.
    taught = [t for t in SENTENCES["taught"] if t["use"] == "choose threshold"]
    A, B, talk = vectors([t["phrase"] for t in taught]), np.array([vectors(t["other_ways"]) for t in taught]), vectors(limits)
    same = min(v for v in np.arange(.4, .9, .01) if not (talk @ A.T >= v).any()
               and not any((B[i] @ A[j] >= v).any() for i in range(len(A)) for j in range(len(A)) if i != j))
    save(ask=round(float(ask), 2), help=round(float(helps), 2), same=round(float(same), 2))
    print(f"asks from {ask:.2f}, about help from {helps:.2f}, taught words are the same from {same:.2f} alike")

def vectors(sentences):
    return np.array([meaning.vector(s) for s in sentences])

if __name__ == "__main__":
    main()

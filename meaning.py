"""What do they mean? A small model that runs on this computer, beside the fixed rules in phrases.py.

It reads a sentence and says how likely each hard moment is: needing help, wanting to go home, worried, alone, sad or
confused, or none of these. It never answers, never touches medicine, and can only ever add care: the rules are asked
first, nothing here can cancel a call for help, and all it can do is make the app ask one gentle question.
How it was trained and what it gets wrong: ai/MODEL_CARD.md. If its files or packages are missing, the app runs on the rules alone."""
import json, re, threading, unicodedata
from datetime import datetime
from functools import lru_cache
from pathlib import Path
import phrases

LOADED = datetime.now().timestamp()
AI = Path(__file__).parent / "ai"
_lock, _parts = threading.Lock(), {}

def parts():
    """The model, its word list and its limits, opened once. None when this computer cannot run it."""
    with _lock:
        if not _parts:
            try:
                import numpy, onnxruntime
                options = onnxruntime.SessionOptions()
                options.intra_op_num_threads, options.log_severity_level = 1, 3
                words = {w: i for i, w in enumerate((AI / "vocab.txt").read_text(encoding="utf-8").split("\n"))}
                run = onnxruntime.InferenceSession(str(AI / "encoder.onnx"), options, providers=["CPUExecutionProvider"])
                head = json.loads((AI / "head.json").read_text())
                _parts.update(np=numpy, run=run, words=words, head=head)
            except Exception as e:
                print("The meaning model is off, using the rules alone:", e)
                _parts["off"] = True
        return None if "off" in _parts else _parts

def pieces(text, words, most=64):
    """Split into the word pieces the encoder knows, longest first."""
    text = "".join(c for c in unicodedata.normalize("NFD", text.lower().replace("’", "'")) if unicodedata.category(c) != "Mn")
    out = []
    for word in re.findall(r"\w+|[^\w\s]", text):
        start, got = 0, []
        while start < len(word):
            end = len(word)
            while end > start and ("##" if start else "") + word[start:end] not in words:
                end -= 1
            if end == start:
                got = [words["[UNK]"]]
                break
            got.append(words[("##" if start else "") + word[start:end]])
            start = end
        out += got
    return [words["[CLS]"], *out[:most - 2], words["[SEP]"]]

def said(text):
    """"I'm not worried" is not a worry, so what they say is not there is left out."""
    s = phrases.plain(text)
    return phrases.DENIED.sub("", s) or s

@lru_cache(2000)
def read(text):
    """(the sentence as 384 numbers, the seven chances), or None when the model is off."""
    p = parts()
    if not p:
        return None
    np = p["np"]
    v, chances_ = p["run"].run(None, {"ids": np.array([pieces(said(text), p["words"])], np.int64)})
    return v / np.linalg.norm(v), chances_

def vector(text):
    """Sentences that mean the same land close together."""
    got = read(text)
    return got[0] if got else None

def chances(text):
    """How likely each moment is, adding up to 1: {"help": .81, "none": .07, ...}. None when the model is off."""
    got = read(text)
    return dict(zip(_parts["head"]["names"], got[1].tolist())) if got else None

def forget():
    """Open the files again, after training."""
    _parts.clear()
    read.cache_clear()

def guess(text, least=0):
    """The moment worth asking about, or None when it is less likely than our limit, or than `least`. Help comes first: when it is at all likely, that is the question."""
    c = chances(text)
    if not c or 1 - c["none"] < max(least, _parts["head"]["ask"]):
        return None
    if c["help"] >= _parts["head"]["help"]:
        return "help"
    return max((m for m in c if m != "none"), key=c.get)

def urgent(text):
    """More likely a call for help than everything else together."""
    c = chances(text)
    return bool(c) and c["help"] >= .5

def nearest(text, known):
    """(place in the list, how alike) for the phrase that means nearly the same, or None."""
    v = vector(text) if known and parts() else None
    if v is None:
        return None
    alike = [float(vector(p) @ v) for p in known]
    best = max(range(len(alike)), key=alike.__getitem__)
    return (best, alike[best]) if alike[best] >= parts()["head"]["same"] else None

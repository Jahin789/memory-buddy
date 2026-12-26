"""How often is it right, and what does it get wrong? Runs the app's own code on sentences it was never trained on.

    python ai/evaluate.py               # about a minute; the two locked sets need no download
    python ai/evaluate.py --locked-1    # only the first locked set, with every sentence it got wrong

The rules alone are the app as it was before the model. Results are written to ai/results.json."""
import json, os, sys, tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
AI = Path(__file__).resolve().parent
sys.path[:0] = [str(AI.parent), str(AI)]
os.chdir(tempfile.mkdtemp())  # a throwaway saved day, never the real one
os.environ.pop("GEMINI_API_KEY", None)
import core, meaning, phrases

core.now = lambda: datetime(2026, 12, 26, 14, 0, tzinfo=core.TZ)
core.notify, core.phone_reached = lambda msg: None, lambda: True
core.add_example_day()
model = meaning.guess

def outcome(text, use_model):
    """What the app does: ("rule" or "asks", moment), ("careful", None) for medicine, or ("nothing", None)."""
    meaning.guess = model if use_model else lambda text, least=0: None
    if core.calls_for_help(text):
        return "rule", "help"
    answer, then = core.reply(text)
    if then and "wondered" in then:
        return "asks", then["moment"]
    if answer.startswith(core.NOT_ALONE):
        return "rule", core.moment_of(text)
    if core.about_medicine(text) and "ask" in answer:
        return "careful", None
    return "nothing", None

def locked(name, show):
    sets, table = json.loads((AI / "sentences.json").read_text(encoding="utf-8"))[name], {}
    for use_model in (False, True):
        right = noticed = 0
        rows = {}
        for moment, sentences in sets.items():
            got = [outcome(s, use_model) for s in sentences]
            n = sum(kind != "nothing" for kind, _ in got)
            r = sum(m == moment or moment == "help" and kind == "careful" for kind, m in got)
            rows[moment] = {"sentences": len(got), "right": len(got) - n if moment == "none" else r, "noticed": n}
            if moment != "none":
                right, noticed = right + r, noticed + n
            if show and use_model:
                for s, (kind, m) in zip(sentences, got):
                    if (m != moment and kind != "careful") if moment != "none" else kind != "nothing":
                        print(f"   {moment:9}-> {kind} {m or ''}: {s}")
        hard = sum(len(v) for k, v in sets.items() if k != "none")
        table["with the model" if use_model else "rules alone"] = {"hard": hard, "right": right, "noticed": noticed, "by_moment": rows}
    return table

def main():
    only = "--locked-1" in sys.argv
    results = {}
    for name in ("locked_1",) if only else ("locked_1", "locked_2"):
        results[name] = locked(name, only)
        for way, t in results[name].items():
            none, help_ = t["by_moment"]["none"], t["by_moment"]["help"]
            print(f"{name} {way:15} right moment {t['right']}/{t['hard']} | noticed at all {t['noticed']}/{t['hard']} | "
                  f"help: right {help_['right']}, noticed {help_['noticed']} of {help_['sentences']} | left ordinary talk alone {none['right']}/{none['sentences']}")
    if only:
        return
    import numpy as np, train
    public, head = train.split(), meaning.parts()["head"]
    def asks(sentences):
        z = train.vectors(sentences) @ np.array(head["weights"]).T + np.array(head["bias"])
        p, names = train.soft(z), head["names"]
        hot = 1 - p[:, names.index("none")] >= head["ask"]
        rules = np.array([bool(phrases.calls_for_help(s) or phrases.moment(s)) for s in sentences])
        return hot, rules, hot & (p[:, names.index("help")] >= head["help"])
    for name in ("test_talk", "test_calm"):
        hot, rules, helps = asks(public[name])
        results[name] = {"sentences": len(hot), "rules_react": int(rules.sum()), "model_would_ask": int((hot & ~rules).sum()), "of_these_about_help": int((helps & ~rules).sum())}
        print(name, results[name])
    people = [s for v in public["test_people"].values() for s in v]
    hot, rules, _ = asks(people)
    results["test_people"] = {"sentences": len(people), "rules_react": int(rules.sum()), "rules_or_model": int((hot | rules).sum())}
    print("test_people (sad, worried or confused, labelled by others)", results["test_people"])
    taught = [t for t in json.loads((AI / "sentences.json").read_text(encoding="utf-8"))["taught"] if t["use"] == "test"]
    A, B, talk = train.vectors([t["phrase"] for t in taught]), np.array([train.vectors(t["other_ways"]) for t in taught]), train.vectors(public["test_talk"])
    hit = [[(b @ A.T).argmax() == i and (b @ A.T).max() >= head["same"] for b in B[i]] for i in range(len(A))]
    results["taught"] = {"phrases": len(A), "other_ways": int(np.size(hit)), "recognised": int(np.sum(hit)),
                         "mistaken_per_1000_ordinary": round(float((talk @ A.T >= head["same"]).mean() * 1000), 2)}
    print("taught", results["taught"])
    (AI / "results.json").write_text(json.dumps(results, indent=1))

if __name__ == "__main__":
    main()

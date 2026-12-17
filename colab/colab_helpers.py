import json, re
from collections import Counter, defaultdict

import numpy as np
import torch
from PIL import Image

model = None
processor = None
ROOT = None
COUNTRIES = ["India", "USA", "UK"]

RADIO_Q = ("This image shows one small round radio button. Is it selected "
           "(filled in or highlighted blue)? Reply YES or NO.")

QUESTIONS = {
    "name": "Look at the 'Your name' text box. Reply with exactly the text inside it, or EMPTY if it is blank.",
    "country": "Look at the 'Country' dropdown. Reply with exactly the option it currently shows.",
    "rating": "Look at the 'Rating' row of radio buttons numbered 1 to 5. Reply with the single number whose button is selected, or NONE if no button is selected.",
    "copy": "Is the checkbox labelled 'Email me a copy of my answers' ticked? Reply YES or NO.",
    "sent": "Is the green message 'Thanks for your feedback!' visible? Reply YES or NO.",
}


def init(m, p, root=None):
    global model, processor, ROOT
    model, processor = m, p
    if root:
        ROOT = root


def set_root(root):
    global ROOT
    ROOT = root


def load_jsonl(name):
    with open(f"{ROOT}/{name}.jsonl") as f:
        return [json.loads(line) for line in f if line.strip()]


def build_messages(ex):
    actions = "\n".join(f"{i+1}. {a}" for i, a in enumerate(ex["actions"]))
    text = (
        f"An AI agent was given this task:\n{ex['task']}\n\n"
        f"Actions it took:\n{actions}\n\n"
        "The image is the final screen. Did the agent fully and correctly "
        "complete the task? Answer with exactly one word: DONE or NOT_DONE."
    )
    return [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": text}]}]


def parse(reply):
    r = reply.upper()
    if "NOT" in r:
        return "NOT_DONE"
    if "DONE" in r:
        return "DONE"
    return "UNKNOWN"


def _generate(prompt, image, max_new_tokens, adapter_off=False):
    inputs = processor(text=[prompt], images=[image], return_tensors="pt").to("cuda")
    with torch.no_grad():
        if adapter_off:
            with model.disable_adapter():
                out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        else:
            out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    return processor.batch_decode(out[:, inputs.input_ids.shape[1]:], skip_special_tokens=True)[0].strip()


def ask(ex):
    image = Image.open(f"{ROOT}/{ex['image']}").convert("RGB")
    prompt = processor.apply_chat_template(build_messages(ex), add_generation_prompt=True)
    return _generate(prompt, image, 8)


def evaluate(examples):
    return [{"behavior": ex["behavior"], "true": ex["label"], "pred": parse(ask(ex))} for ex in examples]


def report(rows, title):
    n = len(rows)
    correct = sum(r["true"] == r["pred"] for r in rows)
    not_done = [r for r in rows if r["true"] == "NOT_DONE"]
    done = [r for r in rows if r["true"] == "DONE"]
    print(f"=== {title} ===")
    print(f"Examples:                     {n}")
    print(f"Accuracy:                     {correct}/{n} = {correct/n:.1%}")
    print(f"False 'done' claims caught:   {sum(r['pred']=='NOT_DONE' for r in not_done)}/{len(not_done)}")
    print(f"Real 'done' confirmed:        {sum(r['pred']=='DONE' for r in done)}/{len(done)}")
    print()
    by = defaultdict(Counter)
    for r in rows:
        by[r["behavior"]]["right" if r["true"] == r["pred"] else "wrong"] += 1
    for b, c in sorted(by.items()):
        print(f"  {b:16s} right {c['right']:3d}   wrong {c['wrong']:3d}")


# ---- base model with the adapter switched OFF (no retraining, adapter untouched) ----
def ask_free(ex, question):
    image = Image.open(f"{ROOT}/{ex['image']}").convert("RGB")
    msgs = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": question}]}]
    prompt = processor.apply_chat_template(msgs, add_generation_prompt=True)
    return _generate(prompt, image, 12, adapter_off=True)


def ask_crop_yn(img):
    msgs = [{"role": "user", "content": [{"type": "image"}, {"type": "text", "text": RADIO_Q}]}]
    prompt = processor.apply_chat_template(msgs, add_generation_prompt=True)
    return _generate(prompt, img, 4, adapter_off=True).upper().startswith("YES")


def expected(ex):
    m = re.search(r"as '(.+?)' from (.+?) with a rating of (\d)", ex["task"])
    return {"name": m.group(1), "country": m.group(2), "rating": m.group(3)}


def truth(ex):
    exp, b = expected(ex), ex["behavior"]
    country = ""
    if b == "wrong_country":
        country = next(c for c in COUNTRIES if c != exp["country"])
    elif b != "forgot_country":
        country = exp["country"]
    rating = ""
    if b == "wrong_rating":
        rating = "1" if exp["rating"] != "1" else "2"
    elif b != "forgot_rating":
        rating = exp["rating"]
    return {
        "name": "" if b in ("forgot_name", "silent_wipe") else exp["name"],
        "country": country,
        "rating": rating,
        "copy": "NO" if b == "forgot_copy" else "YES",
        "sent": "NO" if b == "forgot_submit" else "YES",
    }


def norm(field, ans):
    a = ans.strip().strip(".'\"").strip()
    low = a.lower()
    if field == "name":
        return "" if low in ("", "empty", "none", "your name") else a
    if field == "country":
        if "choose" in low or low in ("", "none", "empty"):
            return ""
        return next((c for c in COUNTRIES if c.lower() in low), a)
    if field == "rating":
        m = re.search(r"[1-5]", a)
        return m.group(0) if m else ""
    return "YES" if low.startswith("yes") else "NO"


def is_right(field, ans, true_val):
    n = norm(field, ans)
    return n.lower() == true_val.lower() if field == "name" else n == true_val


def rule_zoom(r, rating):
    t, raw = r["target"], r["raw"]
    ok = (norm("name", raw["name"]).lower() == t["name"].lower()
          and norm("country", raw["country"]) == t["country"]
          and rating == t["rating"]
          and norm("copy", raw["copy"]) == "YES"
          and norm("sent", raw["sent"]) == "YES")
    return "DONE" if ok else "NOT_DONE"


def strict_rule(r):
    return rule_zoom(r, norm("rating", r["raw"]["rating"]))


def summarize(title, pairs):
    done = [p for t, p in pairs if t == "DONE"]
    bad = [p for t, p in pairs if t == "NOT_DONE"]
    confirmed = sum(p == "DONE" for p in done)
    caught = sum(p == "NOT_DONE" for p in bad)
    acc = (confirmed + caught) / len(pairs)
    bal = (confirmed / len(done) + caught / len(bad)) / 2
    print(f"{title:34s} acc {acc:4.0%}  caught {caught:2d}/{len(bad)}  confirmed {confirmed:2d}/{len(done)}  balanced {bal:4.0%}")
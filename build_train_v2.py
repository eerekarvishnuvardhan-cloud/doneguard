import json
import random
import shutil
from pathlib import Path

OUT = Path("data/dataset_v2")
(OUT / "images").mkdir(parents=True, exist_ok=True)


def read(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def add(records, src_root, prefix):
    out = []
    for r in records:
        new_name = f"{prefix}_{Path(r['image']).name}"
        shutil.copy(Path(src_root) / r["image"], OUT / "images" / new_name)
        r = dict(r)
        r["image"] = f"images/{new_name}"
        r["id"] = f"{prefix}_{r['id']}"
        r["source"] = prefix
        out.append(r)
    return out


form_train = add(read("data/dataset/train.jsonl"), "data/dataset", "form")
form_val = add(read("data/dataset/val.jsonl"), "data/dataset", "form")
form_test = add(read("data/dataset/test.jsonl"), "data/dataset", "form")

news = add(read("data/dataset_news/test.jsonl"), "data/dataset_news", "news")
random.Random(0).shuffle(news)
cut = int(len(news) * 0.8)
news_train, news_val = news[:cut], news[cut:]

splits = {
    "train": form_train + news_train,
    "val": form_val + news_val,
    "test_form": form_test,
}
for name, items in splits.items():
    random.Random(1).shuffle(items)
    (OUT / f"{name}.jsonl").write_text("\n".join(json.dumps(r) for r in items))
    done = sum(r["label"] == "DONE" for r in items)
    print(f"{name:10s}: {len(items):3d} examples, {done} DONE, {len(items) - done} NOT_DONE")
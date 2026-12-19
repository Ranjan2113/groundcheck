import hashlib
from pathlib import Path
from urllib.request import urlretrieve

ROOT = Path(__file__).resolve().parent
BASE = "https://huggingface.co/cross-encoder/nli-deberta-v3-small/resolve/fa2804872c3b4bd748f38c0185cc85775361e735/"
FILES = {
    "tokenizer.json": "5124ef2ead1a10a717703bc436de7f353da76d6340e4587719b42b1693707964",
    "onnx/model_quint8_avx2.onnx": "03c2221313dc0c3eac9cec1f746d1319d33f2c2901fcce1c0f08f4daac9b6dae",
}


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


if __name__ == "__main__":
    for name, expected in FILES.items():
        path = ROOT / "model" / Path(name).name
        path.parent.mkdir(exist_ok=True)
        if path.exists() and digest(path) == expected:
            continue
        tmp = path.with_suffix(".part")
        print("Downloading", name)
        urlretrieve(BASE + name, tmp)
        if digest(tmp) != expected:
            raise ValueError(f"Unexpected checksum for {name}")
        tmp.replace(path)

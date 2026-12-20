"""Run inside the owner's separate NED environment. One JSON line per turn."""
import json
from pathlib import Path
import re
import secrets
import sys


def main():
    sys.path.insert(0, str(Path.cwd()))
    import torch
    from ned.sample import (decode_tokens, encode_prompt, generate_temperature,
                            load_checkpoint, verify_tokenizer)
    from ned.tokenize import load_tokenizer

    torch.set_num_threads(2)
    model, config, fingerprint = load_checkpoint(Path("runs/train-100k"), torch.device("cpu"))
    data = Path("data/expanded100k")
    verify_tokenizer(data, fingerprint)
    tokenizer, info = load_tokenizer(data)
    ids = info["special_ids"]
    bos, eos, pad = (ids[name] for name in ("<bos>", "<eos>", "<pad>"))
    for line in sys.stdin:
        request = json.loads(line)
        prompt = request["prompt"]
        if not isinstance(prompt, str) or not 0 < len(prompt) <= 1000:
            raise ValueError("Invalid prompt")
        x = encode_prompt(tokenizer, prompt, config["context_length"], bos, eos)
        tokens = generate_temperature(model, x, 20 if request["voice"] else 64,
                                      0.8, 40, eos, pad, bos, secrets.randbits(32))
        text = decode_tokens(tokenizer, tokens)
        ends = list(re.finditer(r'[.!?]["”]?(?=\s|$)', text))
        if ends and ends[-1].end() > 3:
            text = text[:ends[-1].end()]
        print(json.dumps(text), flush=True)


if __name__ == "__main__":
    main()

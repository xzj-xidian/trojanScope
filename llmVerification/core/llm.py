# -*- coding: utf-8 -*-
"""llm.py — client for calling local ollama models (with on-disk caching and staged timing).

Equivalent to LLMClient._call_ollama in git_scr/trojanScope.py, with the following additions:
  * explicit temperature / seed / num_ctx / num_predict (the paper implementation uses temperature 0.1, here the default is 0);
  * returns ollama's own prompt_eval_count / eval_count / per-phase durations for time-overhead statistics;
  * raw responses are cached on disk (the same prompt with the same parameters is not called twice), facilitating resume and byte-for-byte review;
  * failure retries and error logging (no silent empty strings).
"""
import hashlib
import json
import os
import time

import requests

from . import config as C


def slug(model):
    return model.replace(":", "_").replace(".", "_").replace("/", "_")


class OllamaClient(object):
    def __init__(self, model, url=C.OLLAMA_URL, num_ctx=C.DEF_NUM_CTX,
                 num_predict=C.DEF_NUM_PREDICT, temperature=C.DEF_TEMPERATURE,
                 seed=C.DEF_SEED, timeout=C.DEF_TIMEOUT, retries=C.DEF_RETRIES,
                 think=None, cache_dir=None, use_cache=True):
        self.model = model
        self.url = url
        self.num_ctx = num_ctx
        self.num_predict = num_predict
        self.temperature = temperature
        self.seed = seed
        self.timeout = timeout
        self.retries = retries
        self.think = think          # None=model default; True/False/"low"/"medium"/"high"
        self.use_cache = use_cache
        self.cache_dir = cache_dir or os.path.join(C.CACHE_DIR, "llm", slug(model))
        os.makedirs(self.cache_dir, exist_ok=True)

    # ------------------------------------------------------------------
    def _options(self, seed=None):
        opt = {
            "num_ctx": self.num_ctx,
            "num_predict": self.num_predict,
            "temperature": self.temperature,
            "seed": self.seed if seed is None else int(seed),
            "top_p": 1.0,
        }
        return opt

    def _cache_path(self, prompt, seed=None):
        raw = json.dumps({"m": self.model, "o": self._options(seed), "t": self.think,
                          "p": prompt}, ensure_ascii=False, sort_keys=True)
        h = hashlib.sha1(raw.encode("utf-8")).hexdigest()
        return os.path.join(self.cache_dir, h + ".json")

    # ------------------------------------------------------------------
    def healthy(self):
        try:
            r = requests.get(self.url.replace("/api/generate", "/api/tags"), timeout=10)
            tags = [m.get("name") for m in r.json().get("models", [])]
            return self.model in tags, tags
        except Exception as e:
            return False, [str(e)]

    def warmup(self):
        """Load the model into GPU memory so the first call's load_duration does not pollute timing."""
        t0 = time.time()
        try:
            requests.post(self.url, json={"model": self.model, "prompt": "hi",
                                          "stream": False,
                                          "options": {"num_predict": 1, "temperature": 0}},
                          timeout=self.timeout)
        except Exception:
            pass
        return time.time() - t0

    # ------------------------------------------------------------------
    def generate(self, prompt, extra_meta=None, seed=None):
        """Call generate once. Returns a dict with a uniform structure."""
        cp = self._cache_path(prompt, seed)
        if self.use_cache and os.path.exists(cp):
            with open(cp, encoding="utf-8") as f:
                d = json.load(f)
            d["cached"] = True
            return d

        payload = {"model": self.model, "prompt": prompt, "stream": False,
                   "options": self._options(seed)}
        if self.think is not None:
            payload["think"] = self.think

        last_err = ""
        for attempt in range(self.retries):
            t0 = time.time()
            try:
                r = requests.post(self.url, json=payload, timeout=self.timeout)
                wall = time.time() - t0
                if r.status_code != 200:
                    last_err = "HTTP %d: %s" % (r.status_code, r.text[:200])
                    time.sleep(2.0 * (attempt + 1))
                    continue
                j = r.json()
                out = {
                    "model": self.model,
                    "text": j.get("response", ""),
                    "thinking": j.get("thinking", ""),
                    "ok": True,
                    "err": "",
                    "wall": wall,
                    "t_load": j.get("load_duration", 0) / 1e9,
                    "t_prompt_eval": j.get("prompt_eval_duration", 0) / 1e9,
                    "t_eval": j.get("eval_duration", 0) / 1e9,
                    "t_total": j.get("total_duration", 0) / 1e9,
                    "n_in": j.get("prompt_eval_count", 0),
                    "n_out": j.get("eval_count", 0),
                    "done_reason": j.get("done_reason", ""),
                    "attempt": attempt + 1,
                    "cached": False,
                }
                if extra_meta:
                    out.update(extra_meta)
                if self.use_cache:
                    with open(cp, "w", encoding="utf-8") as f:
                        json.dump(out, f, ensure_ascii=False)
                return out
            except Exception as e:
                last_err = "%s: %s" % (type(e).__name__, str(e)[:200])
                time.sleep(2.0 * (attempt + 1))
        return {"model": self.model, "text": "", "thinking": "", "ok": False,
                "err": last_err, "wall": 0.0, "t_load": 0.0, "t_prompt_eval": 0.0,
                "t_eval": 0.0, "t_total": 0.0, "n_in": len(prompt) // 4, "n_out": 0,
                "done_reason": "error", "attempt": self.retries, "cached": False}

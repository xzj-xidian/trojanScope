# -*- coding: utf-8 -*-
"""local_llm.py — local LLM calls (migrated from OllamaClient in core/llm.py).

Supports on-disk caching, health checks, and timeouts/retries; with --no-llm it falls back to the
RuleOnly baseline (no service call, empty verdict = keep the original Stage-1 decision), so the
whole pipeline runs end-to-end even without ollama.
"""
import os

from util import paths


class LocalLLM(object):
    def __init__(self, cfg, model=None, url=None, no_llm=False, cache_dir=None,
                 timeout=None, temperature=0.0, use_cache=True):
        s2 = cfg["sota"]["stage2"]
        self.model = model or s2["llm_model"]
        self.url = url or s2["ollama_url"]
        self.no_llm = bool(no_llm)
        self.cache_dir = paths.ensure(cache_dir or cfg["_paths"]["llm_cache"])
        self.timeout = timeout
        self.temperature = temperature
        self.use_cache = use_cache
        self._client = None

    def _client_or_none(self):
        if self.no_llm:
            return None
        if self._client is None:
            os.environ.setdefault("TS_OLLAMA_URL", self.url)
            from .core import llm as CLLM
            self._client = CLLM.OllamaClient(
                self.model, url=self.url, cache_dir=os.path.join(self.cache_dir, "llm"),
                use_cache=self.use_cache,
                **({"timeout": int(self.timeout)} if self.timeout else {}),
            )
        return self._client

    def healthy(self):
        c = self._client_or_none()
        if c is None:
            return True, ["no-llm baseline: no service call"]
        return c.healthy()

    def correct(self, prompt, seed=None):
        """Returns dict(text, ok, cached, err, mode)."""
        c = self._client_or_none()
        if c is None:
            return dict(text="", ok=True, cached=False, err="", mode="rule_only")
        try:
            res = c.generate(prompt, seed=seed)
            return dict(text=str(res.get("text", "") or res.get("response", "")),
                        ok=bool(res.get("ok", True)),
                        cached=bool(res.get("cached", False)),
                        err=str(res.get("err", "") or res.get("error", "") or ""),
                        mode="ollama")
        except Exception as exc:
            return dict(text="", ok=False, cached=False, err=str(exc), mode="ollama")

    def describe(self):
        return dict(model=self.model, url=self.url, no_llm=self.no_llm,
                    cache_dir=self.cache_dir)

# -*- coding: utf-8 -*-
"""collect_agent.py — second half of the agent path: after answers are written into the prompts, read them back and tally.

The user copies 00_TASK_BACKGROUND.txt to the agent, which opens each prompts/agent/<model>/<tag>/NNNN__*.txt
and writes the diff JSON after each <<<ANSWER-BELOW>>>. This script reads only the text after the marker; unanswered circuits are
skipped and listed in the progress output, so the whole process can be interrupted and resumed at any time. --answer-model decides which model directory to collect.
"""
import os

from . import config as C, scoring as S


def _opt(opts, key, default=None):
    return getattr(opts, key, default) if not isinstance(opts, dict) else opts.get(key, default)


def read_answer(path):
    """Return (status, text). status: ok / failed / pending."""
    if not os.path.isfile(path):
        return "pending", ""
    with open(path, encoding="utf-8", errors="replace") as fh:
        raw = fh.read()
    if C.MARK_ANSWER not in raw:
        return "pending", ""
    t = raw.rsplit(C.MARK_ANSWER, 1)[1].strip()
    if not t:
        return "pending", ""
    return ("failed", t) if t.lstrip().startswith("[[FAILED") else ("ok", t)


def progress(tag, model):
    """List unfinished files in this model's directory (writes nothing)."""
    P = C.paths_for(tag, model=model)
    state = S.load_state(tag)
    pending = []
    for m in state[0]["items"]:
        st, _ = read_answer(os.path.join(P["agent_prompts"], m["file"]))
        if st != "ok":
            pending.append((m["id"], m["file"], st))
    return dict(total=len(state[0]["items"]), done=len(state[0]["items"]) - len(pending),
                pending=pending)


def run(cfg, opts):
    tag = str(_opt(opts, "tag") or "en_verifier")
    model = str(_opt(opts, "answer_model") or _opt(opts, "llm_model") or "commercial-agent")
    if bool(_opt(opts, "list_only", False)):
        p = progress(tag, model)
        print("[agent] %s: %d/%d answered; %d pending"
              % (model, p["done"], p["total"], len(p["pending"])))
        for i, fn, st in p["pending"][:20]:
            print("  %04d %s (%s)" % (i, fn, st))
        return p

    P = C.paths_for(tag, model=model)
    state = S.load_state(tag)
    scorer = S.Scorer(cfg, state)
    records, skipped, labels = [], [], {}
    for m in state[0]["items"]:
        st, text = read_answer(os.path.join(P["agent_prompts"], m["file"]))
        if st != "ok":
            skipped.append((m["id"], m["file"], st))
            continue
        wall = S.elapsed_from(text)
        timing = dict(t_llm_wall=wall or 0.0, ok=(st == "ok"))
        # failed lines are also counted as "keep the original decision" to avoid cherry-picking; unparseable JSON naturally yields {}
        rec = scorer.score(m["id"], text, timing=timing, model=model, sink=labels)
        records.append(rec)

    summary, out = S.finalize(tag, model, records, "agent", labels=labels)
    print("[agent] %d/%d collected, %d skipped (unanswered/failed)"
          % (len(records), len(state[0]["items"]), len(skipped)), flush=True)
    if skipped:
        print("[agent] pending examples: %s" % ", ".join("%04d:%s" % (i, s)
                                                        for i, _, s in skipped[:8]))
    print("[agent] -> %s" % out)
    return summary

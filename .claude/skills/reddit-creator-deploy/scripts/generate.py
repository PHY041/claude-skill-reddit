#!/usr/bin/env python3
"""reddit-creator-deploy — turn a KOL roster + subreddit analysis into a
deployable creator network: KOL/KOC two layers, an account x subreddit
deployment matrix, and per-creator persona cards. READ-ONLY, deterministic,
stdlib-only. Compliance (Route A disclosed) is baked into every card.

Consumes reddit-kol-finder's kol_roster.json natively; also accepts a plain
creators list. Emits deployment_matrix.{json,md} + persona_cards.md.

Usage:
  python3 generate.py --roster kol_roster.json --subs subs.json \
      --brand "AcmeGear" --products "rig,cage,quick-release,monitor mount,light" \
      --out-dir out/
"""
from __future__ import annotations
import argparse, json, os, sys

MAX_PER_SUB = 3  # our creators per subreddit ceiling (avoid looking coordinated)


def die(msg, code=2):
    sys.stderr.write(f"ERROR: {msg}\n"); sys.exit(code)


def load_creators(roster_path):
    """Accept kol_roster.json (reddit_native[]) OR a plain [{...}] creators list."""
    if not os.path.exists(roster_path):
        die(f"--roster file not found: {roster_path}")
    data = json.load(open(roster_path))
    if isinstance(data, dict) and "reddit_native" in data:
        rows = data["reddit_native"]
    elif isinstance(data, list):
        rows = data
    else:
        die("roster must be kol_roster.json (has reddit_native[]) or a JSON list")
    out = []
    for r in rows:
        out.append({
            "handle": r.get("handle") or r.get("name") or "u/unknown",
            "subreddits": list(r.get("subreddits") or r.get("communities") or []),
            "tier": (r.get("tier") or "").upper(),
            "signals": r.get("signals") or {},
            "gear": list(r.get("gear") or []),
            "shooting_types": list(r.get("shooting_types") or []),
            "geo": r.get("geo") or r.get("real_location") or "",
            "profession": r.get("profession") or r.get("real_identity") or "",
        })
    return out


def load_subs(subs_path):
    """subs.json: {"videography": {"fit_score":3,"tolerance":"medium"}, ...}
       or a jsonl of {"sub":..,"verdict":{"fit_score":..}} (sweep_metrics)."""
    if not os.path.exists(subs_path):
        die(f"--subs file not found: {subs_path}")
    txt = open(subs_path).read().strip()
    fit = {}
    if txt.startswith("{"):
        for k, v in json.loads(txt).items():
            fit[k.lower()] = v if isinstance(v, dict) else {"fit_score": v}
    else:  # jsonl
        for line in txt.splitlines():
            if not line.strip():
                continue
            o = json.loads(line)
            vd = o.get("verdict") or {}
            fit[(o.get("sub") or vd.get("sub", "")).lower()] = {
                "fit_score": vd.get("fit_score"), "tolerance": vd.get("tolerance")}
    return fit


def layer_of(c):
    """KOL = established authority; KOC = grassroots. tier A -> KOL; else signals."""
    if c["tier"] == "A":
        return "KOL"
    if c["tier"] in ("B", "C"):
        return "KOC"
    up = (c["signals"] or {}).get("upvotes_total", 0)
    return "KOL" if up >= 200 else "KOC"


def rank_subs(c, fit):
    """Order a creator's subreddits by real brand-fit; unknown fit -> 0."""
    def score(s):
        f = fit.get(s.lower().replace("r/", ""), {})
        return f.get("fit_score") or 0
    return sorted(c["subreddits"], key=score, reverse=True)


def cadence(layer):
    return "1 帖 / 2-3 周 + 每周 3-5 真实评论" if layer == "KOL" \
        else "评论为主(每周 3-4) + 1 帖 / 3 周"


def build(creators, fit, brand, products):
    rows, over = [], {}
    for c in creators:
        layer = layer_of(c)
        ranked = rank_subs(c, fit) or ["(待定,依真实器材)"]
        main = ranked[0]
        secondary = ranked[1:3]
        for s in [main] + secondary:
            over[s] = over.get(s, 0) + 1
        rows.append({
            "handle": c["handle"], "layer": layer, "geo": c["geo"] or "?",
            "main_sub": main, "secondary_subs": secondary,
            "cadence": cadence(layer),
            "disclosure": "披露式送测大使:每条相关内容明示与 %s 的关系(FTC)" % brand,
            "profession": c["profession"] or "(补真人)",
        })
    saturated = {s: n for s, n in over.items() if n > MAX_PER_SUB}
    return rows, saturated


def write_outputs(rows, saturated, brand, products, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    kol = [r for r in rows if r["layer"] == "KOL"]
    koc = [r for r in rows if r["layer"] == "KOC"]
    dep = {"brand": brand, "products": products, "n_creators": len(rows),
           "n_kol": len(kol), "n_koc": len(koc), "max_per_sub": MAX_PER_SUB,
           "saturated_subs": saturated, "rows": rows}
    json.dump(dep, open(os.path.join(out_dir, "deployment_matrix.json"), "w"),
              ensure_ascii=False, indent=1)

    # deployment_matrix.md
    m = [f"# {brand} 创作者部署矩阵",
         f"\n创作者 {len(rows)} 名(KOL {len(kol)} · KOC {len(koc)})· 每社区≤{MAX_PER_SUB}人 · 发帖错峰 · **禁止我方创作者互相点赞评论**\n",
         "| 创作者 | 层 | 地理 | 主场 | 副场 | 节奏 | 披露要求 |",
         "|---|---|---|---|---|---|---|"]
    for r in rows:
        m.append(f"| {r['handle']} | {r['layer']} | {r['geo']} | {r['main_sub']} | "
                 f"{' · '.join(r['secondary_subs']) or '—'} | {r['cadence']} | 披露式(送测须FTC披露) |")
    if saturated:
        m.append("\n> ⚠️ **超载社区(>%d 人,需分散)**:%s" % (
            MAX_PER_SUB, ", ".join(f"{s}×{n}" for s, n in saturated.items())))
    m.append("\n## 合规底线\n- 真实身份+真实器材,遇品牌前已是社区成员\n"
             "- 有物质关联即 FTC 披露;门1允许发链接≠免披露\n"
             "- 创作者间不互动;同内容不多 sub 同发;关联身份不披露踩竞品=绝不")
    open(os.path.join(out_dir, "deployment_matrix.md"), "w").write("\n".join(m))

    # persona_cards.md
    p = [f"# {brand} 创作者人设卡(招募画像 · 真人到位后替换)\n"]
    for r in rows:
        p.append(f"## {r['handle']}  ·  {r['layer']}  ·  {r['geo']}")
        p.append(f"- **真实身份**:{r['profession']}")
        p.append(f"- **主场**:{r['main_sub']}  ·  **副场**:{' · '.join(r['secondary_subs']) or '—'}")
        p.append(f"- **社区匹配逻辑**:真实器材 ∩ 真实拍摄类型 ∩ 真实社区历史(需真人核验)")
        p.append(f"- **品牌关系**:{r['disclosure']}")
        p.append(f"- **节奏**:{r['cadence']}\n")
    open(os.path.join(out_dir, "persona_cards.md"), "w").write("\n".join(p))
    return dep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--roster", required=True, help="kol_roster.json or creators list")
    ap.add_argument("--subs", required=True, help="subreddit fit analysis (json/jsonl)")
    ap.add_argument("--brand", required=True)
    ap.add_argument("--products", default="", help="comma list of product lines")
    ap.add_argument("--out-dir", default="out")
    a = ap.parse_args()
    creators = load_creators(a.roster)
    if not creators:
        die("roster produced 0 creators", 3)
    fit = load_subs(a.subs)
    products = [x.strip() for x in a.products.split(",") if x.strip()]
    rows, saturated = build(creators, fit, a.brand, products)
    dep = write_outputs(rows, saturated, a.brand, products, a.out_dir)
    print(json.dumps({"n_creators": dep["n_creators"], "n_kol": dep["n_kol"],
                      "n_koc": dep["n_koc"], "saturated_subs": dep["saturated_subs"],
                      "out_dir": a.out_dir}, ensure_ascii=False))


if __name__ == "__main__":
    main()

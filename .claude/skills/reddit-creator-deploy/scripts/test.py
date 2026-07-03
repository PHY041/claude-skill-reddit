import json, subprocess, os, sys, tempfile
HERE=os.path.dirname(os.path.abspath(__file__))
def run():
    out=tempfile.mkdtemp()
    r=subprocess.run([sys.executable,"generate.py","--roster","fixtures/example_roster.json",
        "--subs","fixtures/subs_fit.json","--brand","AcmeGear","--products","兔笼,快装板","--out-dir",out],
        cwd=HERE,capture_output=True,text=True)
    assert r.returncode==0, f"exit {r.returncode}: {r.stderr}"
    m=json.loads(r.stdout)
    dep=json.load(open(os.path.join(out,"deployment_matrix.json")))
    # ★★ real assertions on shape + content
    assert dep["n_creators"]==5, dep["n_creators"]
    assert dep["n_kol"]+dep["n_koc"]==dep["n_creators"], "layer split must sum"
    assert dep["n_kol"]==2 and dep["n_koc"]==3, (dep["n_kol"],dep["n_koc"])
    # fit-based main-sub ranking: cine-shooter -> FX3 (fit5), wedding -> WeddingVideography (fit4>videography3)
    by={r["handle"]:r for r in dep["rows"]}
    assert by["u/(cine-shooter)"]["main_sub"]=="FX3", by["u/(cine-shooter)"]["main_sub"]
    assert by["u/(wedding-solo)"]["main_sub"]=="WeddingVideography", by["u/(wedding-solo)"]["main_sub"]
    # every row carries disclosure (compliance baked in)
    for row in dep["rows"]:
        assert "披露" in row["disclosure"], row
    # output files exist + non-empty
    for f in ("deployment_matrix.md","persona_cards.md","deployment_matrix.json"):
        p=os.path.join(out,f); assert os.path.getsize(p)>200, f
    print("PASS: 5 creators (2 KOL/3 KOC), fit-ranked mains, disclosure on every row, 3 files emitted")
run()

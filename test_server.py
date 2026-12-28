"""Offline regression tests; all tournament results are synthetic examples."""
import copy, json, tempfile, threading, unittest, urllib.request
from pathlib import Path
from unittest.mock import patch
import server as s

RANK = """<h2>Ranking after Round 2</h2><table>
<tr><th>Rank</th><th>SNo</th><th>Name</th><th>FED</th><th>Pts.</th></tr>
<tr><td>1</td><td>1</td><td>Example, Ada</td><td>TUR</td><td>2</td></tr>
<tr><td>2</td><td>2</td><td>Example, Ada</td><td>GER</td><td>1½</td></tr></table>"""
ROSTER = """<h2>Starting rank</h2><table>
<tr><th>No.</th><th>Name</th><th>FED</th><th>FideID</th></tr>
<tr><td>1</td><td>Example, Ada</td><td>TUR</td><td>1001</td></tr>
<tr><td>2</td><td>Example, Ada</td><td>GER</td><td>1002</td></tr>
<tr><td>3</td><td>Example, Deniz</td><td>SUI</td><td>1003</td></tr></table>"""
def player(name="Ada",source="Example, Ada",fide_id="",score=0):
    return dict(name=name,source=source,fide_id=fide_id,score=score,flag_country="auto")

class ScoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.patches=[patch.object(s,"history",{}),patch.object(s,"directory",{}),patch.object(s,"STATE_FILE",Path(self.tmp.name)/"skorlar.json"),patch.object(s,"state",s.clean(s.DEFAULT)),patch.object(s,"status",s.fresh_status()),patch.object(s,"generation",0),patch.object(s,"OFFICIAL_CACHE",{}),patch.object(s,"ROSTER_CACHE",{}),patch.object(s,"LIVE_CACHE",{})]
        for p in self.patches:
            p.start();self.addCleanup(p.stop)
        self.rank,self.r,_,_=s.parse_table(RANK)
        self.roster,_,_,_=s.parse_table(ROSTER,True)
        self.enriched=s.enrich_ranking(self.rank,self.roster)

    def test_studio_bounds(self):
        a=s.studio({"mode":"scene","w":800,"h":120,"x":1800,"y":1070,"effect":"bad","flash":"oops"})
        self.assertEqual((a["x"],a["y"]),(1120,960))
        self.assertEqual(a["effect"],"off")
        self.assertEqual(a["flash"],s.COLORS["flash"])
        self.assertEqual(s.clean({"players":[]})["studio"]["mode"],"strip")

    def test_results_and_history(self):
        s.state=s.clean({**s.DEFAULT,"players":[player("Ada","Example, Ada","1001")]})
        spec=s.spec_for(s.state)
        row=self.enriched[0]
        game=(s.name_key(row["name"]),s.name_key("Black, Example"),.5,.5)
        s.LIVE_CACHE[s.live_key(spec,3)]={"demo":[game]}
        base=([row],2,None,True,1,None)
        s.apply_source(spec,0,base,None)
        p=s.state["players"][0]
        self.assertEqual((p["score"],p["last_result"],p["result_round"]),(2.5,"draw",3))
        s.apply_source(spec,0,base,None)
        self.assertEqual(len(s.history["rapid"]),1)
        self.assertEqual(s.history["rapid"][0]["players"][0]["score"],0)
        s.apply_source(spec,0,([{**row,"score":2.5}],3,None,True,2,None),None)
        self.assertEqual(p["score"],2.5)
        self.assertEqual(p["last_result"],"draw")

    def test_source_unavailable_preserves_manual(self):
        s.state=s.clean({**s.DEFAULT,"players":[player(fide_id="1001",score=5)]})
        s.apply_source(s.spec_for(s.state),0,([self.enriched[0]],2,None,True,1,"Resmî tabloya ulaşılamadı"),None)
        self.assertEqual(s.state["players"][0]["score"],5)

    def test_title_filter_metadata(self):
        rows=s.parse_table('<table><tr><th>No.</th><th></th><th>Name</th><th>FED</th></tr><tr><td>1</td><td>GM</td><td>Ada Example</td><td>TUR</td></tr></table>',True)[0]
        self.assertEqual((rows[0]["title"],rows[0]["fed"]),("GM","TUR"))

    def test_partial_chess_results_does_not_hide(self):
        roster,_,_,full=s.parse_table(ROSTER+'<a href="?zeilen=99999">Show complete list</a>',True)
        self.assertFalse(full)
        self.assertEqual(s.match_player(player("Yeni","Another, Test"),[],roster,full)[0],"unknown")

    def test_fetch_complete_list_first(self):
        from email.message import Message
        from io import BytesIO
        stream=BytesIO(ROSTER.encode())
        stream.headers=Message()
        with patch.object(s.urllib.request,"urlopen",return_value=stream) as call:
            self.assertTrue(s.fetch_table(s.spec_for(s.state),True)[3])
            self.assertIn("zeilen=99999",call.call_args[0][0].full_url)

    def test_v9_migration_and_gradient(self):
        original=copy.deepcopy(s.state)
        original["studio"].pop("gradient")
        original["studio"].pop("endColor")
        original["players"][0]["score"]=7.5
        original["profiles"]["blitz"]=s.profile_snapshot(original)
        migrated=s.clean(original)
        self.assertEqual(migrated["players"][0]["score"],7.5)
        self.assertFalse(migrated["studio"]["gradient"])
        self.assertFalse(migrated["studio"]["results"])
        migrated["studio"].update(gradient=True,endColor="#123456")
        saved=s.clean(migrated)
        self.assertEqual(saved["studio"]["endColor"],"#123456")
        self.assertTrue(saved["studio"]["gradient"])
        self.assertFalse(saved["profiles"]["blitz"]["studio"]["gradient"])

    def test_quick_overlay_controls(self):
        keys=("clearBG","hideText","hideLogo")
        old=s.clean({})
        self.assertTrue(all(not old["studio"][k] for k in keys))
        old["studio"].update(clearBG=True,hideText=True,hideLogo=True,gradient=True)
        old.update(opacity=67,title="Test",logo_mode="knight")
        new=s.clean(old)
        self.assertTrue(all(new["profiles"]["rapid"]["studio"][k] for k in keys))
        self.assertTrue(new["studio"]["gradient"])
        self.assertEqual((new["opacity"],new["title"],new["logo_mode"]),(67,"Test","knight"))

    def test_defaults_and_validation(self):
        self.assertFalse(s.state["show_flags"])
        self.assertEqual(s.spec_for(s.state,"rapid")["chess_id"],"1562607")
        self.assertEqual(s.spec_for(s.state,"blitz")["chess_id"],"1562609")
        for url in ["123456","https://s3.chess-results.com/tnr123456.aspx?lan=1"]:
            self.assertEqual(s.chess_id(url),"123456")
        for url in ["https://chess-results.com.evil.test/tnr123.aspx","https://example.test/tnr123.aspx"]:
            with self.assertRaises(ValueError):s.chess_id(url)
        self.assertEqual(s.lichess_anchor("https://lichess.org/broadcast/example/ABCDEFGH"),"tour:ABCDEFGH")
        self.assertEqual(s.lichess_anchor("https://lichess.org/broadcast/example/round-1/ABCDEFGH"),"round:ABCDEFGH")

    def test_match_and_federation(self):
        self.assertEqual(self.r,2)
        self.assertEqual(self.enriched[1]["score"],1.5)
        self.assertEqual(self.enriched[1]["country"],"DE")
        self.assertEqual(s.match_player(player(),self.enriched,self.roster,True)[0],"ambiguous")
        status,_,row,entry=s.match_player(player(fide_id="1002"),self.enriched,self.roster,True)
        self.assertEqual((status,row["score"],entry["country"]),("found",1.5,"DE"))
        status,_,row,entry=s.match_player(player("Deniz","Deniz Example"),self.enriched,self.roster,True)
        self.assertEqual((status,row,entry["country"]),("found",None,"CH"))
        self.assertEqual(s.match_player(player(fide_id="9999"),self.enriched,self.roster,True)[0],"ambiguous")
        unknown=[dict(self.enriched[0],fide_id="")]
        self.assertEqual(s.match_player(player(fide_id="1001"),unknown,[],False)[0],"unknown")

    def test_missing_only_when_complete(self):
        p=player("Nobody","Unique, Unknown")
        self.assertEqual(s.match_player(p,self.enriched,self.roster,True)[0],"missing")
        self.assertEqual(s.match_player(p,self.enriched,self.roster,False)[0],"unknown")
        self.assertFalse(s.parse_table(ROSTER+"<p>Number of players: 200</p>",True)[3])
        self.assertFalse(s.parse_table(ROSTER+"<p>Page 1 of 3</p>",True)[3])
        self.assertEqual(s.match_player(p,[],[],False)[0],"unknown")

    def test_custom_cycle_and_failure(self):
        s.state=s.clean({**s.DEFAULT,"event":"cr-123","custom_events":[dict(name="Test",chess_url="123")],"players":[player(fide_id="1002",score=0),player("Deniz","Example, Deniz",score=0),player("Missing","Other, Player",score=3)]})
        spec=s.spec_for(s.state)
        self.assertFalse(spec["anchors"])
        with patch.object(s,"fetch_table",side_effect=lambda spec,roster=False:s.parse_table(ROSTER if roster else RANK,roster)):
            s.run_cycle(spec,0,10,True)
        self.assertEqual([p["score"] for p in s.state["players"]],[1.5,0,3])
        self.assertEqual([p["presence"] for p in s.state["players"]],["found","found","missing"])
        self.assertEqual(s.state["players"][0]["country"],"DE")
        self.assertEqual(s.state["profiles"]["cr-123"]["players"][0]["score"],1.5)
        with patch.object(s,"fetch_table",side_effect=ValueError("no source")):
            s.run_cycle(spec,0,10,True)
        self.assertEqual([p["score"] for p in s.state["players"]],[1.5,0,3])
        self.assertIn("yenilenemedi",s.status["roster_note"])

    def test_live_duplicate_name_not_guessed(self):
        spec=s.spec_for(s.state)
        pg='[Event "Test"]\n[Round "3"]\n[White "Ada Example"]\n[Black "Other Player"]\n[Result "1-0"]'
        games=s.parse_pgn_results(pg,3)
        self.assertEqual(len(games),1)
        s.LIVE_CACHE[s.live_key(spec,3)]={"test":games}
        self.assertEqual(s.live_bonus_for(spec,2,{"id:1001":self.enriched[0]},self.enriched),{})
        self.assertEqual(s.live_bonus_for(spec,2,{"id:1001":self.enriched[0]},self.enriched[:1]),{"id:1001":1})

    def test_http_profiles_and_assets(self):
        http=s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler)
        thread=threading.Thread(target=http.serve_forever,daemon=True);thread.start()
        self.addCleanup(http.server_close);self.addCleanup(http.shutdown)
        base="http://127.0.0.1:"+str(http.server_port)
        def get(path):
            with urllib.request.urlopen(base+path) as res:return res.read()
        def post(data):
            req=urllib.request.Request(base+"/api/state",data=json.dumps(data).encode(),headers={"Content-Type":"application/json"},method="POST")
            with urllib.request.urlopen(req) as res:return json.load(res)
        d=json.loads(get("/api/state"))["state"]
        d["players"][0]["score"]=6
        self.assertTrue(post(d)["ok"])
        d=json.loads(get("/api/state"))["state"]
        rapid=copy.deepcopy(d["profiles"]["rapid"])
        d["event"]="blitz";d["players"][0]["score"]=1;d["show_flags"]=True
        self.assertTrue(post(d)["ok"])
        d=json.loads(get("/api/state"))["state"]
        self.assertEqual(d["profiles"]["rapid"]["players"][0]["score"],6)
        self.assertEqual(d["profiles"]["blitz"]["players"][0]["score"],1)
        d.update(rapid);d["event"]="rapid"
        self.assertTrue(post(d)["ok"])
        d=json.loads(get("/api/state"))["state"]
        self.assertEqual(d["players"][0]["score"],6)
        self.assertFalse(d["show_flags"])
        defaults=json.loads(get("/api/defaults"))
        self.assertNotIn("players",defaults);self.assertFalse(defaults["show_flags"])
        self.assertTrue(get("/flags.png").startswith(b"\x89PNG"))
        self.assertGreater(len(json.loads(get("/flags.json"))["countries"]),200)
        self.assertIn(b"flags.json",get("/overlay"))

if __name__ == "__main__":
    unittest.main()

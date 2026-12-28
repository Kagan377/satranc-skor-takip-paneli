#!/usr/bin/env python3
"""Local-only OBS score overlay; Python standard library, no API key."""
import copy, json, re, threading, time, unicodedata, urllib.request, urllib.error, webbrowser, os, math, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from html.parser import HTMLParser
from urllib.parse import urlsplit
ROOT = Path(__file__).resolve().parent
STATE_FILE = ROOT / "skorlar.json"
LOGO_DIR = ROOT / "logos"
LOGO_LIMIT = 2 * 1024 * 1024
LOGO_PATTERN = re.compile(r"[a-f0-9]{64}\.(png|jpg|webp)")
HOST, PORT = "127.0.0.1", 8765
MANUAL_REFRESH_COOLDOWN=10
OFFICIAL_CACHE={}
INTERVALS=(10,15,30,60)
EVENTS = {"rapid":"1562607", "blitz":"1562609"}
BROADCASTS={"rapid":("QPqdheug","1ZIhM5nO"),"blitz":("vHMreyUz","J5hTt4CV")}
ROUND_LIMIT={"rapid":13,"blitz":19}
ROUND_MAP={}
LIVE_CACHE={}
LIVE_LOCK=threading.RLock()
LICHESS_BACKOFF=0
FONT_FAMILIES = ("Arial", "Inter", "Montserrat", "Barlow Condensed", "Oswald", "Manrope", "IBM Plex Sans")
FONT_FILES = ('inter.ttf', 'montserrat.ttf', 'barlow-condensed.ttf', 'oswald.ttf', 'manrope.ttf', 'ibm-plex-sans.ttf')
PLAYERS = [
 ("Yağız", "Erdogmus, Yagiz Kaan", 4.5), ("Ediz", "Gurel, Ediz", 4.5),
 ("Eray", "Kilic, Eray", 4), ("Baver", "Yilmaz, Baver", 4),
 ("CKG", "Gokerkan, Cem Kaan", 4), ("Atilla", "Kuru, Atilla", 3.5),
 ("Vahap", "Sanal, Vahap", 3), ("Taylan", "Ince, Taylan Ruzgar", 2.5)]
DEFAULT = dict(title="FIDE WORLD RAPID & BLITZ", subtitle="İSTANBUL · 2026",
 event="rapid", auto=False, group=True, background="#142b24", accent="#a9e4bc", opacity=95, font="Arial", refresh_interval=60, names_mode="wrap", names_per_row=3, scroll_speed=34, width_pct=100, height_ratio=18, text_pct=100,
 center_visible=True, show_title=True, show_subtitle=True, center_dividers=True, center_width=27.5, logo_mode="knight", logo_id="", logo_scale=17, names_color="#ffffff", brand_color="#ffffff",
 players=[dict(name=n, source=s, score=v) for n,s,v in PLAYERS])
APPEARANCE_KEYS = tuple(k for k in DEFAULT if k not in ("event","auto","refresh_interval","players"))
LOCK = threading.RLock()
def save():
    temp = STATE_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, STATE_FILE)
def clean(data):
    out = copy.deepcopy(DEFAULT)
    for k in ("title","subtitle"): out[k] = str(data.get(k,out[k]))[:90]
    out["event"] = data.get("event") if data.get("event") in EVENTS else "rapid"
    for k in ("auto","group","center_visible","show_title","show_subtitle","center_dividers"): out[k] = bool(data.get(k,out[k]))
    for k in ("background","accent","names_color","brand_color"):
        value = str(data.get(k,out[k]))
        if re.fullmatch(r"#[0-9a-fA-F]{6}",value): out[k]=value
    interval=int(data.get("refresh_interval",60))
    out["refresh_interval"]=interval if interval in INTERVALS else 60
    out["names_mode"] = data.get("names_mode") if data.get("names_mode") in ("wrap","scroll") else "wrap"
    out["names_per_row"] = max(1,min(3,int(data.get("names_per_row",3))))
    out["scroll_speed"] = max(15,min(80,int(data.get("scroll_speed",34))))
    out["font"] = data.get("font") if data.get("font") in FONT_FAMILIES else "Arial"
    out["width_pct"] = max(25,min(100,int(data.get("width_pct",100))))
    out["height_ratio"] = max(8,min(35,int(data.get("height_ratio",18))))
    out["text_pct"] = max(65,min(130,int(data.get("text_pct",100))))
    out["opacity"] = max(0,min(100,int(data.get("opacity",95))))
    out["center_width"] = max(12,min(50,float(data.get("center_width",27.5))))
    out["logo_scale"] = max(8,min(85,int(data.get("logo_scale",17))))
    logo_id = str(data.get("logo_id",""))
    if LOGO_PATTERN.fullmatch(logo_id) and (LOGO_DIR / logo_id).is_file(): out["logo_id"] = logo_id
    out["logo_mode"] = data.get("logo_mode") if data.get("logo_mode") in ("knight","image","none") else "knight"
    if out["logo_mode"]=="image" and not out["logo_id"]: out["logo_mode"]="knight"
    out["players"] = []
    for p in data.get("players",DEFAULT["players"])[:16]:
        score=float(str(p.get("score",0)).replace(",","."))
        if not 0 <= score <= 100: raise ValueError("Geçersiz puan")
        name=str(p.get("name","")).strip()[:48]
        if name: out["players"].append(dict(name=name,source=str(p.get("source","")).strip()[:100],score=score))
    return out
try: state = clean(json.loads(STATE_FILE.read_text(encoding="utf-8")))
except (OSError, ValueError, TypeError, KeyError): state = copy.deepcopy(DEFAULT)
status = dict(ok=False, text="Henüz kaynak kontrol edilmedi.", round=None, checked=None, updated=None, busy=False, missing=[], source_scores={}, source_updated=None, changes=[], live_round=None, live_note=None, live_bonus={}, official_checked=None, official_note=None, next_check=None)
manual_requested=False
generation=0
WAKE=threading.Event()

def norm(s):
    s = s.replace("ı","i").replace("İ","I")
    return "".join(c for c in unicodedata.normalize("NFKD",s.lower()) if c.isalnum() and not unicodedata.combining(c))

class TableParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows=[]; self.row=None; self.cell=None; self.words=[]; self.headings=[]; self.heading=None
    def handle_starttag(self,tag,attrs):
        if tag in ("h1","h2","h3","h4","h5"): self.heading=[]
        if tag=="tr": self.row=[]; self.cell=None
        elif tag in ("td","th") and self.row is not None: self.cell=[]
    def handle_data(self,data):
        self.words.append(data)
        if self.heading is not None: self.heading.append(data)
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ("h1","h2","h3","h4","h5") and self.heading is not None:
            self.headings.append(" ".join(self.heading)); self.heading=None
        if tag in ("td","th") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split())); self.cell=None
        elif tag=="tr" and self.row is not None:
            self.rows.append(self.row); self.row=None; self.cell=None

def parse_standings(html):
    p=TableParser(); p.feed(html)
    scores={}; columns=None
    for row in p.rows:
        keys=[norm(x) for x in row]
        if "name" in keys and any(x in keys for x in ("pts","points","score")):
            columns=(keys.index("name"), next(i for i,x in enumerate(keys) if x in ("pts","points","score")))
            continue
        if columns:
            ni,si=columns
            if max(ni,si)>=len(row): continue
            name=row[ni]; score=row[si].strip().replace(",",".").replace("½",".5")
            if not name or not re.fullmatch(r"\d+(?:\.\d+)?",score): continue
            val=float(score)
            if 0<=val<=30: scores[norm(name)]=val
    # Read the actual ranking heading, never the list of navigation links for all rounds.
    round_num=None
    for heading in p.headings:
        match=re.search(r"Rank(?:ing)?(?:\s+list)?\s+after\s+(?:Round|Rd\.)\s*(\d+)",heading,re.I)
        if match: round_num=int(match.group(1))
    source_update=re.search(r"Last\s+update\s*(\d{1,2}\.\d{1,2}\.\d{4}\s+\d{1,2}:\d{2}(?::\d{2})?)"," ".join(p.words),re.I)
    if len(scores)<5: raise ValueError("Puan tablosu okunamadı.")
    if round_num is not None and max(scores.values())>round_num: round_num=None
    return scores, round_num, source_update.group(1) if source_update else None

def fetch(event):
    errors=[]
    for host in ("s3.chess-results.com","chess-results.com"):
        url=f"https://{host}/tnr{EVENTS[event]}.aspx?lan=1&art=1&flag=30"
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"OBSChessScore/1.0", "Accept":"text/html","Cache-Control":"no-cache","Pragma":"no-cache"})
            with urllib.request.urlopen(req,timeout=6) as r:
                html=r.read(4_000_000).decode(r.headers.get_content_charset() or "utf-8",errors="replace")
            return parse_standings(html)
        except urllib.error.HTTPError as ex:
            if ex.code==429: raise ValueError("Chess-Results hız sınırına ulaşıldı; sonraki kontrolde tekrar denenecek.")
            errors.append(str(ex))
        except Exception as ex: errors.append(str(ex))
    raise ValueError("Kaynak okunamadı: "+errors[-1][:160])

def fetch_cached(event,interval,force=False):
    """Refresh the official table less frequently than lightweight live results."""
    cached=OFFICIAL_CACHE.get(event)
    now=time.time()
    if cached and not force and now-cached[0]<max(25,interval):
        return (*cached[1],cached[0],"Resmî tablo önbellekten; canlı maç sonucu ayrıca kontrol ediliyor.")
    try:
        data=fetch(event)
        if cached and cached[1][1] is not None and (data[1] is None or data[1]<cached[1][1]):
            return (*cached[1],cached[0],"Kaynak eski tur döndürdü; son başarılı resmî veri korunuyor.")
        OFFICIAL_CACHE[event]=(time.time(),data)
        return (*data,OFFICIAL_CACHE[event][0],None)
    except Exception:
        if cached:
            return (*cached[1],cached[0],"Resmî tabloya ulaşılamadı; son başarılı resmî veri korunuyor.")
        raise

def lichess_get(path, kind):
    global LICHESS_BACKOFF
    if time.time()<LICHESS_BACKOFF: raise ValueError("Lichess geçici hız sınırı; daha sonra kontrol edilecek.")
    req=urllib.request.Request("https://lichess.org"+path,headers={"User-Agent":"OBSChessScore/1.0","Accept":kind})
    try:
        with urllib.request.urlopen(req,timeout=6) as res:
            return res.read(7_000_000).decode("utf-8",errors="replace")
    except urllib.error.HTTPError as ex:
        if ex.code==429: LICHESS_BACKOFF=time.time()+60
        raise

def find_rounds(anchor):
    if anchor in ROUND_MAP: return ROUND_MAP[anchor]
    d=json.loads(lichess_get("/api/broadcast/-/-/"+anchor,"application/json"))
    tour=d.get("tour",{})
    rounds=d.get("rounds") or tour.get("rounds")
    if not rounds:
        tid=tour.get("id")
        if not isinstance(tid,str) or not re.fullmatch(r"[A-Za-z0-9]{8}",tid):
            raise ValueError("Lichess turnuva kimliği bulunamadı.")
        data=json.loads(lichess_get("/api/broadcast/"+tid,"application/json"))
        rounds=data.get("rounds") or data.get("tour",{}).get("rounds")
    out={}
    for r in rounds or []:
        m=re.fullmatch(r"Round\s*(\d+)",str(r.get("name","")).strip(),re.I)
        rid=r.get("id")
        if m and isinstance(rid,str) and re.fullmatch(r"[A-Za-z0-9]{8}",rid): out[int(m.group(1))]=rid
    if not out: raise ValueError("Lichess tur listesi okunamadı.")
    ROUND_MAP[anchor]=out
    return out

def name_key(name):
    name=re.sub(r"^(GM|IM|FM|CM|WGM|WIM|WFM|WCM)\s+","",name.strip(),flags=re.I)
    words=re.findall(r"[^\W_]+",name,flags=re.UNICODE)
    return tuple(sorted(norm(w) for w in words if norm(w)))

def parse_pgn_results(pgn,round_num):
    # Only use completed PGN games. Never infer a result from the final position.
    games=[]; tags={}
    def flush():
        if not all(k in tags for k in ("White","Black","Result")): return
        vals={"1-0":(1,0),"0-1":(0,1),"1/2-1/2":(.5,.5),"½-½":(.5,.5)}.get(tags["Result"].strip())
        if vals is None: return
        declared=tags.get("Round","")
        if declared and re.match(r"^\d+",declared) and int(re.match(r"^\d+",declared).group())!=round_num: return
        w,b=name_key(tags["White"]),name_key(tags["Black"])
        if w and b and w!=b: games.append((w,b,vals[0],vals[1]))
    for line in pgn.splitlines():
        m=re.match(r'^\s*\[([A-Za-z0-9_]+)\s+"((?:[^"\\]|\\.)*)"\]\s*$',line)
        if not m: continue
        k,v=m.groups()
        if k=="Event" and tags:
            flush(); tags={}
        elif k=="White" and "White" in tags:
            flush(); tags={}
        tags[k]=v
    flush()
    return games

def combine_live(event,round_num,scores,players,failures=0,progress=None):
    if round_num is None or round_num>=ROUND_LIMIT[event]:
        return scores,{},None,"Canlı ek tur hesaplanmadı; resmî puanlar gösteriliyor."
    next_round=round_num+1
    with LIVE_LOCK:
        per_board=copy.deepcopy(LIVE_CACHE.get((event,next_round),{}))
    player_values={}
    for games in per_board.values():
        for white,black,wv,bv in games:
            player_values.setdefault(white,set()).add(wv)
            player_values.setdefault(black,set()).add(bv)
    combined=dict(scores);bonus={}
    for source in players:
        vals=player_values.get(name_key(source),set());key=norm(source)
        if key in combined and len(vals)==1 and combined[key]<=round_num:
            value=next(iter(vals));combined[key]+=value;bonus[source]=value
    note=f"Lichess {next_round}. tur · {len(bonus)} takip edilen kesinleşmiş sonuç"
    if progress is not None: note+=f" · {progress}/2 masa grubu kontrol edildi."
    if failures: note+=f" · {failures} masa grubu okunamadı; teyitli sonuçlar korunuyor."
    return combined,bonus,next_round,note

def enrich_live(event,round_num,scores,players,on_progress=None):
    # Independent board groups are read sequentially to respect Lichess rate limits.
    if round_num is None or round_num>=ROUND_LIMIT[event]:
        return combine_live(event,round_num,scores,players)
    next_round=round_num+1;cache_key=(event,next_round);failures=0
    for count,anchor in enumerate(BROADCASTS[event],1):
        try:
            rid=find_rounds(anchor).get(next_round)
            if not rid: raise ValueError("Bir sonraki tur bulunamadı.")
            pgn=lichess_get("/api/broadcast/round/"+rid+".pgn?clocks=false&comments=false","application/x-chess-pgn")
            results=parse_pgn_results(pgn,next_round)
            if results:
                with LIVE_LOCK:
                    per_board=LIVE_CACHE.setdefault(cache_key,{})
                    merged={(g[0],g[1]):g for g in per_board.get(anchor,[])}
                    merged.update({(g[0],g[1]):g for g in results})
                    per_board[anchor]=list(merged.values())
        except Exception:
            failures+=1
        if on_progress: on_progress(failures,count)
    return combine_live(event,round_num,scores,players,failures,2)

def apply_source(scores,round_num,source_updated,event,token,live_bonus=None,live_round=None,live_note=None,official_checked=None,official_note=None,complete=True,baseline=None):
    with LOCK:
        if token!=generation or state["event"]!=event: return
        if round_num is not None and status["round"] is not None and round_num<status["round"]:
            raise ValueError("Kaynak eski tur döndürdü; önceki skorlar korundu.")
        missing=[]; matched=0; changes=[]; source_scores={}
        for player in state["players"]:
            key=norm(player["source"])
            if key in scores:
                old=(baseline or {}).get(player["source"],player["score"]); new=scores[key]; matched+=1
                source_scores[player["source"]]=new
                if old!=new: changes.append(dict(name=player["name"],before=old,after=new))
                player["score"]=new
            else: missing.append(player["name"])
        if state["players"] and matched==0: raise ValueError("Hiçbir oyuncu eşleşmedi; kaynak adlarını kontrol et.")
        save()
        now=time.time()
        status.update(ok=not missing,text=f"{matched} oyuncu eşleşti · {len(changes)} puan değişti"+(" · Eksik: "+", ".join(missing) if missing else ""),
          round=round_num,checked=now if complete else status["checked"],updated=now,busy=not complete,missing=missing,source_scores=source_scores,source_updated=source_updated,changes=changes,live_bonus=live_bonus or {},live_round=live_round,live_note=live_note,official_checked=official_checked,official_note=official_note)

def run_cycle(event,token,players,interval,forced):
    # The two providers can run independently. Publish results as each becomes ready.
    # Never run multiple simultaneous Lichess requests.
    with LOCK: baseline={p["source"]:p["score"] for p in state["players"]}
    cached=OFFICIAL_CACHE.get(event)
    current={"base":(*cached[1],cached[0],"Son bilinen resmî veri") if cached else None}
    cycle_lock=threading.RLock()
    last_progress={"round":None,"failures":0,"count":0}
    def publish(complete=False):
        with cycle_lock:
            base=current["base"]
            if base is None:return
            scores,r,source_updated,ch,note=base
            active_progress=last_progress["round"]==r
            combined,bonus,live_round,live_note=combine_live(event,r,scores,players,last_progress["failures"] if active_progress else 0,last_progress["count"] if active_progress else None)
            apply_source(combined,r,source_updated,event,token,bonus,live_round,live_note,ch,note,complete,baseline)
    def live_job(base):
        scores,r,*_=base
        def on_progress(failures,count):
            with cycle_lock:
                last_progress.update(round=r,failures=failures,count=count)
                publish(False)
        return enrich_live(event,r,scores,players,on_progress)
    with ThreadPoolExecutor(max_workers=2) as pool:
        official_job=pool.submit(fetch_cached,event,interval,forced)
        initial=current["base"]
        live_job_future=pool.submit(live_job,initial) if initial is not None and initial[1] is not None else None
        fresh=official_job.result()
        with cycle_lock:
            current["base"]=fresh
            publish(False)  # official data can appear before the slower second source
        if live_job_future: live_job_future.result()
        if not live_job_future or (initial[1]!=fresh[1] and fresh[1] is not None):
            live_job(fresh)
        publish(True)
    with LIVE_LOCK:
        current_key=(event,fresh[1]+1) if fresh[1] is not None else None
        for key in list(LIVE_CACHE):
            if key[0]==event and key!=current_key: del LIVE_CACHE[key]

def loop():
    global generation,manual_requested
    while True:
        started=time.monotonic()
        with LOCK:
            active=state["auto"]; event=state["event"]; token=generation; players=[p["source"] for p in state["players"]]
            interval=state["refresh_interval"]; forced=manual_requested
            run=active or forced; manual_requested=False
            if run: status.update(busy=True,text="Bağlantılar kontrol ediliyor…",next_check=None)
        if run:
            try:
                run_cycle(event,token,players,interval,forced)
            except Exception as ex:
                with LOCK:
                    if token==generation:
                        status.update(ok=False,text=str(ex)+" · Son skorlar korunuyor.",checked=time.time(),busy=False)
        # Count from the start of each cycle, rather than waiting the full interval
        # after all network calls. Maintain a short minimum gap on slow responses.
        with LOCK:
            active=state["auto"]
            delay=max(3,state["refresh_interval"]-(time.monotonic()-started)) if active else 3600
            status["next_check"]=time.time()+delay if active else None
        WAKE.wait(delay); WAKE.clear()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,body,kind="application/json",code=200):
        if isinstance(body,dict): body=json.dumps(body,ensure_ascii=False).encode()
        elif isinstance(body,str): body=body.encode()
        self.send_response(code); self.send_header("Content-Type",kind+("; charset=utf-8" if kind.startswith("text/") or kind=="application/json" else ""))
        self.send_header("Cache-Control","no-store"); self.send_header("Content-Length",str(len(body)))
        self.send_header("X-Content-Type-Options","nosniff"); self.end_headers()
        try: self.wfile.write(body)
        except (BrokenPipeError,ConnectionResetError): pass
    def do_GET(self):
        path=urlsplit(self.path).path
        if path in ("/","/panel","/overlay"):
            self.reply((ROOT/("overlay.html" if path=="/overlay" else "panel.html")).read_bytes(),"text/html")
        elif path=="/fonts.css":
            self.reply((ROOT/"fonts.css").read_bytes(),"text/css")
        elif path.startswith("/fonts/") and path[7:] in FONT_FILES:
            self.reply((ROOT/"fonts"/path[7:]).read_bytes(),"font/ttf")
        elif path=="/api/defaults":
            self.reply({k:DEFAULT[k] for k in APPEARANCE_KEYS})
        elif path.startswith("/logos/") and LOGO_PATTERN.fullmatch(path[7:]) and (LOGO_DIR/path[7:]).is_file():
            ext=path.rsplit(".",1)[-1]
            self.reply((LOGO_DIR/path[7:]).read_bytes(), {"png":"image/png","jpg":"image/jpeg","webp":"image/webp"}[ext])
        elif path=="/api/state":
            with LOCK: self.reply(dict(state=copy.deepcopy(state),status=copy.deepcopy(status)))
        else: self.reply({"error":"Not found"},code=404)
    def do_POST(self):
        global state,generation,manual_requested
        if self.headers.get("Origin") not in (None,f"http://{HOST}:{PORT}",f"http://localhost:{PORT}"):
            return self.reply({"error":"Origin denied"},code=403)
        path=urlsplit(self.path).path
        try:
            if path=="/api/logo":
                n=int(self.headers.get("Content-Length",0))
                if not 0<n<=LOGO_LIMIT: raise ValueError("Görsel en fazla 2 MB olmalıdır.")
                raw=self.rfile.read(n)
                if raw.startswith(b"\x89PNG\r\n\x1a\n"): ext="png"
                elif raw.startswith(b"\xff\xd8\xff"): ext="jpg"
                elif len(raw)>=12 and raw[:4]==b"RIFF" and raw[8:12]==b"WEBP": ext="webp"
                else: raise ValueError("PNG, JPEG veya WebP görseli seç.")
                name=hashlib.sha256(raw).hexdigest()+"."+ext
                LOGO_DIR.mkdir(exist_ok=True)
                (LOGO_DIR/name).write_bytes(raw)
                self.reply({"ok":True,"logo_id":name})
            elif path=="/api/state":
                n=int(self.headers.get("Content-Length",0))
                if not 0<n<100_000: raise ValueError("Geçersiz veri boyutu")
                data=clean(json.loads(self.rfile.read(n)))
                with LOCK:
                    changed_event=state["event"]!=data["event"]
                    changed_auto=state["auto"]!=data["auto"]
                    changed_interval=state["refresh_interval"]!=data["refresh_interval"]
                    if changed_event:
                        status.update(round=None,checked=None,updated=None,missing=[],source_scores={},source_updated=None,changes=[],live_round=None,live_note=None,live_bonus={},official_checked=None,official_note=None,next_check=None,ok=False)
                    if data["auto"] and not changed_event:
                        for player in data["players"]:
                            if player["source"] in status["source_scores"]:
                                player["score"]=status["source_scores"][player["source"]]
                    state=data; generation+=1
                    status.update(busy=False)
                    if changed_event or changed_auto:
                        status["text"]="Otomatik güncelleme bekleniyor…" if state["auto"] else "Manuel mod · tek seferlik kaynak kontrolü yapabilirsin."
                    save()
                    if changed_event or changed_auto or changed_interval or (state["auto"] and not status["checked"]): WAKE.set()
                self.reply({"ok":True})
            elif path=="/api/refresh":
                with LOCK:
                    if status["busy"]:
                        self.reply({"ok":True,"message":"Kaynak zaten kontrol ediliyor."})
                        return
                    remaining=MANUAL_REFRESH_COOLDOWN-(time.time()-status["checked"]) if status["checked"] else 0
                    if remaining>0:
                        self.reply({"ok":True,"message":f"Tekrar kontrol için {math.ceil(remaining)} sn bekle."})
                        return
                    manual_requested=True
                    status.update(busy=True,text="Kaynak kontrolü sıraya alındı…")
                    WAKE.set()
                self.reply({"ok":True,"message":"Kontrol talebi alındı."})
            else: self.reply({"error":"Not found"},code=404)
        except Exception as ex: self.reply({"error":str(ex)},code=400)

if __name__=="__main__":
    httpd=ThreadingHTTPServer((HOST,PORT),Handler)
    threading.Thread(target=loop,daemon=True).start()
    print(f"OBS Skor Paneli: http://{HOST}:{PORT}/panel\nOBS Overlay: http://{HOST}:{PORT}/overlay\nBu pencereyi yayin boyunca acik tutun.",flush=True)
    if "--no-browser" not in __import__("sys").argv: webbrowser.open(f"http://{HOST}:{PORT}/panel")
    try: httpd.serve_forever()
    except KeyboardInterrupt: pass

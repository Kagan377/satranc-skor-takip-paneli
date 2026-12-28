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
ROSTER_CACHE={}
FLAG_META=json.loads((ROOT/"flags.json").read_text(encoding="utf-8"))
FLAG_CODES={c["code"] for c in FLAG_META["countries"]}
FED_CODES={c["alpha3"]:c["code"] for c in FLAG_META["countries"]}
FED_CODES.update(dict(GER="DE",ENG="GB",SCO="GB",WLS="GB",NIR="GB",NED="NL",SUI="CH",CRO="HR",DEN="DK",GRE="GR",POR="PT",SLO="SI",INA="ID",PHI="PH",VIE="VN",MAS="MY",MGL="MN",UAE="AE",KSA="SA",KUW="KW",SRI="LK",BAN="BD",NEP="NP",CAM="KH",MYA="MM",CHI="CL",PAR="PY",URU="UY",IRI="IR",BIH="BA",MNE="ME",KOS="XK",RSA="ZA",TPE="TW",HKG="HK",SUD="SD",PLE="PS",ALG="DZ",BUL="BG",LAT="LV",CZE="CZ",ROU="RO",UGA="UG"))
INTERVALS=(10,15,30,60)
EVENTS = {"rapid":"1562607", "blitz":"1562609"}
BROADCASTS={"rapid":("QPqdheug","1ZIhM5nO"),"blitz":("vHMreyUz","J5hTt4CV")}
ROUND_LIMIT={"rapid":13,"blitz":19}
ROUND_MAP={}
LIVE_CACHE={}
LIVE_HEALTH={}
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
 center_visible=True, show_title=True, show_subtitle=True, center_dividers=True, center_width=27.5, logo_mode="knight", logo_id="", logo_scale=17, names_color="#ffffff", brand_color="#ffffff", show_flags=False, hide_missing=False,
 players=[dict(name=n, source=s, score=v, fide_id="",flag_country="TR",country="",presence="unchecked",presence_detail="") for n,s,v in PLAYERS])
RANGES={"x":(0,1920,70),"y":(0,1080,60),"w":(160,1920,850),"h":(50,1080,160),"radius":(0,90,0),"duration":(300,5000,1600)}
for part in ("names","score","flag","result","title","subtitle","logo"):
    for suffix in ("X","Y","Scale"):
        RANGES[part+suffix]=(40,180,100) if suffix=="Scale" else (-400,400,0)
CHOICES={"mode":["strip","scene"],"layout":["horizontal","vertical"],"effect":["off","pulse","slide"],"align":["left","center","right"],"resultStyle":["symbol","number","letter"],"scoreFont":list(FONT_FAMILIES)+["inherit"]}
COLORS={"endColor":"#142b24","flash":"#b9f29d","win":"#9de2b3","draw":"#f4d58b","loss":"#ff9999"}
def studio(raw):
    obj={k:max(a,min(b,int(raw.get(k,d)))) for k,(a,b,d) in RANGES.items()}
    for k,opts in CHOICES.items():obj[k]=raw[k] if raw.get(k) in opts else opts[0]
    if "scoreFont" not in raw:obj["scoreFont"]="inherit"
    for k,d in COLORS.items():obj[k]=raw[k] if re.fullmatch("#[a-fA-F0-9]{6}",str(raw.get(k,""))) else d
    for flag in ("clearBG","hideText","hideLogo"):
        obj[flag]=bool(raw.get(flag,False))
    obj["gradient"]=bool(raw.get("gradient",False))
    obj["results"]=bool(raw.get("results",False))
    obj["x"]=min(obj["x"],1920-obj["w"]);obj["y"]=min(obj["y"],1080-obj["h"])
    return obj
DEFAULT["studio"]=studio({})
PROFILE_KEYS = tuple(k for k in DEFAULT if k!="event")
APPEARANCE_KEYS = tuple(k for k in PROFILE_KEYS if k not in ("auto","refresh_interval","players","hide_missing"))
BUILTIN_NAMES={"rapid":"İstanbul 2026 · Rapid Open","blitz":"İstanbul 2026 · Blitz Open"}
LOCK = threading.RLock()
def profile_snapshot(data):
    return {k:copy.deepcopy(data[k]) for k in PROFILE_KEYS}
def save():
    state["profiles"][state["event"]]=profile_snapshot(state)
    temp = STATE_FILE.with_suffix(".tmp")
    temp.write_text(json.dumps(dict(state,_history=history), ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, STATE_FILE)
def clean_profile(data):
    out = copy.deepcopy(DEFAULT)
    for k in ("title","subtitle"): out[k] = str(data.get(k,out[k]))[:90]
    out.pop("event",None)
    out["studio"]=studio(data.get("studio",{}))
    for k in ("auto","group","center_visible","show_title","show_subtitle","center_dividers","show_flags","hide_missing"): out[k] = bool(data.get(k,out[k]))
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
        fide=str(p.get("fide_id","")).strip()
        if fide and not re.fullmatch(r"[0-9]{1,12}",fide): raise ValueError("FIDE ID yalnızca rakam içermeli.")
        flag=str(p.get("flag_country","auto")).upper()
        if flag not in FLAG_CODES: flag="none" if flag=="NONE" else "auto"
        if name: out["players"].append(dict(name=name,source=str(p.get("source","")).strip()[:100],score=score,fide_id=fide,
          flag_country=flag,last_result="",result_round=None,country="",presence="unchecked",presence_detail=""))
    return out
def chess_id(value):
    text=str(value).strip()
    if re.fullmatch(r"[0-9]{1,12}",text): return text
    u=urlsplit(text if "://" in text else "https://"+text)
    host=u.hostname or ""
    if u.scheme not in ("http","https") or not (host=="chess-results.com" or re.fullmatch(r"(?:www|s[0-9]+)\.chess-results\.com",host)):
        raise ValueError("Chess-Results turnuva bağlantısı veya numarası gir.")
    m=re.fullmatch(r"/tnr([0-9]{1,12})\.aspx/?",u.path,re.I)
    if not m: raise ValueError("Chess-Results bağlantısında tnr...aspx turnuva numarası bulunamadı.")
    return m.group(1)
def lichess_anchor(value):
    value=str(value).strip()
    if not value: return None
    u=urlsplit(value if "://" in value else "https://"+value)
    if u.scheme not in ("http","https") or u.hostname not in ("lichess.org","www.lichess.org"): raise ValueError("Geçerli bir Lichess yayın bağlantısı gir.")
    parts=u.path.strip("/").split("/")
    if len(parts) not in (3,4) or parts[0]!="broadcast" or not re.fullmatch(r"[A-Za-z0-9]{8}",parts[-1]):
        raise ValueError("Lichess turnuva veya tur yayın bağlantısı gerekli.")
    return ("tour:" if len(parts)==3 else "round:")+parts[-1]
def clean(data):
    registry={}; raw=data.get("custom_events",[])
    if not isinstance(raw,list) or len(raw)>20: raise ValueError("En fazla 20 özel turnuva eklenebilir.")
    for item in raw:
        cid=chess_id(item.get("chess_url",""))
        key="cr-"+cid
        title=str(item.get("name","")).strip()[:100] or "Turnuva "+cid
        link=str(item.get("lichess_url","")).strip()[:500]
        lichess_anchor(link)
        registry[key]=dict(id=key,name=title,chess_url="https://chess-results.com/tnr"+cid+".aspx",lichess_url=link)
    out=clean_profile(data);out["custom_events"]=list(registry.values())
    valid=set(EVENTS)|set(registry)
    out["event"]=data.get("event") if data.get("event") in valid else "rapid"
    profiles=data.get("profiles",{})
    out["profiles"]={k:clean_profile(v) for k,v in profiles.items() if k in valid and isinstance(v,dict)} if isinstance(profiles,dict) else {}
    out["profiles"][out["event"]]=profile_snapshot(out)
    return out
def spec_for(data,event=None):
    event=event or data["event"]
    if event in EVENTS:
        return dict(key=event,chess_id=EVENTS[event],anchors=tuple("round:"+a for a in BROADCASTS[event]),limit=ROUND_LIMIT[event])
    item=next((x for x in data["custom_events"] if x["id"]==event),None)
    if not item:raise ValueError("Özel turnuva bulunamadı.")
    anchor=lichess_anchor(item["lichess_url"])
    return dict(key=event,chess_id=chess_id(item["chess_url"]),anchors=(anchor,) if anchor else (),limit=None)
def fresh_status():
    return dict(ok=False,text="Henüz kaynak kontrol edilmedi.",round=None,checked=None,updated=None,busy=False,missing=[],source_scores={},matched_scores={},source_updated=None,changes=[],live_round=None,live_note=None,live_bonus={},official_checked=None,official_note=None,next_check=None,roster_checked=None,roster_note=None)
try: state = clean(json.loads(STATE_FILE.read_text(encoding="utf-8")))
except (OSError, ValueError, TypeError, KeyError): state = clean(DEFAULT)
try:history=json.loads(STATE_FILE.read_text(encoding="utf-8")).get("_history",{})
except Exception:history={}
directory={}
def record(before,after,reason):
    if before["event"]!=after["event"]:return
    def scores(d):return [(p["name"],p["source"],p["fide_id"],p["score"]) for p in d["players"]]
    if scores(before)==scores(after):return
    log=history.setdefault(before["event"],[])
    log.insert(0,dict(time=time.time(),reason=reason,players=copy.deepcopy(before["players"])))
    del log[30:]
status=fresh_status()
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

def parse_table(html, roster=False):
    p=TableParser();p.feed(html)
    records=[];columns=None
    def column(keys,options):
        return next((i for i,k in enumerate(keys) if k in options),None)
    for row in p.rows:
        keys=[norm(x) for x in row]
        ni=column(keys,("name","player","playername","namefirstname"))
        si=column(keys,("pts","points","score","point"))
        fi=column(keys,("fideid","fideno","fideident","fideidnumber"))
        ci=column(keys,("fed","federation","country"))
        sn=column(keys,("sno","stno","startno","startnumber","no","nr"))
        if ni is not None and (si is not None or (roster and (fi is not None or ci is not None or sn is not None))):
            columns=(ni,si,fi,ci,sn);continue
        if not columns:continue
        ni,si,fi,ci,sn=columns
        if len(row)<=ni:continue
        def cell(i):return row[i].strip() if i is not None and i<len(row) else ""
        name=cell(ni)
        if not name or not any(c.isalpha() for c in name):continue
        score=None
        if si is not None:
            val=cell(si).replace(",",".").replace("½",".5")
            if re.fullmatch(r"(?:[0-9]+(?:\.[0-9]+)?|\.5)",val):
                score=float(val)
                if not 0<=score<=100:score=None
        if not roster and score is None:continue
        fide=cell(fi);fide=fide if re.fullmatch(r"[0-9]{1,12}",fide) and int(fide)>0 else ""
        start=cell(sn);start=start if re.fullmatch(r"[0-9]{1,8}",start) else ""
        fed=cell(ci).upper()
        country=FED_CODES.get(fed,fed if fed in FLAG_CODES else "")
        if country not in FLAG_CODES:country=""
        if roster and not (start or fide or re.fullmatch(r"[A-Z]{2,3}",fed)):continue
        title=next((c.upper() for c in row[:ni] if c.upper() in ("GM","IM","FM","CM","WGM","WIM","WFM","WCM")),"")
        rec=dict(name=name,title=title,fed=fed,score=score,fide_id=fide,start=start,country=country)
        if rec not in records:records.append(rec)
    if not records:raise ValueError("Başlangıç listesi okunamadı." if roster else "Puan tablosu henüz yayımlanmamış veya okunamadı.")
    round_num=None
    for heading in p.headings:
        m=re.search(r"(?:Rank(?:ing)?(?:\s+list)?|Standings)\s+after\s+(?:Round|Rd\.)\s*(\d+)",heading,re.I)
        if m:round_num=int(m.group(1))
    words=" ".join(p.words)
    updated=re.search(r"Last\s+update\s*(\d{1,2}\.\d{1,2}\.\d{4}\s+\d{1,2}:\d{2}(?::\d{2})?)",words,re.I)
    if round_num is not None and any(r["score"] is not None and r["score"]>round_num for r in records):round_num=None
    # Explicit pagination/count shortfall means absence must not be inferred.
    partial=bool(re.search(r"\bPage\s+\d+\s+(?:of|/)\s+(?:[2-9]|[1-9]\d+)\b|Next page|Show\s+complete\s+list",words,re.I))
    total=re.search(r"(?:Number of players|Total players|Participants)\s*:?\s*(\d+)",words,re.I)
    if total and int(total.group(1))>len(records):partial=True
    if roster and records and all(v["start"] for v in records):
        if max(int(v["start"]) for v in records)>len(records):partial=True
    return records,round_num,updated.group(1) if updated else None,not partial
def fetch_table(spec,roster=False):
    errors=[];incomplete=None
    for host,expand in (("s3.chess-results.com",True),("chess-results.com",True),("s3.chess-results.com",False),("chess-results.com",False)):
        url=f"https://{host}/tnr{spec['chess_id']}.aspx?lan=1&art={0 if roster else 1}&flag=30"
        if expand:url+=f"&tno={spec['chess_id']}&zeilen=99999"
        try:
            req=urllib.request.Request(url,headers={"User-Agent":"OBSChessScore/1.0","Accept":"text/html","Cache-Control":"no-cache","Pragma":"no-cache"})
            with urllib.request.urlopen(req,timeout=6) as r:
                html=r.read(6_000_000).decode(r.headers.get_content_charset() or "utf-8",errors="replace")
            result=parse_table(html,roster)
            if result[3]:return result
            if incomplete is None or len(result[0])>len(incomplete[0]):incomplete=result
        except urllib.error.HTTPError as ex:
            if ex.code==429:raise ValueError("Chess-Results hız sınırı; sonraki kontrolde tekrar denenecek.")
            errors.append(str(ex))
        except Exception as ex:errors.append(str(ex))
    if incomplete:return incomplete
    raise ValueError("Kaynak okunamadı: "+errors[-1][:160])
def fetch_cached(spec,interval,force=False):
    key=spec["chess_id"];cached=OFFICIAL_CACHE.get(key)
    now=time.time()
    if cached and not force and now-cached[0]<max(25,interval):
        return (*cached[1],cached[0],"Resmî tablo önbellekten; varsa canlı maçlar ayrıca kontrol ediliyor.")
    try:
        data=fetch_table(spec)
        if cached and cached[1][1] is not None and (data[1] is None or data[1]<cached[1][1]):
            return (*cached[1],cached[0],"Kaynak eski tur döndürdü; son başarılı resmî veri korunuyor.")
        OFFICIAL_CACHE[key]=(time.time(),data)
        return (*data,OFFICIAL_CACHE[key][0],None)
    except Exception:
        if cached:return (*cached[1],cached[0],"Resmî tabloya ulaşılamadı; son başarılı resmî veri korunuyor.")
        raise
def fetch_roster(spec,force=False):
    key=spec["chess_id"];cached=ROSTER_CACHE.get(key);now=time.time()
    if cached and not force and now-cached[0]<120:return (*cached[1],cached[0],True,None)
    try:
        data=fetch_table(spec,True);ROSTER_CACHE[key]=(time.time(),data)
        return (*data,ROSTER_CACHE[key][0],True,None)
    except Exception as ex:
        if cached:return (*cached[1],cached[0],False,"Katılımcı listesi yenilenemedi; önceki liste gösteriliyor.")
        return [],None,None,False,None,False,"Katılımcı listesine ulaşılamadı: "+str(ex)[:100]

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
    if anchor in ROUND_MAP and time.time()-ROUND_MAP[anchor][0]<300:return ROUND_MAP[anchor][1]
    kind,aid=anchor.split(":",1)
    d=json.loads(lichess_get(("/api/broadcast/" if kind=="tour" else "/api/broadcast/-/-/")+aid,"application/json"))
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
        m=re.fullmatch(r"(?:Round|Rd\.?|Tur)\s*(\d+)(?:\s*[-–:]\s*.*)?",str(r.get("name","")).strip(),re.I)
        rid=r.get("id")
        if m and isinstance(rid,str) and re.fullmatch(r"[A-Za-z0-9]{8}",rid): out[int(m.group(1))]=rid
    if not out: raise ValueError("Lichess tur listesi okunamadı.")
    ROUND_MAP[anchor]=(time.time(),out)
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

def player_key(p):
    return "id:"+p["fide_id"] if p.get("fide_id") else "name:"+norm(p.get("source",""))
def enrich_ranking(ranking,roster):
    result=[];names={};numbers={}
    for v in roster:
        nk=name_key(v["name"])
        names.setdefault(nk,[]).append(v)
        if v["start"]:numbers.setdefault((nk,v["start"]),[]).append(v)
    for r in ranking:
        nk=name_key(r["name"]);matches=numbers.get((nk,r["start"])) or names.get(nk,[])
        m=matches[0] if len(matches)==1 else None
        result.append({**r,"fide_id":r["fide_id"] or (m["fide_id"] if m else ""), "country":r["country"] or (m["country"] if m else "")})
    return result
def match_player(player,ranking,roster,roster_complete):
    # Presence from start list OR ranking; unique matches only, never apply a conflicting FIDE ID.
    fid=player.get("fide_id","");source=player.get("source","")
    def find(rows):
        if fid:
            hits=[r for r in rows if r["fide_id"]==fid]
            if hits:return hits
        if not source:return []
        exact=[r for r in rows if norm(r["name"])==norm(source)]
        return exact or [r for r in rows if name_key(r["name"])==name_key(source)]
    r=find(ranking);v=find(roster)
    if len(r)>1 or len(v)>1:return "ambiguous","Birden fazla eşleşme; FIDE ID gir.",None,None
    rec=r[0] if r else None;entry=v[0] if v else None
    if fid and any(x and x["fide_id"] and x["fide_id"]!=fid for x in (rec,entry)):
        return "ambiguous","İsim ve FIDE ID uyuşmuyor.",None,None
    if fid and rec and entry and name_key(rec["name"])!=name_key(entry["name"]):
        return "ambiguous","Puan ve katılımcı listesi farklı oyuncuları gösteriyor.",None,None
    if fid and (rec or entry) and not any(x and x["fide_id"]==fid for x in (rec,entry)):
        return "unknown","FIDE ID kaynakta doğrulanamadı; skor değiştirilmedi.",None,None
    if fid and rec and rec["fide_id"]!=fid:
        # The roster has verified the identity, but the ranking row cannot safely be attached.
        rec=None
    if rec or entry:
        verified=fid and any(x and x["fide_id"]==fid for x in (rec,entry))
        detail="FIDE ID ile eşleşti." if verified else ("Tam ad ile eşleşti; FIDE ID kaynakta görünmüyor." if fid else "Tam ad ile eşleşti.")
        if rec is None:detail+=" Puan tablosunda henüz skor yok."
        return "found",detail,rec,entry or rec
    if not fid and not source:return "unchecked","Tam ad veya FIDE ID gir.",None,None
    if fid and roster_complete and any(not r["fide_id"] for r in roster):
        return "unknown","Başlangıç listesinde tüm FIDE ID'ler yayımlanmamış.",None,None
    if roster_complete:return "missing","Okunan başlangıç listesinde eşleşme yok.",None,None
    return "unknown","Katılımcı listesi tam doğrulanamadı.",None,None
def live_key(spec,round_num):
    return (spec["key"],tuple(spec["anchors"]),round_num)
def live_bonus_for(spec,round_num,matched,ranking):
    if round_num is None or not spec["anchors"] or (spec["limit"] is not None and round_num>=spec["limit"]):return {}
    with LIVE_LOCK: per_board=copy.deepcopy(LIVE_CACHE.get(live_key(spec,round_num+1),{}))
    vals={}
    for games in per_board.values():
        for w,b,wv,bv in games:
            vals.setdefault(w,set()).add(wv);vals.setdefault(b,set()).add(bv)
    # Multiple ranking players with equivalent names cannot be resolved safely by PGN name alone.
    count={}
    for v in ranking:
        if v:count[name_key(v["name"])]=count.get(name_key(v["name"]),0)+1
    out={}
    for key,r in matched.items():
        if r and r["score"] is not None and r["score"]<=round_num:
            nk=name_key(r["name"]);v=vals.get(nk,set())
            if len(v)==1 and count[nk]==1:out[key]=next(iter(v))
    return out
def enrich_live(spec,round_num,on_progress=None):
    if round_num is None or not spec["anchors"] or (spec["limit"] is not None and round_num>=spec["limit"]):return
    next_round=round_num+1;failures=0;key=live_key(spec,next_round)
    for count,anchor in enumerate(spec["anchors"],1):
        started=time.monotonic()
        try:
            rid=find_rounds(anchor).get(next_round)
            if not rid:raise ValueError("Bir sonraki tur bulunamadı.")
            pgn=lichess_get("/api/broadcast/round/"+rid+".pgn?clocks=false&comments=false","application/x-chess-pgn")
            results=parse_pgn_results(pgn,next_round)
            if results:
                with LIVE_LOCK:
                    board=LIVE_CACHE.setdefault(key,{})
                    merged={(g[0],g[1]):g for g in board.get(anchor,[])};merged.update({(g[0],g[1]):g for g in results});board[anchor]=list(merged.values())
            LIVE_HEALTH[anchor]=dict(at=time.time(),ms=round((time.monotonic()-started)*1000),ok=True)
        except Exception as err:
            failures+=1
            LIVE_HEALTH[anchor]=dict(at=time.time(),ms=round((time.monotonic()-started)*1000),ok=False,error=str(err)[:100])
        if on_progress:on_progress(failures,count)
def apply_source(spec,token,base,roster_data,complete=True,progress=None,baseline=None,ranking_error=None):
    with LOCK:
        if token!=generation or state["event"]!=spec["key"]:return
        ranking,r,source_updated,_,official_checked,official_note=base if base else ([],None,None,False,None,ranking_error)
        roster,_,_,full,roster_checked,roster_fresh,roster_note=roster_data if roster_data else ([],None,None,False,None,False,"Katılımcı listesi bekleniyor…")
        if not full and roster:roster_note="Liste kısmi. Eşleşmeyen oyuncular gizlenmedi."
        if base and not base[3]:official_note=(official_note or "")+" Puan tablosu kısmi."
        if r is not None and status["round"] is not None and r<status["round"]:raise ValueError("Kaynak eski tur döndürdü; önceki skorlar korundu.")
        ranking=enrich_ranking(ranking,roster)
        if ranking or roster:
            rows=list(ranking)
            seen={(name_key(v["name"]),v["start"]) for v in ranking}
            rows.extend(v for v in roster if (name_key(v["name"]),v["start"]) not in seen)
            directory[spec["key"]]=rows
        results={};matched={}
        for p in state["players"]:
            key=player_key(p);res=match_player(p,ranking,roster,full and roster_fresh);results[key]=res
            if res[0]=="found" and res[2]:matched[key]=res[2]
        bonus=live_bonus_for(spec,r,matched,ranking)
        previous={}
        if r and spec["anchors"]:
            previous=live_bonus_for({**spec,"limit":None},r-1,{k:{**v,"score":0} for k,v in matched.items()},ranking)
        before={"event":state["event"],"players":copy.deepcopy(state["players"])}
        missing=[];changes=[];scores={};by_key={};found=0
        for p in state["players"]:
            key=player_key(p);presence,detail,rec,entry=results[key]
            # An incomplete/unavailable list never hides anyone or changes known scores.
            if presence=="unknown" and p.get("presence") in ("found","missing","ambiguous") and not roster_fresh:
                detail="Son doğrulama korunuyor · kaynak güncel değil."
                presence=p["presence"]
            p["presence"]=presence;p["presence_detail"]=detail
            if entry and entry.get("country"):p["country"]=entry["country"]
            if presence=="found":found+=1
            if presence=="missing":missing.append(p["name"])
            if rec and rec["score"] is not None and not (official_note and ("ulaşılamadı" in official_note or "eski tur" in official_note or "Son bilinen" in official_note) and key not in bonus):
                if key in bonus or key in previous:
                    val=bonus.get(key,previous.get(key))
                    p.update(last_result={1:"win",0:"loss",.5:"draw"}[val],result_round=r+int(key in bonus))
                elif p.get("result_round")!=r:p.update(last_result="",result_round=None)
                new=rec["score"]+bonus.get(key,0);old=(baseline or {}).get(key,p["score"])
                if new!=old:changes.append(dict(name=p["name"],before=old,after=new))
                p["score"]=new;by_key[key]=new;scores[p["source"] or p["fide_id"]]=new
        record(before,state,"Kaynak")
        save();now=time.time()
        live_round=r+1 if r is not None and spec["anchors"] and (spec["limit"] is None or r<spec["limit"]) else None
        live_note=f"Lichess {live_round}. tur · {len(bonus)} kesinleşmiş sonuç" if live_round is not None else ("Lichess bağlantısı eklenmedi; yalnızca Chess-Results kullanılıyor." if not spec["anchors"] else "Canlı ek tur hesaplanmadı.")
        if progress and live_round is not None:live_note+=f" · {progress[1]}/{len(spec['anchors'])} yayın grubu kontrol edildi"+(f" · {progress[0]} grup okunamadı." if progress[0] else ".")
        status.update(live_health=[LIVE_HEALTH[a] for a in spec["anchors"] if a in LIVE_HEALTH],ok=bool(base or roster_fresh),text=f"{found}/{len(state['players'])} oyuncu doğrulandı · {len(changes)} puan değişti"+(f" · {len(missing)} eşleşmedi" if missing else ""),
          round=r if base else status["round"],checked=now if complete else status["checked"],updated=now if by_key else status["updated"],busy=not complete,missing=missing,
          source_scores=scores,matched_scores=by_key,source_updated=source_updated,changes=changes,live_bonus={p["source"] or p["fide_id"]:bonus[player_key(p)] for p in state["players"] if player_key(p) in bonus},live_round=live_round,live_note=live_note,official_checked=official_checked,official_note=official_note,roster_checked=roster_checked,roster_note=roster_note)
        if ranking_error:status["text"]+=" · Puan tablosu okunamadı; son puanlar korunuyor."
def run_cycle(spec,token,interval,forced):
    # Three independent sources; use official scores as soon as available.
    with LOCK:baseline={player_key(p):p["score"] for p in state["players"]}
    cached=OFFICIAL_CACHE.get(spec["chess_id"]);roster_cached=ROSTER_CACHE.get(spec["chess_id"])
    current={"base":(*cached[1],cached[0],"Son bilinen resmî veri") if cached else None,
      "roster":(*roster_cached[1],roster_cached[0],False,"Önceki katılımcı listesi") if roster_cached else None,"progress":None,"error":None}
    cycle_lock=threading.RLock()
    def publish(complete=False):
        with cycle_lock:
            if current["base"] is not None or current["roster"] is not None:
                apply_source(spec,token,current["base"],current["roster"],complete,current["progress"],baseline,current["error"])
    def live_job(round_num):
        if round_num is None:return
        def progress(failures,count):
            with cycle_lock:
                if current["base"] and current["base"][1]==round_num:
                    current["progress"]=(failures,count);publish()
        enrich_live(spec,round_num,progress)
    with ThreadPoolExecutor(max_workers=3) as pool:
        of=pool.submit(fetch_cached,spec,interval,forced);rf=pool.submit(fetch_roster,spec,forced)
        initial=current["base"];live=pool.submit(live_job,initial[1]) if initial and initial[1] is not None and spec["anchors"] else None
        try:
            fresh=of.result()
            with cycle_lock:current["base"]=fresh;publish()
        except Exception as ex:
            fresh=None;current["error"]=str(ex)
        next_live=None
        if fresh and fresh[1] is not None and (not live or initial[1]!=fresh[1]):
            next_live=pool.submit(live_job,fresh[1])
        new_roster=rf.result()
        with cycle_lock:current["roster"]=new_roster;publish()
        if live:live.result()
        if next_live:next_live.result()
        if fresh and fresh[1] and spec["anchors"] and (state["studio"]["results"] or state["studio"]["effect"]!="off") and live_key(spec,fresh[1]) not in LIVE_CACHE and time.time()>=LICHESS_BACKOFF:
            enrich_live(spec,fresh[1]-1)
        if not current["base"] and not current["roster"][5]:raise ValueError(current["error"] or current["roster"][6])
        publish(True)
    with LIVE_LOCK:
        keep=live_key(spec,current["base"][1]+1) if current["base"] and current["base"][1] is not None else None
        for k in list(LIVE_CACHE):
            if k[0]==spec["key"] and k!=keep and (not keep or k[2]!=keep[2]-1):del LIVE_CACHE[k]

def loop():
    global generation,manual_requested
    while True:
        started=time.monotonic()
        with LOCK:
            active=state["auto"]; spec=spec_for(state); token=generation
            interval=state["refresh_interval"]; forced=manual_requested
            run=active or forced; manual_requested=False
            if run: status.update(busy=True,text="Bağlantılar kontrol ediliyor…",next_check=None)
        if run:
            try:
                run_cycle(spec,token,interval,forced)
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
        elif path in ("/studio.js","/studio.css"):
            self.reply((ROOT/path[1:]).read_bytes(),"text/javascript" if path.endswith("js") else "text/css")
        elif path=="/api/directory":
            with LOCK:self.reply(dict(event=state["event"],rows=directory.get(state["event"],[])))
        elif path=="/api/history":
            with LOCK:self.reply(dict(event=state["event"],items=history.get(state["event"],[])))
        elif path=="/fonts.css":
            self.reply((ROOT/"fonts.css").read_bytes(),"text/css")
        elif path.startswith("/fonts/") and path[7:] in FONT_FILES:
            self.reply((ROOT/"fonts"/path[7:]).read_bytes(),"font/ttf")
        elif path=="/flags.png":
            self.reply((ROOT/"flags.png").read_bytes(),"image/png")
        elif path=="/flags.json":
            self.reply((ROOT/"flags.json").read_bytes())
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
            if path=="/api/undo":
                with LOCK:
                    log=history.get(state["event"],[])
                    if not log or self.headers.get("X-Event")!=state["event"]:raise ValueError("Geri alınacak kayıt bulunamadı.")
                    state["players"]=log.pop(0)["players"];state["auto"]=False
                    generation+=1;manual_requested=False;status.clear();status.update(fresh_status())
                    status["text"]="Son değişiklik geri alındı · manuel mod"
                    save();WAKE.set()
                return self.reply({"ok":True})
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
            elif path in ("/api/state","/api/validate"):
                n=int(self.headers.get("Content-Length",0))
                if not 0<n<2_000_000: raise ValueError("Geçersiz veri boyutu")
                data=clean(json.loads(self.rfile.read(n)))
                if path=="/api/validate":return self.reply(data)
                with LOCK:
                    changed_event=state["event"]!=data["event"] or spec_for(state)!=spec_for(data)
                    changed_auto=state["auto"]!=data["auto"]
                    changed_interval=state["refresh_interval"]!=data["refresh_interval"]
                    old={player_key(p):p for p in state["players"]}
                    changed_players=set(old)!=set(player_key(p) for p in data["players"])
                    if changed_event:status.clear();status.update(fresh_status());manual_requested=False
                    if changed_event and state["event"] in data["profiles"]:
                        # Keep the most recent automatic scores while leaving a profile.
                        prior=data["profiles"][state["event"]]
                        if state["auto"] and prior["auto"]:
                            now_scores={player_key(p):p["score"] for p in state["players"]}
                            for person in prior["players"]:person["score"]=now_scores.get(player_key(person),person["score"])
                    if not changed_event:
                        for player in data["players"]:
                            key=player_key(player);prev=old.get(key)
                            if prev and prev["source"]==player["source"] and prev["fide_id"]==player["fide_id"]:
                                for k in ("presence","presence_detail","country"):player[k]=prev[k]
                                if player["score"]==prev["score"]:
                                    for k in ("last_result","result_round"):player[k]=prev.get(k)
                            if data["auto"] and key in status["matched_scores"] and prev and prev["source"]==player["source"]:
                                player["score"]=status["matched_scores"][key]
                    record(state,data,"Panel")
                    for key in list(history):
                        if key not in data["profiles"]:history.pop(key,None)
                    state=data;generation+=1
                    status.update(busy=False)
                    if changed_event or changed_auto or changed_players:
                        status["text"]="Otomatik güncelleme bekleniyor…" if state["auto"] else "Manuel mod · oyuncuları ve skoru tek seferlik kontrol edebilirsin."
                    save()
                    if changed_event or changed_auto or changed_interval or changed_players or (state["auto"] and not status["checked"]):WAKE.set()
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

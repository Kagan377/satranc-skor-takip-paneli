const parts={names:'İsimler',score:'Puanlar',flag:'Bayraklar',result:'Son sonuç',title:'Başlık',subtitle:'Alt başlık',logo:'Logo'};
function control(group,id,label,options,min,max){
 const input=el(options instanceof Object?'select':'input',{id});
 if(options instanceof Object)for(const [v,t] of Object.entries(options))input.add(new Option(t,v));
 else Object.assign(input,{type:options,...(min!=null?{min,max}:{})});
 const l=el('label',{textContent:label});l.append(input);$(group).append(l);return input
}
const part=control('parts','component','Bileşen',parts);
const bound={x:[0,1760],y:[0,1030],w:[160,1920],h:[50,1080],radius:[0,90],duration:[300,5000]};
for(const [k,t] of Object.entries({x:'X · px',y:'Y · px',w:'Genişlik',h:'Yükseklik',radius:'Köşe · px',duration:'Süre · ms'}))control('xywh'.includes(k)?'coords':'motion',k,t,'number',...bound[k]);
for(const k of ['X','Y','Scale'])control('parts','off'+k,k==='Scale'?'Boyut %':'Kaydırma '+k,'number',...(k==='Scale'?[40,180]:[-400,400]));
control('parts','align','İsim hizası',{left:'Sol',center:'Orta',right:'Sağ'});
control('parts','scoreFont','Puan fontu',{inherit:'İsimlerle aynı',...Object.fromEntries([...$('font').options].map(o=>[o.value,o.value]))});
control('motion','effect','Skor animasyonu',{off:'Kapalı',pulse:'Vurgu',slide:'Yukarı kaydır'});
control('motion','flash','Vurgu rengi','color');
control('result-options','results','Son maç','checkbox');
control('result-options','resultStyle','Gösterim',{symbol:'✓ / = / ×',letter:'G / B / M',number:'1 / ½ / 0'});
for(const [k,t] of Object.entries({win:'Galibiyet',draw:'Beraberlik',loss:'Mağlubiyet'}))control('result-options',k,t,'color');
const controls=[...document.querySelectorAll('.vgrid input,.vgrid select')].filter(i=>!i.closest('#searchbox')&&!['component','preset'].includes(i.id));
const keyOf=i=>i.id.startsWith('off')?part.value+i.id.slice(3):i.id;
function syncStudio(){
 if(!draft)return;
 for(const i of controls){const v=draft.studio[keyOf(i)];if(i.type==='checkbox')i.checked=v;else i.value=v}
 scenePreview(draft);
}
part.onchange=syncStudio;
function scenePreview(s){
 const a=s.studio,scene=a.mode==='scene';
 $('scene-tools').hidden=$('dragbox').hidden=!scene;
 for(const k of ['width_pct','height_ratio'])$(k).disabled=scene;
 if(!scene){$("stage").style.backgroundSize="0 0";return false} $("stage").style.backgroundSize="100% 100%";
 const width=$('stage').clientWidth;
 $('overlay-preview').style.height=width*9/16+'px';
 Object.assign($('dragbox').style,{left:a.x/19.2+'%',top:a.y/10.8+'%',width:a.w/19.2+'%',height:a.h/10.8+'%'});
 $('size-hint').textContent='Sahne modunda boyutları önizlemenin altından ayarla.';return true
}
function clampScene(){
 let a=draft.studio;
 for(const [k,[lo,hi]] of Object.entries(bound))a[k]=Math.max(lo,Math.min(hi,Math.round(a[k])));
 a.x=Math.min(a.x,1920-a.w);a.y=Math.min(a.y,1080-a.h);
}
for(const i of controls){
 i.oninput=()=>{if(!draft||i.value==='')return;
 draft.studio[keyOf(i)]=i.type==='checkbox'?i.checked:i.type==='number'?Math.max(+i.min,Math.min(+i.max,Math.round(+i.value))):i.value;
 clampScene();sizeUI();changed()};
 i.onchange=syncStudio
}
$('preset').onchange=e=>{
 if(!draft||!e.target.value)return;
 const v=e.target.value,vertical=v==='Dikey';
 const [background,accent,font]=({'Minimal':['#10141a','#ffffff','Inter'],'Modern':['#101c36','#60e5d3','Montserrat'],'Klasik':['#142b24','#a9e4bc','Arial'],'Dikey':['#15231f','#ffda86','Barlow Condensed']})[v];
 Object.assign(draft,{font,background,accent,names_color:'#ffffff',brand_color:'#ffffff',center_visible:v!=='Minimal',opacity:v==='Minimal'?75:95});
 Object.assign(draft.studio,{layout:vertical?'vertical':'horizontal',radius:v==='Modern'?18:0,w:vertical?420:880,h:vertical?700:156,mode:vertical?'scene':draft.studio.mode});
 clampScene();syncFields();changed();e.target.value=''
};
let gesture;
$('dragbox').onpointerdown=e=>{gesture={x:e.clientX,y:e.clientY,a:{...draft.studio},resize:e.target.tagName==='I'};$('dragbox').setPointerCapture(e.pointerId)};
$('dragbox').onlostpointercapture=()=>gesture=null;
$('dragbox').onpointermove=e=>{
 if(!gesture)return;
 const {a,resize,x,y}=gesture,k=1920/$('stage').clientWidth,dx=(e.clientX-x)*k,dy=(e.clientY-y)*k;
 Object.assign(draft.studio,resize?{w:Math.min(1920-a.x,a.w+dx),h:Math.min(1080-a.y,a.h+dy)}:{x:a.x+dx,y:a.y+dy});
 clampScene();syncStudio();changed()
};
let reference;
$('clearref').onclick=()=>{if(reference)URL.revokeObjectURL(reference);$('stage').style.backgroundImage='';$('stage').classList.remove('ref');$('reference').value=''};
$('reference').onchange=e=>{const f=e.target.files[0];if(f){$('clearref').click();reference=URL.createObjectURL(f);$('stage').style.backgroundImage='url('+reference+')';$('stage').classList.add('ref')}};
let liveEvent,rows=[],rowEvent,lastCheck;
function health(d){
 const s=d.status;liveEvent=d.state.event;
 const age=t=>t?Math.max(0,Math.round(Date.now()/1000-t))+' sn önce':'henüz veri yok';
 const warn=s.live_health?.some(x=>!x.ok)||!s.ok||!!s.roster_note||/ulaşılamadı|eski tur/.test(s.official_note||'')||/okunamadı/.test(s.live_note||'')||Date.now()/1000-s.official_checked>Math.max(90,d.state.refresh_interval*2);
 $('health').className=warn?'warn':'';
 $('health').textContent=(s.busy?'Kontrol ediliyor':!s.checked?'Kontrol bekleniyor':warn?'Kaynağı kontrol et':'Bağlantı güncel')+' · Puan tablosu '+age(s.official_checked)+' · Liste '+age(s.roster_checked);
 for(const [i,entry] of (s.live_health||[]).entries()){
  const label=entry.ok?entry.ms+' ms':entry.error;
  $('health').append(el('div',{textContent:'Lichess '+(i+1)+' · '+label+' · '+age(entry.at)}))
 }
 if(lastCheck!==s.checked||rowEvent!==liveEvent){lastCheck=s.checked;if($('searchbox').open)directoryLoad()}
}
const fold=x=>String(x).replace(/ı/g,'i').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/[^\p{L}\d]/gu,'');
async function directoryLoad(){
 const d=await(await fetch('/api/directory')).json();rows=d.rows;rowEvent=d.event;
 for(const [id,k] of [['fed','fed'],['ranktitle','title']]){
 const v=$(id).value;$(id).replaceChildren(new Option('Tümü',''),...[...new Set(rows.map(r=>r[k]).filter(Boolean))].sort().map(x=>new Option(x,x)));$(id).value=v;if($(id).selectedIndex<0)$(id).selectedIndex=0
 }filterRows()
}
function filterRows(){
 if(!draft)return;
 const list=$('matches');list.replaceChildren();$('bulk').disabled=true;
 if(rowEvent!==draft.event||!rows.length){$('found').textContent='Seçili turnuva için önce Oyuncuları ve skorları kontrol et düğmesini kullan.';return}
 const q=$('query').value.trim().split(/\s+/).map(fold),lo=$('minpts').value,hi=$('maxpts').value;
 const matches=rows.filter(r=>q.every(t=>fold(r.name+' '+r.fide_id).includes(t))&&(!$('fed').value||r.fed===$('fed').value)&&(!$('ranktitle').value||r.title===$('ranktitle').value)&&(lo===''||r.score!=null&&r.score>=+lo)&&(hi===''||r.score!=null&&r.score<=+hi));
 const exists=r=>draft.players.some(p=>r.fide_id&&p.fide_id?r.fide_id===p.fide_id:fold(r.name)===fold(p.source));
 function add(rs){
 if(draft.event!==rowEvent)return;
 for(const r of rs)if(!exists(r)&&draft.players.length<16)draft.players.push({name:r.name,source:r.name,fide_id:r.fide_id,score:r.score??0,flag_country:'auto',country:r.country,presence:'found',presence_detail:'Turnuva listesinden eklendi.'});
 drawPlayers();changed();filterRows()
 }
 const n=Math.min(16-draft.players.length,matches.filter(r=>!exists(r)).length);
 $('found').textContent=matches.length+' eşleşme · '+draft.players.length+'/16 oyuncu';
 $('bulk').disabled=n<=0;$('bulk').textContent='İlk '+n+' yeni oyuncuyu ekle';$('bulk').onclick=()=>add(matches);
 for(const r of matches){
 const div=el('div',{className:'hit'});div.append(el('span',{textContent:[r.title,r.name,r.fed,r.fide_id,r.score==null?'':r.score+' puan'].filter(Boolean).join(' · ')}),el('button',{textContent:exists(r)?'Eklendi':'+ Ekle',disabled:exists(r)||draft.players.length>=16,onclick:()=>add([r])}));list.append(div)}
}
$('fetchlist').onclick=directoryLoad;$('searchbox').ontoggle=()=>{if($('searchbox').open)directoryLoad()};
for(const id of ['query','fed','ranktitle','minpts','maxpts'])$(id).oninput=filterRows;
async function logs(){
 const d=await(await fetch('/api/history')).json();
 $('timeline').replaceChildren(...d.items.map(i=>el('p',{className:'hit',textContent:new Date(i.time*1000).toLocaleString('tr-TR')+' · '+i.reason+' · '+i.players.map(p=>p.name+' '+p.score).join(', ')})));
 $('undo').disabled=!d.items.length||d.event!==draft.event
}
$('log').ontoggle=()=>{if($('log').open)logs()};
$('undo').onclick=async()=>{
 if(dirty||draft.event!==liveEvent){$('feedback').textContent='Önce taslağı uygula veya sayfayı yenile.';return}
 const r=await fetch('/api/undo',{method:'POST',headers:{'X-Event':draft.event}});
 $('feedback').textContent=r.ok?'Geri alındı · otomatik kontrol kapalı':(await r.json()).error;snapshot='';logs()
};
$('export').onclick=async()=>{
 try{
 const state=structuredClone(draft),logos={};state.profiles[state.event]=profileSnapshot(state);
 for(const p of Object.values(state.profiles)){
 if(!p.logo_id||logos[p.logo_id])continue;
 const r=await fetch('/logos/'+p.logo_id);if(!r.ok)throw Error('Logo okunamadı');
 const blob=await r.blob();logos[p.logo_id]=await new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result);reader.onerror=no;reader.readAsDataURL(blob)})
 }
 const a=el('a',{href:URL.createObjectURL(new Blob([JSON.stringify({version:9,state,logos})],{type:'application/json'})),download:'Skor-profilleri-v9.json'});a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
 }catch(e){$('feedback').textContent=e.message}
};
$('import').onclick=()=>$('jsonfile').click();
$('jsonfile').onchange=async e=>{
 const f=e.target.files[0];e.target.value='';if(!f)return;
 try{
 if(f.size>70000000)throw Error('Dosya çok büyük');
 const data=JSON.parse(await f.text());if(data.version!==9||!data.state?.players||!data.state?.profiles)throw Error('V9 profil dosyası gerekli.');
 if(!confirm('Tüm profiller taslakta değiştirilecek. Otomatik kontrol kapalı başlayacak. Devam edilsin mi?'))return;
 for(const [id,src] of Object.entries(data.logos||{})){
 if(!/^[a-f0-9]{64}\.(png|jpg|webp)$/.test(id)||!/^data:image\/(png|jpeg|webp);base64,/.test(src))throw Error('Geçersiz logo');
 const blob=await(await fetch(src)).blob(),res=await fetch('/api/logo',{method:'POST',body:blob});
 if(!res.ok||(await res.json()).logo_id!==id)throw Error('Logo doğrulanamadı')
 }
 const r=await fetch('/api/validate',{method:'POST',body:JSON.stringify(data.state)}),d=await r.json();if(!r.ok)throw Error(d.error);
 d.auto=false;for(const p of Object.values(d.profiles))p.auto=false;
 dirty=true;load(d);changed();$('feedback').textContent='Profiller taslakta. Kontrol edip yayına uygula.'
 }catch(err){$('feedback').textContent='İçe aktarılamadı · '+err.message}
};


const $=x=>document.getElementById(x), E=(tag,props={},...kids)=>{const n=document.createElement(tag);Object.assign(n,props);n.append(...kids);return n}, div=(c,...kids)=>E('div',{className:c},...kids),btn=(t,f,c='')=>E('button',{onclick:f,className:c,textContent:t}),copy=x=>JSON.parse(JSON.stringify(x));
const icon=path=>'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+path+'"/></svg>';
$('undo').innerHTML=icon('M9 4 3 10l6 6M4 10h10a7 7 0 0 1 7 7v2');$('expand').innerHTML=icon('M4 9V4h5m6 0h5v5m0 6v5h-5M9 20H4v-5');
const refs={};let polling=false,s=null,page=0,part='names',timer,tipButton,flags,defaults,historyItems=[],live=null,dirty=false,saving=false,epoch=0,historyKey='',loaded=false;
const format=n=>Number(n).toLocaleString('tr-TR'),log=()=>historyItems,content=$('content'),modal=$('modal');
const names={rapid:'İstanbul 2026 · Rapid',blitz:'İstanbul 2026 · Blitz'};
const profileSnapshot=d=>Object.fromEntries(Object.entries(d).filter(([k])=>!['profiles','custom_events','event'].includes(k)).map(([k,v])=>[k,copy(v)]));
const api=async(path,body,headers={})=>{
 const res=await fetch(path,body===undefined?{cache:'no-store'}:{method:'POST',headers,body:body instanceof Blob?body:JSON.stringify(body)});
 const d=await res.json();if(!res.ok)throw Error(d.error||'Sunucu hatası');return d
};
const warn=err=>notice(err.message||String(err));
function changed(){dirty=true;$('state').textContent='Taslak · henüz yayında değil';$('commit').disabled=false;$('cancel').hidden=false}
function events(){
 $('event').replaceChildren(...Object.entries(names).map(([k,v])=>new Option(v,k)),...s.custom_events.map(e=>new Option(e.name,e.id)));$('event').value=s.event
}
function load(d){s=copy(d);events();render()}
function statusView(){
 if(!live||!s)return;
 const d=live.status,t=x=>x?new Date(x*1000).toLocaleTimeString('tr-TR'):'—',same=live.state.event===s.event;
 const warning=!!(d.roster_note||d.official_note?.match(/eski tur|ulaşılamadı|kısmi/)||d.live_health?.some(h=>!h.ok)||(!d.ok&&d.checked));
 $('run').disabled=saving||same&&d.busy&&!dirty;
 $('round').textContent=!same?'Turnuva taslakta':d.busy?'Kontrol ediliyor…':d.round!=null?'Resmî tur '+d.round+' · '+t(d.checked):d.checked?'Kontrol · '+t(d.checked):'Kaynak bekleniyor';
 $('sync').className=warning?'error':'';
 $('sync').textContent=!same?'Kontrol seçtiğin turnuvayı yayına uygular.':(!d.checked&&!d.busy?'Henüz doğrulanmadı · kayıtlı veya örnek puanlar':d.text)+(warning?' · Kaynak uyarısı':'');
 if($('report')){
 const box=$('report');box.replaceChildren();
 if(!same){box.textContent='Veri için önce turnuvayı uygula.';return}
 const lines=[d.text,'Son puan tablosu alımı · '+t(d.official_checked),'Katılımcı listesi · '+t(d.roster_checked),d.source_updated?'Kaynağın yayın saati · '+d.source_updated:'',d.next_check?'Sonraki kontrol · '+t(d.next_check):'',d.official_note,d.roster_note,d.live_note,...(d.live_health||[]).map((h,i)=>'Lichess '+(i+1)+' · '+(h.ok?h.ms+' ms':h.error)+' · '+t(h.at)),...(d.changes||[]).map(c=>c.name+' '+format(c.before)+' → '+format(c.after))];
 for(const p of live.state.players){let v=p.fide_id?d.matched_scores?.['id:'+p.fide_id]:d.source_scores?.[p.source];if(v!=null)lines.push(p.name+' · '+format(v)+(p.score!==v?' (yayında '+format(p.score)+')':''))}
 for(const v of lines.filter(Boolean))box.append(E('p',{className:'sub',textContent:v}))
 }
}
async function poll(){
 if(polling)return;polling=true;const token=epoch;
 try{
 const d=await api('/api/state');if(token!==epoch||saving)return;
 const stateChanged=JSON.stringify(live?.state)!==JSON.stringify(d.state);
 live=d;
 if(!dirty&&(!s||stateChanged||!loaded)&&!modal.open&&!(content.contains(document.activeElement)&&document.activeElement.matches('input:focus,select:focus'))){
  if(s&&s.event===d.state.event&&page!==0&&JSON.stringify({...s,profiles:null,players:null})===JSON.stringify({...d.state,profiles:null,players:null})){
   s.players=d.state.players;s.profiles=d.state.profiles;preview()
  }else load(d.state);
  loaded=true
 }else if(stateChanged)loaded=false;
 statusView();
 if(s&&historyKey!==JSON.stringify([d.state.event,d.state.players]))await getHistory()
 }catch(e){$('sync').textContent='Yerel sunucuya ulaşılamadı · '+e.message}finally{polling=false}
}
async function getHistory(){
 const h=await api('/api/history');if(h.event!==live?.state.event)return;
 historyItems=h.items;historyKey=JSON.stringify([live.state.event,live.state.players]);$('undo').disabled=!h.items.length||s.event!==h.event;if(page===4)render()
}
async function commit(){
 if(!s||saving)return false;
 if(s.center_visible&&!s.studio.hideLogo&&s.logo_mode==='image'&&!s.logo_id){notice('Önce bir logo seç.');return false}
 saving=true;epoch++;document.querySelector('main').inert=true;
 try{
  await api('/api/state',s);const d=await api('/api/state');dirty=false;live=d;loaded=true;load(d.state);statusView();await getHistory();notice('Yayına uygulandı');return true
 }catch(e){warn(e);return false}finally{saving=false;document.querySelector('main').inert=false;statusView()}
}
async function check(){
 if(!s||saving)return;
 if(dirty&&!await commit())return;
 try{const d=await api('/api/refresh',{});notice(d.message);await poll()}catch(err){warn(err)}
}
async function undo(){
 if(dirty){notice('Önce taslağı uygula veya iptal et.');return}
 try{await api('/api/undo',{}, {'X-Event':s.event});epoch++;loaded=false;await poll();notice('Son değişiklik geri alındı · manuel mod')}catch(e){warn(e)}
}
function changeEvent(id){
 if(!s||s.event===id)return;
 s.profiles[s.event]=profileSnapshot(s);
 let next=copy(s.profiles[id]||profileSnapshot(s));
 if(!s.profiles[id]){
  next.auto=false;next.players.forEach(p=>p.score=0);
  if(!names[id]){next.title=s.custom_events.find(v=>v.id===id).name;next.subtitle=''}
 }
 for(const p of next.players)Object.assign(p,{country:'',presence:'unchecked',presence_detail:'',last_result:'',result_round:null});
 Object.assign(s,next,{event:id});changed();events();render();statusView()
}
function sourceSettings(){
 const custom=s.custom_events.find(v=>v.id===s.event);
 const link=custom?.chess_url||'https://chess-results.com/tnr'+(s.event==='rapid'?'1562607':'1562609')+'.aspx';
 content.append(div('action',E('h2',{textContent:'Canlı veri'}),btn('+ Turnuva',()=>editEvent(null),'text')));
 if(custom)content.append(div('line',btn('Turnuvayı düzenle',()=>editEvent(custom),'text'),btn('Kaldır',()=>{if(confirm('Bu profili taslaktan kaldırmak istiyor musun?')){changeEvent('rapid');s.custom_events=s.custom_events.filter(x=>x.id!==custom.id);delete s.profiles[custom.id];events();render()}},'danger')));
 content.append(row('Otomatik güncelle',s,'auto','checkbox','Açıp yayına uyguladığında kaynak puanları otomatik yayımlanır. Elle puan değiştirmek otomatik modu kapatır.'),row('Kontrol aralığı',s,'refresh_interval',{10:'10 saniye',15:'15 saniye',30:'30 saniye',60:'60 saniye'},'Canlı sonuçlar bu aralıkta kontrol edilir. Resmî tablo ve katılımcılar daha uzun süre önbellekte kalabilir.'),row('Listede olmayanları gizle',s,'hide_missing','checkbox','Sadece tam başlangıç listesinde eşleşmeyen isimler gizlenir. Belirsiz eşleşmeler korunur.'),E('p',{className:'sub',textContent:'“Kontrol et” önce taslağı kaydeder, sonra kaynak puanlarını yayına uygular.'}),E('a',{textContent:'Chess-Results tablosunu aç ↗',href:link+'?lan=1&art=1&zeilen=99999',target:'_blank',rel:'noopener noreferrer'}),group('Kaynak durumu',E('div',{id:'report',className:'break'})),group('Yayın profilleri',E('p',{className:'sub',textContent:'Tüm turnuvaları, puanları ve logoları bir JSON dosyasında taşı.'}),btn('Dışa aktar',()=>$('export').click(),'outline'),btn('İçe aktar',()=>$('import').click(),'outline')),div('line',btn('OBS adresini kopyala',copyURL,'text'),E('small',{textContent:location.origin+'/overlay',className:'break'})));
 statusView()
}
function editEvent(old){
 const fields=[],inputs={};
 for(const [k,label] of [['name','Turnuva adı'],['chess_url','Chess-Results bağlantısı veya numarası'],['lichess_url','Lichess yayını (isteğe bağlı)']]){
 const input=E('input',{id:'edit'+k,value:old?.[k]||'',placeholder:k==='chess_url'?'tnr bağlantısı veya numara':''});inputs[k]=input;fields.push(E('label',{htmlFor:input.id,textContent:label}),input)}
 const error=E('p',{className:'danger'});
 dialog(old?'Turnuvayı düzenle':'Turnuva ekle',...fields,error,btn('Taslağa ekle',async()=>{
 try{
 const entry=Object.fromEntries(Object.entries(inputs).map(([k,v])=>[k,v.value.trim()]));
 const result=await api('/api/validate',{custom_events:[entry],players:[]});const item=result.custom_events[0];
 const items=s.custom_events.filter(e=>e.id!==item.id);if(items.length>=20)throw Error('20 özel turnuva sınırına ulaştın.');
 s.custom_events=[...items,item];changed();changeEvent(item.id);events();modal.close();render()
 }catch(e){error.textContent=e.message}
 },'primary'))
}
async function copyURL(){try{await navigator.clipboard.writeText(location.origin+'/overlay');notice('OBS adresi kopyalandı')}catch{prompt('OBS adresi',location.origin+'/overlay')}}
async function uploadLogo(url){
 try{const blob=await(await fetch(url)).blob();if(blob.size>2097152)throw Error('En fazla 2 MB logo seçin.');const target=s,id=s.event;const d=await api('/api/logo',blob);if(s!==target||s.event!==id)return;s.logo_id=d.logo_id;s.logo_mode='image';changed();preview();notice('Logo taslağa eklendi')}catch(e){warn(e)}
}

function notice(t){clearTimeout(timer);$('float').textContent=t;$('float').hidden=false;timer=setTimeout(()=>$('float').hidden=true,2200)}
function hide(){tipButton=null;$('tip').hidden=true}
function info(t){
 const i=btn('',null,'info');i.setAttribute('aria-label','Bilgi: '+t);
 function show(){const tip=$('tip');tipButton=i;tip.textContent=t;tip.hidden=false;let r=i.getBoundingClientRect();tip.style.left=Math.max(10,Math.min(innerWidth-tip.offsetWidth-10,r.left-30))+'px';tip.style.top=(r.top>tip.offsetHeight+12?r.top-tip.offsetHeight-4:r.bottom+5)+'px'}
 i.onpointerenter=e=>{if(e.pointerType==='mouse')show()};i.onpointerleave=e=>{if(e.pointerType==='mouse')hide()};i.onfocus=()=>{if(i.matches(':focus-visible'))show()};i.onblur=hide;i.onclick=e=>{e.preventDefault();e.stopPropagation();show()};return i
}
document.addEventListener('pointerdown',e=>{if(e.target!==tipButton)hide()});addEventListener('scroll',hide,true);addEventListener('keydown',e=>{if(e.key==='Escape'){hide();if(modal.open)modal.close()}});$('sim').append(info('Bekleyen taslağı yayına uygular ve gerçek turnuva puanlarını getirir. Tekrar kontrol için en fazla 10 saniye beklenir.'));
function save(){changed()}
const layers=['clearBG','hideText','hideLogo'];
$('layersInfo').append(info('Şeffaf zemin, arka planı ve çizgileri kaldırır. Orta yazılar ve logo gizlendiğinde kendi logon için yer kalır. Bu alanı kapatmak için Görünüm → Başlık ve logo → Orta bölümü göster seçeneğini kapat.'));
for(const id of layers)$(id).onchange=()=>{
 if(!s)return;
 s.studio[id]=$(id).checked;changed();preview()
};
let testTimer=null;
function finishEffect(){
 clearTimeout(testTimer);testTimer=null;
 $('canvas').classList.remove('testing');
 $('tryEffect').textContent='Efektleri dene';
 $('tryEffect').setAttribute('aria-pressed','false');
}
$('tryEffect').onclick=()=>{
 if(testTimer!==null){preview();return}
 if(!s)return;
 const sample=copy(s);
 const visible=sample.players.filter(p=>p.name.trim()&&!(sample.hide_missing&&p.presence==='missing'));
 if(!visible.length){notice('Önce görünür bir oyuncu ekle.');return}
 const fallback=sample.studio.effect==='off';
 sample.demoEffect=true;
 $('tryEffect').textContent='Testi bitir';
 $('tryEffect').setAttribute('aria-pressed','true');
 $('canvas').classList.add('testing');
 $('frame').contentWindow.postMessage({type:'score-preview',state:sample,baseline:s},location.origin);
 notice(fallback?'Önizleme · Efekt kapalı, örnek renk vurgusu':'Önizleme · Yayın puanları değişmez');
 testTimer=setTimeout(preview,Math.max(2200,sample.studio.duration+450));
};
function preview(){
 if(!s)return;const a=s.studio,scene=a.mode==='scene',board=$('board'),frame=$('frame'),h=$('handle');
 for(const id of layers){
  const n=$(id);n.checked=!!a[id];n.disabled=id!=='clearBG'&&!s.center_visible
 }
 const restore=testTimer!==null;
 if(restore)finishEffect();
 $('tryEffect').disabled=false;
 $('canvas').classList.toggle('scene',scene);document.querySelector('aside').classList.toggle('large',scene);
 const w=board.clientWidth;
 frame.style.height=(scene?w*9/16:Math.max(48,Math.ceil(w*s.width_pct*s.height_ratio/10000)))+'px';
 board.style.backgroundImage=scene&&refs[s.event]?'url('+refs[s.event]+')':'';board.style.backgroundSize=scene&&refs[s.event]?'100% 100%':'20px 20px';
 h.hidden=!scene||page!==1;Object.assign(h.style,{left:a.x/19.2+'%',top:a.y/10.8+'%',width:a.w/19.2+'%',height:a.h/10.8+'%'});
 frame.contentWindow?.postMessage({type:'score-preview',state:s,restore},location.origin);
 $('undo').disabled=!log().length||s.event!==live?.state.event;
 if(!dirty){$('commit').disabled=true;$('cancel').hidden=true;$('state').textContent=s.auto?'Otomatik kontrol açık':'Manuel mod'}
}
$('frame').onload=preview;$('frame').src='/overlay?preview=1';addEventListener('resize',preview);
$('expand').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await $('canvas').requestFullscreen()}catch{notice('Büyütmek için telefonu yatay çevirin.')}};document.addEventListener('fullscreenchange',preview);

$('undo').onclick=undo;$('event').onchange=e=>changeEvent(e.target.value);$('run').onclick=check;$('commit').onclick=commit;
$('cancel').onclick=()=>{dirty=false;load(live.state);statusView()};

function switchTab(i){page=i;render();window.scrollTo(0,0)}
const nav=document.querySelector('nav');['Skorlar','Yerleşim','Görünüm','Kaynak','Geçmiş'].forEach((v,i)=>nav.append(btn(v,()=>switchTab(i))));
function select(opts,v,fn){const n=E('select');for(const [k,t] of Object.entries(opts))n.add(new Option(t,k));n.value=v;n.onchange=()=>fn(n.value);return n}
function field(label,node,tip){let box=div('help',E('span',{textContent:label}));if(tip)box.append(info(tip));node.setAttribute('aria-label',label);return div('setting',box,node)}
function group(title,...nodes){return E('details',{},E('summary',{textContent:title}),...nodes)}
function redraw(){let opened=[...content.querySelectorAll('details')].map(d=>d.open);render();content.querySelectorAll('details').forEach((d,i)=>d.open=!!opened[i])}
function row(label,obj,k,type,tip,refresh=false){
 const update=v=>{changed();obj[k]=v;preview();if(refresh)redraw()};
 let n;if(typeof type==='object')n=select(type,obj[k],v=>update(typeof obj[k]==='number'?+v:v));
 else {n=E('input',{type});if(type==='checkbox'){n.checked=obj[k];n.onchange=()=>update(n.checked)}else{n.value=obj[k]??'';n.oninput=()=>update(n.value)}}
 return field(label,n,tip)
}
function range(label,obj,k,min,max,unit='%',tip='',step=1){
 const n=E('input',{type:'range',min,max,step,value:obj[k]}),out=E('output',{textContent:obj[k]+unit}),r=field(label,n,tip);r.classList.add('slider');r.firstChild.append(out);
 n.oninput=()=>{changed();obj[k]=+n.value;out.textContent=n.value+unit;preview()};return r
}
function dialog(title,...nodes){modal.replaceChildren(div('line',E('h2',{textContent:title}),btn('Kapat',()=>modal.close(),'text')),...nodes);if(!modal.open)modal.showModal()}
function edit(i){
 const p=copy(s.players[i]||{name:'',source:'',fide_id:'',country:'',flag_country:'auto',score:0,last_result:''});
 const fields=[];for(const [k,t] of Object.entries({name:'Yayın adı',source:'Tam ad',fide_id:'FIDE ID'})){const n=E('input',{value:p[k],maxLength:k==='fide_id'?12:48,id:'edit'+k});n.oninput=()=>p[k]=k==='fide_id'?n.value=n.value.replace(/\D/g,''):n.value;fields.push(E('label',{textContent:t,htmlFor:n.id}),n)}
 const fl=select({auto:'Otomatik',none:'Bayraksız',...Object.fromEntries(flags.countries.map(c=>[c.code,c.name]))},p.flag_country,x=>p.flag_country=x);fl.id='fl';
 const commit=()=>{if(!p.name.trim())return $('editname').focus();p.name=p.name.trim();if(p.fide_id!==s.players[i]?.fide_id||p.source!==s.players[i]?.source)Object.assign(p,{presence:'unchecked',presence_detail:'',country:'',last_result:''});save(i<0?'Oyuncu eklendi':'Oyuncu düzenlendi');if(i<0)s.players.push(p);else s.players[i]=p;modal.close();render()};
 dialog(i<0?'Oyuncu ekle':'Oyuncuyu düzenle',E('p',{className:'sub',textContent:p.presence_detail||'Kaynağın tam adını veya FIDE ID bilgisini gir.'}),...fields,E('label',{textContent:'Bayrak',htmlFor:'fl'}),fl,div('line',i<0?btn('Listeden seç',search,'text'):btn('Oyuncuyu sil',()=>{save('Oyuncu silindi');s.players.splice(i,1);modal.close();render()},'danger'),btn('Kaydet',commit,'primary')))
}
async function search(){
 if(s.event!==live.state.event){notice('Önce turnuvayı uygula ve kontrol et.');return}
 let roster;try{const d=await api('/api/directory');if(d.event!==s.event)return;roster=d.rows}catch(e){warn(e);return}
 if(!roster.length){notice('Oyuncu listesini almak için önce Kontrol et düğmesine bas.');return}
 
 const q=E('input',{placeholder:'Ad veya FIDE ID',type:'search'}),list=div(''),min=E('input',{type:'number',placeholder:'En az puan',step:.5}),max=E('input',{type:'number',placeholder:'En çok puan',step:.5});
 const filter=(key,title)=>select({'':title,...Object.fromEntries(roster.map(r=>[r[key],r[key]]))},'',update);
 const fed=filter('fed','Tüm ülkeler'),title=filter('title','Tüm unvanlar'),bulk=btn('',null,'primary');
 const fold=v=>v.toLowerCase().replaceAll('ı','i').normalize('NFD').replace(/[\u0300-\u036f,]/g,'');
 function add(rows){save('Listeden eklendi');for(const r of rows.slice(0,16-s.players.length))s.players.push({name:r.name,source:r.name,fide_id:r.fide_id,score:r.score,flag_country:'auto',country:r.country,last_result:''});modal.close();render()}
 function update(){
 const rows=roster.filter(r=>q.value.split(' ').every(x=>fold(r.name+r.fide_id).includes(fold(x)))&&(!fed.value||r.fed===fed.value)&&(!title.value||r.title===title.value)&&(!min.value||r.score!=null&&r.score>=+min.value)&&(!max.value||r.score!=null&&r.score<=+max.value));
 const free=rows.filter(r=>!s.players.some(p=>p.fide_id&&r.fide_id?p.fide_id===r.fide_id:p.source===r.name));bulk.textContent='Yeni oyuncuları ekle ('+Math.min(16-s.players.length,free.length)+')';bulk.disabled=!free.length||s.players.length>=16;bulk.onclick=()=>add(free);list.replaceChildren();
 for(const r of rows){const b=btn(free.includes(r)?'Ekle':'Eklendi',()=>add([r]),'text');b.disabled=!free.includes(r)||s.players.length>=16;list.append(div('line match',E('span',{textContent:[r.title,r.name,r.fed,r.fide_id].filter(Boolean).join(' · ')+' · '+(r.score==null?'—':format(r.score))}),b))}
 if(!rows.length)list.textContent='Eşleşme bulunamadı.'
 }
 q.oninput=min.oninput=max.oninput=update;dialog('Turnuva katılımcıları',q,div('filters',fed,title,min,max),bulk,list);update()
}
function scores(){
 const add=btn('+ Oyuncu',()=>edit(-1),'primary');add.disabled=s.players.length>=16;
 content.append(div('action',E('h2',{textContent:'Oyuncular'}),div('tools',btn('Listede ara',search,'text'),add)));
 for(const [i,p] of s.players.entries()){
 const person=btn('',()=>edit(i),'person');person.append(E('span',{textContent:p.name}));person.firstChild.insertAdjacentHTML('beforeend',icon('M4 16 16 4l4 4L8 20H4zM13 7l4 4'));
 const status=({found:'Doğrulandı',missing:'Listede yok',unknown:'Doğrulanamadı',ambiguous:'Kimliği kontrol et'})[p.presence];
 if(status||s.studio.results&&p.last_result)person.append(E('small',{textContent:[status,s.studio.results&&p.last_result?({win:'Galibiyet',draw:'Beraberlik',loss:'Mağlubiyet'})[p.last_result]:''].filter(Boolean).join(' · '),title:p.presence_detail||''}));
 const pts=E('input',{type:'text',value:format(p.score),inputMode:'decimal'});pts.setAttribute('aria-label',p.name+' puanı');
 function set(v){if(!Number.isFinite(v)||v<0||v>100){pts.value=format(p.score);notice('0 ile 100 arasında puan gir');return}if(v!==p.score){save(p.name+' · '+format(p.score)+' → '+format(v));p.score=v;p.last_result='';if(s.auto){s.auto=false;notice('Elle puan girildi · otomatik kontrol taslakta kapandı')}if(person.querySelector('small'))person.querySelector('small').textContent=status||'';preview()}pts.value=format(p.score)}
 pts.onchange=()=>set(pts.value.trim()?Number(pts.value.replace(',','.')):NaN);pts.onfocus=()=>pts.select();pts.onkeydown=e=>{if(e.key==='Enter')pts.blur()};
 const buttons=[-.5,.5].map(v=>{let b=btn(v<0?'−½':'+½',()=>set(Math.max(0,Math.min(100,p.score+v))));b.setAttribute('aria-label',p.name+(v<0?' yarım puan azalt':' yarım puan ekle'));return b});
 content.append(div('entry',person,div('steps',buttons[0],pts,buttons[1])))
 }
 content.append(row('Ülke bayrakları',s,'show_flags','checkbox'),row('Son maç',s.studio,'results','checkbox','Galibiyet ✓, beraberlik =, mağlubiyet × ile gösterilir. Elle puan girdiğinde o oyuncunun simgesi kalkar.',true))
}
function constrain(){changed();
 let a=s.studio;a.w=Math.max(160,Math.min(1920,a.w));a.h=Math.max(50,Math.min(1080,a.h));a.x=Math.max(0,Math.min(1920-a.w,a.x));a.y=Math.max(0,Math.min(1080-a.h,a.y));
 for(const k of 'xywh')if($('val'+k))$('val'+k).value=a[k];preview()
}
let gesture;const handle=$('handle');
handle.onpointerdown=e=>{gesture={a:{...s.studio},x:e.clientX,y:e.clientY,size:e.target!==handle};handle.setPointerCapture(e.pointerId)};handle.onlostpointercapture=()=>gesture=null;
handle.onpointermove=e=>{if(!gesture)return;let {x,y,a,size}=gesture,k=1920/$('board').clientWidth,dx=Math.round((e.clientX-x)*k),dy=Math.round((e.clientY-y)*k);Object.assign(s.studio,size?{w:Math.min(1920-a.x,a.w+dx),h:Math.min(1080-a.y,a.h+dy)}:{x:a.x+dx,y:a.y+dy});constrain()};
function file(label,fn){const n=E('input',{type:'file',accept:'image/png,image/jpeg,image/webp'});n.onchange=()=>{let f=n.files[0];if(!f)return;if(f.size>10000000)return notice('En fazla 10 MB görsel seç');let reader=new FileReader();reader.onload=()=>{fn(reader.result);preview()};reader.readAsDataURL(f)};return field(label,n)}
function layout(){
 const a=s.studio;content.append(E('h2',{textContent:'Yerleşim'}),row('Yayın alanı',a,'mode',{strip:'Kompakt şerit',scene:'1920 × 1080'},'Kompakt modda yalnızca şeridi görürsün. Sahne modunda şeridi sürükleyip sağ altından boyutlandırabilirsin.',true),row('Yön',a,'layout',{horizontal:'Yatay',vertical:'Dikey'}));
 if(a.mode==='scene'){
 content.append(E('p',{className:'sub',textContent:'Şeridi sürükle veya turuncu köşeden boyutlandır.'}));
 for(const [k,t] of Object.entries({x:'Soldan · px',y:'Üstten · px',w:'Genişlik · px',h:'Yükseklik · px'})){
 const n=E('input',{type:'number',value:a[k],id:'val'+k});n.onchange=()=>{a[k]=Math.round(+n.value);constrain()};content.append(field(t,n))}
 content.append(group('Sahne arka planı',E('p',{className:'sub',textContent:'Yayın ekran görüntüsünü seçerek çakışmaları kontrol et. Görsel sadece burada kalır.'}),file('Görsel',url=>refs[s.event]=url),btn('Arka planı kaldır',()=>{delete refs[s.event];redraw()},'text')))
 }else content.append(range('Şerit genişliği',s,'width_pct',25,100),range('Şerit yüksekliği',s,'height_ratio',8,35,'%','Yükseklik şerit genişliğine göre hesaplanır. 800 pikselin %18’i 144 pikseldir.'));
 content.append(range('Yazı boyutu',s,'text_pct',65,130),row('Eşit puanları grupla',s,'group','checkbox','Aynı puandaki isimleri tek puanın yanında toplar.',true));
 if(s.group)content.append(row('Uzun gruplar',s,'names_mode',{wrap:'Alt satıra geçir',scroll:'Kayan yazı'},'',true),s.names_mode==='wrap'?row('Satırdaki oyuncu sayısı',s,'names_per_row',{1:'1',2:'2',3:'3'}):range('Kayma hızı',s,'scroll_speed',15,80,' px/sn'));
 content.append(group('Bileşen ayarları',field('Bileşen',select({names:'İsimler',score:'Puanlar',flag:'Bayraklar',result:'Son maç',title:'Başlık',subtitle:'Alt başlık',logo:'Logo'},part,v=>{part=v;redraw()}),'Aşağıdaki üç ayar sadece seçilen öğeyi etkiler.'),range('Boyut',a,part+'Scale',40,180),range('Yatay kaydırma',a,part+'X',-400,400,' px'),range('Dikey kaydırma',a,part+'Y',-400,400,' px'),row('İsim hizası',a,'align',{left:'Sol',center:'Orta',right:'Sağ'})))
}
function appearance(){
 const a=s.studio,fonts=Object.fromEntries(['Arial','Inter','Montserrat','Barlow Condensed','Oswald','Manrope','IBM Plex Sans'].map(x=>[x,x]));
 const designs={
 'Klasik':['#142b24','#a9e4bc','Arial'],
 'Minimal':['#17181a','#ffffff','Inter'],
 'Modern':['#10213d','#61efdd','Montserrat'],
 'Dikey':['#222e28','#ffdb85','Barlow Condensed'],
 'Gece':['#111325','#ceb9ff','Manrope','#362351'],
 'Okyanus':['#0d223e','#b8ffed','Inter','#116669'],
 'Kâğıt':['#f9f5eb','#9e341d','IBM Plex Sans','','#272421'],
 'Füme':['#212124','#ffad69','Oswald','#3c3d41'],
 'Bordo':['#480e26','#ffdfa5','Montserrat','#842b38']};
 const choose=div('swatches');
 for(const [k,[bg,accent,font,end,ink='#ffffff']] of Object.entries(designs)){
 const b=btn(k,()=>{
 changed();Object.assign(s,{font,accent,background:bg,center_visible:k!=='Minimal',names_color:ink,brand_color:ink,opacity:95});
 if(k==='Dikey'){a.previousMode=a.mode;Object.assign(a,{layout:'vertical',mode:'scene',w:430,h:670})}
 else if(a.layout==='vertical')Object.assign(a,{layout:'horizontal',mode:a.previousMode||a.mode,w:850,h:160});
 Object.assign(a,{radius:k==='Modern'?16:0,gradient:!!end,endColor:end||bg,win:ink==='#ffffff'?'#9de2b3':'#115335',draw:ink==='#ffffff'?'#f4d58b':'#805700',loss:ink==='#ffffff'?'#ff9999':'#ac2531'});
 constrain();render()
 });
 b.style.background=end?'linear-gradient(115deg,'+bg+','+end+')':bg;b.style.color=ink;b.style.fontFamily=font;
 b.append(E('b',{textContent:'4,5',style:'color:'+accent}));
 b.classList.toggle('selected',s.background===bg&&s.accent===accent&&a.gradient===!!end);
 choose.append(b)
 }

 content.append(div('action',E('h2',{textContent:'Görünüm'}),btn('Sıfırla',()=>{if(confirm('Görünüm ve yerleşim sıfırlansın mı? Puanlar korunur.')){changed();Object.assign(s,copy(defaults));s.imageData='';render()}},'text')),choose,row('Yazı tipi',s,'font',fonts),row('Puan yazı tipi',a,'scoreFont',{inherit:'İsimlerle aynı',...fonts}),row('Bayrakları göster',s,'show_flags','checkbox'),row('Son maçı göster',a,'results','checkbox','Sonuç simgelerini açar. Simgeleri ve renkleri aşağıda değiştirebilirsin.',true));
 if(a.results)content.append(group('Son maç biçimi',row('Gösterim',a,'resultStyle',{symbol:'✓ / = / ×',letter:'G / B / M',number:'1 / ½ / 0'}),row('Galibiyet',a,'win','color'),row('Beraberlik',a,'draw','color'),row('Mağlubiyet',a,'loss','color')));
 content.append(group('Renkler ve zemin',row('Zemin',s,'background','color'),row('Gradyan',a,'gradient','checkbox','İki renk arasında yumuşak geçiş oluşturur.',true),...(a.gradient?[row('İkinci renk',a,'endColor','color')]:[]),row('Puan',s,'accent','color'),row('Oyuncu adı',s,'names_color','color'),row('Başlık',s,'brand_color','color'),range('Opaklık',s,'opacity',0,100,'%','Düşük değerlerde şeridin arkasındaki görüntü daha çok görünür.'),range('Köşe yuvarlaklığı',a,'radius',0,90,' px')),
 group('Başlık ve logo',row('Orta bölümü göster',s,'center_visible','checkbox'),row('Başlığı göster',s,'show_title','checkbox'),row('Başlık',s,'title','text'),row('Alt başlığı göster',s,'show_subtitle','checkbox'),row('Alt başlık',s,'subtitle','text'),row('Görsel',s,'logo_mode',{knight:'Satranç atı',image:'Özel görsel',none:'Yok'},'',true),...(s.logo_mode==='image'?[file('Logo',uploadLogo),btn('Logoyu sil',()=>{changed();s.imageData='';s.logo_id='';s.logo_mode='none';redraw()},'text')]:[]),range('Görsel boyutu',s,'logo_scale',8,85),range('Orta bölüm genişliği',s,'center_width',12,50,'%','Şeritten başlık ve logo için ayrılan paydır.',.5),row('Ayırıcı çizgiler',s,'center_dividers','checkbox')),
 group('Puan animasyonu',row('Efekt',a,'effect',{off:'Kapalı',pulse:'Renk vurgusu',slide:'Yukarı kaydır'},'Artış miktarı puanın sağında belirip kaybolur. İsimler efekt sırasında yer değiştirmez.'),range('Süre',a,'duration',300,5000,' ms','1000 ms bir saniyedir.',100),row('Diğer puan artışları',a,'flash','color','Doğrulanan sonuçlarda galibiyet yeşil, beraberlik sarı, mağlubiyet kırmızıdır. Elle girilen puan artışlarında bu renk kullanılır.')))
}
function historyView(){
 let b=btn('Geri al',undo,'outline');b.disabled=!log().length;content.append(div('action',E('h2',{textContent:'Skor geçmişi'}),b));let list=div('');list.id='history';
 if(!log().length)list.textContent='Henüz puan veya oyuncu değişikliği yok.';
 for(const l of log())list.append(E('p',{},new Date(l.time*1000).toLocaleString('tr-TR')+'  ·  '+l.reason,E('small',{textContent:'Önceki puanlar · '+l.players.map(p=>p.name+' '+format(p.score)).join(', ')})));
 content.append(list,E('p',{className:'sub',textContent:'Son 30 değişiklik yerel olarak saklanır. Geri alma oyuncu listesini ve puanları geri yükler, otomatik kontrolü kapatır.'}))
}
function render(){if(!s)return;hide();content.replaceChildren();[...nav.children].forEach((n,j)=>n.classList.toggle('active',page===j));[scores,layout,appearance,sourceSettings,historyView][page]();preview()}
$('export').onclick=async()=>{
 try{
 const state=copy(s),logos={};state.profiles[state.event]=profileSnapshot(state);
 for(const p of Object.values(state.profiles)){
 if(!p.logo_id||logos[p.logo_id])continue;
 const r=await fetch('/logos/'+p.logo_id);if(!r.ok)throw Error('Logo okunamadı');
 const blob=await r.blob();logos[p.logo_id]=await new Promise((ok,no)=>{const reader=new FileReader();reader.onload=()=>ok(reader.result);reader.onerror=no;reader.readAsDataURL(blob)})
 }
 const a=E('a',{href:URL.createObjectURL(new Blob([JSON.stringify({version:9,state,logos})],{type:'application/json'})),download:'Skor-profilleri-v9.json'});a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)
 }catch(e){warn(e)}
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
 dirty=true;load(d);changed();notice('Profiller taslakta. Kontrol edip yayına uygula.')
 }catch(err){warn(err)}
};

function theme(v){document.documentElement.dataset.theme=v;$('theme').value=v;try{localStorage.setItem('skor-masasi-theme',v)}catch{}}
try{theme(localStorage.getItem('skor-masasi-theme')||'light')}catch{theme('light')}
$('theme').onchange=e=>theme(e.target.value);
async function start(){
 try{[defaults,flags]=await Promise.all([api('/api/defaults'),api('/flags.json')]);await poll();setInterval(poll,1000)}
 catch(e){warn(e);setTimeout(start,3000)}
}
start();

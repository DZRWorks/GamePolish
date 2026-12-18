'use strict';
(() => {
const $ = id => document.getElementById(id);
const esc = x => String(x ?? '').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const ico = id => '<svg class="ico" aria-hidden="true"><use href="#s-'+id+'"/></svg>';
const link = (url,label) => '<a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+esc(label)+ico('open')+'</a>';
const format = n => n == null ? '待定' : String(n);
const normalized = str => str.normalize('NFKC').toLowerCase().replace(/[^\p{L}\p{N}]/gu,'');
const axes = ['美术一致性','光色与层次','细节打磨','视觉辨识度','构图焦点','信息可读性','操作可辨性','目标与风险','状态与反馈','组图互补性'];
const games=window.GP_DATA, byId=new Map(games.map(g=>[g.id,g]));
games.forEach(g => g.query=[g.name,g.en,g.alias,g.id].map(normalized));
const focus=['1091500','2358720','gta6','367520','70'];
const picks=new Set();
let active=0, tab='all', sort='total', asc=false, page=1, query='', timer, modal, pair;
const size=20;
const orderNames={total:'统一标准分',era:'年代修正分',detail:'细节打磨分',date:'发售时间',diff:'年代补偿量'};
axes.forEach((t,i)=>{if(i!==2)orderNames['axis'+i]=t;});
const art=(src,alt,cls='',lazy=true,backup='')=>src?'<img class="'+cls+'" src="'+esc(src)+'" alt="'+esc(alt)+'" '+(lazy?'loading="lazy"':'fetchpriority="high"')+(backup?' data-backup="'+esc(backup)+'"':'')+' decoding="async">':'';
document.addEventListener('error',e=>{
 const el=e.target;if(!(el instanceof HTMLImageElement))return;
 if(el.dataset.backup&&el.src!==el.dataset.backup){const url=el.dataset.backup;delete el.dataset.backup;el.src=url;return;}
 if(el.src.includes('shared.akamai.steamstatic.com')){el.src=el.src.replace('shared.akamai.steamstatic.com','shared.fastly.steamstatic.com');return;}
 if(el.parentElement?.classList.contains('thumb'))el.parentElement.textContent=el.alt.slice(0,2);
 else el.hidden=true;
},true);
function metrics(g){
 return '<div class="metrics">'+[[g.total,'统一标准分','indigo'],[g.era,'年代修正分','teal']].map(([v,t,c])=>
 '<div class="metric"><span>'+t+'</span><div><strong class="'+c+'">'+format(v)+'</strong>'+(v==null?'':'<small> / 100</small>')+'</div></div>').join('')+'</div>';
}
const shortAxes=['美术一致','光色层次','细节打磨','视觉辨识','构图焦点','信息可读','操作可辨','目标风险','状态反馈','组图互补'];
const axisKey=i=>i===2?'detail':'axis'+i;
function allScores(g, where){
 return '<div class="breakdown '+where+'" aria-label="十项评分，每项满分十分">'+g.axes.map((v,i)=>{
  const name=shortAxes[i], selected=where==='onList'&&sort===axisKey(i);
  return '<div class="subscore '+(i===2?'detail ':'')+(selected?'sorted':'')+'" title="'+axes[i]+' · '+v+' / 10" aria-label="'+axes[i]+' '+v+' 分"><span>'+name+'</span><b>'+v+'</b><i style="--amount:'+v*10+'%"></i></div>';
 }).join('')+'</div>';
}
function spotlight(i){
 active=(i+focus.length)%focus.length;
 const g=byId.get(focus[active]);$('spot').dataset.key=g.id;
 $('spot').innerHTML='<button class="featuredArt" data-view="'+g.id+'" aria-label="查看'+esc(g.name)+'评测">'+art(g.hero,'','',false,g.shots[0])+'</button>'+
 '<div class="featuredText"><div class="eyebrow">'+ico('spark')+'精选样本</div><h2><button data-view="'+g.id+'">'+esc(g.name)+ico('open')+'</button></h2>'+
 '<div class="topline">'+esc(g.genre)+' · '+g.release.slice(0,4)+' 年 · '+ (g.id==='gta6'?'Rockstar':'Steam')+'</div>'+metrics(g)+'</div>'+
 '<div class="featureScores"><div class="topline"><b>十项评分</b><span>每项满分 10</span></div>'+allScores(g,'onFeature')+'</div>';
 $('pager').innerHTML=focus.map((id,k)=>'<button aria-label="'+esc(byId.get(id).name)+'评测" data-spot="'+k+'" aria-current="'+(active===k)+'"></button>').join('');
}
function jump(){ $('rank').scrollIntoView({block:'start'}); }
function sortCol(k,text,label,cls=''){
 const chosen=k===sort;
 return '<button data-sort="'+k+'" class="colsort '+cls+' '+(chosen?'active ':'')+(asc?'asc ':'')+'" title="'+text+' · 点击排序" aria-label="'+text+'，'+(chosen&&!asc?'点击升序':'点击降序')+'">'+
 '<span>'+(label||text)+'</span>'+(chosen?ico('arrow'):'')+'</button>';
}
function tableHead(){
 return '<span class="rankNumber">#</span><div class="colTitle">游戏名称 '+sortCol('date','发售年份','年份','yearBtn')+'</div>'+
 sortCol('total','统一标准分','统一标准分','indigo')+sortCol('era','年代修正分','年代修正分','teal')+
 '<div class="axisNames">'+axes.map((a,i)=>sortCol(axisKey(i),a,shortAxes[i],i===2?'gold':'')).join('')+'</div><span class="pluscol">对比</span>';
}
function value(g){
 if(sort==='date')return g.release ? Number(g.release.replaceAll('-','')) : null;
 if(sort==='diff')return g.era==null?null:g.era-g.total;
 if(sort==='detail')return g.axes[2];
 if(sort.startsWith('axis'))return g.axes[Number(sort.slice(4))];
 return g[sort];
}
function compare(a,b){
 const x=value(a),y=value(b);
 if(x==null||y==null)return (x==null)-(y==null);
 return (asc?x-y:y-x)||b.total-a.total||b.axes[2]-a.axes[2]||a.name.localeCompare(b.name,'zh');
}
const subtitle=g=> {
 
 if(sort==='diff')return '年代补偿 · '+(g.era==null?'待定':'+'+Number((g.era-g.total).toFixed(2)));
 if(tab==='peak')return '在线峰值第 '+g.peak+' 名';
 if(tab==='seller')return '全球畅销第 '+g.seller+' 名';
 return (g.name.toLowerCase()===g.en.toLowerCase()?g.genre:g.en);
};
function scoreCell(v,c){
 const label=c==='indigo'?'统一分':'年代分';
 return '<div class="score '+c+(v==null?' pending':'')+'"><span>'+label+'</span><b>'+format(v)+'</b></div>';
}
function track(v){return '<span class="track" aria-hidden="true"><i style="width:'+v*10+'%"></i></span>';}
function selectBtn(g,large=false){
 const has=picks.has(g.id);
 const t=has?'移出对比':'加入对比';
 return '<button class="'+(large?'smallbtn':'add')+(has?' selected':'')+'" data-pick="'+g.id+'" aria-pressed="'+has+'" title="'+t+'" aria-label="'+esc(g.name)+' · '+t+'">'+ico(has?'check':'plus')+(large?t:'')+'</button>';
}
function gameRow(g,idx){
 const num=(page-1)*size+idx+1;
 const stamp=g.release?.slice(0,4)||'待定';
 return '<article class="row game" data-row="'+g.id+'"><span class="num '+(num<=3?'medal m'+num:'')+'">'+num+'</span>'+
  '<button class="identity" data-view="'+g.id+'" title="'+esc(g.name)+' · 查看评分依据" aria-label="'+esc(g.name)+' · 统一分 '+g.total+' · 年代分 '+format(g.era)+' · 细节分 '+g.axes[2]+'">'+
  '<span class="thumb">'+(art(g.thumb,g.name,'',idx>=6,g.shots[0])||ico('spark'))+'</span><span><b>'+esc(g.name)+'</b><small>'+stamp+' · '+esc(subtitle(g))+'</small></span></button>'+
  scoreCell(g.total,'indigo')+scoreCell(g.era,'teal')+allScores(g,'onList')+
  '<span class="rowActions">'+selectBtn(g)+'</span></article>';
}
function render(scroll=false){
 $('hero').hidden=!!query;
 const filtered=games.filter(g=>(tab==='all'||g[tab])&&(!query||g.query.some(n=>n.includes(query)))).sort(compare);
 const count=filtered.length, n=Math.max(1,Math.ceil(count/size));
 page=Math.min(n,Math.max(page,1));
 $('resultcount').textContent=count+' 款';
 $('filters').querySelectorAll('button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.filter===tab));
 $('order').value=sort;
 $('orderText').textContent=orderNames[sort];$('reverse').classList.toggle('ascending',asc);$('reverse').setAttribute('aria-label',asc?'当前升序，切换至降序':'当前降序，切换至升序');
 $('columns').innerHTML=tableHead();
 const ctx={all:'',peak:'Steam 在线峰值前 100 款游戏 · 按当前评分指标重排',seller:'Steam 全球畅销前 100 个商品中有 98 款游戏 · 按当前评分指标重排',pick:'精选 33 款，包含主流新作和初代经典。',gap:'已找到早期技术限制的游戏。年代分会减轻对应的技术扣分。'};
 const msg=query?'搜索「'+esc($('q').value.trim())+'」'+(tab==='all'?'':' · '+ctx[tab]):ctx[tab];
 $('context').hidden=!msg;
 $('context').innerHTML=msg+(query?'<button data-do="clear">清除搜索</button>':'');
 $('list').innerHTML=filtered.slice((page-1)*size,page*size).map(gameRow).join('')||'<div class="empty">没有符合条件的游戏<button data-do="clear">查看全部游戏</button></div>';
 const pb=(i,label,text)=>'<button class="page '+(i===page?'active':'')+'" aria-label="'+label+'" data-page="'+i+'" '+(i===page?'aria-current="page"':(i<1||i>n?'disabled':''))+'>'+text+'</button>';
 let pages=pb(page-1,'上一页','‹'),last=0;
 for(let i=1;i<=n;i++)if(i===1||i===n||Math.abs(page-i)<=1||page===1&&i===3||page===n&&i===n-2){
  if(last+1<i)pages+='<span class="ellip">…</span>';
  pages+=pb(i,'第 '+i+' 页',i);last=i;
 }
 $('pages').innerHTML=n>1?pages+pb(page+1,'下一页','›'):'';
 if(scroll)jump();
}
function notify(text){
 clearTimeout(timer);
 const t=$('toast');($('sheet').open?$('sheet'):document.body).append(t);t.hidden=false;t.textContent=text;
 timer=setTimeout(()=>t.hidden=true,2600);
}
function top(title,canShare=false){
 return '<div class="titlebar"><h2 id="dialogTitle">'+esc(title)+'</h2><div class="tools">'+
 (canShare?'<button class="plainIcon" data-do="share" title="复制链接" aria-label="复制链接">'+ico('link')+'</button>':'')+
 '<button class="plainIcon" data-do="close" aria-label="关闭">'+ico('close')+'</button></div></div>';
}
function show(content){
 const s=$('sheet');
 $('inner').innerHTML=content;
 if(!s.open)s.showModal();
 s.scrollTop=0;
 s.querySelector('[data-do="close"]').focus({preventScroll:true});
}
function changeHash(h){
 if(h!==location.hash)history.replaceState(null,'',location.pathname+location.search+h);
}
function resetDialog(){
 modal=null;
 if(/^#(game-|vs-|method)/.test(location.hash))changeHash('');
 $('toast').hidden=true;
}
function detail(g){
 if(!g)return;
 modal=g.id;changeHash('#game-'+g.id);
 const dates=g.release?g.release.split('-').join('.')+(g.ea?' 抢先体验':''):'尚未公布';
 const refs=[g.genre,dates,g.peak?'在线峰值 #'+g.peak:'',g.seller?'全球畅销 #'+g.seller:''].filter(Boolean);
 const obs=g.proof.map(([a,b],i)=>{
  const proof=(q,n)=>'<span>第'+n+'轮 '+q[0]+' 分 · 图'+q[1].split('').join('、')+'</span>　'+esc(q[2]);
  return '<div class="axis '+(i===2?'detail':'')+'"><b><span class="letter">'+String.fromCharCode(65+i)+'</span>'+axes[i]+'</b>'+track(g.axes[i])+'<span class="rate">'+g.axes[i]+'</span><p>'+proof(a,'一')+'<br>'+proof(b,'二')+'</p></div>';
 }).join('');
 const frames=g.shots.map((url,i)=>'<a class="shot" href="'+esc(url)+'" target="_blank" rel="noreferrer noopener">'+art(url,g.name+' 图 '+(i+1),'',false)+'<span>图 '+(i+1)+' '+ico('open')+'</span></a>').join('');
 const reason=g.gap?'技术扣分按 '+g.gap+' 分试算 · 补回 '+Number((g.era-g.total).toFixed(2))+' 分':g.era==null?'年代分待定':'两项总分相同';
 const compareWith=g.id==='gta6'?'3240220':g.id==='3240220'?'gta6':g.id==='70'?'10':g.id==='10'?'70':null;
 const other=[...picks].find(id=>id!==g.id)||compareWith;
 show(top(g.name,true)+'<div class="tags">'+refs.map(v=>'<span>'+esc(v)+'</span>').join('')+'</div>'+metrics(g)+allScores(g,'onDialog')+
 '<div class="inset"><p><b>'+reason+'</b>　'+esc(g.note)+'</p>'+(g.info?'<p class="muted">'+esc(g.info)+'</p>':'')+
 (g.refs?'<div class="tags">'+g.refs.map((u,i)=>link(u,'技术资料 '+(i+1))).join('')+'</div>':'')+'</div>'+
 '<h3>截图证据</h3>'+(frames?'<div class="shots">'+frames+'</div>':'')+
 '<div class="tags">'+link(g.url,g.id==='gta6'?'Rockstar 图库':'Steam 商店')+'<span>选取原图 '+g.nums.join('、')+'</span>'+link(g.appDate,'版本日期')+(g.other?link(g.other,'共用入口'):'')+'</div>'+
 '<h3>十项评分</h3><p class="muted">两轮分别为 '+g.rounds.join('、')+' 分，逐项取均值。'+(g.known?'评阅者已认出作品。':'两轮均自报未认出作品。')+(g.review.length?'两轮评分有明显分歧，建议复核。':'')+'</p>'+
 '<div class="axes">'+obs+'</div><div class="tools dock">'+selectBtn(g,true)+
 '<button class="btn primary" data-vs="'+g.id+','+(other||'')+'">'+ico('compare')+(other?'和 '+esc(byId.get(other).name.slice(0,13))+' 对比':'选择对比游戏')+'</button></div>');
}
const sortedGames=[...games].sort((a,b)=>a.name.localeCompare(b.name,'zh'));
function choose(a,b){
 const A=byId.get(a)||byId.get('gta6');
 const B=byId.get(b)&&b!==A.id?byId.get(b):byId.get(A.id==='gta6'?'3240220':'gta6');
 pair=[A.id,B.id];
 modal='vs';changeHash('#vs-'+pair.join('-'));
 const col=(g,n)=>'<div class="pick"><label for="side'+n+'">游戏 '+(n===0?'A':'B')+'</label><select id="side'+n+'" data-side="'+n+'">'+
 sortedGames.map(o=>'<option value="'+o.id+'" '+(o.id===g.id?'selected':o.id===pair[1-n]?'disabled':'')+'>'+esc(o.name)+'</option>').join('')+'</select>'+art(g.thumb,g.name,'',false,g.shots[0])+'</div>';
 const big=(k,x,y)=>'<div class="pair big"><div><b>'+format(x)+'</b></div>'+k+'<div><b>'+format(y)+'</b></div></div>';
 const axesHtml=axes.map((label,i)=>'<div class="pair"><div>'+track(A.axes[i])+'<b>'+A.axes[i]+'</b></div>'+label+'<div><b>'+B.axes[i]+'</b>'+track(B.axes[i])+'</div></div>').join('');
 const diffs=A.axes.map((x,i)=>Math.abs(x-B.axes[i]));
 const max=Math.max(...diffs);
 const diffText=max?'分差最大的是'+axes.filter((_,i)=>diffs[i]===max).join('、')+'，相差 '+max+' 分。':'十项原始均分相同。';
 show(top('游戏对比',true)+'<div class="vs">'+col(A,0)+col(B,1)+'</div>'+
 big('统一标准分',A.total,B.total)+big('年代修正分',A.era,B.era)+big('细节打磨 / 10',A.axes[2],B.axes[2])+
 '<h3>十项原始分</h3><p class="muted">'+diffText+' 不同选图会影响结果。</p>'+axesHtml+
 '<div class="comparehead"><button class="smallbtn" data-view="'+A.id+'">查看 A 的依据</button><button data-do="swap" aria-label="交换左右游戏">'+ico('compare')+'</button><button class="smallbtn" data-view="'+B.id+'">查看 B 的依据</button></div>');
}
function method(){
 modal='method';changeHash('#method');
 show(top('评分说明与数据来源')+
 '<div class="method"><p><b>GamePolish 衡量游戏在发售前通过商店截图传达制作水准和玩法的能力。</b> 开发者可在上线前用两三张商店截图，检查玩家能否看出制作细节、理解目标、判断下一步操作和反馈。榜单中的已发售游戏供横向参照，使用采集当时的公开截图，不能还原其发售前的页面。</p><p>未发售作品先看统一标准分和十个小分，年代修正分留到发售日期可用后再计算。每组由两个独立的视觉模型会话评阅。相同模型可能有共同偏好。评分没有涵盖手感、声音、完整游戏体验或销量。</p>'+
 '<h3>两个百分制分数怎么看？</h3>'+
 '<p><b>统一标准分</b>　用今天的同一套标准看图。十项每项满分 10，两轮分别打分，逐项取均值后相加。金色的细节打磨分已包含在总分里。</p>'+
 '<p><b>年代修正分</b>　减轻发售当时的技术限制带来的扣分。先锁定原分，再核对版本日期和证据。只有光色与层次、细节打磨里有技术依据的扣分能获得补偿。像素风、构图和选图不会因年限获得加分。</p>'+
 '<div class="inset"><b>年代分 = 统一分 + 技术扣分 × (1 − 2<sup>−版本年龄 / 5</sup>)</b><p>半衰期暂定 5 年，年龄按天数除以 365.2425 计算。例子取自初代《半条命》，以模型和纹理合计 2 分技术扣分试算，76.5 分修正为 78.46 分。技术归因和半衰期均为估计，尚未用玩家调查校准。</p></div>'+
 '<h3>两列为何常常同分？</h3><p>157 款没有找到可补偿的技术扣分，两列分数相同。2 款按可见技术差距试算。Deadlock 尚未公布发行日期，年代分留空。按年代分排序时，待定作品排在最后。</p>'+
 '<h3>十项分别看什么？</h3><ul><li>美术与打磨 · 风格是否一致，光色能否分层，近看细节是否精致，有没有辨识度。</li><li>信息传达 · 视线能否找到主体，角色、物件和界面是否清晰。</li><li>玩法线索 · 能否看出玩家做什么、目标和风险，以及动作带来的反馈。</li><li>组图互补 · 每张图是否展示了新的信息。</li></ul>'+
 '<p>列表中的十项均为原始分，满分各 10 分。点击游戏可查看截图和两轮评分依据。原始评分相差至少 10 分或单项差至少 3 分时标记分歧。总分并列时按细节分和名称排列，同一游戏在筛选后的序号可能变化。</p>'+
 '<h3>160 款游戏从哪里来？</h3><p>2026 年 12 月 17 日采集 SteamDB 24 小时峰值榜和 Steam 全球畅销榜。剔除软件等条目后，在线峰值顺延至 100 款，全球畅销保留原榜 98 款游戏。两个榜按 AppID 合并后有 153 款，《使命召唤》两入口同图合并为 1 款。另补评 8 款。热门精选为人工选出的 33 款。</p>'+
 '<p>评估日为 2026 年 12 月 18 日。默认使用美区 Steam 版日期，重制或复用商店页时参考对应版本公告。发行日可能与玩家所在地相差一天。商店截图未必来自首发版本。</p>'+
 '<h3>取图和来源</h3><p>通常取图库第 1、2、4 张，依次标为组内图 1、2、3。点开每款游戏查看实际图号和每轮判断。GTA 6 取 Rockstar 官网图库。部分分级作品仅提供证据文字和商店链接。封面只用于识别游戏，不参与评分。图像由各官方站点提供，权利归原权利人。</p>'+
 '<div class="tags">'+link('https://steamdb.info/charts/?sort=24h','SteamDB 在线峰值')+link('https://store.steampowered.com/charts/topselling/global','Steam 全球畅销')+link('https://www.rockstargames.com/VI/media/screenshots','Rockstar')+link('https://github.com/DZRWorks/GamePolish/blob/main/skills/game-polish/references/rubric.md','完整评分规则')+'</div></div>');
}
function updatePicks(id){
 const g=byId.get(id);
 if(!g)return;
 pair=null;
 if(picks.has(id))picks.delete(id);
 else{if(picks.size>=2)picks.delete([...picks][0]);picks.add(id);}
 $('count').hidden=!picks.size;$('count').textContent=picks.size;
 document.querySelectorAll('[data-pick]').forEach(el=>el.outerHTML=selectBtn(byId.get(el.dataset.pick),el.classList.contains('smallbtn')));
 if(picks.size===2)choose(...picks);
 else notify(picks.size?'已选中 '+byId.get([...picks][0]).name+'，再选一款即可对比':'已清空对比选择');
}
function reset(){
 tab='all';page=1;$('q').value='';query='';render(true);
}
async function share(){
 const url=location.href;
 try{await navigator.clipboard.writeText(url);notify('已复制当前页面链接');}
 catch{window.prompt('复制当前页面链接',url);}
}
const actions={reverse:()=>{asc=!asc;page=1;render();},prev:()=>spotlight(active-1),next:()=>spotlight(active+1),method,clear:reset,
 compare:()=>choose(...(pair||[...picks])),swap:()=>choose(pair[1],pair[0]),share,close:()=>$('sheet').close()};
document.addEventListener('click',ev=>{
 const el=ev.target.closest('button,[data-row]');if(!el)return;
 const d=el.dataset;
 if(d.do)actions[d.do]();
 else if(d.spot!=null){spotlight(Number(d.spot));$('pager').querySelector('[aria-current=true]').focus({preventScroll:true});}
 else if(d.pick)updatePicks(d.pick);
 else if(d.view||d.row)detail(byId.get(d.view||d.row));
 else if(d.vs)choose(...d.vs.split(','));
 else if(d.filter){tab=d.filter;page=1;render();}
 else if(d.sort){asc=sort===d.sort?!asc:false;sort=d.sort;page=1;render();if($('rank').getBoundingClientRect().top<0)jump();}
 else if(d.page){page=Number(d.page);render(true);}
});
$('sheet').addEventListener('change',ev=>{
 const {side}=ev.target.dataset;
 if(side!=null){pair[Number(side)]=ev.target.value;choose(...pair);$('side'+side).focus({preventScroll:true});}
});
$('sheet').addEventListener('close',resetDialog);
$('sheet').addEventListener('click',e=>{if(e.target===$('sheet')){
 const b=$('sheet').getBoundingClientRect();
 if(e.clientX<b.left||e.clientX>b.right||e.clientY<b.top||e.clientY>b.bottom)$('sheet').close();
}});
$('order').innerHTML=Object.entries(orderNames).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('');
$('order').addEventListener('change',()=>{sort=$('order').value;asc=false;page=1;render();});
$('q').addEventListener('input',()=>{
 query=normalized($('q').value);tab='all';page=1;render();window.scrollTo(0,0);
});
document.addEventListener('keydown',ev=>{
 if(ev.key==='/'&&!ev.altKey&&!ev.ctrlKey&&!ev.metaKey&&!$('sheet').open&&ev.target!==$('q')){ev.preventDefault();$('q').focus();$('q').select();}
 if(ev.key==='Escape'&&ev.target===$('q')){$('q').value='';query='';page=1;render();$('q').blur();}
});
function readHash(){
 const h=location.hash;
 if(h==='#demo'||h==='#start'||h==='#trial'){location.replace('tool.html'+h);return;}
 if(h.startsWith('#game-'))detail(byId.get(h.slice(6)));
 else if(h.startsWith('#vs-'))choose(...h.slice(4).split('-'));
 else if(h==='#method')method();
 else if($('sheet').open)$('sheet').close();
}
window.addEventListener('hashchange',readHash);
spotlight(0);render();readHash();
})();
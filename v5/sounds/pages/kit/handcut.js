// ---- hand-set cuts: hold a cut, move it in a magnified popup, play, tick ----
const HC={},TOUCH=.006,MINW=.03,PXMS=3,WIN=.3,HOLDMS=260;
const clone=x=>x?JSON.parse(JSON.stringify(x)):x;
L.forEach(e=>{e.now0=clone(e.now);e.guess0=clone(e.guess);e.hc=[];e.hcSig='[]'});
const cid=(i,side,j)=>id(i,'cut-'+side+j);
function cutsOf(i){const p=id(i,'cut-');return Object.keys(HC).filter(k=>k.startsWith(p)).sort().map(k=>HC[k])}
function applyTo(W,c){if(!W)return;const j=c.j,n=W.length;
 if(c.side==='s'){W[j][1]=c.t;if(j>0&&(c.touch||W[j-1][2]>c.t))W[j-1][2]=c.t}
 else{W[j][2]=c.t;if(j<n-1&&W[j+1][1]<c.t)W[j+1][1]=c.t}}
function applyCuts(i){const e=L[i],cs=cutsOf(i);e.now=clone(e.now0);e.guess=clone(e.guess0);cs.forEach(c=>{applyTo(e.now,c);applyTo(e.guess,c)});e.hc=cs.map(c=>c.t);e.hcSig=JSON.stringify(cs.map(c=>[c.side,c.j,c.t]));
 document.querySelectorAll(`#x${i} .strip`).forEach(s=>{s.outerHTML=strip(e,i,s.dataset.k)})}
function bounds(W){const B=[];W.forEach((w,j)=>{if(j>0&&Math.abs(W[j-1][2]-w[1])<TOUCH)B.push({side:'s',j,t:w[1],touch:true});else{if(j>0)B.push({side:'e',j:j-1,t:W[j-1][2]});B.push({side:'s',j,t:w[1],touch:false})}});B.push({side:'e',j:W.length-1,t:W[W.length-1][2],touch:false});return B}
function lim(W,b,e){const j=b.j,n=W.length;
 if(b.side==='s')return[j===0?e.t0:(b.touch?W[j-1][1]+MINW:W[j-1][2]),W[j][2]-MINW];
 return[W[j][1]+MINW,j===n-1?e.t1:W[j+1][1]]}
function resaveFinal(i){const k=id(i,'final');if(!ticks[k]||!db)return;const e=L[i];ticks[k]=Object.assign({},ticks[k],{now:e.now,guess:e.guess||null,hand:cutsOf(i),at:new Date().toISOString()});db.doc('ticks/'+k).set(ticks[k]).catch(()=>{})}
const plain=w=>w.replace(/[.;,]/g,'');
const hcp=document.getElementById('hcp'),cv=document.getElementById('hcc'),list=document.getElementById('list');
let hold=null,pop=null,eatClick=false,praf=0,pplay=null;
const stripEl=(i,k)=>document.querySelector(`#x${i} .strip[data-k="${k}"]`);
function nearest(st,clientX){const r=st.getBoundingClientRect(),i=+st.dataset.i,e=L[i],W=e[st.dataset.k];if(!r.width)return null;
 const x=clientX-r.left,T=t=>(t-e.t0)/(e.t1-e.t0)*r.width;let best=null,bd=1e9;bounds(W).forEach(b=>{const d=Math.abs(T(b.t)-x);if(d<bd){bd=d;best=b}});return bd<=24?best:null}
list.addEventListener('pointerdown',ev=>{if(pop||ev.button>0)return;const st=ev.target.closest('.strip');if(!st)return;const b=nearest(st,ev.clientX);if(!b)return;
 const h={st,i:+st.dataset.i,k:st.dataset.k,b,x0:ev.clientX,y0:ev.clientY,pid:ev.pointerId,open:false};
 h.timer=setTimeout(()=>{if(hold!==h)return;h.open=true;try{st.setPointerCapture(h.pid)}catch(x){}if(navigator.vibrate)navigator.vibrate(15);h.tStart=h.b.t;try{openPop(h.i,h.k,h.b)}catch(x){}},HOLDMS);hold=h});
list.addEventListener('pointermove',ev=>{const h=hold;if(!h||ev.pointerId!==h.pid)return;
 if(!h.open){if(Math.hypot(ev.clientX-h.x0,ev.clientY-h.y0)>9){clearTimeout(h.timer);hold=null}return}
 ev.preventDefault();setT(h.tStart+(ev.clientX-h.x0)/PXMS/1000)});
const endHold=ev=>{const h=hold;if(!h||ev.pointerId!==h.pid)return;clearTimeout(h.timer);if(h.open){eatClick=true;setTimeout(()=>{eatClick=false},450)}hold=null};
addEventListener('pointerup',endHold);addEventListener('pointercancel',endHold);
list.addEventListener('touchmove',ev=>{if(hold&&hold.open)ev.preventDefault()},{passive:false});
list.addEventListener('contextmenu',ev=>{if(ev.target.closest('.strip'))ev.preventDefault()});
list.addEventListener('click',ev=>{if(eatClick&&ev.target.closest('.strip')){eatClick=false;ev.stopImmediatePropagation();ev.preventDefault()}},true);
function openPop(i,k,b){const e=L[i],W=e[k],W0=e[k+'0'];
 const orig=b.side==='s'?W0[b.j][1]:W0[b.j][2];
 const saved=HC[cid(i,b.side,b.j)];
 pop={i,k,b,t:b.t,orig,saved:!!saved,lo:0,hi:0,c0:0};[pop.lo,pop.hi]=lim(W,b,e);
 const before=b.side==='s'?(b.j>0?W[b.j-1][0]:null):W[b.j][0],after=b.side==='s'?W[b.j][0]:(b.j<W.length-1?W[b.j+1][0]:null);pop.before=before;pop.after=after;
 document.getElementById('hcw').textContent=b.side==='s'?(before&&b.touch?`${plain(before)} | ${plain(after)}`:`Start of ${plain(after)}`):`End of ${plain(before)}`;
 const pa=document.getElementById('hcpa'),pb=document.getElementById('hcpb');
 pa.hidden=!before;pa.textContent=before?`▶ ${plain(before)}`:'';pb.hidden=!after;pb.textContent=after?`▶ ${plain(after)} from the cut`:'';if(!after){pa.textContent=`▶ ${plain(before)} to the cut`}
 document.getElementById('hcundo').hidden=!saved;document.getElementById('hcboth').hidden=!(before&&after);
 recentre(true);hcp.hidden=false;place(i,k);draw();
 Promise.resolve().then(()=>buf(i)).then(B=>{if(bufs[i])bufs[i].__b=B;draw()}).catch(()=>{})}
function place(i,k){const st=stripEl(i,k),r=st.getBoundingClientRect(),vw=innerWidth,vh=innerHeight,w=Math.min(440,vw-16);hcp.style.width=w+'px';hcp.style.left=((vw-w)/2)+'px';
 const h=hcp.offsetHeight||330;let top=r.top-h-14;if(top<8)top=r.bottom+14;if(top+h>vh-8)top=Math.max(8,vh-h-8);hcp.style.top=top+'px'}
function recentre(force){const e=L[pop.i];if(force||pop.t<pop.c0+WIN*.12||pop.t>pop.c0+WIN*.88){pop.c0=Math.min(Math.max(e.t0,pop.t-WIN/2),Math.max(e.t0,e.t1-WIN))}}
function setT(t){if(!pop)return;t=Math.round(Math.min(pop.hi,Math.max(pop.lo,t))*1000)/1000;if(t===pop.t)return;pop.t=t;recentre(false);draw()}
const fmt=t=>t.toFixed(3);
const probe=document.createElement('span');probe.style.display='none';document.body.appendChild(probe);
const col=(v,f)=>{probe.style.color=`var(${v})`;const c=getComputedStyle(probe).color;return c&&c!=='rgba(0, 0, 0, 0)'?c:f};
function draw(){if(!pop)return;const sg=pop.t-pop.orig;document.getElementById('hcm').innerHTML=`Cut <b>${fmt(pop.t)} s</b> · was ${fmt(pop.orig)} (${sg>=0?'+':'−'}${Math.round(Math.abs(sg)*1000)} ms)${pop.saved?' · your cut':''}`;
 const g=cv.getContext&&cv.getContext('2d');if(!g)return;const dpr=devicePixelRatio||1,Wd=cv.clientWidth||400,Hd=cv.clientHeight||120;if(cv.width!==Math.round(Wd*dpr)){cv.width=Math.round(Wd*dpr);cv.height=Math.round(Hd*dpr)}
 g.setTransform(dpr,0,0,dpr,0,0);g.clearRect(0,0,Wd,Hd);const e=L[pop.i],X=t=>(t-pop.c0)/WIN*Wd;
 const ink=col('--ink','#14201b'),mut=col('--mut','#5b6b64'),gc=col('--g','#00463c');
 g.fillStyle=mut;g.font='11px Inter,sans-serif';for(let ms=Math.ceil(pop.c0*100);ms/100<=pop.c0+WIN;ms++){const x=X(ms/100),big=ms%5===0;g.fillRect(x,Hd-(big?10:5),1,big?10:5);if(big)g.fillText((ms/100).toFixed(2),x+2,Hd-12)}
 const B=bufs[pop.i]&&bufs[pop.i].__b;if(B){const d=B.getChannelData(0),sr=B.sampleRate,s0=Math.max(0,Math.floor((pop.c0-e.t0)*sr)),s1=Math.min(d.length,Math.floor((pop.c0+WIN-e.t0)*sr));let pk=1e-4;for(let s=s0;s<s1;s++){const a=Math.abs(d[s]);if(a>pk)pk=a}
  const mid=(Hd-14)/2,amp=mid*.95/pk;g.fillStyle=gc;for(let x=0;x<Wd;x++){const a=s0+Math.floor(x/Wd*(s1-s0)),b2=s0+Math.floor((x+1)/Wd*(s1-s0));let lo=0,hi=0;for(let s=a;s<Math.max(a+1,b2)&&s<s1;s++){const v=d[s];if(v<lo)lo=v;if(v>hi)hi=v}g.fillRect(x,mid-hi*amp,1,Math.max(1,(hi-lo)*amp))}}
 const xo=X(pop.orig);g.strokeStyle=mut;g.setLineDash([4,4]);g.lineWidth=1.5;g.beginPath();g.moveTo(xo,0);g.lineTo(xo,Hd-14);g.stroke();g.setLineDash([]);
 const xc=X(pop.t);g.strokeStyle='#ff6f59';g.lineWidth=3;g.beginPath();g.moveTo(xc,0);g.lineTo(xc,Hd-14);g.stroke();
 g.fillStyle=ink;g.font='600 13px "Noto Sans Gurmukhi",sans-serif';if(pop.before){g.textAlign='right';g.fillText(plain(pop.before),xc-6,15)}if(pop.after){g.textAlign='left';g.fillText(plain(pop.after),xc+6,15)}g.textAlign='left';
 if(pplay){let el=getCtx().currentTime-pplay.t,p=pplay.a+el;if(pplay.gap){const k=pplay.cut-pplay.a;p=el<k?pplay.a+el:(el<k+pplay.gap?-1:pplay.cut+el-k-pplay.gap)}if(p>=0&&p<=pplay.b){const xp=X(p);g.fillStyle=ink;g.fillRect(xp,0,2,Hd-14)}}}
function popPlay(a,b){if(!pop)return;const st=stripEl(pop.i,pop.k);play(pop.i,st,a,b,null).then(()=>{pplay={a,b,t:getCtx().currentTime+.02};cancelAnimationFrame(praf);const loop=()=>{if(!pop||!pplay)return;draw();if(getCtx().currentTime-pplay.t>pplay.b-pplay.a+.05){pplay=null;draw();return}praf=requestAnimationFrame(loop)};loop()})}
let dipOn=false;const DIP={down:.03,gap:.06,up:.03};
async function playParts(i,parts){const c=getCtx();if(c.state==='suspended')c.resume();stop();const e=L[i];let B;try{B=await buf(i)}catch(x){cutStatus(i,'The sound did not load. Try again.');return null}
 let t=c.currentTime+.02;const t0=t;parts.forEach(p=>{if(p.gap){t+=p.gap;return}const d=Math.max(.02,p.b-p.a),s=c.createBufferSource();s.buffer=B;const g=c.createGain();s.connect(g);g.connect(c.destination);
  const fi=p.fin||.01,fo=p.fout||.006;g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(1,t+fi);g.gain.setValueAtTime(1,t+Math.max(fi,d-fo));g.gain.linearRampToValueAtTime(0,t+d);
  s.start(t,Math.max(0,p.a-e.t0),d);XS.push(s);t+=d});return{t0,end:t}}
function bothPlay(){if(!pop)return;const e=L[pop.i],W=e[pop.k],b=pop.b,jb=b.side==='s'?b.j-1:b.j,ja=b.side==='s'?b.j:b.j+1;if(jb<0||ja>=W.length)return;
 const A=W[jb][1],Bt=W[ja][2],cut=pop.t;const parts=dipOn?[{a:A,b:cut,fout:DIP.down},{gap:DIP.gap},{a:cut,b:Bt,fin:DIP.up}]:[{a:A,b:Bt}];
 playParts(pop.i,parts).then(r=>{if(!r)return;pplay={a:A,b:Bt,t:r.t0,cut,gap:dipOn?DIP.gap:0};cancelAnimationFrame(praf);const loop=()=>{if(!pop||!pplay)return;draw();if(getCtx().currentTime>r.end+.05){pplay=null;draw();return}praf=requestAnimationFrame(loop)};loop()})}
function closePop(){stop();pplay=null;cancelAnimationFrame(praf);hcp.hidden=true;pop=null}
hcp.addEventListener('click',ev=>{const bt=ev.target.closest('button');if(!bt||!pop)return;const e=L[pop.i],W=e[pop.k],b=pop.b;
 if(bt.dataset.d){setT(pop.t+(+bt.dataset.d)/1000);return}
 if(bt.id==='hcx'){closePop();return}
 if(bt.id==='hcpa'){const j=b.side==='s'?b.j-1:b.j;popPlay(W[j][1],pop.t);return}
 if(bt.id==='hcpb'){const j=b.side==='s'?b.j:b.j+1;popPlay(pop.t,W[j][2]);return}
 if(bt.id==='hcboth'){bothPlay();return}
 if(bt.id==='hcdip'){dipOn=!dipOn;bt.setAttribute('aria-pressed',dipOn);bt.textContent='Dip at the cut: '+(dipOn?'on':'off');return}
 if(bt.id==='hcok'){saveCut();return}
 if(bt.id==='hcundo'){undoCut();return}});
addEventListener('keydown',ev=>{if(!pop)return;if(ev.key==='Escape')closePop();if(ev.key==='ArrowLeft')setT(pop.t-(ev.shiftKey?.005:.001));if(ev.key==='ArrowRight')setT(pop.t+(ev.shiftKey?.005:.001))});
let cdrag=null;cv.addEventListener('pointerdown',ev=>{if(!pop)return;cdrag={x0:ev.clientX,t0:pop.t,pid:ev.pointerId};try{cv.setPointerCapture(ev.pointerId)}catch(x){}ev.preventDefault()});
cv.addEventListener('pointermove',ev=>{if(cdrag&&ev.pointerId===cdrag.pid){ev.preventDefault();setT(cdrag.t0+(ev.clientX-cdrag.x0)/PXMS/1000)}});
const cend=ev=>{if(cdrag&&ev.pointerId===cdrag.pid)cdrag=null};cv.addEventListener('pointerup',cend);cv.addEventListener('pointercancel',cend);
function cutStatus(i,msg){const s=document.getElementById('s'+i);if(s)s.textContent=msg}
function saveCut(){const P=pop,e=L[P.i],b=P.b,W0=e[P.k+'0'],k=cid(P.i,b.side,b.j);
 const doc={ang:e.ang,line:e.line,kind:'cut',side:b.side,j:b.j,touch:!!b.touch,strip:P.k,before:P.before,after:P.after,old:P.orig,t:P.t,at:new Date().toISOString()};
 HC[k]=doc;applyCuts(P.i);resaveFinal(P.i);closePop();
 if(!db){cutStatus(P.i,'Cut not saved: this view can\'t save.');return}cutStatus(P.i,'Saving your cut…');
 db.doc('ticks/'+k).set(doc).then(()=>cutStatus(P.i,`Your cut saved: ${fmt(doc.t)} s`)).catch(()=>cutStatus(P.i,'Cut not saved. Hold the cut and tick again to retry.'))}
function undoCut(){const P=pop,k=cid(P.i,P.b.side,P.b.j);delete HC[k];applyCuts(P.i);resaveFinal(P.i);closePop();
 if(!db){cutStatus(P.i,'Not saved: this view can\'t save.');return}cutStatus(P.i,'Putting the cut back…');
 db.doc('ticks/'+k).delete().then(()=>cutStatus(P.i,'Cut put back')).catch(()=>cutStatus(P.i,'Not saved. Try again.'))}
function cutsFromSnapshot(docs){for(const k in HC)delete HC[k];docs.forEach(([k,x])=>{HC[k]=x});
 L.forEach((e,i)=>{const sig=JSON.stringify(cutsOf(i).map(c=>[c.side,c.j,c.t]));if(sig!==e.hcSig&&!(pop&&pop.i===i))applyCuts(i)})}
addEventListener('resize',()=>{if(pop){place(pop.i,pop.k);draw()}});

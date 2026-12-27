{
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const still=matchMedia('(prefers-reduced-motion:reduce)').matches;

$('#tong').onclick=()=>{const r=document.documentElement,t=r.dataset.theme==='dark'?'light':'dark';r.dataset.theme=t;try{localStorage.setItem('friday-tong',t)}catch(e){}};
const nav=$('#nav'),mn=$('#menu');
const open=v=>{nav.classList.toggle('on',v);mn.setAttribute('aria-expanded',v);mn.setAttribute('aria-label',v?'Đóng menu':'Mở menu')};
mn.onclick=()=>open(!nav.classList.contains('on'));nav.onclick=()=>open(false);
addEventListener('keydown',e=>{if(e.key==='Escape')open(false)});

// Dải chữ chạy: lặp nội dung hai lần để nối liền.
$$('.tape').forEach(t=>{const h=t.dataset.t.split('|').map(x=>`<span>${x}</span>`).join('');t.innerHTML=h+h.replaceAll('<span>','<span aria-hidden="true">')});

// ---- Cảnh cuộn. scrollcraft lo ghim khung và tính tiến độ (--sc-p); phần vẽ riêng của Friday nằm ở đây.
const small=matchMedia('(max-width:860px)').matches,anim=document.documentElement.classList.contains('anim');
matchMedia('(max-width:860px)').onchange=()=>location.reload();
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),mix=(a,b,t)=>a+(b-a)*t,sm=(x,a,b)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)};
// Mỗi cánh là một lớp riêng để bay độc lập; chữ luôn đứng thẳng.
const petals=(box,names,fill)=>{box.innerHTML=names.map((n,i)=>`<svg viewBox="-100 -100 200 200" style="--r:${i*60}deg"><path d="M-1-13C-18-28-32-50-28-70C-25-87-12-98 3-98C20-98 31-84 30-67C29-48 13-31-1-13Z" fill="url(#${fill[i]||fill[0]})"/>${n?`<g style="transform:translate(1px,-62px)"><text>${n}</text></g>`:''}</svg>`).join('');return [...box.children]};
// Vẽ mượt: chỉ chạy khi cảnh ở trong màn hình, đuổi theo vị trí cuộn từng khung hình.
function scene(act,draw){let on=0,cur=-1;const loop=()=>{if(!on)return;const t=parseFloat(act.style.getPropertyValue('--sc-p'))||0,n=cur<0?t:cur+(t-cur)*.16;if(Math.abs(n-cur)>.0002||cur<0||draw.live)draw(cur=n);requestAnimationFrame(loop)};
new IntersectionObserver(([e])=>{const v=e.isIntersecting;if(v&&!on){on=1;loop()}on=+v},{rootMargin:'10% 0px'}).observe(act)}

const intro=$('#intro'),hero=$('#hero'),lam=$('#lam');
// Điện thoại: lời mở đầu đứng riêng phía trên, bông hoa có trọn một màn hình bên dưới.
if(small&&anim){const b=document.createElement('div');b.className='w lead-in';intro.removeAttribute('data-sc-cue');hero.before(b);b.append(intro);hero.dataset.scSpan='2.1';$('.beat').dataset.scCue='.4 1 .3 0';$('#swap').dataset.scAct='flow';lam.dataset.scSpan='4.4'}
if(!anim){$$('[data-sc-act]').forEach(x=>{x.removeAttribute('data-sc-act');x.removeAttribute('data-sc-span')});$$('[data-sc-cue]').forEach(x=>x.removeAttribute('data-sc-cue'))}

// 1. Mở đầu: sáu bộ não rời nhau ghép thành bông hoa Friday.
const hp=petals($('#bloom'),['Claude','ChatGPT','Gemini','Grok','DeepSeek','Ollama'],['gI','gG','gI','gI','gS','gI']);
// x, y: tâm cánh so với tâm hoa (theo cỡ hoa); góc; tỉ lệ; độ sâu
const S=small?[[-.3,-.42,-35,.8,.6],[.3,-.5,18,.62,.3],[.36,-.04,70,1,.9],[.28,.46,130,.75,.5],[-.12,.12,200,1.12,1.2],[-.36,.52,250,.6,.3]]:[[-.36,-.34,-35,.92,.7],[.14,-.5,18,.66,.3],[.52,-.16,70,1.12,1],[.36,.38,130,.82,.6],[-.1,.12,200,1.24,1.4],[-.24,.5,250,.6,.3]];
let mx=0,my=0,tx=0,ty=0;
if(anim&&!small&&matchMedia('(hover:hover) and (pointer:fine)').matches)addEventListener('pointermove',e=>{tx=e.clientX/innerWidth-.5;ty=e.clientY/innerHeight-.5},{passive:true});
const far=$('.far'),near=$('.near'),bl=$('#bloom');
const drawHero=p=>{const F=bl.offsetWidth,W=innerWidth,H=innerHeight,g=sm(p,small?.03:.1,small?.5:.58);
mx+=(tx-mx)*.06;my+=(ty-my)*.06;
const cx=small?0:mix(.235*W,0,g),cy=small?0:mix(.05*H,0,g);
hp.forEach((s,i)=>{const [x,y,r,k,z]=S[i],a=r*Math.PI/180,q=.275*k,ox=(x-Math.sin(a)*q)*F,oy=(y+Math.cos(a)*q)*F,rot=mix(r,i*60,g),e=1-g;
s.style.transform=`translate3d(${(cx+ox*e+mx*z*46*e).toFixed(1)}px,${(cy+oy*e+my*z*46*e-p*z*60*e).toFixed(1)}px,0) rotate(${rot.toFixed(2)}deg) scale(${mix(k,1,g).toFixed(3)})`;s.style.setProperty('--r',rot.toFixed(2)+'deg')});
far.style.transform=`translate3d(${-mx*14}px,${-p*90}px,0) rotate(${-24+p*16}deg)`;near.style.transform=`translate3d(${mx*90}px,${-p*H*1.15}px,0) rotate(${38-p*30}deg)`};
drawHero.live=!small;
if(anim)scene(hero,drawHero);
// Dùng phím Tab quay lại nút đã mờ thì đưa trang về chỗ nút còn đọc được.
intro.addEventListener('focusin',()=>setTimeout(()=>{if(+getComputedStyle(intro).opacity<.85)scrollTo({top:0,behavior:'instant'})},60));

// 2. Một vòng: màn hình đang nằm nghiêng dựng thẳng dậy, rồi từng trang kéo lên.
const film=$('#film'),im=$$('#film img'),cp4=$$('#caps li');
if(anim)scene($('#video'),p=>{const u=sm(p,.0,.2);film.style.transform=`translate3d(0,${mix(small?16:24,0,u)}vh,0) perspective(1400px) rotateX(${mix(small?28:46,0,u)}deg) scale(${mix(.8,1,u)})`;
let k=0;im.forEach((x,i)=>{const t=i?sm(p,.12+i*.21,.21+i*.21):1;if(t>.5)k=i;x.style.clipPath=`inset(${(1-t)*100}% 0 0 0)`;if(small)x.style.objectPosition=`${sm(p,.12+i*.21,.36+i*.21)*42}% 0`});
cp4.forEach((x,i)=>x.classList.toggle('on',i===k&&p>.14))});

// 3. Cao trào: một câu giao việc đi qua cả đội, bài viết hoàn thành dưới tay người cuộn.
const R=[['Bạn','Giao việc bằng một câu'],['Nghiên cứu','Gemini tìm ý trong ghi chú cũ'],['Người viết','Claude đang soạn bài'],['Người duyệt','ChatGPT gạch câu không có căn cứ'],['Người đăng','Grok xếp lịch lên Fanpage'],['Bộ não','Bài và kinh nghiệm được giữ lại']];
const wp=petals($('#wheel'),R.map(x=>x[0]),['gD']),doc=$('#doc'),dk=$$('.k',doc),now=$('#now'),dr=$('#draft');
wp.forEach(s=>{const c=s.firstElementChild.cloneNode();c.setAttribute('fill','url(#gG)');c.classList.add('lit');s.firstElementChild.after(c)});
const T=[.0,.13,.28,.52,.68,.82];
if(anim){dr.innerHTML=dr.textContent.split(' ').map(x=>`<span>${x}</span>`).join(' ');const ws=$$('span',dr);let was=-1;
scene(lam,p=>{let k=0;T.forEach((t,i)=>{if(p>=t)k=i});
wp.forEach((s,i)=>{const t=i?sm(p,T[i],T[i]+.07):1,z=sm(p,.86,.95);s.style.transform=`rotate(${i*60}deg) translateY(${(-(t*2+z*2)).toFixed(2)}%) scale(${(.93+t*.07).toFixed(3)})`;s.style.setProperty('--on',t.toFixed(3))});
ws.forEach((w,i)=>w.style.opacity=sm(p,T[2]+.02+i*.0088,T[2]+.05+i*.0088).toFixed(2));
if(k!==was){was=k;dk[0].classList.add('on');[1,2,4,5].forEach((n,i)=>dk[i+1].classList.toggle('on',k>=n));now.innerHTML=`<b>${R[k][0]}</b><span>${R[k][1]}</span>`}
doc.classList.toggle('raw',p>T[2]+.17);doc.classList.toggle('cut',p>T[3]+.04)})}
else{wp.forEach((s,i)=>{s.style.transform=`rotate(${i*60}deg)`;s.style.setProperty('--on',1)});now.innerHTML='<b>Cả đội</b><span>Mỗi người một phần, một bài hoàn chỉnh</span>'}

// 4. Khép lại: bông hoa nở ra sau lời chào.
const ep=petals($('#close'),['','','','','',''],['gD']);
if(anim)scene($('#end'),p=>{const t=sm(p,.12,.6);ep.forEach((s,i)=>s.style.transform=`rotate(${i*60*t}deg) scale(${mix(.55,1,t)})`)});

// Trước đây / Có Friday
const desk=v=>{$('#desk').classList.toggle('b',v);$$('#desk button').forEach(x=>x.setAttribute('aria-pressed',(x.dataset.k==='b')===v))};
let dsk=false,mine=false;$$('#desk button').forEach(b=>b.onclick=()=>{mine=true;desk(b.dataset.k==='b')});
if(anim)scene($('#why'),p=>{const v=p>(small?.7:.52);if(v!==dsk){dsk=v;if(!mine)desk(v)}});

// Đổi model
$('#pick').innerHTML=['Claude','ChatGPT','Gemini','Grok','DeepSeek','Ollama'].map((x,i)=>`<button aria-pressed="${!i}">${x}</button>`).join('');
const pk=$$('#pick button'),slot=$('#slot');let pn0=0;
const pickM=i=>{pn0=i;slot.textContent=pk[i].textContent;if(anim)slot.animate([{opacity:0,transform:'translateY(60%)'},{opacity:1,transform:'none'}],{duration:220,easing:'cubic-bezier(.23,1,.32,1)'});pk.forEach((x,n)=>x.setAttribute('aria-pressed',n===i))};
pk.forEach((b,i)=>b.onclick=()=>pickM(i));
let seen=0;if(anim)scene($('#swap'),p=>{const a=small?.3:.08,z=small?.7:.92,i=Math.min(5,Math.floor(cl((p-a)/(z-a))*6));if(i!==seen){seen=i;if(i!==pn0)pickM(i)}});

// Tab dùng chung, có phím mũi tên
function tabs(box,fn){const b=$$('button',box);const pick=x=>{b.forEach(y=>{y.setAttribute('aria-selected',y===x);y.tabIndex=y===x?0:-1});fn(x)};b.forEach((x,i)=>{x.tabIndex=i?-1:0;x.onclick=()=>pick(x);x.onkeydown=e=>{const d={ArrowRight:1,ArrowLeft:-1}[e.key];if(d){const y=b[(i+d+b.length)%b.length];y.focus();pick(y)}}})}
tabs($('#ws'),x=>{const i=$('#wi');i.src=`img/${x.dataset.i}.webp`;i.alt=x.dataset.a});

// Cài đặt: lấy đúng lệnh trong tệp .github/README.md của kho friday-os
const U='https://github.com/pvietanh26-ops/friday-os',nix=`cd ~\ngit clone ${U}.git friday\ncd friday\nchmod +x install.sh && ./install.sh`;
const I=[['Nhờ AI cài','Cách dễ nhất. Mở Claude Code hoặc Codex trên máy bạn rồi dán câu này:',`Cài FRIDAY OS trên máy này giúp tôi từ ${U}\nLàm đúng phần "Cài đặt" trong tệp .github/README.md của kho đó. Không dùng Docker.\nCài xong thì mở http://localhost:7777 và báo tôi bước tiếp theo.`],
['Windows','Mở PowerShell và chạy lần lượt. Máy chưa có Git thì chạy winget install Git.Git trước, rồi mở lại PowerShell.',`cd $HOME\ngit clone ${U}.git friday\ncd friday\npowershell -ExecutionPolicy Bypass -File install.ps1`],
['macOS','Mở Terminal và chạy lần lượt. Đừng đặt thư mục này trong Desktop hay Documents, macOS sẽ chặn chương trình chạy nền.',nix],
['Linux','Mở Terminal và chạy lần lượt.',nix],
['Máy chủ VPS','Muốn Friday chạy cả khi bạn tắt máy tính thì thuê một máy chủ Linux rồi chạy các lệnh này. Đặt mật khẩu mạnh và bật xác thực hai lớp trước khi mở ra Internet.',nix]];
const os=$('#os'),pn=$('#pane'),cp=$('button',pn);
os.innerHTML=I.map((x,i)=>`<button role="tab" aria-controls="pane" aria-selected="${!i}" data-n="${i}">${x[0]}</button>`).join('');
const put=x=>{const v=I[x.dataset.n];$('p',pn).textContent=v[1];$('pre',pn).textContent=v[2];cp.textContent='Sao chép'};
tabs(os,put);put($('button',os));
cp.onclick=async()=>{try{await navigator.clipboard.writeText($('pre',pn).textContent);cp.textContent='Đã chép'}catch(e){getSelection().selectAllChildren($('pre',pn));cp.textContent='Bấm Ctrl/Cmd+C'}};

ScrollCraft.mount(document);
}

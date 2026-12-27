{
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const still=matchMedia('(prefers-reduced-motion:reduce)').matches;
// Chạy một hàm theo nhịp, chỉ khi phần đó đang trong màn hình.
function every(el,ms,fn){let id=0;new IntersectionObserver(([e])=>{clearInterval(id);if(e.isIntersecting&&!still)id=setInterval(fn,ms)},{threshold:.2}).observe(el)}

$('#tong').onclick=()=>{const r=document.documentElement,t=r.dataset.theme==='dark'?'light':'dark';r.dataset.theme=t;try{localStorage.setItem('friday-tong',t)}catch(e){}};
const nav=$('#nav'),mn=$('#menu');
const open=v=>{nav.classList.toggle('on',v);mn.setAttribute('aria-expanded',v);mn.setAttribute('aria-label',v?'Đóng menu':'Mở menu')};
mn.onclick=()=>open(!nav.classList.contains('on'));nav.onclick=()=>open(false);
addEventListener('keydown',e=>{if(e.key==='Escape')open(false)});

// Dải chữ chạy: lặp nội dung hai lần để nối liền.
$$('.tape').forEach(t=>{const h=t.dataset.t.split('|').map(x=>`<span>${x}</span>`).join('');t.innerHTML=h+h.replaceAll('<span>','<span aria-hidden="true">')});

// Bông hoa: mỗi cánh là một bộ não, cánh sáng là cộng sự đang làm.
const P=[['Claude','Người viết','Đang soạn bài cho tuần mới'],['ChatGPT','Người duyệt','Đã soát xong, sửa hai chỗ'],['Gemini','Nghiên cứu','Đang tìm nguồn'],['Grok','Người đăng','Đã xếp lịch bài thứ Hai'],['DeepSeek','Số liệu','Báo cáo cuối ngày đã xong'],['Ollama','Thư ký','Đang sắp lại ghi chú riêng']];
$('#fl').innerHTML=P.map(([n],i)=>{const a=(i*60-90)*Math.PI/180;return `<use href="#p" class="pt" transform="rotate(${i*60})"/><text x="${62*Math.cos(a)}" y="${62*Math.sin(a)+2.5}">${n}</text>`}).join('');
let k=-1;const petals=$$('.pt'),names=$$('#fl text');
petals[0].classList.add('on');names[0].classList.add('on');
every($('.flower'),2600,()=>{k=(k+1)%6;petals.forEach((p,i)=>p.classList.toggle('on',i===k));names.forEach((p,i)=>p.classList.toggle('on',i===k));$('#say').innerHTML=`<b>${P[k][1]}</b>${P[k][2]}`});

// Trước đây / Có Friday
$$('#desk button').forEach(b=>b.onclick=()=>{$('#desk').classList.toggle('b',b.dataset.k==='b');$$('#desk button').forEach(x=>x.setAttribute('aria-pressed',x===b))});

// Một vòng quanh Friday
const im=$$('#film img'),C=['Lập từng cộng sự, mỗi người một vai.','Ghép họ thành team và giao việc trong một phòng chat.','Theo dõi việc đang chờ, đang làm và cần bạn duyệt.','Tin nhắn của khách từ mọi kênh về một hộp thư.'];
let f=0,go=!still;const pl=$('#play'),II='<path d="M7 5h4v14H7zM13 5h4v14h-4z"/>',TR='<path d="M8 5v14l11-7z"/>';
const show=()=>{im.forEach((x,i)=>x.classList.toggle('on',i===f));$('#cap').textContent=C[f]},lab=()=>{pl.firstElementChild.innerHTML=go?II:TR;pl.setAttribute('aria-label',go?'Dừng':'Chạy')};
lab();pl.onclick=()=>{go=!go;lab();if(go){f=(f+1)%4;show()}};
new IntersectionObserver(([e])=>{clearInterval(show.id);if(e.isIntersecting)show.id=setInterval(()=>{if(go){f=(f+1)%4;show()}},3600)}).observe($('#film'));

// Một yêu cầu, cả đội làm
const W=$$('.work div'),D=['Tìm được 3 ý từ ghi chú','Bản nháp đã xong','Sửa một chỗ, đạt','Đã xếp lịch đăng'],N=['Đang đọc bộ não','Đang viết','Đang soát','Đang xếp lịch'],out=$('.out');
let s=still?4:-1;const step=()=>{s=still?4:(s+1)%6;W.forEach((w,i)=>{w.classList.toggle('on',i===s);w.classList.toggle('ok',i<s);$('em',w).textContent=i<s?D[i]:i===s?N[i]:''});out.textContent=s>3?'Đã lưu vào bộ não: noi-dung/tra-sen.md':''};
step();every($('#flow'),1700,step);

// Đổi model
$('#pick').innerHTML=['Claude','ChatGPT','Gemini','Grok','DeepSeek','Ollama'].map((x,i)=>`<button aria-pressed="${!i}">${x}</button>`).join('');
$$('#pick button').forEach(b=>b.onclick=()=>{$('#slot').textContent=b.textContent;$$('#pick button').forEach(x=>x.setAttribute('aria-pressed',x===b))});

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
}

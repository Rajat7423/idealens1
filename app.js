const input = document.getElementById('ideaInput');
const count = document.getElementById('charCount');
const btn = document.getElementById('analyzeBtn');
const errorBox = document.getElementById('error');
input.addEventListener('input', () => count.textContent = input.value.length);
btn.addEventListener('click', async () => {
  errorBox.textContent = '';
  btn.disabled = true; btn.innerHTML = 'Analyzing <span class="spinner"></span>';
  try {
    const res = await fetch('/analyze', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({idea:input.value})});
    const data = await res.json();
    if(data.error) throw new Error(data.error);
    render(data); loadHistory();
    document.getElementById('results').classList.remove('hidden');
    document.getElementById('results').scrollIntoView({behavior:'smooth', block:'start'});
  } catch(e) { errorBox.textContent = e.message || 'Something went wrong. Please try again.'; }
  finally { btn.disabled = false; btn.innerHTML = 'Run analysis <span>↗</span>'; }
});
function render(d) {
  document.getElementById('overall').textContent = d.overall;
  document.getElementById('verdict').textContent = d.verdict;
  document.getElementById('scoreRing').style.setProperty('--score', d.overall * 3.6 + 'deg');
  const rows = document.getElementById('scoreRows'); rows.innerHTML = '';
  Object.entries(d.scores).forEach(([name, score]) => {
    const row = document.createElement('div'); row.className='score-row';
    row.innerHTML = `<div class="row-label"><span>${name}</span><b>${score}</b></div><div class="bar"><i style="width:${score}%"></i></div>`;
    rows.appendChild(row);
  });
  fillList('strengths', d.strengths); fillList('weaknesses', d.weaknesses); fillList('roadmap', d.roadmap, true);
  const stack = document.getElementById('stack'); stack.innerHTML = '';
  d.stack.forEach(x => {const el=document.createElement('span');el.className='stack-tag';el.textContent=x;stack.appendChild(el);});
  document.getElementById('disclaimer').textContent = d.disclaimer + ' · ' + d.created_at;
}
function fillList(id, items, numbered=false) {
  const el=document.getElementById(id); el.innerHTML='';
  items.forEach(t=>{const li=document.createElement('li');li.textContent=t;el.appendChild(li);});
}
async function loadHistory() {
  const res=await fetch('/history'); const items=await res.json(); const el=document.getElementById('historyList'); el.innerHTML='';
  if(!items.length){el.innerHTML='<span class="muted small">Your analyses will appear here.</span>';return;}
  items.forEach(x=>{const div=document.createElement('div');div.className='history-item';div.innerHTML=`<span class="history-dot"></span><span class="history-name"></span><b>${x.score}</b>`;div.querySelector('.history-name').textContent=x.idea;el.appendChild(div);});
}
loadHistory();

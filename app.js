const input = document.getElementById('ideaInput');
const count = document.getElementById('charCount');
const btn = document.getElementById('analyzeBtn');
const errorBox = document.getElementById('error');
let lastIdea = '';
input.addEventListener('input', () => count.textContent = input.value.length);
btn.addEventListener('click', async () => {
  errorBox.textContent = '';
  btn.disabled = true; btn.innerHTML = 'Analyzing <span class="spinner"></span>';
  try {
    const res = await fetch('/analyze', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({idea:input.value})});
    const data = await res.json();
    if(data.error) throw new Error(data.error);
    lastIdea = input.value.trim();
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

document.querySelectorAll('.tool-tab').forEach(tab => tab.addEventListener('click', () => {
  document.querySelectorAll('.tool-tab').forEach(x => x.classList.toggle('active', x === tab));
  document.querySelectorAll('.tool-panel').forEach(x => x.classList.toggle('hidden', x.id !== `panel-${tab.dataset.panel}`));
}));
document.querySelectorAll('[data-action]').forEach(button => button.addEventListener('click', async () => {
  const action = button.dataset.action;
  const targetMap = {competitors:'competitorOutput', calculator:'calculatorOutput', pitch:'pitchOutput', roadmap:'roadmapOutput', mentor:'mentorOutput'};
  const output = document.getElementById(targetMap[action]); output.replaceChildren();
  const payload = {idea: lastIdea || input.value.trim()};
  if(action === 'competitors') payload.competitors = document.getElementById('competitorInput').value.split(',').map(x=>x.trim()).filter(Boolean);
  if(action === 'calculator') Object.assign(payload, {cost:document.getElementById('fixedCost').value, price:document.getElementById('unitPrice').value, variable:document.getElementById('unitCost').value});
  if(action === 'pitch') payload.audience = document.getElementById('pitchAudience').value;
  if(action === 'mentor') payload.question = document.getElementById('mentorQuestion').value;
  button.disabled = true;
  const original = button.innerHTML; button.innerHTML = 'Working <span class="spinner"></span>';
  try {
    const response = await fetch(`/${action === 'competitors' ? 'market' : action}`, {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(payload)});
    const result = await response.json(); if(!response.ok || result.error) throw new Error(result.error || 'Could not create this result.');
    renderToolResult(action, result, output);
  } catch(error) { const p=document.createElement('p'); p.className='tool-error'; p.textContent=error.message || 'Please try again.'; output.appendChild(p); }
  finally {button.disabled=false;button.innerHTML=original;}
}));
function renderToolResult(action, data, output) {
  if(action==='competitors') {
    data.items.forEach(item=>{const card=document.createElement('div');card.className='output-card';const h=document.createElement('h4');h.textContent=item.name;card.appendChild(h);item.questions.forEach(q=>{const p=document.createElement('p');p.textContent='• '+q;card.appendChild(p)});output.appendChild(card)});
    const note=document.createElement('p');note.className='tool-note';note.textContent=data.note;output.appendChild(note);
  } else if(action==='calculator') {
    const card=document.createElement('div');card.className='output-card';card.innerHTML=`<b>${data.break_even_customers.toLocaleString()} customers</b> needed to break even each month · contribution ₹${data.contribution.toLocaleString()} per customer.`;
    const note=document.createElement('p');note.className='tool-note';note.textContent=data.assumption;output.append(card,note);
  } else if(action==='pitch') {
    data.slides.forEach((slide,i)=>{const card=document.createElement('div');card.className='output-card pitch-slide';const h=document.createElement('h4');h.textContent=`${String(i+1).padStart(2,'0')} · ${slide.title}`;const b=document.createElement('b');b.textContent=slide.headline;const p=document.createElement('p');p.textContent=slide.body;card.append(h,b,p);output.appendChild(card)});
    const copy=document.createElement('button');copy.className='copy-btn';copy.textContent='Copy outline';copy.onclick=()=>navigator.clipboard.writeText(data.slides.map((s,i)=>`${i+1}. ${s.title}\n${s.headline}\n${s.body}`).join('\n\n'));output.appendChild(copy);
  } else if(action==='roadmap') {
    data.weeks.forEach(week=>{const card=document.createElement('div');card.className='output-card';const h=document.createElement('h4');h.textContent=week.title;card.appendChild(h);week.tasks.forEach(task=>{const p=document.createElement('p');p.textContent='□ '+task;card.appendChild(p)});output.appendChild(card)});
  } else {
    const card=document.createElement('div');card.className='output-card';const h=document.createElement('h4');h.textContent=data.mode;const p=document.createElement('p');p.textContent=data.answer;card.append(h,p);output.appendChild(card);
  }
}

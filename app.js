const input = document.getElementById('ideaInput');
const count = document.getElementById('charCount');
const btn = document.getElementById('analyzeBtn');
const errorBox = document.getElementById('error');
let lastIdea = '';
const languageSelect = document.getElementById('languageSelect');
const lang = () => languageSelect.value;
languageSelect.value = localStorage.getItem('idealens-language') || 'en';
languageSelect.addEventListener('change', () => { localStorage.setItem('idealens-language', lang()); renderIdeaBankLabels(); });
input.addEventListener('input', () => count.textContent = input.value.length);
btn.addEventListener('click', async () => {
  errorBox.textContent = '';
  btn.disabled = true; btn.innerHTML = 'Analyzing <span class="spinner"></span>';
  try {
    const res = await fetch('/analyze', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({idea:input.value, language:lang()})});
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

const favoriteKey = 'idealens-favorites';
function getFavorites(){try{return JSON.parse(localStorage.getItem(favoriteKey)||'[]')}catch{return []}}
function renderFavorites(){
  const list=document.getElementById('favoritesList'); list.replaceChildren();
  const favorites=getFavorites();
  if(!favorites.length){const empty=document.createElement('span');empty.className='muted small';empty.textContent='Save ideas you want to revisit.';list.appendChild(empty);return;}
  favorites.forEach((idea,index)=>{const row=document.createElement('div');row.className='history-item';const name=document.createElement('span');name.className='history-name';name.textContent=idea.title;const remove=document.createElement('button');remove.className='favorite-remove';remove.textContent='×';remove.setAttribute('aria-label',`Remove ${idea.title}`);remove.onclick=()=>{const all=getFavorites();all.splice(index,1);localStorage.setItem(favoriteKey,JSON.stringify(all));renderFavorites()};row.append(name,remove);list.appendChild(row)});
}
renderFavorites();
let ideaNextOffset=null;
async function requestIdeas(append=false){
  const button=document.getElementById('generateBtn'), more=document.getElementById('moreIdeasBtn'), error=document.getElementById('generatorError'), container=document.getElementById('generatedIdeas');
  error.textContent='';if(!append){container.replaceChildren();ideaNextOffset=0;more.classList.add('hidden')}button.disabled=true;more.disabled=true;
  const oldButton=button.innerHTML,oldMore=more.textContent;button.innerHTML='Finding ideas <span class="spinner"></span>';if(append)more.textContent='Loading more…';
  const fields={category:'genCategory',industry:'genIndustry',location:'genLocation',budget:'genBudget',skills:'genSkills',customers:'genCustomers'};
  const payload={language:lang(),mode:document.getElementById('genMode').value,experience:document.getElementById('genExperience').value,offset:append?(ideaNextOffset||0):0};
  Object.entries(fields).forEach(([key,id])=>payload[key]=document.getElementById(id).value.trim());
  try{
    const response=await fetch('/generate-ideas',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    const data=await response.json();if(!response.ok||data.error)throw new Error(data.error||'Could not load ideas.');
    data.ideas.forEach(idea=>container.appendChild(ideaCard(idea)));
    document.getElementById('ideaBankNote').textContent=data.note||'';ideaNextOffset=data.next_offset;
    more.classList.toggle('hidden',ideaNextOffset===null);more.textContent=lang()==='hi'?'6 और विचार दिखाएँ':lang()==='hinglish'?'6 aur ideas dikhayein':'Show 6 more ideas';
  }catch(e){error.textContent=e.message||'Please try again.'}
  finally{button.disabled=false;button.innerHTML=oldButton;more.disabled=false;if(append&&ideaNextOffset!==null)more.textContent=lang()==='hi'?'6 और विचार दिखाएँ':lang()==='hinglish'?'6 aur ideas dikhayein':'Show 6 more ideas';else if(append&&ideaNextOffset===null)more.textContent=oldMore}
}
document.getElementById('generateBtn').addEventListener('click',()=>requestIdeas(false));
document.getElementById('moreIdeasBtn').addEventListener('click',()=>requestIdeas(true));
document.querySelectorAll('[data-idea-filter]').forEach(chip=>chip.addEventListener('click',()=>{document.getElementById('genCategory').value=chip.dataset.ideaFilter;document.getElementById('genIndustry').value='';requestIdeas(false)}));
function renderIdeaBankLabels(){
  const labels={
    en:{categories:['🤖 Robotics & machines','🍲 Food','🌱 Agriculture','🏨 Hotels & stays','⚙️ Manufacturing','🛠 Local services','📚 Education','♻️ Sustainability'],hint:'Pick a category or enter your budget and skills. You can browse without filling anything.',button:'Show ideas'},
    hi:{categories:['🤖 रोबोटिक्स और मशीनें','🍲 खाना','🌱 खेती','🏨 होटल और ठहराव','⚙️ निर्माण','🛠 स्थानीय सेवाएँ','📚 शिक्षा','♻️ पर्यावरण'],hint:'श्रेणी चुनें या बजट और कौशल लिखें। खाली छोड़कर भी विचार देख सकते हैं।',button:'विचार दिखाएँ'},
    hinglish:{categories:['🤖 Robotics & machines','🍲 Food','🌱 Farming','🏨 Hotels & stays','⚙️ Manufacturing','🛠 Local services','📚 Education','♻️ Sustainability'],hint:'Category choose karein ya budget aur skills likhein. Sab blank chhod kar bhi ideas dekh sakte hain.',button:'Ideas dikhayein'}
  }[lang()];
  document.querySelectorAll('[data-idea-filter]').forEach((chip,index)=>chip.textContent=labels.categories[index]);
  document.getElementById('ideaBankHint').textContent=labels.hint;
  const button=document.getElementById('generateBtn');if(!button.disabled)button.innerHTML=`${labels.button} <span>↗</span>`;
}
renderIdeaBankLabels();
function ideaCard(idea){
  const card=document.createElement('article');card.className='generated-card';
  const title=document.createElement('h3');title.textContent=idea.title||'Business idea';card.appendChild(title);
  const fieldLabels={en:['Problem','Solution','Target customers','Why customers may choose it','What you need','Estimated startup cost','How it earns money','Difficulty','Growth opportunity'],hi:['समस्या','हल','लक्षित ग्राहक','ग्राहक इसे क्यों चुनें','ज़रूरी चीज़ें','अनुमानित शुरुआती खर्च','कमाई का तरीका','कठिनाई','बढ़ने का मौका'],hinglish:['Problem','Solution','Target customers','Customers aapko kyun chunein','Kya chahiye','Estimated starting cost','Earning kaise hogi','Difficulty','Growth opportunity']}[lang()];
  const fields=fieldLabels.map((label,i)=>[label,[idea.problem,idea.solution,idea.target_audience,idea.usp,(idea.resources||[]).join(' · '),idea.startup_cost,idea.revenue_model,idea.difficulty,idea.growth_opportunities][i]]);
  fields.forEach(([label,value])=>{if(!value)return;const section=document.createElement('p');const strong=document.createElement('b');strong.textContent=`${label}: `;section.append(strong,document.createTextNode(Array.isArray(value)?value.join(' · '):value));card.appendChild(section)});
  const save=document.createElement('button');save.className='save-idea';save.textContent=getFavorites().some(x=>x.title===idea.title)?'Saved ✓':'☆ Save idea';save.onclick=()=>{const all=getFavorites();if(!all.some(x=>x.title===idea.title)){all.unshift(idea);localStorage.setItem(favoriteKey,JSON.stringify(all.slice(0,20)));renderFavorites()}save.textContent='Saved ✓'};card.appendChild(save);return card;
}
const blueprintButton=document.getElementById('blueprintBtn');
blueprintButton.addEventListener('click',async()=>{
  const error=document.getElementById('blueprintError'), results=document.getElementById('blueprintResults');
  error.textContent=''; results.replaceChildren(); blueprintButton.disabled=true; blueprintButton.innerHTML='Building your plan <span class="spinner"></span>';
  const payload={goal:document.getElementById('businessGoal').value.trim(),location:document.getElementById('blueprintLocation').value.trim(),budget:document.getElementById('blueprintBudget').value.trim(),experience:document.getElementById('blueprintExperience').value,language:lang()};
  try{
    const response=await fetch('/blueprint',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    const data=await response.json(); if(!response.ok||data.error)throw new Error(data.error||'Could not build this roadmap.');
    renderBlueprint(data,results); results.classList.remove('hidden'); results.scrollIntoView({behavior:'smooth',block:'start'});
  }catch(e){error.textContent=e.message||'Please try again.'}
  finally{blueprintButton.disabled=false;blueprintButton.innerHTML='Make my roadmap <span>↗</span>'}
});
function renderBlueprint(data,root){
  const words={en:{mode:'Your practical startup roadmap',photos:'Real reference photos',note:'These photos are examples for visual understanding.',customer:'Who will buy this?',first:'What to start with',resources:'What you will need',roadmap:'Your step-by-step roadmap',money:'Simple money plan',risks:'What can go wrong — and how to reduce it',growth:'How to grow',first3:'Your first three actions',purpose:'Why you need it',when:'When to get it',cost:'Rough cost guide',goal:'Goal',actions:'What to do',done:'You are ready for the next step when',earn:'How money works',risk:'Risk',reduce:'How to reduce it',sources:'Official rules and references'},hi:{mode:'आपके काम का आसान रोडमैप',photos:'असली उदाहरण तस्वीरें',note:'ये तस्वीरें समझने के लिए उदाहरण हैं।',customer:'आपके ग्राहक कौन होंगे?',first:'शुरुआत किससे करें',resources:'आपको क्या-क्या चाहिए',roadmap:'आपका आसान कदम-दर-कदम रास्ता',money:'पैसों का आसान हिसाब',risks:'क्या गलत हो सकता है — और बचाव कैसे करें',growth:'आगे कैसे बढ़ें',first3:'आपके पहले तीन काम',purpose:'किस काम आएगा',when:'कब लें',cost:'मोटा खर्च',goal:'लक्ष्य',actions:'क्या करें',done:'अगले कदम पर तब जाएं जब',earn:'पैसा कैसे आएगा',risk:'जोखिम',reduce:'बचाव',sources:'सरकारी नियम और संदर्भ'},hinglish:{mode:'Aapke goal ka simple roadmap',photos:'Real reference photos',note:'Yeh photos samajhne ke liye examples hain.',customer:'Aapke customers kaun honge?',first:'Shuruaat kis se karein',resources:'Aapko kya-kya chahiye',roadmap:'Aapka step-by-step roadmap',money:'Simple money plan',risks:'Kya galat ho sakta hai — aur bachav kaise karein',growth:'Aage kaise grow karein',first3:'Aapke first three actions',purpose:'Kis kaam aayega',when:'Kab lena hai',cost:'Rough cost guide',goal:'Goal',actions:'Kya karein',done:'Next step par tab jayein jab',earn:'Paise kaise aayenge',risk:'Risk',reduce:'Bachav',sources:'Official rules aur references'}}[lang()];
  const heading=document.createElement('div');heading.className='blueprint-title';const eyebrow=document.createElement('div');eyebrow.className='eyebrow';eyebrow.textContent=words.mode;const h=document.createElement('h2');h.textContent=data.title;const summary=document.createElement('p');summary.textContent=data.summary||'';heading.append(eyebrow,h,summary);root.appendChild(heading);
  const intro=document.createElement('div');intro.className='blueprint-intro';const introText=document.createElement('p');introText.textContent=data.what_this_means||'';const customer=document.createElement('p');customer.innerHTML='';const cb=document.createElement('b');cb.textContent=`${words.customer} `;customer.append(cb,document.createTextNode(data.customer||''));const first=document.createElement('p');const fb=document.createElement('b');fb.textContent=`${words.first} `;first.append(fb,document.createTextNode(data.first_version||''));intro.append(introText,customer,first);root.appendChild(intro);
  const gallery=document.createElement('section');gallery.className='blueprint-section photo-section';const ph=document.createElement('h3');ph.textContent=words.photos;gallery.appendChild(ph);const grid=document.createElement('div');grid.className='photo-grid';(data.images||[]).forEach(image=>{const figure=document.createElement('figure');const img=document.createElement('img');img.src=image.src;img.alt=image.alt||'Real reference photo';img.loading='lazy';img.onerror=()=>{img.classList.add('image-unavailable');img.alt='Photo could not load; open the source photo instead.'};const caption=document.createElement('figcaption');const credit=document.createElement('span');credit.textContent=image.credit||'Photo source';const link=document.createElement('a');link.href=image.link;link.target='_blank';link.rel='noopener noreferrer';link.textContent='View photo ↗';caption.append(credit,link);figure.append(img,caption);grid.appendChild(figure)});gallery.append(grid);const note=document.createElement('p');note.className='tool-note';note.textContent=data.image_note||words.note;gallery.appendChild(note);root.appendChild(gallery);
  addBlueprintSection(root,words.resources,(data.resources||[]).map(item=>({title:item.name,lines:[[words.purpose,item.purpose],[words.when,item.when_to_buy],[words.cost,item.cost_estimate]]})));
  addBlueprintSection(root,words.roadmap,(data.roadmap||[]).map(step=>({title:step.stage,lines:[[words.goal,step.goal],[words.actions,(step.actions||[]).map(x=>`• ${x}`).join('\n')],[words.done,step.done_when]]})));
  addBlueprintSection(root,words.money,(data.money_plan||[]).map(item=>({title:item.item,lines:[[words.earn,item.explanation]]})));
  addBlueprintSection(root,words.risks,(data.risks||[]).map(item=>({title:`${words.risk}: ${item.risk}`,lines:[[words.reduce,item.reduce_it]]})));
  addBlueprintSection(root,words.growth,(data.growth||[]).map(item=>({title:item,lines:[]})));
  addBlueprintSection(root,words.first3,(data.first_3_actions||[]).map((item,index)=>({title:`${index+1}. ${item}`,lines:[]})));
  if((data.sources||[]).length){const section=document.createElement('section');section.className='blueprint-section';const h3=document.createElement('h3');h3.textContent=words.sources;section.appendChild(h3);const grid=document.createElement('div');grid.className='blueprint-card-grid';data.sources.forEach(source=>{const card=document.createElement('article');card.className='blueprint-detail-card';const h4=document.createElement('h4');h4.textContent=source.title;const p=document.createElement('p');p.textContent=source.claim||'';const a=document.createElement('a');a.href=source.url;a.target='_blank';a.rel='noopener noreferrer';a.textContent='Open official source ↗';a.style.color='#b5a3ff';card.append(h4,p,a);grid.appendChild(card)});section.appendChild(grid);root.appendChild(section)}
  if(data.note){const disclaimer=document.createElement('p');disclaimer.className='blueprint-disclaimer';disclaimer.textContent=data.note;root.appendChild(disclaimer)}
}
function addBlueprintSection(root,title,items){if(!items.length)return;const section=document.createElement('section');section.className='blueprint-section';const heading=document.createElement('h3');heading.textContent=title;section.appendChild(heading);const grid=document.createElement('div');grid.className='blueprint-card-grid';items.forEach(item=>{const card=document.createElement('article');card.className='blueprint-detail-card';const h=document.createElement('h4');h.textContent=item.title;card.appendChild(h);(item.lines||[]).forEach(([label,value])=>{if(!value)return;const p=document.createElement('p');const b=document.createElement('b');b.textContent=`${label}: `;p.append(b,document.createTextNode(value));card.appendChild(p)});grid.appendChild(card)});section.appendChild(grid);root.appendChild(section)}

document.querySelectorAll('.tool-tab').forEach(tab => tab.addEventListener('click', () => {
  document.querySelectorAll('.tool-tab').forEach(x => x.classList.toggle('active', x === tab));
  document.querySelectorAll('.tool-panel').forEach(x => x.classList.toggle('hidden', x.id !== `panel-${tab.dataset.panel}`));
}));
document.querySelectorAll('[data-action]').forEach(button => button.addEventListener('click', async () => {
  const action = button.dataset.action;
  const targetMap = {competitors:'competitorOutput', calculator:'calculatorOutput', pitch:'pitchOutput', roadmap:'roadmapOutput', mentor:'mentorOutput'};
  const output = document.getElementById(targetMap[action]); output.replaceChildren();
  const payload = {idea: lastIdea || input.value.trim(), language:lang()};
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

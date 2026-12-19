const $ = id => document.getElementById(id);
const fields = ['reference','answer','required'].map($);
const labels = ['supported','contradicted','unsupported'];
const title = s => s[0].toUpperCase()+s.slice(1);
const pct = n => n == null ? '—' : Math.round(n*100)+'%';
let report, revision=0;
function add(parent,tag,text,cls=''){
  const el=document.createElement(tag);
  el.textContent=text;
  el.className=cls;
  parent.append(el);
  return el;
}
document.querySelectorAll('nav button').forEach((button,i)=>{
  button.onclick=()=>{
    document.querySelector('.active').classList.remove('active');
    button.classList.add('active');
    document.querySelectorAll('section').forEach((section,j)=>section.hidden=i!==j);
  };
});
const facts=()=>$('required').value.split('\n').map(x=>x.trim()).filter(Boolean);
function changed(){
  revision++;
  $('report').hidden=true;
  $('notice').textContent='';
  $('count').textContent=facts().length;
  fields.slice(0,2).forEach(field=>{
    field.nextElementSibling.textContent=(field.value.match(/\S+/g)||[]).length+' words';
  });
}
fields.forEach(field=>field.oninput=()=>{changed();$('demo').value='Custom'});
document.querySelectorAll('.clear').forEach((btn,i)=>btn.onclick=()=>{
  fields[i].value='';fields[i].oninput();fields[i].focus();
});
function highlight(parent,field,text){
  const index=field.value.indexOf(text);
  const box=add(parent,'div',field.value.slice(0,index));
  add(box,'mark',text);
  box.append(field.value.slice(index+text.length));
}
function render(filter='all'){
  const rows=report.claims;
  $('percent').textContent=pct(report.support_rate);
  $('track').replaceChildren();
  $('filters').replaceChildren();
  $('rows').replaceChildren();
  $('missing').textContent=report.missing.length?'Required facts needing review — '+report.missing.join(' • '):'';
  for(const label of ['all',...labels]){
    const n=rows.filter(r=>label==='all'||r.verdict===label).length;
    if(label!=='all' && n) add($('track'),'span','',label).style.width=n/rows.length*100+'%';
    const btn=add($('filters'),'button',title(label)+'  '+n,label+(filter===label?' chosen':''));
    btn.onclick=()=>render(label);
  }
  const visible=rows.filter(r=>filter==='all'||filter===r.verdict);
  if(!visible.length) add($('rows'),'p','No claims to display.');
  visible.forEach(row=>{
    const card=add($('rows'),'article','',row.verdict);
    const button=add(card,'button','','claim');
    add(button,'span',title(row.verdict),'badge');
    button.append(row.claim);
    const panel=add(card,'div','','explain');
    panel.hidden=true;
    button.setAttribute('aria-expanded','false');
    button.onclick=()=>{
      panel.hidden=!panel.hidden;
      button.setAttribute('aria-expanded',String(!panel.hidden));
    };
    add(panel,'small',row.verdict==='unsupported'?'Closest wording · insufficient evidence':'Reference evidence');
    highlight(panel,fields[0],row.evidence);
    add(panel,'small','Answer');
    highlight(panel,fields[1],row.claim);
    add(panel,'p',row.reason);
  });
  $('report').hidden=false;
}
const browserMode=document.body.hasAttribute('data-browser');
let worker;
function browserCheck(input){
  return new Promise((resolve,reject)=>{
    worker??=new Worker('worker.mjs',{type:'module'});
    worker.onmessage=({data})=>{
      if(data.progress)$('notice').textContent=data.progress;
      else if(data.error)reject(new Error(data.error));
      else resolve(data.result);
    };
    worker.onerror=()=>{
      worker.terminate();
      worker=null;
      reject(new Error('Could not start inference. Try a current desktop browser or the Python version.'));
    };
    worker.postMessage(input);
  });
}
async function serverCheck(input){
  const response=await fetch('/check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(input)});
  const data=await response.json();
  if(!response.ok)throw Error(typeof data.detail==='string'?data.detail:'Check input lengths and number of required facts.');
  return data;
}
$('run').onclick=async()=>{
  const version=revision;
  $('run').disabled=true;
  $('notice').textContent='Checking locally…';
  try{
    const input={reference:fields[0].value,answer:fields[1].value,required:facts()};
    if(!input.reference.trim()||!input.answer.trim())throw Error('Enter both a reference and an answer.');
    const data=await (browserMode?browserCheck:serverCheck)(input);
    if(version!==revision){$('notice').textContent='Inputs changed. Run the check again.';return}
    report=data;
    $('notice').textContent='';
    render();
  }catch(error){$('notice').textContent=error.message}
  finally{$('run').disabled=false}
};
$('save').onclick=()=>{
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));
  link.download='groundcheck.json';link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
async function init(){
  const [examples,stats]=await Promise.all(['examples','results'].map(name=>fetch(name+'.json').then(r=>r.json())));
  for(const name of [...Object.keys(examples),'Custom']) add($('demo'),'option',name);
  $('demo').onchange=()=>{
    const data=examples[$('demo').value];
    fields.forEach(field=>field.value=data?[data[field.id]].flat().join('\n'):'');
    changed();
    if(data&&!browserMode)$('run').click();
  };
  $('demo').onchange();
  const table=add($('stats'),'table','');
  const header=add(table,'tr','');
  for(const h of ['Method','Correct','Accuracy','Macro F1','False support','Time'])add(header,'th',h);
  for(const [name,s] of Object.entries(stats)){
    const row=add(table,'tr','');
    for(const cell of [title(name),s.correct+'/'+s.total,pct(s.correct/s.total),s.macro_f1.toFixed(3),pct(s.false_support),s.seconds+' s'])add(row,'td',cell);
  }
  for(const e of stats.hybrid.errors){
    const card=add($('errors'),'article','');
    add(card,'b',e.claim);
    add(card,'p',e.reference);
    add(card,'div','Expected '+e.expected+' · Predicted '+e.verdict);
  }
}
init().catch(e=>$('notice').textContent=e.message);

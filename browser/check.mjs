import * as ort from './ort.wasm.min.mjs';
import {Tokenizer} from './tokenizers.min.mjs';

ort.env.wasm.numThreads = 1;
let session, tokenizer;

export async function load(json, bytes) {
  tokenizer = new Tokenizer(json, {});
  session = await ort.InferenceSession.create(bytes, {executionProviders:['wasm']});
}

async function infer(source, claim) {
  const encoded = tokenizer.encode(source, {text_pair:claim});
  if (encoded.ids.length > 512) throw Error('Split long sentences into shorter passages.');
  const tensor = values => new ort.Tensor('int64', BigInt64Array.from(values, BigInt), [1,values.length]);
  const result = await session.run({input_ids:tensor(encoded.ids),attention_mask:tensor(encoded.attention_mask)});
  const logits = Array.from(result[session.outputNames[0]].data);
  const weights = logits.map(v=>Math.exp(v-Math.max(...logits)));
  return weights.map(v=>v/weights.reduce((a,b)=>a+b));
}

const split = text => text.split(/(?<=[.!?])\s+|[\n;]+|,\s+(?:and |but )?(?=\w+ (?:is|are|can|must|will|takes?|costs?)\b)|\s+(?:and|but) (?=\w+ (?:is|are|can|must|will|takes?|costs?)\b)/i).map(x=>x.trim()).filter(Boolean);
const words = s => new Set(s.toLowerCase().match(/\w+/g)||[]);
function overlap(a,b){
  const x=words(a), y=words(b);
  return [...x].filter(w=>y.has(w)).length / Math.max(1,new Set([...x,...y]).size);
}

const quantity = /[$€£₹]?\d+(?:,\d{3})*(?:\.\d+)?(?:%|\s+(?:business |calendar )?(?:days?|hours?|weeks?|months?|years?))?/gi;
const stop = new Set('the is are a an within for of in to and or may must can be have has days day hours weeks business calendar customers'.split(' '));
const stems = s => [...words(s)].filter(w=>/^[a-z]+$/.test(w)).map(w=>w.replace(/s+$/,''));
async function compare(source,claim){
  const [a,b]=[source,claim].map(s=>s.toLowerCase().replace(/^\.+|\.+$/g,''));
  if(a===b)return ['supported','Direct match in the reference.'];
  const x=a.match(quantity)||[], y=b.match(quantity)||[];
  const unit=v=>v.replace(/[\d.,]/g,'').replace(/s+$/,'');
  const value=v=>Number(v.replace(/,/g,'').match(/[\d.]+/)[0]);
  if(x.length===1 && y.length===1 && a.replace(quantity,'#')===b.replace(quantity,'#')
    && unit(x[0])===unit(y[0]) && value(x[0])!==value(y[0])
    && !/\b(within|up to|at least|at most|over|under|more|less|about|before|after)\b/.test(a))
    return ['contradicted','Same wording, different value ('+x[0]+' vs '+y[0]+').'];
  const [conflict,support]=await infer(source,claim);
  if(support>=.8){
    if(x.length && y.length && x.join('|')!==y.join('|'))
      return ['unsupported','The quantities differ. Check units and scope manually.'];
    return ['supported','The local inference model finds that this passage implies the claim.'];
  }
  const other=new Set(stems(b));
  if(conflict>=.8 && stems(a).some(w=>other.has(w)&&!stop.has(w)))
    return ['contradicted','The local inference model finds a conflict with this passage.'];
  return ['unsupported','No passage clearly establishes or contradicts this claim.'];
}

async function verify(sources,claim){
  const decisions={};
  for(const evidence of [...sources].sort((a,b)=>overlap(b,claim)-overlap(a,claim))){
    const [verdict,reason]=await compare(evidence,claim);
    decisions[verdict]??={claim,evidence,verdict,reason};
  }
  if(decisions.supported && decisions.contradicted)
    return {...decisions.supported,verdict:'unsupported',reason:'Conflicting evidence. Review also: '+decisions.contradicted.evidence};
  return decisions.supported||decisions.contradicted||decisions.unsupported;
}

export async function check({reference,answer,required=[]}){
  const sources=split(reference), parts=split(answer);
  if(!sources.length)throw Error('Provide a reference document.');
  if(parts.length*(sources.length+required.length)>200)throw Error('Use shorter inputs (maximum 200 comparisons).');
  const claims=[],missing=[];
  for(const c of parts)claims.push(await verify(sources,c));
  const grounded=claims.filter(r=>r.verdict==='supported').map(r=>r.claim);
  for(const f of required)if((await verify(grounded,f))?.verdict!=='supported')missing.push(f);
  return {mode:'browser',claims,missing,support_rate:claims.length?grounded.length/claims.length:null};
}

import {readFileSync as read} from 'node:fs';
import {load,check} from '../scratch/site/check.mjs';
import assert from 'node:assert/strict';
await load(JSON.parse(read('model/tokenizer.json')),new Uint8Array(read('scratch/site/model.onnx')));
const examples=JSON.parse(read('web/examples.json'));
const mixed=await check(examples.Mixed);
assert.deepEqual(mixed.claims.map(r=>r.verdict),['supported','contradicted','unsupported']);
assert.deepEqual(mixed.missing,examples.Mixed.required);
const errors=JSON.parse(read('web/results.json')).hybrid.errors;
const [header,...rows]=read('heldout.tsv','utf8').trim().split(/\r?\n/);
const labels=header.split('\t').slice(1);
let matches=0;
for(const row of rows){
  const [reference,...claims]=row.split('\t');
  for(const [i,answer] of claims.entries()){
    const expected=errors.find(e=>e.claim===answer)?.verdict??labels[i];
    const result=await check({reference,answer});
    if(result.claims[0].verdict===expected)matches++;
    else console.log('Divergence:',answer,result.claims[0].verdict,expected);
  }
}
console.log('Agrees with Python:',matches,'of 30');
assert.equal(matches,30);


import {load,check} from './check.mjs';
let ready=false;
async function asset(name){
  const response=await fetch(name);
  if(!response.ok)throw Error('Could not load '+name+'. Check your connection and retry.');
  return response;
}
self.onmessage=async ({data})=>{
  try{
    if(!ready){
      const model=await asset('model.onnx');
      const bytes=new Uint8Array(172503005);
      let offset=0;
      const reader=model.body.getReader();
      for(;;){
        const {done,value}=await reader.read();
        if(done)break;
        bytes.set(value,offset);
        offset+=value.length;
        postMessage({progress:'Loading model · '+Math.floor(100*offset/bytes.length)+'%'});
      }
      if(offset!==bytes.length)throw Error('Incomplete model download. Please retry.');
      postMessage({progress:'Preparing browser inference…'});
      await load(await (await asset('tokenizer.json')).json(),bytes);
      ready=true;
    }
    postMessage({progress:'Checking in your browser…'});
    postMessage({result:await check(data)});
  }catch(e){postMessage({error:e.message})}
};

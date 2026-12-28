import test from 'node:test';
import assert from 'node:assert/strict';
import {handle} from './corpus-mcp-server.mjs';
test('read-only discovery and invalid limit',async()=>{
 const result=await handle({id:1,method:'tools/list'});
 assert.deepEqual(result.result.tools.map(t=>t.name),['corpus_search']);
 assert.equal(result.result.tools[0].annotations.readOnlyHint,true);
 const invalid=await handle({id:2,method:'tools/call',params:{name:'corpus_search',arguments:{task:'x',limit:true}}});
 assert.equal(invalid.result.isError,true);
});

test('only a valid advice list can indicate an empty search or lessons', async (t) => {
 let payload;
 t.mock.method(globalThis, 'fetch', async () => Response.json(payload));
 const search = async body => {
  payload = body;
  const reply = await handle({id:3, method:'tools/call', params:{
   name:'corpus_search', arguments:{task:'synthetic test',limit:1}}});
  return reply.result;
 };
 for (const body of [{ok:false,advice:[]}, {}, {advice:null}, {error:'private-detail',advice:[]},
                     {advice:[{lesson:'private-detail'}]}, {advice:[{id:42,lesson:''}]}]) {
  const failed = await search(body);
  assert.equal(failed.isError,true);
  assert.doesNotMatch(JSON.stringify(failed),/private-detail|No relevant/);
 }
 assert.match((await search({ok:true,advice:[]})).content[0].text,/No relevant/);
 assert.match((await search({advice:[{id:42,lesson:'Test'}]})).content[0].text,/^#42 /);
});

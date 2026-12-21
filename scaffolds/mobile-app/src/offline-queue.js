// Offline mutation queue: persist, replay in order, drop only on 2xx.
export function createQueue(store){let q=store.load()||[];
 return{enqueue(op){q.push(op);store.save(q)},
  async flush(send){while(q.length){const r=await send(q[0]);if(!r.ok)break;q.shift();store.save(q)}return q.length},
  size:()=>q.length}}

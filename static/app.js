
'use strict';
const $ = id => document.getElementById(id);
const money = cents => new Intl.NumberFormat('en-SG', {style:'currency',currency:'SGD'}).format(cents/100);
let orders=[];
async function request(path, options={}) {
  const res=await fetch(path,options);
  const data=await res.json();
  if(!res.ok) throw new Error(data.error||'Request failed.');
  return data;
}
function show(message){$('message').textContent=message;}
function render(){
  const list=$('orders'); list.replaceChildren();
  const filter=$('filter').value;
  const visible=orders.filter(o=>filter==='All'||o.status===filter);
  if(!visible.length){const tr=document.createElement('tr'); const td=document.createElement('td');td.colSpan=6;td.textContent='No matching orders.';tr.append(td);list.append(tr);}
  for(const o of visible){
    const tr=document.createElement('tr');
    for(const value of [o.customer,o.service,money(o.cents),o.status,o.created]){
      const td=document.createElement('td');td.textContent=value;tr.append(td);
    }
    const td=document.createElement('td');const button=document.createElement('button');
    const next=o.status==='Paid'?'Pending':'Paid';button.textContent='Mark '+next.toLowerCase();
    button.onclick=async()=>{button.disabled=true;try{await request('/api/orders/'+o.id,{method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({status:next})});await load();show('Payment status updated.');}catch(e){show(e.message);}finally{button.disabled=false;}};
    td.append(button);tr.append(td);list.append(tr);
  }
}
async function load(){
  orders=await request('/api/orders');
  const s=await request('/api/summary');
  $('paid').textContent=money(s.paid_cents);$('pending').textContent=money(s.pending_cents);$('total').textContent=money(s.total_cents);$('count').textContent=`${s.customers} / ${s.orders}`;render();
}
$('filter').addEventListener('change',render);
$('order-form').addEventListener('submit',async e=>{
  e.preventDefault();const form=e.currentTarget;const button=form.querySelector('button');button.disabled=true;
  try{const fields=Object.fromEntries(new FormData(form));const data={customer:fields.customer,service:fields.service,cents:Math.round(Number(fields.amount)*100),status:fields.status};await request('/api/orders',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});form.reset();await load();show('Order saved.');}catch(err){show(err.message);}finally{button.disabled=false;}
});
load().catch(e=>show(e.message));

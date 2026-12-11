// Shared helpers: token storage, API calls, small UI utilities.
function getToken(){return localStorage.getItem('tutor_token')||'';}
function setSession(d){localStorage.setItem('tutor_token',d.token);localStorage.setItem('tutor_user',JSON.stringify({username:d.username,full_name:d.full_name,role:d.role}));}
function getUser(){try{return JSON.parse(localStorage.getItem('tutor_user')||'null');}catch(e){return null;}}
function clearSession(){localStorage.removeItem('tutor_token');localStorage.removeItem('tutor_user');}
async function api(path,options){
  options=options||{};
  var headers={'Content-Type':'application/json'};
  if(getToken())headers['Authorization']='Bearer '+getToken();
  var res=await fetch(path,{method:options.method||'GET',headers:headers,body:options.body?JSON.stringify(options.body):undefined});
  var data={};
  try{data=await res.json();}catch(e){}
  if(res.status===401&&!path.startsWith('/api/login')){clearSession();location.href='/index.html';throw new Error(data.error||'Please log in again.');}
  if(!res.ok)throw new Error(data.error||('Request failed ('+res.status+')'));
  return data;
}
function requireLogin(){if(!getToken()){location.href='/index.html';return false;}return true;}
async function logout(){try{await api('/api/logout',{method:'POST',body:{}});}catch(e){}clearSession();location.href='/index.html';}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function masteryBar(pct,strength){var p=Math.max(0,Math.min(100,Number(pct)||0));return '<div class="bar"><div class="'+esc(strength||'weak')+'" style="width:'+p+'%"></div></div>';}
function badge(strength){return '<span class="badge '+esc(strength)+'">'+esc(strength)+'</span>';}
function setUserChip(){var u=getUser(),el=document.getElementById('user-name');if(el&&u)el.textContent=u.full_name+' ('+u.role+')';}
function modelCardHtml(m){
  if(!m||!m.trained)return '<b>ML model:</b> '+(m?esc(m.message):'not available');
  return '<b>'+esc(m.model_type)+'</b> predicts whether you will remember or forget a topic.<br>'+
    '<b>Accuracy: '+m.accuracy+'%</b> &nbsp; Precision: '+m.precision+'% &nbsp; Recall: '+m.recall+'%<br>'+
    '<span class="muted">'+esc(m.message)+' Dataset: '+esc(m.dataset)+'</span>';
}
function param(name){return new URLSearchParams(location.search).get(name);}

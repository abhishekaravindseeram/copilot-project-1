function showPanel(name){
  ['insights','topic','question'].forEach(function(p){
    document.getElementById('panel-'+p).classList.toggle('hidden',p!==name);
    document.getElementById('tab-'+p).classList.toggle('active',p===name);
  });
}
function showMsg(text,ok){
  var m=document.getElementById('msg');m.textContent=text;
  m.className=(ok?'ok-box':'error-box');m.classList.remove('hidden');
  window.scrollTo({top:0,behavior:'smooth'});
}
function val(id){return document.getElementById(id).value.trim();}
async function loadOverview(){
  var d=await api('/api/teacher/overview');
  document.getElementById('user-name').textContent=d.teacher+' (teacher)';
  document.getElementById('ml-metrics').innerHTML=modelCardHtml(d.model);
  document.getElementById('class-topics').innerHTML=
    '<table><tr><th>Topic</th><th>Students tried</th><th>Avg mastery</th><th>Weak</th><th>Medium</th><th>Strong</th></tr>'+
    d.topics.map(function(t){return '<tr><td><b>'+esc(t.name)+'</b></td><td>'+t.attempted+'</td><td>'+
      (t.avg_mastery===null?'—':t.avg_mastery+'%')+'</td><td>'+t.weak+'</td><td>'+t.medium+'</td><td>'+t.strong+'</td></tr>';}).join('')+'</table>';
  document.getElementById('class-students').innerHTML=d.students.length?
    '<table><tr><th>Student</th><th>Topics tried</th><th>Avg mastery</th><th>Weak</th><th>Strong</th><th>Answers</th></tr>'+
    d.students.map(function(s){return '<tr><td><b>'+esc(s.full_name)+'</b> <span class="muted">('+esc(s.username)+')</span></td><td>'+
      s.attempted+'</td><td>'+(s.avg_mastery===null?'—':s.avg_mastery+'%')+'</td><td>'+s.weak+'</td><td>'+s.strong+
      '</td><td>'+s.total_attempts+'</td></tr>';}).join('')+'</table>'
    :'<p class="muted">No students yet.</p>';
  document.getElementById('q-topic').innerHTML=d.topics.map(function(t){
    return '<option value="'+t.id+'">'+esc(t.name)+'</option>';}).join('');
}
async function addTopic(ev){
  ev.preventDefault();
  try{
    var r=await api('/api/teacher/topic',{method:'POST',body:{
      name:val('t-name'),fast_definition:val('t-fast'),kid_explanation:val('t-kid'),
      example:val('t-example'),exam_answer:val('t-exam'),remember_box:val('t-remember'),
      statements:[val('t-s1'),val('t-s2'),val('t-s3')]}});
    showMsg(r.message,true);ev.target.reset();await loadOverview();showPanel('insights');
  }catch(e){showMsg(e.message,false);}
  return false;
}
async function addQuestion(ev){
  ev.preventDefault();
  try{
    var r=await api('/api/teacher/question',{method:'POST',body:{
      topic_id:Number(document.getElementById('q-topic').value),
      difficulty:document.getElementById('q-difficulty').value,
      question_text:val('q-text'),option_a:val('q-a'),option_b:val('q-b'),
      option_c:val('q-c'),option_d:val('q-d'),
      correct_option:document.getElementById('q-correct').value,
      simple_explanation:val('q-expl')}});
    showMsg(r.message,true);ev.target.reset();await loadOverview();
  }catch(e){showMsg(e.message,false);}
  return false;
}
(async function(){
  if(!requireLogin())return;setUserChip();
  var u=getUser();
  if(u&&u.role!=='teacher'){showMsg('Only the teacher/admin can open this page. Redirecting to your dashboard…',false);
    setTimeout(function(){location.href='/dashboard.html';},1200);return;}
  try{await loadOverview();}catch(e){showMsg(e.message,false);}
})();

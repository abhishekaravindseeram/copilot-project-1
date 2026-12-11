(async function(){
  if(!requireLogin())return;setUserChip();
  var id=param('topic_id');
  if(!id){document.getElementById('loading').textContent='No topic selected.';return;}
  try{
    var t=await api('/api/topic/'+id);
    document.title=t.name+' - Forget-Proof AI Tutor';
    document.getElementById('topic-name').textContent=t.name;
    var b=document.getElementById('topic-badge');b.className='badge '+t.strength;b.textContent=t.strength;
    document.getElementById('topic-pct').textContent=t.mastery_percent+'%';
    document.getElementById('topic-bar').innerHTML=masteryBar(t.mastery_percent,t.strength);
    document.getElementById('fast-def').textContent=t.fast_definition;
    document.getElementById('kid-expl').textContent=t.kid_explanation;
    document.getElementById('example').textContent=t.example;
    document.getElementById('exam-ans').textContent=t.exam_answer;
    document.getElementById('remember').textContent=t.remember_box;
    document.getElementById('statements').innerHTML=(t.statements||[]).map(function(s){return '<li>'+esc(s)+'</li>';}).join('');
    document.getElementById('quiz-btn').href='/quiz.html?topic_id='+t.id+'&type=learning';
    document.getElementById('q-count').textContent=t.question_count+' questions in the bank for this topic. You get 5.';
    document.getElementById('loading').classList.add('hidden');
    document.getElementById('content').classList.remove('hidden');
  }catch(e){document.getElementById('loading').textContent='Could not load topic: '+e.message;}
})();

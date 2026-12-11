(async function(){
  if(!requireLogin())return;setUserChip();
  try{
    var d=await api('/api/dashboard');
    document.getElementById('user-name').textContent=d.user.full_name;
    document.getElementById('user-streak').textContent='Streak: '+d.streak+' day'+(d.streak===1?'':'s');
    if(d.next_lesson){
      document.getElementById('next-lesson-name').textContent=d.next_lesson.name;
      document.getElementById('next-lesson-bar').innerHTML=masteryBar(d.next_lesson.mastery_percent,d.next_lesson.strength)+
        '<span class="muted">'+d.next_lesson.mastery_percent+'% mastery &middot; forget risk '+d.next_lesson.forget_risk+'%</span>';
      document.getElementById('next-lesson-btn').href='/topic.html?topic_id='+d.next_lesson.id;
    }
    document.getElementById('due-count').textContent=d.revisions_due+' topic'+(d.revisions_due===1?'':'s')+' due';
    document.getElementById('topic-grid').innerHTML=d.topics.map(function(t){
      return '<a class="topic-card" href="/topic.html?topic_id='+t.id+'"><h3>'+esc(t.name)+'</h3>'+
        masteryBar(t.mastery_percent,t.strength)+
        '<div class="spread"><span><b>'+t.mastery_percent+'%</b> mastery</span>'+badge(t.strength)+'</div>'+
        '<div class="muted">Forget risk: '+t.forget_risk+'%'+(t.due_today?' &middot; <b style="color:var(--red)">revision due today</b>':(t.next_review_date?' &middot; next revision '+esc(t.next_review_date):''))+'</div></a>';
    }).join('')||'<p class="muted">No topics yet.</p>';
    document.getElementById('stat-attempts').textContent=d.stats.total_attempts;
    document.getElementById('stat-accuracy').textContent=d.stats.overall_accuracy+'%';
    document.getElementById('stat-strong').textContent=d.stats.strong;
    document.getElementById('stat-weak').textContent=d.stats.weak;
    document.getElementById('ml-card').innerHTML=modelCardHtml(d.model);
    document.getElementById('loading').classList.add('hidden');
    document.getElementById('content').classList.remove('hidden');
  }catch(e){document.getElementById('loading').textContent='Could not load: '+e.message;}
})();

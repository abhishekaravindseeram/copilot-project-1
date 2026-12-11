(async function(){
  if(!requireLogin())return;setUserChip();
  try{
    var d=await api('/api/revision');
    document.getElementById('date-line').textContent='Date: '+d.today+' · Most urgent (highest forget risk) first.';
    document.getElementById('loading').classList.add('hidden');
    document.getElementById('due-list').innerHTML=d.due.length?d.due.map(function(t){
      return '<div class="card spread"><div><b style="font-size:18px">'+esc(t.name)+'</b> '+badge(t.strength)+
        '<div class="muted">Mastery '+t.mastery_percent+'% · Forget risk '+t.forget_risk+'% · Due '+esc(t.next_review_date)+'</div>'+
        '<div style="max-width:340px">'+masteryBar(t.mastery_percent,t.strength)+'</div></div>'+
        '<span><a class="btn ghost" href="/topic.html?topic_id='+t.id+'">Revise topic</a> '+
        '<a class="btn primary" href="/quiz.html?topic_id='+t.id+'&type=revision">Start revision quiz</a></span></div>';
    }).join(''):'<div class="card"><b>Nothing due today.</b><div class="muted">You are ahead of your forgetting curve. Learn a new weak topic from the dashboard.</div></div>';
    document.getElementById('upcoming-list').innerHTML=d.upcoming.length?d.upcoming.map(function(t){
      return '<div class="card spread"><span><b>'+esc(t.name)+'</b> <span class="muted">mastery '+t.mastery_percent+'%</span></span>'+
        '<span class="chip">Next: '+esc(t.next_review_date)+'</span></div>';
    }).join(''):'<p class="muted">No upcoming revisions scheduled yet. Take a quiz first.</p>';
  }catch(e){document.getElementById('loading').textContent='Could not load: '+e.message;}
})();

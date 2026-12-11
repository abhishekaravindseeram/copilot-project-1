var quiz=null,idx=0,attempt=1,session='',startedAt=0,timerId=null,review=[],busy=false;
var topicId=param('topic_id'),quizType=param('type')==='revision'?'revision':'learning';
function tick(){document.getElementById('timer').textContent=Math.floor((Date.now()-startedAt)/1000)+'s';}
function stopTimer(){if(timerId)clearInterval(timerId);timerId=null;}
(async function(){
  if(!requireLogin())return;setUserChip();
  if(!topicId){document.getElementById('loading').textContent='No topic selected.';return;}
  document.getElementById('quiz-mode').textContent=quizType==='revision'?'Revision quiz — checking what you still remember':'First quiz on this topic';
  try{
    quiz=await api('/api/quiz/start/'+topicId);
    session='q-'+Date.now()+'-'+Math.random().toString(36).slice(2,9);
    document.getElementById('topic-name').textContent=quiz.topic_name;
    document.getElementById('topic-bar').innerHTML=masteryBar(quiz.mastery_percent,quiz.strength)+
      '<span class="muted">Mastery now: '+quiz.mastery_percent+'%</span>';
    document.getElementById('loading').classList.add('hidden');
    document.getElementById('quiz-view').classList.remove('hidden');
    showQuestion();
  }catch(e){document.getElementById('loading').textContent='Could not start quiz: '+e.message;}
})();
function showQuestion(){
  attempt=1;busy=false;
  var q=quiz.questions[idx];
  document.getElementById('progress').textContent='Question '+(idx+1)+' of '+quiz.total;
  var chip=document.getElementById('difficulty-chip');chip.className='badge '+q.difficulty;chip.textContent=q.difficulty;
  document.getElementById('question-text').textContent=q.question_text;
  var fb=document.getElementById('feedback');fb.className='feedback hidden';fb.textContent='';
  document.getElementById('next-btn').classList.add('hidden');
  document.getElementById('options').innerHTML=q.options.map(function(o){
    return '<button class="option" data-letter="'+esc(o.letter)+'" onclick="answer(this)">'+
      '<b>'+esc(o.letter)+'.</b> '+esc(o.text)+'</button>';
  }).join('');
  startedAt=Date.now();tick();stopTimer();timerId=setInterval(tick,500);
}
async function answer(btn){
  if(busy)return;busy=true;stopTimer();
  var q=quiz.questions[idx],letter=btn.getAttribute('data-letter');
  var seconds=(Date.now()-startedAt)/1000;
  try{
    var r=await api('/api/quiz/answer',{method:'POST',body:{
      topic_id:Number(topicId),question_id:q.question_id,selected:letter,
      time_taken_seconds:seconds,attempt_number:attempt,
      quiz_type:quizType,quiz_session:session}});
    var fb=document.getElementById('feedback');
    document.getElementById('topic-bar').innerHTML=masteryBar(r.mastery_percent,r.mastery_percent>=70?'strong':r.mastery_percent>=40?'medium':'weak')+
      '<span class="muted">Mastery now: '+r.mastery_percent+'%</span>';
    if(r.is_correct){
      btn.classList.add('correct');lockOptions();
      fb.className='feedback good';fb.textContent='Correct! '+r.simple_explanation;
      review.push({q:q,correct:true,explanation:r.simple_explanation,correctText:btn.textContent});
      showNext();
    }else if(attempt===1){
      btn.classList.add('wrong');btn.disabled=true;attempt=2;busy=false;
      fb.className='feedback bad';fb.textContent='Not quite — try once more. Hint: '+r.simple_explanation;
      startedAt=Date.now();timerId=setInterval(tick,500);
    }else{
      btn.classList.add('wrong');lockOptions();markCorrect(r.correct_option);
      fb.className='feedback bad';
      fb.textContent='Correct answer: '+(r.correct_text||r.correct_option)+'. '+r.simple_explanation;
      review.push({q:q,correct:false,explanation:r.simple_explanation,correctText:r.correct_text||r.correct_option});
      showNext();
    }
  }catch(e){busy=false;alert(e.message);}
}
function lockOptions(){document.querySelectorAll('.option').forEach(function(b){b.disabled=true;});}
function markCorrect(letter){document.querySelectorAll('.option').forEach(function(b){if(b.getAttribute('data-letter')===letter)b.classList.add('correct');});}
function showNext(){
  var n=document.getElementById('next-btn');
  n.textContent=idx+1>=quiz.total?'See my result →':'Next question →';
  n.classList.remove('hidden');
}
async function nextQuestion(){
  idx++;
  if(idx<quiz.total){showQuestion();return;}
  document.getElementById('next-btn').disabled=true;
  try{
    var r=await api('/api/quiz/finish',{method:'POST',body:{
      topic_id:Number(topicId),quiz_type:quizType,quiz_session:session}});
    document.getElementById('quiz-view').classList.add('hidden');
    document.getElementById('result-view').classList.remove('hidden');
    document.getElementById('score').textContent=r.correct_count+' / '+r.total;
    document.getElementById('result-message').textContent=r.message;
    document.getElementById('result-bar').innerHTML=masteryBar(r.mastery_percent,r.strength);
    document.getElementById('result-pct').textContent=r.mastery_percent+'% ('+r.strength+')';
    document.getElementById('next-review').textContent='Next revision: '+r.next_review_date+
      ' (in '+r.interval_days+' day'+(r.interval_days===1?'':'s')+') · Streak: '+r.streak_count+' day'+(r.streak_count===1?'':'s');
    document.getElementById('review-list').innerHTML=review.map(function(item,i){
      return '<div class="review-item"><b>'+(i+1)+'. '+esc(item.q.question_text)+'</b><br>'+
        (item.correct?'<span class="badge strong">correct</span>':'<span class="badge weak">wrong</span>')+
        ' <span class="muted">Answer: '+esc(item.correctText)+'</span><br>'+esc(item.explanation)+'</div>';
    }).join('');
  }catch(e){alert(e.message);document.getElementById('next-btn').disabled=false;}
}

function showTab(which){
  document.getElementById('login-form').style.display=which==='login'?'':'none';
  document.getElementById('register-form').style.display=which==='register'?'':'none';
  document.getElementById('tab-login').classList.toggle('active',which==='login');
  document.getElementById('tab-register').classList.toggle('active',which==='register');
  hideError();
}
function showError(msg){var e=document.getElementById('auth-error');e.textContent=msg;e.style.display='';}
function hideError(){document.getElementById('auth-error').style.display='none';}
async function doLogin(ev){
  ev.preventDefault();hideError();
  try{
    var d=await api('/api/login',{method:'POST',body:{
      username:document.getElementById('login-username').value.trim(),
      password:document.getElementById('login-password').value}});
    setSession(d);
    location.href=d.role==='teacher'?'/admin.html':'/dashboard.html';
  }catch(e){showError(e.message);}
  return false;
}
async function doRegister(ev){
  ev.preventDefault();hideError();
  var username=document.getElementById('reg-username').value.trim();
  var password=document.getElementById('reg-password').value;
  try{
    await api('/api/register',{method:'POST',body:{
      full_name:document.getElementById('reg-name').value.trim(),
      username:username,password:password}});
    var d=await api('/api/login',{method:'POST',body:{username:username,password:password}});
    setSession(d);location.href='/dashboard.html';
  }catch(e){showError(e.message);}
  return false;
}
if(getToken()){var u=getUser();location.href=(u&&u.role==='teacher')?'/admin.html':'/dashboard.html';}

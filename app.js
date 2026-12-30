const $=id=>document.getElementById(id);
const sleep=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const headers=token=>({Accept:"application/vnd.github+json",Authorization:`Bearer ${token}`,"X-GitHub-Api-Version":"2022-11-28"});
async function api(url,token,options={}){const r=await fetch(url,{...options,headers:{...headers(token),...(options.headers||{})}});if(!r.ok)throw Error("GitHub API "+r.status+": "+(await r.text()).slice(0,350));return r.status===204?null:r.json()}
function showResult(url){$("result").hidden=false;$("video").src=url;$("download").href=url;$("result").scrollIntoView({behavior:"smooth",block:"start"})}
async function waitForReel(owner,repo,token,startedAt){
 const base=`https://api.github.com/repos/${owner}/${repo}`;
 for(let i=0;i<75;i++){
  $("status").textContent=`Reel बन रही है… GitHub पर जाँच ${i+1}/75`;
  const data=await api(base+"/actions/runs?per_page=20",token);
  const run=(data.workflow_runs||[]).find(x=>x.event==="workflow_dispatch"&&Date.parse(x.created_at)>=startedAt-60000&&x.path?.endsWith("/reel.yml"));
  if(run){
   if(run.status==="completed"){
    if(run.conclusion!=="success")throw Error("GitHub workflow "+run.conclusion+" हुआ। GitHub Actions में लॉग देखें।");
    const release=await api(base+"/releases/tags/reel-"+run.id,token);
    const video=(release.assets||[]).find(x=>x.name==="sonex-reel.mp4");
    if(!video)throw Error("Workflow पूरा हुआ, लेकिन MP4 release में नहीं मिली।");
    $("status").textContent="आपकी Reel तैयार है!";
    showResult(video.browser_download_url);
    return;
   }
  }
  await sleep(8000);
 }
 throw Error("10 मिनट में Reel तैयार नहीं हुई। GitHub Actions में status देखें।");
}
$("previewVoice").addEventListener("click",()=>{if(!("speechSynthesis" in window)){ $("status").textContent="इस browser में voice preview उपलब्ध नहीं है।";return;} speechSynthesis.cancel();const sample=$("storyMode").value==="manual"&&$("story").value.trim()?$("story").value.trim():$("topic").value.trim()||"नमस्ते! यह आपकी Reel की आवाज़ का नमूना है।";const u=new SpeechSynthesisUtterance(sample.slice(0,280));const lm={Hindi:"hi-IN",English:"en-US",Hinglish:"hi-IN",Gujarati:"gu-IN"};u.lang=lm[$("language").value]||"hi-IN";const vs=speechSynthesis.getVoices().filter(v=>v.lang.toLowerCase().startsWith(u.lang.toLowerCase()));const female=/female|zira|susan|heera|swara|dhwani|aria/i;const male=/male|david|mark|madhur|niranjan|guy/i;const pick=vs.find(v=>($("voice").value==="female"?female:male).test(v.name));if(pick)u.voice=pick;speechSynthesis.speak(u);});
$("storyMode").addEventListener("change",()=>{$("storyLabel").hidden=$("storyMode").value!=="manual";$("story").required=$("storyMode").value==="manual"});
$("reel").addEventListener("submit",async e=>{
 e.preventDefault();
 const files=[...$("photos").files];
 if(files.length>5){$("status").textContent="अधिकतम 5 फोटो चुनें।";return}
 if(files.some(f=>f.size>5*1024*1024)){$("status").textContent="हर फोटो 5 MB से छोटी होनी चाहिए।";return}
 const owner=$("owner").value.trim(),repo=$("repo").value.trim(),token=$("token").value.trim();
 $("submit").disabled=true;$("result").hidden=true;
 try{
  const paths=[];
  if(files.length) $("status").textContent="फोटो GitHub पर अपलोड हो रही हैं…";
  for(let i=0;i<files.length;i++){
   const f=files[i],ext=(f.name.split(".").pop()||"jpg").toLowerCase().replace(/[^a-z0-9]/g,"");
   const path=`uploads/reel-${Date.now()}-${i}.${ext}`;
   const b64=await new Promise((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(reader.result.split(",")[1]);reader.onerror=reject;reader.readAsDataURL(f)});
   await api(`https://api.github.com/repos/${owner}/${repo}/contents/${path}`,token,{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({message:"Upload reel photos",content:b64,branch:"main"})});
   paths.push(path);
  }
  const startedAt=Date.now();
  $("status").textContent="Request भेजी जा रही है…";
  await api(`https://api.github.com/repos/${owner}/${repo}/actions/workflows/reel.yml/dispatches`,token,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ref:"main",inputs:{topic:$("topic").value,story:$("storyMode").value==="manual"?$("story").value:"",kind:$("kind").value,language:$("language").value,aspect:$("aspect").value,photo_paths:paths.join(","),prompt:$("prompt").value.trim(),voice:$("voice").value}})});
  await waitForReel(owner,repo,token,startedAt);
 }catch(err){$("status").textContent="Error: "+err.message}
 finally{$("token").value="";$("submit").disabled=false}
});

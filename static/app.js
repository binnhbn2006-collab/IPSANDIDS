const $ = id => document.getElementById(id);
let lastIP = null;

async function api(url, options={}) {
  const response = await fetch(url, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Có lỗi xảy ra.");
  return data;
}
function payloadFromForm() {
  const number = id => Number($(id).value);
  return {
    ip: $("ip").value.trim(),
    threshold: number("threshold"),
    features: {
      failed_count_60s:number("failed_count_60s"),
      failed_count_300s:number("failed_count_300s"),
      success_count_60s:number("success_count_60s"),
      failure_ratio:number("failure_ratio"),
      unique_accounts:number("unique_accounts"),
      avg_interval:number("avg_interval"),
      success_after_failure:number("success_after_failure"),
      off_hours:number("off_hours")
    }
  };
}
function setFeatures(data) {
  $("ip").value = data.ip;
  Object.entries(data.features).forEach(([k,v]) => { if ($(k)) $(k).value = v; });
}
function renderResult(r) {
  lastIP = r.ip;
  $("emptyState").classList.add("hidden");
  $("result").classList.remove("hidden");
  $("decisionText").textContent = r.decision;
  $("reasonText").textContent = r.reason;
  $("ruleResult").textContent = r.rule_flag ? "ĐÁNG NGHI" : "BÌNH THƯỜNG";
  $("ruleDetail").textContent = r.rule_flag ? "Đạt ngưỡng số lần thất bại." : "Chưa đạt ngưỡng.";
  $("mlResult").textContent = r.ml_flag ? "BẤT THƯỜNG" : "BÌNH THƯỜNG";
  $("mlDetail").textContent = r.ml_flag ? "Nằm ngoài vùng bình thường đã học." : "Nằm trong vùng bình thường đã học.";
  $("score").textContent = r.ml_score === null ? "—" : r.ml_score;
  const badge = $("levelBadge");
  badge.className = "level " + (r.hybrid_level==="HIGH"?"high":r.hybrid_level==="MEDIUM"?"medium":r.hybrid_level==="LOW"?"low":"neutral");
  badge.textContent = r.hybrid_level;
}
async function refresh() {
  const [s,e] = await Promise.all([api("/api/status"), api("/api/events")]);
  $("modelStatus").textContent = s.model_ready ? "Mô hình đã sẵn sàng" : "Chưa có mô hình";
  $("blockedCount").textContent = s.blocked_count;
  $("eventCount").textContent = s.event_count;
  $("thresholdStat").textContent = `≥ ${s.rule_threshold} lần / 60 giây`;
  $("eventRows").innerHTML = e.events.length ? e.events.map(x => `
    <tr><td>${escapeHtml(x.ip||"—")}</td>
    <td>${x.rule_flag===undefined?"—":(x.rule_flag?"Đáng nghi":"Bình thường")}</td>
    <td>${x.ml_flag===undefined?"—":(x.ml_flag?"Bất thường":"Bình thường")}</td>
    <td>${escapeHtml(x.hybrid_level||"—")}</td>
    <td>${escapeHtml(x.decision||"—")}</td></tr>`).join("") : '<tr><td colspan="5" class="muted">Chưa có sự kiện.</td></tr>';
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
$("analysisForm").addEventListener("submit", async e => {
  e.preventDefault();
  try {
    const r = await api("/api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payloadFromForm())});
    renderResult(r); await refresh();
  } catch(err){alert(err.message);}
});
$("loadScenario").addEventListener("click", async () => {
  try {
    const scenario = $("scenario").value;
    const r = await api("/api/demo",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({scenario,threshold:Number($("threshold").value)})});
    setFeatures({ip:r.ip,features:r.features});
    renderResult(r); await refresh();
  } catch(err){alert(err.message);}
});
$("blockBtn").addEventListener("click", async () => {
  if (!lastIP) return;
  try { const r=await api("/api/action",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ip:lastIP,action:"block"})}); alert(r.message); await refresh(); }
  catch(err){alert(err.message);}
});
$("unblockBtn").addEventListener("click", async () => {
  if (!lastIP) return;
  try { const r=await api("/api/action",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({ip:lastIP,action:"unblock"})}); alert(r.message); await refresh(); }
  catch(err){alert(err.message);}
});
$("uploadCsv").addEventListener("click", async () => {
  const file=$("csvFile").files[0]; if(!file){alert("Hãy chọn file CSV.");return;}
  const form=new FormData();form.append("file",file);
  try {
    const r=await api("/api/upload",{method:"POST",body:form});
    if(r.results.length) renderResult({...r.results[0],decision:`Đã phân tích ${r.count} dòng CSV. Dòng đầu tiên: ${r.results[0].decision}`});
    alert(`Đã phân tích ${r.count} dòng CSV.`);await refresh();
  }catch(err){alert(err.message);}
});
$("resetBtn").addEventListener("click", async () => {
  if(!confirm("Xóa lịch sử và danh sách chặn của phiên mô phỏng?")) return;
  await api("/api/reset",{method:"POST"});$("result").classList.add("hidden");$("emptyState").classList.remove("hidden");await refresh();
});
refresh().catch(err=>{$("modelStatus").textContent=err.message;});

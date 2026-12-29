const state={
  scenario:"balanced",
  data:null
},
$=id=>document.getElementById(id),
fmt=(n,
d=0)=>Number(n??0).toLocaleString(undefined,
{
  maximumFractionDigits:d,
  minimumFractionDigits:d
});
async function api(path,
options){
  const r=await fetch(path,
  options);
  let data;
  try{
    data=await r.json()
  }
  catch{
    throw Error("Unreadable response from local engine")
  }
  if(!r.ok)throw Error(data.error||"Request failed");
  return data
}
function notify(s){
  $("toast").textContent=s;
  $("toast").classList.add("show");
  setTimeout(()=>$("toast").classList.remove("show"),
  2500)
}
function view(name){
  document.querySelectorAll(".view").forEach(x=>x.classList.toggle("active",
  x.id===name));
  document.querySelectorAll("[data-view]").forEach(x=>{
    const on=x.dataset.view===name;
    x.classList.toggle("active",
    on);
    if(x.classList.contains("nav"))on?x.setAttribute("aria-current",
    "page"):x.removeAttribute("aria-current")
  });
  $("crumb").textContent=({
    overview:"Overview",
    dispatch:"Dispatch studio",
    forecast:"Forecast",
    assets:"Generation fleet",sensitivity:"Sensitivity lab"
  })[name];
  if(name==="forecast"&&state.data){
    chart($("chartlarge"),
    state.data.forecast);
    socChart($("socchart"),
    state.data.forecast)
  }
}
function technology(d,
t){
  return d.generators.filter(x=>x.technology===t).reduce((a,
  x)=>a+x.dispatched_mw,
  0)
}
function render(p){
  state.data=p;
  state.scenario=p.scenario.key;
  const d=p.dispatch,
  m=d.metrics;
  $("description").textContent=p.scenario.description;
  $("scenario").innerHTML=p.scenario_catalog.map(s=>'<option value="'+s.key+'">'+s.name+'</option>').join("");
  $("scenario").value=state.scenario;
  $("sensitivity-scenario").innerHTML=p.scenario_catalog.map(s=>'<option value="'+s.key+'">'+s.name+'</option>').join("");
  $("sensitivity-scenario").value=state.scenario;
  $("demand").textContent=fmt(d.demand_mw)+" MW";
  $("renewable").textContent=fmt(m.renewable_share_pct,
  1)+"%";
  $("reserve").textContent=fmt(m.reserve_margin_pct,
  1)+"%";
  $("status").textContent=d.status.toUpperCase();
  $("status").style.color=d.status==="critical"?"#ff8588":d.status==="constrained"?"#f2bd70":"var(--mint)";
  $("served").textContent=fmt(d.served_load_mw)+" MW served";
  $("unserved").textContent=fmt(d.unserved_load_mw)+" MW";
  $("emissions").textContent=fmt(m.estimated_emissions_tonnes_per_hour,
  2)+" t/h";
  $("cost").textContent=fmt(m.operating_cost_per_hour)+" units/h";
  $("curtailment").textContent=fmt(d.renewable.curtailed_mw)+" MW";
  $("notice").textContent=d.warnings.join(" ")||"Modeled demand is fully served and the reserve indicator is above the advisory threshold.";
  $("soc").textContent=fmt(d.battery.soc_after_mwh);
  $("socpct").textContent=fmt(d.battery.soc_pct,
  1)+"% of energy capacity";
  $("socbar").style.width=Math.max(0,
  Math.min(100,
  d.battery.soc_pct))+"%";
  const mix=[["Renewables",
  d.renewable.to_load_mw,
  "#63d8bc"],
  ["Nuclear",
  technology(d,
  "Nuclear"),
  "#b9a5e9"],
  ["Hydro",
  technology(d,
  "Hydro"),
  "#79aee0"],
  ["Coal",
  technology(d,
  "Coal"),
  "#ae987e"],
  ["Gas & peakers",
  technology(d,
  "Gas")+technology(d,
  "Peaker"),
  "#83bdf0"],
  ["Battery",
  d.battery.discharge_mw,
  "#4eae9a"]],
  sum=mix.reduce((a,
  x)=>a+x[1],
  0)||1;
  $("mix").innerHTML=mix.filter(x=>x[1]>.01).map(x=>'<div class="mixrow"><div><span>'+x[0]+'</span><b>'+fmt(x[1])+' MW</b></div><div class="bar"><i style="width:'+Math.min(100,
  x[1]/sum*100)+'%;background:'+x[2]+'"></i></div></div>').join("");
  $("demandinput").value=d.demand_mw;
  $("renewinput").value=d.renewable.available_mw;
  sliders();
  renderDispatch(d);
  renderForecast(p.forecast,
  p.forecast_summary);
  renderAssets(d.generators);
  chart($("chart"),
  p.forecast);
  socChart($("socchart"),
  p.forecast);
  if($("forecast").classList.contains("active")){
    chart($("chartlarge"),
    p.forecast);
    socChart($("socchart"),
    p.forecast)
  }
  $("updated").textContent="Updated "+new Date().toLocaleTimeString([],
  {
    hour:"2-digit",
    minute:"2-digit"
  })
}
function sliders(){
  $("demandout").textContent=fmt($("demandinput").value);
  $("renewout").textContent=fmt($("renewinput").value)
}
function renderDispatch(d){
  const status=d.status.toUpperCase();
  $("resultstatus").textContent=status;
  $("resultstatus").className="state "+d.status;
  $("flowserved").textContent=fmt(d.served_load_mw)+" MW";
  $("flowreserve").textContent=fmt(d.metrics.reserve_margin_pct,
  1)+"%";
  $("flowrenew").textContent=fmt(d.renewable.dispatched_mw)+" MW";
  $("flowbattery").textContent=d.battery.mode==="discharging"?"−"+fmt(d.battery.discharge_mw)+" MW":d.battery.mode==="charging"?"+"+fmt(d.battery.charge_mw)+" MW":"Standby";
  $("flowfirm").textContent=fmt(d.generators.reduce((a,
  x)=>a+x.dispatched_mw,
  0))+" MW";
  $("flowshare").textContent=fmt(d.metrics.renewable_share_pct,
  1)+"%";
  $("flowcurtail").textContent=fmt(d.renewable.curtailed_mw)+" MW";
  $("flowunserved").textContent=fmt(d.unserved_load_mw)+" MW";
  $("resultnote").textContent=d.warnings.join(" ")||"The modeled demand is fully served. Estimated cost: "+fmt(d.metrics.operating_cost_per_hour)+" units per hour.";
  $("generators").innerHTML=d.generators.map(g=>'<tr><td>'+g.name+'</td><td>'+g.technology+'</td><td>'+fmt(g.dispatched_mw)+' MW</td><td>'+fmt(g.headroom_mw)+' MW</td><td>'+fmt(g.marginal_cost_per_mwh)+' units/MWh</td></tr>').join("")
}
function renderForecast(rows,
summary){
  $("forecast-demand").textContent=fmt(summary.demand_energy_mwh)+" MWh";
  $("forecast-unserved").textContent=fmt(summary.unserved_energy_mwh,
  1)+" MWh";
  $("forecast-reserve").textContent=fmt(summary.minimum_reserve_margin_pct,
  1)+"%";
  $("forecast-cost").textContent=fmt(summary.operating_cost)+" units";
  $("forecast-emissions").textContent=fmt(summary.estimated_emissions_tonnes,
  2)+" t";
  $("forecastrows").innerHTML=rows.map(x=>'<tr><td>'+x.hour+'</td><td>'+fmt(x.demand_mw)+' MW</td><td>'+fmt(x.renewable_mw)+' MW</td><td>'+fmt(x.reserve_margin_pct,
  1)+'%</td><td>'+fmt(x.battery_soc_mwh)+' MWh ('+fmt(x.battery_soc_pct,
  1)+'%)</td><td>'+x.battery_mode+'</td><td>'+fmt(x.unserved_load_mw)+' MW</td><td><span class="status-pill '+x.status+'">'+x.status+'</span></td></tr>').join("")
}
function renderAssets(rows){
  $("assetrows").innerHTML=rows.map(g=>'<tr><td>'+g.name+'</td><td>'+fmt(g.dispatched_mw)+' MW</td><td>'+fmt(g.capacity_mw)+' MW</td><td>'+fmt(g.capacity_mw?g.dispatched_mw/g.capacity_mw*100:0,
  1)+'%</td></tr>').join("")
}
function chart(canvas,
rows){
  if(!canvas||!rows?.length)return;
  const w=Math.max(260,
  canvas.clientWidth),
  h=Math.max(150,
  canvas.clientHeight),
  r=Math.min(devicePixelRatio||1,
  2);
  canvas.width=w*r;
  canvas.height=h*r;
  const c=canvas.getContext("2d");
  c.setTransform(r,
  0,
  0,
  r,
  0,
  0);
  c.clearRect(0,
  0,
  w,
  h);
  const l=40,
  top=10,
  bottom=10,
  pw=w-l-8,
  ph=h-top-bottom,
  max=Math.max(1000,
  ...rows.map(x=>Math.max(x.demand_mw,
  x.renewable_mw)))*1.1,
  x=i=>l+i/(rows.length-1)*pw,
  y=v=>top+ph-v/max*ph;
  c.font="9px monospace";
  c.textAlign="right";
  for(let i=0;
  i<=4;
  i++){
    const v=max*i/4,
    yy=y(v);
    c.strokeStyle="#29414b";
    c.beginPath();
    c.moveTo(l,
    yy);
    c.lineTo(w-8,
    yy);
    c.stroke();
    c.fillStyle="#78929a";
    c.fillText((v/1000).toFixed(1)+"k",
    l-6,
    yy)
  }
  for(const [k,
  color] of [["demand_mw",
  "#83bdf0"],
  ["renewable_mw",
  "#63d8bc"]]){
    c.beginPath();
    rows.forEach((a,
    i)=>i?c.lineTo(x(i),
    y(a[k])):c.moveTo(x(i),
    y(a[k])));
    c.strokeStyle=color;
    c.lineWidth=2;
    c.stroke()
  }
}
function socChart(canvas,
rows){
  if(!canvas||!rows?.length)return;
  const w=Math.max(260,
  canvas.clientWidth),
  h=Math.max(130,
  canvas.clientHeight),
  r=Math.min(devicePixelRatio||1,
  2);
  canvas.width=w*r;
  canvas.height=h*r;
  const c=canvas.getContext("2d");
  c.setTransform(r,
  0,
  0,
  r,
  0,
  0);
  c.clearRect(0,
  0,
  w,
  h);
  const l=42,
  top=10,
  bottom=12,
  pw=w-l-8,
  ph=h-top-bottom,
  x=i=>l+i/(rows.length-1)*pw,
  y=v=>top+ph-Math.max(0,
  Math.min(100,
  v))/100*ph;
  c.font="9px monospace";
  c.textAlign="right";
  for(let pct=0;
  pct<=100;
  pct+=25){
    const yy=y(pct);
    c.strokeStyle="#29414b";
    c.beginPath();
    c.moveTo(l,
    yy);
    c.lineTo(w-8,
    yy);
    c.stroke();
    c.fillStyle="#78929a";
    c.fillText(pct+"%",
    l-6,
    yy+3)
  }
  c.beginPath();
  rows.forEach((a,
  i)=>i?c.lineTo(x(i),
  y(a.battery_soc_pct)):c.moveTo(x(i),
  y(a.battery_soc_pct)));
  c.strokeStyle="#63d8bc";
  c.lineWidth=2;
  c.stroke();
  c.fillStyle="#a1e3d1";
  rows.forEach((a,
  i)=>{
    if(i%3===0||i===rows.length-1){
      c.beginPath();
      c.arc(x(i),
      y(a.battery_soc_pct),
      2.5,
      0,
      Math.PI*2);
      c.fill()
    }
  })
}
function csvCell(value){
  const text=String(value??"");
  return /[",\r\n]/.test(text)?'"'+text.replace(/"/g,
  '""')+'"':text
}
function exportForecast(){
  if(!state.data?.forecast?.length){
    notify("Forecast data is not available.");
    return
  }
  const cols=[["hour",
  "Hour"],
  ["demand_mw",
  "Demand (MW)"],
  ["renewable_mw",
  "Renewable availability (MW)"],
  ["reserve_margin_pct",
  "Reserve margin (%)"],
  ["battery_soc_mwh",
  "Battery SOC (MWh)"],
  ["battery_soc_pct",
  "Battery SOC (%)"],
  ["battery_mode",
  "Battery mode"],
  ["unserved_load_mw",
  "Unserved load (MW)"],
  ["status",
  "Status"]];
  const lines=[cols.map(x=>csvCell(x[1])).join(","),
  ...state.data.forecast.map(row=>cols.map(([key])=>csvCell(row[key])).join(","))];
  const blob=new Blob(["\uFEFF"+lines.join("\r\n")],
  {
    type:"text/csv;charset=utf-8"
  });
  const url=URL.createObjectURL(blob);
  const link=document.createElement("a");
  link.href=url;
  link.download="sage-"+state.scenario+"-24-hour-outlook.csv";
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(()=>URL.revokeObjectURL(url),
  1000);
  notify("Chronological forecast CSV exported.")
}
function renderSensitivity(result){
  const summary=result.summary;
  $("sensitivity-reserve").textContent=fmt(summary.minimum_reserve_margin_pct,1)+"%";
  $("sensitivity-shortage").textContent=fmt(summary.maximum_unserved_load_mw)+" MW";
  $("sensitivity-cost").textContent=fmt(summary.minimum_operating_cost_per_hour)+"–"+fmt(summary.maximum_operating_cost_per_hour);
  $("sensitivity-emissions").textContent=fmt(summary.minimum_emissions_tonnes_per_hour,2)+"–"+fmt(summary.maximum_emissions_tonnes_per_hour,2)+" t/h";
  $("sensitivityrows").innerHTML=result.rows.map(row=>'<tr><td>'+fmt(row.parameter_value_mw)+' MW</td><td>'+row.status+'</td><td>'+fmt(row.reserve_margin_pct,1)+'%</td><td>'+fmt(row.unserved_load_mw)+' MW</td><td>'+fmt(row.renewable_share_pct,1)+'%</td><td>'+fmt(row.operating_cost_per_hour)+'</td><td>'+fmt(row.estimated_emissions_tonnes_per_hour,2)+' t/h</td><td><span class="status-pill '+row.status+'">'+row.status+'</span></td></tr>').join("");
  $("sensitivity-feedback").textContent=result.point_count+" independent dispatch points evaluated for "+result.scenario.name+". The non-swept input remains at its scenario default.";
}
async function runSensitivity(){
  const button=$("run-sensitivity");
  button.disabled=true;
  $("sensitivity-feedback").textContent="Evaluating sensitivity sweep…";
  try{
    const result=await api("/api/sensitivity",{
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({
        scenario:$("sensitivity-scenario").value,
        parameter:$("sensitivity-parameter").value,
        start:Number($("sensitivity-start").value),
        stop:Number($("sensitivity-stop").value),
        points:Number($("sensitivity-points").value)
      })
    });
    renderSensitivity(result);
    notify("Sensitivity analysis completed.");
  }
  catch(error){
    $("sensitivity-feedback").textContent=error.message;
    notify(error.message);
  }
  finally{
    button.disabled=false;
  }
}
async function load(key=state.scenario){
  try{
    const start=performance.now();
    render(await api("/api/dashboard?scenario="+encodeURIComponent(key)));
    $("engine-latency")&&($("engine-latency").textContent=Math.round(performance.now()-start)+" ms");
    return true
  }
  catch(e){
    notify(e.message);
    return false
  }
}
async function run(){
  const button=$("run");
  button.disabled=true;
  $("feedback").textContent="Calculating constrained dispatch…";
  try{
    const r=await api("/api/dispatch",
    {
      method:"POST",
      headers:{
        "Content-Type":"application/json"
      },
      body:JSON.stringify({
        scenario:state.scenario,
        demand_mw:Number($("demandinput").value),
        renewable_mw:Number($("renewinput").value)
      })
    });
    renderDispatch(r.dispatch);
    renderAssets(r.dispatch.generators);
    $("feedback").textContent="Optimization complete. Results updated.";
    notify("Dispatch simulation completed.");
    view("dispatch")
  }
  catch(e){
    $("feedback").textContent=e.message;
    notify(e.message)
  }
  finally{
    button.disabled=false
  }
}
document.querySelectorAll("[data-view]").forEach(x=>x.addEventListener("click",
()=>view(x.dataset.view)));
$("scenario").addEventListener("change",
e=>load(e.target.value));
$("refresh").addEventListener("click",
()=>load());
$("run").addEventListener("click",
run);
$("export-forecast").addEventListener("click",
exportForecast);
$("run-sensitivity").addEventListener("click",
runSensitivity);
$("demandinput").addEventListener("input",
sliders);
$("renewinput").addEventListener("input",
sliders);
$("reset").addEventListener("click",
()=>load().then(ok=>{
  if(ok)$("feedback").textContent="Controls restored to scenario defaults."
}));
window.addEventListener("resize",
()=>{
  if(state.data){
    chart($("chart"),
    state.data.forecast);
    chart($("chartlarge"),
    state.data.forecast);
    socChart($("socchart"),
    state.data.forecast)
  }
});
load();

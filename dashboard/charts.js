"use strict";

const data = JSON.parse(document.querySelector("#rent-data").textContent);
const $ = id => document.getElementById(id);
const all = selector => Array.from(document.querySelectorAll(selector));
const cities = ["Almaty", "Astana", "Shymkent"];
const colors = ["#3466f6", "#08a68b", "#f29832"];
const dates = [...new Set(data.monthly.map(r => r.month))].sort();
const months = Array.from({length:12}, (_, i) => new Date(2020, i).toLocaleString("en", {month:"long"}));
const study = Object.keys(data.calendars)[0];
const latest = dates.at(-1);
const records = new Map(data.monthly.map(r => [r.city + r.month, r]));
const rowAt = (city, date) => records.get(city + date);
const currency = n => Math.round(n).toLocaleString("en-US") + " ₸";
const pretty = date => months[Number(date.slice(5))-1] + " " + date.slice(0,4);
const monthKey = n => String(n).padStart(2,"0");
const rate = (city, date = $("snapshot").value) => rowAt(city, date).rent;
const signed = (x, precision=1) => (x > 0 ? "+" : x < 0 ? "−" : "") + Math.abs(x).toFixed(precision) + "%";
const dot = i => '<i class="dot" style="background:' + colors[i] + '"></i>';
const defaults = {city:"Almaty", area:45, month:10, people:2, budget:300000, offer:"", deposit:1};
let plan = {...defaults};
let span = 60;
let previousApp = "overview";
let displayedSize = defaults.area;
const active = new Set(cities);

function options(id, items, label = String) {
  items.forEach(item => $(id).add(new Option(label(item), item)));
}

function cards() {
  $("rentIntro").textContent = "Monthly estimates for a "+displayedSize+" m² flat. Choose a city to get started.";
  if (!$("cityCards").children.length) {
    $("cityCards").innerHTML = cities.map((city,i) =>
      '<button type="button" class="city panel" data-choice="'+city+'"><img src="assets/'+city+'.webp" alt="">'+
      '<span class="city-name">'+dot(i)+city+'</span><strong></strong><small></small></button>').join("");
  }
  all("[data-choice]").forEach(button=>{
    const city = button.dataset.choice;
    button.setAttribute("aria-pressed",city===plan.city);
    button.querySelector("strong").textContent = currency(rate(city)*displayedSize);
    button.querySelector("small").textContent = currency(rate(city))+" per m²";
  });
  $("selectedCity").textContent = plan.city;
}

// Convert all published prices to the same flat size for a direct comparison.
function trend() {
  if ($("overview").hidden) return;
  $("chartUnits").textContent = "₸ per month · "+displayedSize+" m²";
  const end = dates.indexOf($("snapshot").value);
  const x = dates.slice(span ? Math.max(0,end-span+1) : 0,end+1);
  const shown = cities.filter(c => active.has(c));
  all("[data-range]").forEach(b => b.setAttribute("aria-pressed",Number(b.dataset.range) === span));
  all("[data-series]").forEach(b => {
    b.setAttribute("aria-pressed",active.has(b.dataset.series));
    b.disabled = shown.length === 1 && active.has(b.dataset.series);
  });
  const traces = shown.map(city => {
    const color = colors[cities.indexOf(city)];
    return {
      type:"scatter", name:city, x, y:x.map(d => rate(city,d)*displayedSize), mode:"lines+markers",
      line:{color,width:2.7,shape:"linear"},
      marker:{color,size:x.map((_,i) => i === x.length-1 ? 8 : 0), line:{width:0}},
      hovertemplate:"%{y:,.0f} ₸<extra>" + city + "</extra>"
    };
  });
  const narrow = $("trend").clientWidth < 480;
  const ticks = Array.from({length:narrow ? 4 : 6}, (_,i) => x[Math.round(i*(x.length-1)/(narrow?3:5))]);
  const last = x.at(-1);
  const axis = {fixedrange:true,zeroline:false,tickfont:{size:narrow?10:12,color:"#64748b"}};
  const levels = traces.flatMap(t => t.y);
  const low = Math.min(...levels), high = Math.max(...levels);
  const step = [100,250,500,1000,2000,5000,10000,20000,25000,50000,100000,200000,250000,500000].find(s => s >= (high-low)/5) || 500000;
  const top = Math.ceil((high + step*.1)/step)*step;
  const bottom = Math.floor((low - step*.1)/step)*step;
  const pad = 24*3600*1000*30.44*x.length*.013;
  Plotly.react("trend",traces,{
    margin:{t:10,b:35,l:narrow?55:76,r:narrow?23:33,pad:6}, autosize:true, showlegend:false,
    font:{family:"Manrope, sans-serif",color:"#233651"},
    hovermode:"x unified",hoverlabel:{bgcolor:"white",bordercolor:"#dfe7f2",font:{size:13}},
    xaxis:{...axis,type:"date",showgrid:false,hoverformat:"%B %Y",tickvals:ticks,
      range:[Date.parse(x[0])-pad,Date.parse(last)+pad].map(d => new Date(d).toISOString()),
      ticktext:ticks.map(d => pretty(d).slice(0,3)+" "+(narrow ? "’"+d.slice(2,4) : d.slice(0,4))),tickangle:0},
    yaxis:{...axis,gridcolor:"#e4eaf3",griddash:"dot",tickformat:",.0f",range:[bottom,top],dtick:step}
  },{displayModeBar:false,responsive:true,scrollZoom:false});
  const costs = shown.map(c => rate(c,last));
  const leader = shown[costs.indexOf(Math.max(...costs))];
  const other = shown[costs.indexOf(Math.min(...costs))];
  let summary = leader + " cost " + currency(rate(leader,last)*displayedSize) + " a month in " + pretty(last) + ".";
  if (shown.length > 1 && leader !== other) {
    summary = "In " + pretty(last) + ", a "+displayedSize+" m² flat in " + leader + " cost " +
      currency((rate(leader,last)-rate(other,last))*displayedSize) + " more per month than in " + other + ".";
  }
  $("trendNote").textContent = summary;
}

function calendarRows(period,city) {
  return data.calendars[period].filter(r => r.city === city);
}
function recent(city,month) {
  const row = rowAt(city,latest.slice(0,4)+"-"+monthKey(month));
  if (!row) return "Prices for "+months[month-1]+" "+latest.slice(0,4)+" are not available yet.";
  const verb = row.change===0 ? "stayed the same" : (row.change>0?"went up":"fell")+" by "+Math.abs(row.change).toFixed(1)+"%";
  return "In "+pretty(row.month)+", rent "+verb+".";
}
function timingNote(row) {
  const previous = months[(row.month_number+10)%12];
  return row.rises>=5 ? "Start comparing offers in "+previous+" if you can. Prices can still fall." :
    "Compare a few listings before you sign. Rent can go up or down in any month.";
}
function renterCalendar() {
  const month = Number(plan.month);
  const rows = calendarRows(study,plan.city);
  const choice = rows[month-1];
  $("monthQuestion").textContent = "Rent increases in "+plan.city;
  if (!$("moveMonths").children.length) {
    $("moveMonths").innerHTML = rows.map(r=>'<button type="button" data-move="'+r.month_number+
      '"><b>'+r.month_name+'</b><span></span><i></i></button>').join("");
  }
  all("[data-move]").forEach((button,i)=>{
    const r = rows[i];
    button.setAttribute("aria-pressed",r.month_number===month);
    button.querySelector("span").textContent = r.rises+" of "+r.years+" years";
    button.querySelector("i").style.setProperty("--fill",r.rise_pct+"%");
  });
  $("monthTitle").textContent = choice.month_name+" in "+plan.city;
  $("monthImage").src = "assets/"+plan.city+".webp";
  $("monthHistory").textContent = "Rent went up in "+choice.rises+" of "+choice.years+" years from 2019 to 2025. "+
    recent(plan.city,month);
  $("moveTip").textContent = timingNote(choice);
}
function pickCity(city) {
  if (plan.city !== city) {
    plan.city = city;
    plan.offer = "";
  }
  sync();
}
// The market snapshot sets the reference rate. Move month only selects the historical comparison.
function sync(except) {
  all("[data-field]").forEach(el => {
    if(el !== except) el.value = plan[el.dataset.field];
  });
  const area = Number(plan.area);
  const validArea = Number.isInteger(area) && area >= 10 && area <= 300;
  $("areaSlider").style.setProperty("--progress",(($("areaSlider").value-10)/290*100)+"%");
  $("smaller").disabled = validArea && area === 10;
  $("larger").disabled = validArea && area === 300;
  const price = rate(plan.city);
  const estimate = price*area;
  $("quickEstimate").textContent = validArea ? currency(estimate) : "—";
  $("quickSummary").textContent = validArea ? plan.city+" · "+area+" m² · "+pretty($("snapshot").value) : "Enter a whole number from 10 to 300.";
  const changedSize = validArea && area !== displayedSize;
  if (validArea) displayedSize = area;
  cards();
  renterCalendar();
  if (changedSize) trend();
  const valid = $("planForm").checkValidity() && validArea;
  $("planDetails").hidden = $("printPlan").disabled = !valid;
  $("savePlan").disabled = !valid || saved.length >= 4;
  $("saveInfo").textContent = saved.length === 4 ? "Remove one option to add another." : "Keep up to four options while this page is open.";
  $("formError").hidden = valid;
  $("formError").textContent = valid ? "" : "Enter a whole size from 10 to 300 m² and a whole amount from 1 to 100,000,000 ₸ for each price. You can leave the listing empty.";
  $("planResult").innerHTML = "";
  $("planLabel").textContent = plan.city+(plan.offer ? " · Your listing" : " · "+pretty($("snapshot").value));
  if (!valid) return;
  const {people,deposit,budget,offer} = plan;
  const rent = Number(offer) || estimate;
  const due = rent*(1+Number(deposit));
  const difference = budget-rent;
  const comment = offer ? (rent === estimate ? "Your listing matches the city estimate." :
    "Your listing is "+currency(Math.abs(rent-estimate))+(rent>estimate?" above":" below")+" the city estimate of "+currency(estimate)+".") :
    "This is a city average for "+area+" m². Enter a listing price to check a specific flat.";
  $("planResult").innerHTML = '<div class="result"><strong>'+currency(rent)+'</strong><b class="badge '+
    (difference >= 0?"down":"up")+'">'+(difference===0?"On budget":currency(Math.abs(difference))+
    (difference>0?" left":" over budget"))+'</b></div><p>'+comment+'</p><div class="breakdown">'+
    [["Deposit",rent*deposit],["First month + deposit",due],["Monthly per person",rent/people],
      ["Move-in per person",due/people]].map(([label,n])=>'<div><small>'+label+'</small><b>'+currency(n)+'</b></div>').join("")+
    '</div><p class="fine">Amounts are rounded to the nearest tenge. A deposit may be returned when you move out.</p>';
  $("compareLabel").textContent = area+" m² · "+pretty($("snapshot").value);
  const highest = Math.max(...cities.map(c=>rate(c)));
  $("comparison").innerHTML = cities.map((city,i) => {
    const amount = rate(city)*area;
    return '<div><b>'+city+'</b><div class="bar"><i style="width:'+rate(city)/highest*100+'%;background:'+
      colors[i]+'"></i></div><strong>'+currency(amount)+'</strong><span class="'+
      (amount>budget?"up":"down")+'">'+(amount>budget?"Over budget":"In budget")+'</span></div>';
  }).join("");
  const month = Number(plan.month);
  const r = calendarRows(study,plan.city)[month-1];
  $("timingTitle").textContent = r.month_name+" in "+plan.city;
  $("timing").textContent = "Rent went up in "+r.rises+" of "+r.years+" years from 2019 to 2025. "+recent(plan.city,month);
  $("newEvidence").textContent = timingNote(r);
}

// Options stay in this tab so a shared classroom computer keeps no saved rents.
const saved = [];
let optionNumber = 1;
function showOptions() {
  $("saved").hidden = saved.length === 0;
  if (!saved.length) return;
  $("shortlist").innerHTML = saved.map((item,i) => {
    const p = item.settings;
    const fields = [
      ["Option "+item.id+" · "+p.city, p.area+" m² · "+months[p.month-1]],
      [p.offer ? "Listing" : "City estimate", currency(item.rent)],
      ["First month + deposit", currency(item.start)],
      ["Monthly per person", currency(item.rent/p.people)]
    ];
    return '<div class="option">'+fields.map(([name,value]) => '<div><small>'+name+
      '</small><b>'+value+'</b></div>').join("")+'<div><button class="link" data-open="'+i+
      '">Open</button><button class="link" data-remove="'+i+'">Remove</button></div></div>';
  }).join("");
  const best = key => {
    const lowest = Math.min(...saved.map(item=>item[key]));
    return saved.filter(item=>item[key]===lowest).map(item=>"Option "+item.id).join(" and ")+" ("+currency(lowest)+")";
  };
  $("choice").textContent = saved.length===1 ? "Change the rent or deposit and add another option to compare." :
    "Lowest rent for the flat · "+best("rent")+". Lowest move-in cost · "+best("start")+".";
}
$("savePlan").onclick = () => {
  const date = $("snapshot").value;
  const settings = Object.fromEntries(Object.entries(plan).map(([k,v])=>[k,String(v)]));
  if (saved.some(s=>s.date===date && JSON.stringify(s.settings)===JSON.stringify(settings))) {
    $("saveInfo").textContent = "This option is already in the list.";
    return;
  }
  const rent = Number(plan.offer) || rate(plan.city)*plan.area;
  saved.push({settings,date,rent,start:rent*(1+Number(plan.deposit)),id:optionNumber++});
  showOptions();
  sync();
  $("saved").scrollIntoView({block:"nearest"});
};
$("shortlist").onclick = e => {
  const {open,remove} = e.target.dataset;
  if(open !== undefined) {
    const option = saved[Number(open)];
    plan = {...option.settings};
    $("snapshot").value = option.date;
    refresh();
    window.scrollTo(0,0);
  } else if(remove !== undefined) {
    saved.splice(Number(remove),1);
    showOptions();
    sync();
  }
};
$("clearSaved").onclick = ()=>{saved.length = 0;optionNumber=1;showOptions();sync();};

// Both menus use links so a presentation can start on any tab.
function route() {
  const name = location.hash.slice(1);
  const project = all("#studyNav a").some(a=>a.hash==="#"+name);
  const view = project || ["calendar","planner"].includes(name) ? name : "overview";
  if(!project) previousApp = view;
  $("backToApp").href = "#"+previousApp;
  for(const id of ["appNav","toProject"]) $(id).hidden = project;
  for(const id of ["studyNav","groupLabel","backToApp","report"]) $(id).hidden = !project;
  document.body.classList.toggle("project",project);
  all(".screen").forEach(el => el.hidden = el.id !== view);
  all("nav a").forEach(a => {
    if(a.hash==="#"+view) a.setAttribute("aria-current","page");
    else a.removeAttribute("aria-current");
  });
  if(project) initStudy();
  const title = $(view).querySelector("h1");
  document.title = title.textContent+" · QalaRent";
  title.tabIndex=-1;
  requestAnimationFrame(() => {
    trend();
    if(location.hash) title.focus({preventScroll:true});
    window.scrollTo(0,0);
  });
}
function refresh() { sync(); trend(); }
options("snapshot",dates.slice(-36).reverse(),pretty);
options("rentCity",cities);
$("cityCards").onclick = e => {
  const button = e.target.closest("[data-choice]");
  if(button) pickCity(button.dataset.choice);
};
$("moveMonths").onclick = e => {
  const button = e.target.closest("[data-move]");
  if(button) {plan.month=Number(button.dataset.move);sync();}
};
options("quickCity",cities);
options("planCity",cities);
options("moveMonth",months.map((_,i)=>i+1),m=>months[m-1]);
$("legend").innerHTML = cities.map((name,i)=>'<button data-series="'+name+'">'+dot(i)+name+'</button>').join("");
$("snapshot").onchange = refresh;

all("[data-range]").forEach(b => b.onclick = () => {span = Number(b.dataset.range); trend();});
all("[data-series]").forEach(b => b.onclick = () => {
  const city = b.dataset.series;
  if (active.has(city)) active.delete(city);
  else active.add(city);
  trend();
});
all("[data-field]").forEach(el=>el.addEventListener("input",()=>{
  if (el.dataset.field==="city" && el.id!=="planCity") {
    pickCity(el.value);
    return;
  }
  if(el.dataset.field==="area" && el.id!=="size") plan.offer = "";
  plan[el.dataset.field] = el.value;
  sync(el);
}));
for(const [id,by] of [["smaller",-1],["larger",1]]) {
  $(id).onclick=()=>{plan.offer="";plan.area = Math.max(10,Math.min(300,Math.round(Number(plan.area)||45)+by));sync();};
}
$("planForm").onsubmit = e => e.preventDefault();
$("reset").onclick=()=>{plan = {...defaults}; $("snapshot").value=latest; refresh();};
$("printPlan").onclick=()=>window.print();
window.addEventListener("hashchange",route);
all('a[href^="#"]').forEach(a=>a.addEventListener("click",e=>{
  if(location.hash===a.hash) {e.preventDefault();route();}
}));
let resizeTimer;
window.addEventListener("resize",()=>{clearTimeout(resizeTimer);resizeTimer=setTimeout(trend,150);});
sync();
route();

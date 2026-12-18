"use strict";

// The presentation has its own inputs. Exploring a source cell never changes a renter's plan.
let calendarCity = "Shymkent", calendarMonth = 10;
let studyReady = false;

function initStudy() {
  if(studyReady) return;
  options("period",Object.keys(data.calendars));
  options("traceCity",cities);
  options("traceDate",dates.slice().reverse(),pretty);
  $("traceCity").value = "Shymkent";
  $("traceDate").value = "2026-10";
  $("traceCity").onchange = $("traceDate").onchange = showSource;
  $("period").onchange = calendar;
  $("exampleYear").onchange = showCalculation;
  $("exampleArea").oninput = showCalculation;
  $("calendarGrid").onclick = e => {
    const cell = e.target.closest("[data-month]");
    if (!cell) return;
    calendarCity = cell.dataset.city;
    calendarMonth = Number(cell.dataset.month);
    detail();
  };
  showSource();
  calendar();
  tests();
  modelScores();
  studyReady = true;
}

function yearStrip(id, period, city, month) {
  const years = period.split("–").map(Number);
  const rows = data.monthly.filter(r => r.city === city && Number(r.month.slice(5)) === month &&
    Number(r.month.slice(0,4)) >= years[0] && Number(r.month.slice(0,4)) <= years[1]);
  $(id).className = "years";
  $(id).innerHTML = rows.map(r => '<div><small>'+r.month.slice(0,4)+'</small><b class="' +
    (r.change>0?"up":r.change<0?"down":"flat")+'">'+signed(r.change,2)+'</b></div>').join("");
}
function calendar() {
  const period = $("period").value;
  const grid = $("calendarGrid");
  grid.innerHTML = '<div class="monthline"><span></span>' +
    months.map(m => '<small>'+m.slice(0,3)+'</small>').join("") + '</div>';
  cities.forEach((city,i) => {
    const cells = calendarRows(period,city).map(r => {
      const key = city+r.month_number;
      const info = city+", "+r.month_name+", "+r.rises+" rises in "+r.years+" years";
      const tone = Math.round(r.rise_pct/100*7);
      return '<button id="'+key+'" title="'+info+'" aria-label="'+info+'" class="tone'+tone+
        '" data-city="'+city+'" data-month="'+r.month_number+'"><small>'+r.month_name.slice(0,3)+
        '</small>'+r.rises+'/'+r.years+'</button>';
    });
    grid.insertAdjacentHTML("beforeend",'<div class="cityline"><b>'+dot(i)+city+'</b>'+cells.join("")+'</div>');
  });
  detail();
}
function detail() {
  const period = $("period").value;
  const rows = calendarRows(period,calendarCity);
  const row = rows.find(r => r.month_number === calendarMonth);
  const max = Math.max(...rows.map(r => r.rises));
  const top = rows.filter(r => r.rises === max).map(r => r.month_name).join(", ");
  all("[data-month]").forEach(el => el.setAttribute("aria-pressed",el.id === calendarCity+calendarMonth));
  $("detail").innerHTML = '<div><h3>'+row.city+' · '+row.month_name+'</h3><p>Rent rose in <b>'+row.rises+
    ' of '+row.years+' years</b>. The median change was <b>'+signed(row.median_change,2)+
    '</b>. '+recent(row.city,calendarMonth)+'</p></div><div class="best"><small>Most frequent rises · '+
    max+'/'+row.years+'</small><b>'+top+'</b></div>';
  yearStrip("yearStrip",period,row.city,calendarMonth);
  const years = period.split("–").map(Number);
  const old = Number($("exampleYear").value);
  const optionsList = Array.from({length:years[1]-years[0]+1},(_,i)=>years[1]-i);
  $("exampleYear").replaceChildren();
  options("exampleYear",optionsList);
  if(optionsList.includes(old)) $("exampleYear").value = old;
  $("riseMath").innerHTML = '<div><small>Years with a rise ÷ years observed</small><b>'+row.rises+" ÷ "+row.years+
    " × 100 = "+row.rise_pct.toFixed(1)+'%</b></div><div><small>Median · middle value after sorting</small><b>'+
    signed(row.median_change,2)+'</b></div>';
  showCalculation();
}

function showCalculation() {
  const date = $("exampleYear").value+"-"+monthKey(calendarMonth);
  const r = rowAt(calendarCity,date);
  const input = $("exampleArea");
  const digits = Math.max(1,(String(r.change).split(".")[1] || "").length);
  const price = input.checkValidity() ?
    currency(r.rent)+" × "+Number(input.value)+" = "+currency(r.rent*input.value) : "Enter 10 to 300 whole m².";
  $("example").innerHTML = '<h3>'+r.city+' · '+pretty(date)+'</h3><div class="calculation">'+
    '<div><small>1. Rent index · '+r.index_cell+'</small><b>'+r.rent_index+' − 100 = '+signed(r.change,digits)+'</b></div>'+
    '<div><small>2. Did rent rise?</small><b>'+(r.change>0 ? "Yes · count 1" : "No · count 0")+'</b></div>'+
    '<div><small>3. Rent per m² × area · '+r.price_cell+'</small><b>'+price+'</b></div></div>';
  $("exampleSource").href = "../data/raw/"+r.file;
  $("exampleSource").textContent = "Download "+r.file.split("/").at(-1);
}

function showSource() {
  const r = rowAt($("traceCity").value, $("traceDate").value);
  const values = [
    ["Asking rent · "+r.price_cell, currency(r.rent)+" per m²"],
    ["Monthly index · "+r.index_cell, String(r.rent_index)],
    ["Index minus 100", signed(r.change, Math.max(1, (String(r.change).split(".")[1] || "").length))]
  ];
  $("sourceCells").innerHTML = values.map(([label,value])=>'<div><small>'+label+'</small><b>'+value+'</b></div>').join("");
  $("original").href = "../data/raw/"+r.file;
  $("original").textContent = "Download "+r.file.split("/").at(-1);
}
function tests() {
  const {season,cities:test} = data.tests;
  const first = season.p_holm.toFixed(3);
  const second = test.p_holm.toFixed(3);
  $("testCards").innerHTML =
    '<article class="panel"><small>01 · One-sided sign-flip test</small><h2>More rises in August and September?</h2>'+
    '<p><b>H₀</b> The yearly gaps are symmetric around zero.<br><b>H₁</b> The gap tends to be positive.</p>'+
    '<div class="stat"><b>+'+season.gap_pp.toFixed(1)+' pp</b><span>Adjusted p = '+first+'</span></div>'+
    '<p>We flipped the signs of seven yearly gaps in all 128 ways. The one-sided p-value was '+season.p.toFixed(4)+
    '. We used the Holm correction for two tests.</p><p>The 95% bootstrap interval was '+season.ci[0].toFixed(2)+' to '+
    season.ci[1].toFixed(2)+' percentage points. We sampled whole years 10,000 times. This interval has no correction for multiple tests.</p>'+
    '<p class="insight">The observed gap was positive. With only seven years, we have limited evidence that it will last.</p></article>'+
    '<article class="panel"><small>02 · Friedman test</small><h2>Do some cities have larger changes?</h2>'+
    '<p><b>H₀</b> City ranks can be swapped within a year.<br><b>H₁</b> At least one city tends to rank differently.</p>'+
    '<div class="stat"><b>Q = '+test.q.toFixed(2)+'</b><span>Adjusted p = '+second+'</span></div>'+
    '<p>We took the size of each change, ignoring its direction. We compared the three city medians within each year and shuffled city labels 30,000 times.</p>'+
    '<p>The raw p-value was '+test.p.toFixed(4)+'. Kendall’s W was '+test.kendall_w.toFixed(2)+
    ' on a scale from 0 to 1. A higher value means the city order is more stable.</p>'+
    '<p class="insight">Both adjusted p-values exceed 0.05. We cannot claim a stable city ranking or a shared seasonal effect.</p></article>';
  const share = pair => '<td>'+pair[0].toFixed(1)+'%</td><td>'+pair[1].toFixed(1)+'%</td><td>+'+(pair[0]-pair[1]).toFixed(1)+' pp</td>';
  $("gapBreakdown").innerHTML = '<table><thead><tr><th>City</th><th>Aug–Sep</th><th>Other months</th><th>Gap</th></tr></thead><tbody>'+
    cities.map(c=>'<tr><td>'+c+'</td>'+share(season.by_city[c])+'</tr>').join("")+
    '</tbody></table><p>Mean gap = ('+cities.map(c=>{
      const pair=season.by_city[c];return (pair[0]-pair[1]).toFixed(1);
    }).join(" + ")+') ÷ 3 ≈ '+season.gap_pp.toFixed(1)+' percentage points (pp).</p>';
}

function scoreTable(rows) {
  const a = data.models;
  return '<table><thead><tr><th>Model and metric</th><th>2024–25</th><th>Jan–Nov 2026</th></tr></thead><tbody>'+
    rows.map(([label,key,score])=>'<tr><td>'+label+'</td><td>'+a[key][score].toFixed(2)+
      '</td><td>'+a.update[key][score].toFixed(2)+'</td></tr>').join("")+'</tbody></table>';
}

function modelScores() {
  const m = data.models;
  const [[tn,fp],[fn,tp]]=m.classification.confusion;
  const regression = [["No change · MAE","regression_baseline","mae"],["Ridge · MAE","regression","mae"],
    ["Ridge · RMSE","regression","rmse"],["Ridge · R²","regression","r2"]];
  const classification = [["Majority · F1","classification_baseline","f1"],["Always rise · F1","always_rise","f1"],
    ["Logistic · F1","classification","f1"],["Logistic · ROC AUC","classification","roc_auc"]];
  $("metrics").innerHTML = '<div class="model-pair"><div><h3>Size of the change</h3>'+scoreTable(regression)+
    '<p>MAE is the mean absolute error in percentage points. RMSE gives more weight to large errors. Smaller is better for both. R² shows how much variation the model explains.</p></div>'+
    '<div><h3>Chance of a rise</h3>'+scoreTable(classification)+
    '<p>F1 balances precision and recall. Higher is better. An AUC near 0.50 means the model ranks rises about as well as a random guess.</p></div></div>'+
    '<p class="insight">Ridge beat the zero-change rule in both periods. The logistic model had a lower F1 than always predicting a rise. We use published prices for the budget.</p>'+
    '<details><summary>How we calculated the scores</summary><p>For each month, error = actual change − predicted change. MAE = sum of absolute errors ÷ number of predictions. In 2024–2025, that was '+
    (m.regression.mae*m.test_n).toFixed(2)+' ÷ '+m.test_n+' ≈ '+m.regression.mae.toFixed(2)+' percentage points for Ridge.</p>'+
    '<p>Logistic regression found '+tp+' rises, missed '+fn+', gave '+fp+' false alerts and correctly identified '+tn+' months without a rise.</p>'+
    '<p>Precision = '+tp+' ÷ ('+tp+' + '+fp+') = '+m.classification.precision.toFixed(2)+
    '. Recall = '+tp+' ÷ ('+tp+' + '+fn+') = '+m.classification.recall.toFixed(2)+
    '. F1 = 2 × '+tp+' ÷ (2 × '+tp+' + '+fp+' + '+fn+') = '+m.classification.f1.toFixed(2)+'.</p></details>'+
    '<details><summary>Training, settings and data leakage</summary><p>We trained on '+m.train_n+' rows. Each validation year from 2021 to 2023 came after its training years. The first test had '+m.test_n+
    ' rows. The new check had '+m.update.test_n+'.</p><p>We used city, the calendar, earlier rent and past changes. The current index gives away the answer, so we left it out. Each training fold fitted its own scaler and city encoding.</p>'+
    '<p>Grid search chose Ridge alpha = '+m.ridge_alpha+' by MAE and logistic C = '+m.logistic_c+' by F1. Both models used the same settings for the two later checks.</p></details>';
}

"use strict";
const el = id => document.getElementById(id);
const reasons = {
  ties: "Tied sort values move B onto page two. A unique secondary sort key keeps C in the export.",
  retry: "A lost acknowledgement causes a second delivery. Updating by ID prevents extra copies.",
  crash: "The client stops between saving progress and writing rows. One transaction keeps both changes together.",
  stale: "An older version of A arrives last. Checking the stored version prevents a rollback.",
  late: "A and B reach version 2 at different times. A global cutoff skips B’s update.",
  delete: "An old copy of B arrives after deletion. Retaining the deletion version prevents resurrection."
};
const labels = {
  ties:"Tied sort values",retry:"Repeated delivery",crash:"Interrupted write",
  stale:"Stale version",late:"Late update",delete:"Deleted record returns",
  guarded:"Guarded · apply safeguards",naive:"Naive · no safeguards",
  snapshot:"File snapshot",comparison:"Comparison"
};
const outcomes = {
  ties:["C is missing. B arrived twice.","All four orders arrived once."],
  retry:["A and B each arrived twice.","Six deliveries left four unique orders."],
  crash:["A and B never reached storage.","The client recovered both skipped orders."],
  stale:["An old update replaced the latest A.","A kept its newer version."],
  late:["B missed its update to version 2.","Both A and B reached version 2."],
  delete:["A replay brought B back.","B stayed deleted. Three orders remain."]
};
let demo = [], rows = [], local = false, generation = 0;
const object = x => x && typeof x === "object" && !Array.isArray(x);
const strings = x => Array.isArray(x) && x.every(v => typeof v === "string");
const count = x => Number.isSafeInteger(x) && x >= 0;
const extra = r => Object.values(r.duplicates).reduce((a,b) => a+b,0);
function valid(r) {
  if (!object(r) || !count(r.expected) || !count(r.destination) ||
    !strings(r.missing) || !strings(r.unexpected) || !object(r.duplicates) ||
    !Object.values(r.duplicates).every(v => count(v) && v > 0) ||
    !object(r.changed) || !Object.values(r.changed).every(strings)) return false;
  const errors = r.missing.length + r.unexpected.length + extra(r) + Object.keys(r.changed).length;
  return r.ok === (errors === 0) && r.missing.length <= r.expected &&
    r.expected-r.missing.length+r.unexpected.length+extra(r) === r.destination &&
    ((r.case === undefined && r.policy === undefined) ||
    (Object.hasOwn(reasons,r.case) && typeof r.case==="string" && ["naive","guarded"].includes(r.policy)));
}
function options(id,values) {
  el(id).replaceChildren(...[...new Set(values)].map(x => new Option(labels[x],x)));
}
function install(data, uploaded) {
  if (!Array.isArray(data) || !data.length || data.length > 100 || !data.every(valid)) throw Error();
  rows = data;
  local = uploaded;
  options("scenario", rows.map(r=>r.case || "snapshot"));
  el("error").textContent="";
  policies();
}
function policies() {
  options("policy", rows.filter(r=>(r.case || "snapshot")===el("scenario").value).map(r=>r.policy || "comparison"));
  render();
}
function node(tag,text,cls) {
  const n=document.createElement(tag);
  n.textContent=text;
  if(cls) n.className=cls;
  return n;
}
function render() {
  const output=el("output");
  output.replaceChildren();
  for(const r of rows) {
    if((r.case || "snapshot")!==el("scenario").value || (r.policy || "comparison")!==el("policy").value) continue;
    const card=node("article","","result");
    card.append(node("small",(local?"LOCAL FILE":"RECORDED RUN")+" / "+(r.ok?"MATCH":"MISMATCH"),r.ok?"":"warn"));
    if(!local) card.append(node("h3",outcomes[r.case][Number(r.ok)]));
    const metrics=node("div","","metrics");
    for(const [name,value] of Object.entries({Expected:r.expected,Stored:r.destination,Missing:r.missing.length,"Extra copies":extra(r),Changed:Object.keys(r.changed).length,Unexpected:r.unexpected.length})) {
      const box=node("div",name,value && !["Stored","Expected"].includes(name) ? "warn" : "");
      box.prepend(node("strong",String(value)));
      metrics.append(box);
    }
    card.append(metrics);
    if(!local) card.append(node("p",reasons[r.case]));
    const details=node("details","");
    details.append(node("summary","Inspect keys and evidence"),node("pre",JSON.stringify(r,null,2)));
    card.append(details);
    output.append(card);
  }
}
el("scenario").onchange=policies;
el("policy").onchange=render;
el("open").onclick=()=>el("file").click();
el("file").onchange=async event=>{
  const file=event.target.files[0];
  if(!file) return;
  const token=++generation;
  event.target.value="";
  try {
    if(file.size>2000000) throw Error();
    const data=JSON.parse(await file.text());
    if(token===generation) install(data,true);
  } catch {
    if(token===generation) el("error").textContent="Could not open this report. Choose a SyncProof JSON array under 2 MB. Previous results remain visible.";
  }
};
el("reset").onclick=()=>{generation++;install(demo,false)};
el("reset").disabled=true;
fetch("cases.json").then(r=>r.json()).then(data=>{
  if(!generation) install(data,false);
  demo=data;
  el("reset").disabled=false;
}).catch(()=>{el("error").textContent="Recorded runs unavailable. Open a local JSON report or reload."});

el("fix").onclick=()=>{
  const fixed=el("flow").classList.toggle("fixed");
  el("third").textContent=fixed?"C":"B";
  el("verdict").textContent=fixed?"Stable sort · all 4 matched":"C missing · B duplicated";
  el("fix").textContent=fixed?"Undo fix ↶":"Show fix →";
  el("flow").querySelector("svg").setAttribute("aria-label",fixed
    ?"Stable sorting keeps A, B, C and D in order."
    :"A, B, C, D become A, B, B, D. Order C is lost and B appears twice.");
};
document.querySelectorAll("[data-copy]").forEach(button=>{
  const status=button.querySelector("span");
  status.setAttribute("role","status");
  button.onclick=async()=>{
    try {
      await navigator.clipboard.writeText(button.dataset.copy);
      status.textContent="Copied";
    } catch {
      const range=document.createRange();
      range.selectNodeContents(button.querySelector("code"));
      const selection=window.getSelection();
      selection.removeAllRanges();
      selection.addRange(range);
      status.textContent="Copy manually";
    }
    setTimeout(()=>{status.textContent="⧉"},2200);
  };
});

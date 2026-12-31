"use strict";
const $ = (id) => document.getElementById(id);
const pretty = (data) => JSON.stringify(data, null, 2);
async function request(path, body) {
  if (window.pagesRequest) return window.pagesRequest(path, body);
  if (document.documentElement.hasAttribute("data-pages"))
    throw new Error("Browser runtime unavailable. Reload the lab to fetch the current release.");
  const response = await fetch(path, body === undefined ? {} : {
    method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(body)
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
  return data;
}
function render(snapshot) {
  $("state").textContent = pretty(snapshot.state);
  const feed = $("events"); feed.replaceChildren();
  for (const item of [...snapshot.events].reverse()) {
    const li = document.createElement("li");
    const title = document.createElement("strong");
    title.textContent = `#${item.sequence}  ${item.event}`;
    const details = document.createElement("pre");
    const {sequence, event, ...rest} = item;
    details.textContent = pretty(rest);
    li.append(title, details); feed.appendChild(li);
  }
  if (!snapshot.events.length) {
    const li = document.createElement("li"); li.textContent = "No events yet. Run an action to see the system at work."; feed.append(li);
  }
}
function status(message, ok=true) {
  $("status").textContent=message;
  $("status").className=ok?"status ok":"status error";
}
async function perform(action, data) {
  try {
    const response=await request("/api/action",{action,data});
    $("response").textContent=pretty(response.result);
    render(response); status(window.pagesRequest ? "Simulation completed · inspect the state and trace below." : "Request completed · inspect the state and trace below.");
  } catch(err) { status(err.message,false); $("response").textContent=err.message; }
}
async function init() {
  const spec=await request("/api/spec");
  $("title").textContent=spec.title; $("subtitle").textContent=spec.subtitle;
  $("concept").textContent=spec.concept;
  $("flow").replaceChildren();
  for (const [i,node] of spec.flow.entries()) {
    if(i){const arrow=document.createElement("span");arrow.className="arrow";arrow.textContent="→";$("flow").append(arrow);}
    const chip=document.createElement("span");chip.className="chip";chip.textContent=node;$("flow").append(chip);
  }
  const actions=$("actions"); actions.replaceChildren();
  for(const action of spec.actions){
    const form=document.createElement("form"); form.className="card action";
    const heading=document.createElement("h3"); heading.textContent=action.label;
    const desc=document.createElement("p"); desc.textContent=action.description;
    form.append(heading,desc);
    for(const f of action.fields){
      const label=document.createElement("label");label.textContent=f.label;
      const input=f.options?document.createElement("select"):document.createElement("input");
      input.name=f.name;
      if(f.options){for(const option of f.options){const o=document.createElement("option");o.value=option;o.textContent=option;input.append(o);}}
      else{input.type=f.type==="number"?"number":"text";}
      input.value=f.default??"";label.appendChild(input);form.appendChild(label);
    }
    const btn=document.createElement("button");btn.type="submit";btn.textContent=action.label;form.appendChild(btn);
    form.addEventListener("submit",async(e)=>{e.preventDefault();const data={};for(const f of action.fields){
      const val=form.elements.namedItem(f.name).value;data[f.name]=f.type==="number"?Number(val):val;
    }btn.disabled=true;await perform(action.id,data);btn.disabled=false;});
    actions.appendChild(form);
  }
  $("reset").onclick=async()=>{try{render(await request("/api/reset",{}));$("response").textContent="{}";status("Lab reset.");}catch(err){status(err.message,false);}};
  $("refresh").onclick=async()=>{try{render(await request("/api/state"));status("State refreshed.");}catch(err){status(err.message,false);}};
  render(await request("/api/state"));status("Ready");
}
init().catch(err=>status(err.message,false));

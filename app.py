"""ROUTEWISE — interactive CVRP decision-support dashboard."""
from __future__ import annotations

import hashlib
import html
import streamlit as st
from parser import parse_vrp
from solver import solve_cvrp
from validation import validate_solution
from visualisation import route_figure, vehicle_charts

st.set_page_config(page_title="ROUTEWISE | CVRP Decision Support",page_icon="🧭",layout="wide")
st.markdown("""
<style>
.stApp {background:#f4f7fb} .block-container {padding-top:1.7rem;max-width:1500px}
.hero {background:linear-gradient(115deg,#10243a,#173d59 68%,#247a78);padding:1.5rem 2rem;border-radius:18px;color:white;margin-bottom:1.2rem}
.hero h1 {margin:0;color:white;font-size:2.1rem}.hero p {margin:.4rem 0 0;color:#dbe8f0}
.kpi {background:white;border:1px solid #e2e9f0;border-radius:14px;padding:1rem 1.1rem;box-shadow:0 4px 14px #10243a0b;min-height:100px}
.kpi-label {color:#627286;font-size:.82rem}.kpi-value {font-size:1.55rem;font-weight:700;color:#17334d;margin-top:.3rem}
</style>
<div class="hero"><h1>ROUTEWISE</h1><p>Intelligent Vehicle Routing &amp; Optimisation System · Plan with clarity. Deliver efficiently.</p></div>
""",unsafe_allow_html=True)

with st.sidebar:
    st.header("Planning workspace")
    upload=st.file_uploader("Upload a standard CVRP file",type=["vrp"],help="File is parsed in memory and kept in this browser session.")
    st.caption("Benchmark mode uses the uploaded file’s original capacity, an unrestricted homogeneous fleet, integer EUC_2D distance and random seed 42.")

if not upload:
    st.info("Upload a .vrp instance to inspect its data and build a feasible routing plan.")
    st.markdown("#### What ROUTEWISE reports")
    cols=st.columns(3)
    for col,title,body in zip(cols,["Feasible plans","Transparent performance","Scenario exploration"],["Every customer is checked once, route loads respect capacity and each route returns to the depot.","Review integer travel distance, vehicles used, runtime and when the best plan was found.","Explore alternative capacities and fleet limits without mixing scenarios into benchmark results."]):
        with col:st.markdown(f"**{title}**\n\n{body}")
    st.stop()

try:
    upload_bytes=upload.getvalue()
    upload_id=hashlib.sha256(upload_bytes).hexdigest()
    instance=parse_vrp(upload_bytes)
except Exception as exc:
    st.error(f"Could not read this CVRP file: {exc}")
    st.stop()

st.subheader("Instance overview")
cols=st.columns(4)
safe_filename=html.escape(upload.name)
for col,label,value in zip(cols,["Input file","Customers","Depot","Capacity / metric"],[safe_filename,f"{len(instance.customers):,}",str(instance.depot),f"{instance.capacity:,} · {instance.edge_weight_type}"]):
    with col:st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div></div>',unsafe_allow_html=True)

if st.button("Start optimisation",type="primary",use_container_width=True):
    with st.spinner("Constructing routes and improving the plan…"):
        result=solve_cvrp(instance,time_limit=30.0,seed=42)
        validation=validate_solution(instance,result.routes,result.capacity,result.max_vehicles) if result.routes else None
        st.session_state["routewise_run"]={"upload_id":upload_id,"instance":instance,"result":result,"validation":validation}
        st.session_state.pop("routewise_scenario",None)

run=st.session_state.get("routewise_run")
if not run or run["upload_id"]!=upload_id:
    st.caption("Choose **Start optimisation** to generate results for this input.")
    st.stop()
instance=run["instance"]; result=run["result"]; validation=run["validation"]
st.divider();st.subheader("Optimisation results")
status="FEASIBLE" if validation and validation.feasible else "NOT FEASIBLE"
values=[( "Total distance",f"{result.total_distance:,}" if result.total_distance is not None else "—"),
        ("Vehicles used",str(len(result.routes))),("Customers served",f"{len(instance.customers):,}" if validation and validation.feasible else "—"),
        ("Optimisation time",f"{result.elapsed_seconds:.2f} s"),("Feasibility",status),
        ("Best found at",f"{result.best_found_seconds:.2f} s" if result.best_found_seconds is not None else "—")]
for group in (values[:3],values[3:]):
    cols=st.columns(3)
    for col,(label,value) in zip(cols,group):
        with col:st.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div></div>',unsafe_allow_html=True)
if validation and validation.feasible:
    st.success("Independent validation passed: full customer coverage, valid depot legs, capacity compliance and recalculated integer distance.")
    if validation.total_distance!=result.total_distance:st.error("Internal objective mismatch detected; do not use this plan.")
    tabs=st.tabs(["Route map","Vehicle analysis","Scenario analysis"])
    with tabs[0]:
        st.plotly_chart(route_figure(instance,result.routes),use_container_width=True,config={"scrollZoom":True,"displaylogo":False})
        st.caption("Click a vehicle in the legend to show or hide it; hover over a route point to inspect its node, visit sequence and demand.")
    rows=[]
    for i,(route,distance,load) in enumerate(zip(result.routes,validation.route_distances,validation.route_loads),1):
        rows.append({"Vehicle":f"Vehicle {i}","Customer Sequence":" → ".join(map(str,route[1:-1])),"Distance":distance,"Load":load,"Capacity Utilisation":f"{load/result.capacity*100:.1f}%"})
    with tabs[1]:
        st.dataframe(rows,use_container_width=True,hide_index=True)
        left,right=st.columns(2)
        charts=vehicle_charts(rows)
        left.plotly_chart(charts[0],use_container_width=True);right.plotly_chart(charts[1],use_container_width=True)
    with tabs[2]:
        st.info("Alternative operating conditions are solved separately from the original benchmark run.")
        c1,c2=st.columns(2)
        scenario_capacity=c1.number_input("Alternative vehicle capacity",min_value=1,value=instance.capacity,step=1,key="scenario_capacity")
        scenario_fleet=c2.number_input("Maximum fleet size (0 = unrestricted)",min_value=0,value=0,step=1,key="scenario_fleet")
        if st.button("Run alternative scenario"):
            with st.spinner("Solving alternative scenario from scratch…"):
                sc=solve_cvrp(instance,capacity=int(scenario_capacity),max_vehicles=int(scenario_fleet) or None,time_limit=30.0,seed=42)
                sv=validate_solution(instance,sc.routes,sc.capacity,sc.max_vehicles) if sc.routes else None
                st.session_state["routewise_scenario"]=(sc,sv)
        scenario=st.session_state.get("routewise_scenario")
        if scenario:
            sc,sv=scenario
            if sv and sv.feasible:
                st.dataframe([{"Measure":"Distance","Benchmark":result.total_distance,"Alternative":sc.total_distance},
                              {"Measure":"Vehicles","Benchmark":len(result.routes),"Alternative":len(sc.routes)},
                              {"Measure":"Feasibility","Benchmark":"FEASIBLE","Alternative":"FEASIBLE"},
                              {"Measure":"Mean capacity utilisation","Benchmark":f"{sum(validation.route_loads)/(len(validation.route_loads)*result.capacity)*100:.1f}%","Alternative":f"{sum(sv.route_loads)/(len(sv.route_loads)*sc.capacity)*100:.1f}%"}],hide_index=True,use_container_width=True)
            else:st.warning("No feasible alternative plan was found under the selected capacity and fleet limit.")
else:
    st.error("A feasible plan was not found. " + "; ".join(result.validation_errors))

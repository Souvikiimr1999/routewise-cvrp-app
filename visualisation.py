"""Plotly route map and vehicle analysis figures."""
from __future__ import annotations

import plotly.express as px
import plotly.graph_objects as go


def route_figure(instance, routes):
    fig=go.Figure()
    palette=px.colors.qualitative.Bold
    for i,route in enumerate(routes):
        color=palette[i%len(palette)]
        xs=[instance.coordinates[n][0] for n in route]
        ys=[instance.coordinates[n][1] for n in route]
        fig.add_trace(go.Scatter(x=xs,y=ys,mode="lines+markers",name=f"Vehicle {i+1}",
            line={"color":color,"width":2},marker={"size":7},
            customdata=[[seq,n,instance.demands.get(n,0)] for seq,n in enumerate(route)],
            hovertemplate="Vehicle route<br>Stop %{customdata[0]} · Node %{customdata[1]}<br>Demand %{customdata[2]}<extra>%{fullData.name}</extra>"))
    depot=instance.depot
    fig.add_trace(go.Scatter(x=[instance.coordinates[depot][0]],y=[instance.coordinates[depot][1]],
        mode="markers+text",name=f"Depot {depot}",text=["DEPOT"],textposition="top center",
        marker={"symbol":"star", "size":18,"color":"#f97316","line":{"color":"white","width":1.5}},
        hovertemplate=f"Depot {depot}<extra></extra>"))
    fig.update_layout(template="plotly_white",height=610,margin={"l":10,"r":10,"t":25,"b":10},
        xaxis_title="X coordinate",yaxis_title="Y coordinate",legend_title="Routes",
        hovermode="closest",clickmode="event+select",uirevision="route-map")
    fig.update_yaxes(scaleanchor="x",scaleratio=1)
    return fig


def vehicle_charts(rows):
    import pandas as pd
    df=pd.DataFrame(rows)
    loads=px.bar(df,x="Vehicle",y="Load",color="Vehicle",title="Vehicle loads")
    distances=px.bar(df,x="Vehicle",y="Distance",color="Vehicle",title="Route distances")
    for fig in (loads,distances):
        fig.update_layout(template="plotly_white",showlegend=False,height=320,margin={"l":10,"r":10,"t":50,"b":10})
    return loads,distances

"""
Proyecto Fin de Semestre - ADM-3083 Herramientas y Visualización
Grupo 8 - Caso A: Rentabilidad y operaciones (Superstore)

Ejecutar con:  streamlit run proyecto_grupo8_app.py
(el archivo superstore.csv debe estar en la misma carpeta)
"""
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ----------------------------------------------------------------------------
# 1. CONFIGURACIÓN Y PALETA PROPIA
# ----------------------------------------------------------------------------
st.set_page_config(page_title="Superstore Giant | Rentabilidad", page_icon="📉", layout="wide")

AZUL = "#1F3A5F"       # color base
AZUL_CLARO = "#7A8CA5"
GRIS = "#B8BEC6"
GRIS_OSC = "#5B6770"   # textos
ROJO = "#D1495B"       # ÉNFASIS: pérdidas
VERDE = "#2A9D8F"      # ganancias
AMBAR = "#EDAE49"
ESCALA_DIV = [[0, ROJO], [0.5, "#F4F4F4"], [1, VERDE]]

NIVELES = ["0% (sin desc.)", "1-20%", "21-40%", "41-60%", ">60%"]
COLOR_NIVEL = {
    "0% (sin desc.)": "#DDE2E8",
    "1-20%": GRIS,
    "21-40%": AMBAR,
    "41-60%": "#E27D60",
    ">60%": ROJO,
}

CODIGOS = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR", "California": "CA",
    "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE", "District of Columbia": "DC",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID", "Illinois": "IL",
    "Indiana": "IN", "Iowa": "IA", "Kansas": "KS", "Kentucky": "KY", "Louisiana": "LA",
    "Maine": "ME", "Maryland": "MD", "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN",
    "Mississippi": "MS", "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV",
    "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK", "Oregon": "OR",
    "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC", "South Dakota": "SD",
    "Tennessee": "TN", "Texas": "TX", "Utah": "UT", "Vermont": "VT", "Virginia": "VA",
    "Washington": "WA", "West Virginia": "WV", "Wisconsin": "WI", "Wyoming": "WY",
}


# ----------------------------------------------------------------------------
# 2. FUNCIONES AUXILIARES
# ----------------------------------------------------------------------------
@st.cache_data
def cargar_datos():
    df = pd.read_csv("superstore.csv", encoding="latin-1")
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y")
    df["Año"] = df["Order Date"].dt.year
    df["Año_dt"] = df["Order Date"].dt.to_period("Y").dt.to_timestamp()
    df["Trim_dt"] = df["Order Date"].dt.to_period("Q").dt.to_timestamp()

    # ---- VARIABLES CALCULADAS ----
    df["Margen"] = df["Profit"] / df["Sales"]                       # utilidad / ventas
    df["Pierde"] = df["Profit"] < 0                                  # la venta dejó pérdida
    df["Nivel_Desc"] = pd.cut(
        df["Discount"].round(2),
        bins=[-0.01, 0, 0.2, 0.4, 0.6, 1.0],
        labels=NIVELES,
    )
    df["Estado_cod"] = df["State"].map(CODIGOS)
    return df


def usd(x):
    if pd.isna(x):
        return "n/d"
    return f"-${abs(x):,.0f}" if x < 0 else f"${x:,.0f}"


def pct(x, d=1):
    return "n/d" if pd.isna(x) else f"{x*100:.{d}f}%"


def margen(d):
    s = d["Sales"].sum()
    return d["Profit"].sum() / s if s > 0 else np.nan


def estilo(fig, h=380, legend=False):
    """Estilo común: fondo blanco, sin cuadrículas ni bordes que sobren."""
    fig.update_layout(
        template="plotly_white", paper_bgcolor="white", plot_bgcolor="white",
        height=h, margin=dict(l=10, r=10, t=10, b=10), showlegend=legend,
        font=dict(color=GRIS_OSC, size=13),
        legend=dict(orientation="h", y=1.08, x=0, title_text=""),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, showline=True, linecolor="#D0D4D9")
    fig.update_yaxes(showgrid=False, zeroline=False, showline=False)
    return fig


def md(texto, **kw):
    """st.markdown que escapa el signo $ (si no, Streamlit lo interpreta como fórmula matemática)."""
    st.markdown(texto.replace("$", "\\$"), **kw)


def info(texto):
    st.info(texto.replace("$", "\\$"))


def usd_c(x):
    """Formato compacto para las métricas: $2.30M, $286K."""
    s_ = "-" if x < 0 else ""
    a = abs(x)
    if a >= 1e6:
        return f"{s_}${a / 1e6:.2f}M"
    if a >= 1e3:
        return f"{s_}${a / 1e3:.0f}K"
    return f"{s_}${a:.0f}"


def graf(fig, nombre, h=380, legend=False, margin=None):
    """Dibuja el gráfico con el estilo común. 'nombre' aparece al pasar el mouse por el ? de la barra del gráfico."""
    estilo(fig, h, legend)
    if margin:
        fig.update_layout(margin=margin)
    fig.update_layout(meta=nombre)
    # theme=None: el gráfico conserva su fondo blanco y sus textos oscuros también en tema oscuro
    st.plotly_chart(fig, theme=None, config={"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]})


def titulo(txt):
    md(f"##### {txt}")



st.markdown(
    """
    <style>
    /* Tarjetas de métricas: todas del mismo tamaño y con el texto completo */
    div[data-testid="stMetric"] {
        /* fondo semitransparente: se lee en tema claro y oscuro */
        background: rgba(128, 140, 160, 0.08); border: 1px solid rgba(128, 140, 160, 0.28); border-radius: 12px; padding: 10px;
        height: 132px; box-sizing: border-box; overflow: hidden;
    }
    [data-testid="stMetricLabel"] { height: 2.5em; align-items: flex-start; font-size: 0.85rem; }
    [data-testid="stMetricLabel"] p { font-size: clamp(0.75rem, 1vw, 0.9rem); }
    [data-testid="stMetricLabel"] *, [data-testid="stMetricValue"] * {
        white-space: normal !important; overflow: visible !important; text-overflow: clip !important;
        line-height: 1.25;
    }
    [data-testid="stMetricValue"] { font-size: clamp(1.15rem, 1.7vw, 1.6rem); }
    div[data-testid="stAlert"] { border-radius: 12px; overflow-wrap: anywhere; }
    </style>
    """,
    unsafe_allow_html=True,
)

df = cargar_datos()

# ----------------------------------------------------------------------------
# 3. BARRA LATERAL: FILTROS (afectan a TODA la app)
# ----------------------------------------------------------------------------
st.sidebar.title("🔎 Filtros")
st.sidebar.caption("Estos filtros cambian todas las métricas y todos los gráficos.")

regiones_all = sorted(df["Region"].unique())
sel_reg = st.sidebar.multiselect("Región", regiones_all, default=regiones_all)
sel_cat = st.sidebar.selectbox("Categoría", ["Todas"] + sorted(df["Category"].unique()))
sel_desc = st.sidebar.slider("Rango de descuento (%)", 0, 80, (0, 80), step=1)
años = sorted(df["Año"].unique())
sel_años = st.sidebar.select_slider("Años", options=años, value=(años[0], años[-1]))

with st.sidebar.expander("📚 Fuentes y uso de IA"):
    md(
        "**Dataset**  \n"
        "Vivek468. (s.f.). *Superstore dataset* [Conjunto de datos]. Kaggle. "
        "https://www.kaggle.com/datasets/vivek468/superstore-dataset-final\n\n"
        "**Inteligencia artificial**  \n"
        "Anthropic. (2026). *Claude* (versión Claude Sonnet 5.5) [Modelo de lenguaje grande]. "
        "https://claude.ai"
    )

# Aplicación de los filtros
f = df[df["Region"].isin(sel_reg)]
if sel_cat != "Todas":
    f = f[f["Category"] == sel_cat]
f = f[(f["Discount"] * 100).round().between(sel_desc[0], sel_desc[1])]
f = f[f["Año"].between(sel_años[0], sel_años[1])]

# ----------------------------------------------------------------------------
# 4. ENCABEZADO Y MÉTRICAS
# ----------------------------------------------------------------------------
st.title(" Superstore Giant: ¿dónde y en qué productos los descuentos destruyen rentabilidad?")
st.caption("Dashboard para la Dirección Financiera · Grupo 8 · Caso A: Rentabilidad y operaciones")

if f.empty:
    st.warning("Los filtros seleccionados no dejan ningún dato. Amplía la selección en la barra lateral.")
    st.stop()

m_glob = margen(df)
m_f = margen(f)
c1, c2, c3, c4, c5, c6, c7 = st.columns(7)
c1.metric("Ventas", usd_c(f["Sales"].sum()), help=f"Valor exacto: {usd(f['Sales'].sum())}")
c2.metric("Utilidad", usd_c(f["Profit"].sum()), help=f"Valor exacto: {usd(f['Profit'].sum())}")
c3.metric("Margen", pct(m_f), f"{(m_f - m_glob) * 100:+.1f} pp",
          help="Margen = utilidad / ventas. El delta compara con el margen de toda la empresa (sin filtros).")
c4.metric("Pedidos", f"{f['Order ID'].nunique():,}",
          help="Pedidos distintos (Order ID sin repetir). Cada fila del archivo es un producto dentro de un pedido.")
c5.metric("Desc. promedio", pct(f["Discount"].mean()))
c6.metric("Con pérdida", pct(f["Pierde"].mean()),
          help="Líneas con pérdida: % de filas (líneas de producto) con Profit negativo")
c7.metric("Pérdidas", usd_c(f.loc[f["Pierde"], "Profit"].sum()),
          help=f"Pérdida acumulada: suma de la utilidad de las líneas que perdieron dinero. Valor exacto: {usd(f.loc[f['Pierde'], 'Profit'].sum())}")

with st.expander("ℹ️ Variables calculadas en esta app (cómo se calculan)"):
    md(
        "- **Margen** = `Profit / Sales`. Es la utilidad por cada dólar vendido; permite comparar grupos de "
        "distinto tamaño (la utilidad total favorece a los grupos grandes). Para grupos se calcula como "
        "`suma(Profit) / suma(Sales)`.\n"
        "- **Nivel_Desc**: agrupa `Discount` en 5 tramos (0%, 1-20%, 21-40%, 41-60%, >60%).\n"
        "- **Pierde**: `True` si `Profit < 0` en esa línea.\n"
        "- **Unidad de análisis:** cada fila del archivo es un *producto dentro de un pedido* (línea). "
        "Los **pedidos** se cuentan con `Order ID` sin repetir. `Discount` es una proporción (0.2 = 20%)."
    )

tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "1️⃣ Descuento y utilidad",
    "2️⃣ Productos",
    "3️⃣ Zonas",
    "4️⃣ Pregunta propia: ¿evolución?",
    "✅ Conclusiones y recomendaciones",
])

# ----------------------------------------------------------------------------
# TAB 1: DESCUENTO VS UTILIDAD
# ----------------------------------------------------------------------------
with tab1:
    md(
        "**Qué muestra esta pestaña:** cómo cambia la rentabilidad a medida que sube el descuento. "
        "Las barras rojas son niveles de descuento donde, en conjunto, la empresa pierde dinero. "
        "En el gráfico de puntos, cada punto es una línea de producto: los rojos son líneas con pérdida."
    )

    por_nivel = (f.groupby("Nivel_Desc", observed=True)
                 .agg(Ventas=("Sales", "sum"), Utilidad=("Profit", "sum"),
                      Pierde=("Pierde", "mean"), Lineas=("Profit", "size"))
                 .reset_index())
    por_nivel["Margen"] = por_nivel["Utilidad"] / por_nivel["Ventas"]

    por_desc = f.groupby("Discount")["Profit"].sum().reset_index().sort_values("Discount")
    umbral = None
    for i in range(len(por_desc)):
        if (por_desc["Profit"].iloc[i:] < 0).all():
            umbral = por_desc["Discount"].iloc[i]
            break

    primero, ultimo = por_nivel.iloc[0], por_nivel.iloc[-1]
    if len(por_nivel) > 1:
        t_bar = (f"El margen pasa de {pct(primero['Margen'], 0)} con «{primero['Nivel_Desc']}» "
                 f"a {pct(ultimo['Margen'], 0)} con «{ultimo['Nivel_Desc']}»")
        t_box = (f"{pct(ultimo['Pierde'], 0)} de las ventas con «{ultimo['Nivel_Desc']}» pierden dinero, "
                 f"frente a {pct(primero['Pierde'], 0)} con «{primero['Nivel_Desc']}»")
    else:
        t_bar = f"Margen del tramo «{primero['Nivel_Desc']}»: {pct(primero['Margen'], 0)}"
        t_box = f"{pct(primero['Pierde'], 0)} de las ventas de este tramo pierden dinero"

    col_a, col_b = st.columns(2)
    with col_a:
        titulo(t_bar)
        fig = go.Figure(go.Bar(
            x=por_nivel["Nivel_Desc"].astype(str), y=por_nivel["Margen"],
            marker_color=[ROJO if v < 0 else AZUL for v in por_nivel["Margen"]],
            text=[pct(v, 0) for v in por_nivel["Margen"]], textposition="outside",
            hovertemplate="%{x}<br>Margen: %{y:.1%}<extra></extra>",
        ))
        fig.add_hline(y=0, line_color=GRIS_OSC, line_width=1)
        fig.update_yaxes(tickformat=".0%", visible=False)
        fig.update_xaxes(title="Nivel de descuento")
        graf(fig, "Margen por nivel de descuento (barras)", 360)
    with col_b:
        titulo(t_box)
        fig = px.box(f, x="Nivel_Desc", y="Margen", points=False,
                     category_orders={"Nivel_Desc": NIVELES}, color_discrete_sequence=[AZUL_CLARO])
        fig.add_hline(y=0, line_dash="dash", line_color=ROJO,
                      annotation_text="Margen 0: bajo esta línea se pierde", annotation_font_color=ROJO,
                      annotation_position="top right")
        fig.update_yaxes(tickformat=".0%", range=[-1.6, 0.7], title="Margen por venta")
        fig.update_xaxes(title="Nivel de descuento")
        graf(fig, "Distribución del margen por nivel de descuento (boxplot)", 360)
        st.caption("Eje vertical recortado entre -160% y 70% para que se lea la caja.")

    titulo("Cada punto es una línea de producto: al subir el descuento, las pérdidas se vuelven más profundas")
    fp = f.assign(Resultado=np.where(f["Pierde"], "Pierde", "Gana"))
    fig = px.scatter(fp, x="Discount", y="Profit", color="Resultado", opacity=0.45,
                     color_discrete_map={"Pierde": ROJO, "Gana": GRIS},
                     hover_data=["Sub-Category", "State", "Sales"])
    fig.add_hline(y=0, line_color=GRIS_OSC, line_width=1)
    if umbral is not None:
        fig.add_vline(x=umbral, line_dash="dash", line_color=AZUL,
                      annotation_text=f"Desde {umbral:.0%} la utilidad acumulada es negativa",
                      annotation_font_color=AZUL, annotation_position="top")
    fig.update_xaxes(tickformat=".0%", title="Descuento")
    fig.update_yaxes(title="Utilidad por línea (USD)")
    graf(fig, "Descuento vs. utilidad por línea de producto (dispersión)", 400, legend=True)

    txt = (f"Con los filtros actuales, las ventas **sin descuento** tienen un margen de "
           f"**{pct(margen(f[f['Discount'] == 0]))}** y las que llevan descuento **mayor a 20%** de "
           f"**{pct(margen(f[f['Discount'] > 0.2]))}**. ")
    if umbral is not None:
        txt += (f"A partir de **{umbral:.0%}** de descuento, cada nivel de descuento deja utilidad acumulada "
                f"negativa. ")
    else:
        txt += "En este recorte no hay un nivel de descuento a partir del cual todos los niveles pierdan. "
    txt += f"En total, **{pct(f['Pierde'].mean(), 0)}** de las líneas de producto pierden dinero, y **{pct(f.loc[f['Pierde'], 'Order ID'].nunique() / f['Order ID'].nunique(), 0)}** de los pedidos tienen al menos una línea con pérdida."
    info(txt)

# ----------------------------------------------------------------------------
# TAB 2: PRODUCTOS
# ----------------------------------------------------------------------------
with tab2:
    md(
        "**Qué muestra esta pestaña:** qué subcategorías venden mucho y aun así pierden dinero, y a qué "
        "nivel de descuento. En los gráficos, el **rojo** marca pérdida. Usa el selector de abajo para "
        "comparar por **utilidad total** o por **margen** (utilidad/ventas); ese selector solo cambia esta pestaña."
    )
    modo = st.radio("Comparar subcategorías por:", ["Utilidad total (USD)", "Margen sobre ventas (%)"],
                    horizontal=True, key="modo_prod")
    col_m = "Utilidad" if modo.startswith("Utilidad") else "Margen"

    sub = (f.groupby(["Category", "Sub-Category"])
           .agg(Ventas=("Sales", "sum"), Utilidad=("Profit", "sum"), Desc=("Discount", "mean"))
           .reset_index())
    sub["Margen"] = sub["Utilidad"] / sub["Ventas"]
    sub["Resultado"] = np.where(sub["Utilidad"] < 0, "Pierde", "Gana")

    col_a, col_b = st.columns(2)
    with col_a:
        s = sub.sort_values(col_m)
        n_loss = int((s[col_m] < 0).sum())
        titulo(f"{n_loss} subcategorías tienen {'utilidad negativa' if col_m == 'Utilidad' else 'margen negativo'}"
               if n_loss else "Ninguna subcategoría tiene resultado negativo con estos filtros")
        fig = go.Figure()
        for _, r in s.iterrows():
            c = ROJO if r[col_m] < 0 else AZUL_CLARO
            fig.add_trace(go.Scatter(x=[0, r[col_m]], y=[r["Sub-Category"]] * 2, mode="lines",
                                     line=dict(color=c, width=2), hoverinfo="skip", showlegend=False))
        fig.add_trace(go.Scatter(
            x=s[col_m], y=s["Sub-Category"], mode="markers",
            marker=dict(size=11, color=[ROJO if v < 0 else AZUL for v in s[col_m]]),
            hovertemplate="%{y}<br>" + ("%{x:$,.0f}" if col_m == "Utilidad" else "%{x:.1%}") + "<extra></extra>",
            showlegend=False))
        if col_m == "Margen":
            fig.add_vline(x=m_f, line_dash="dash", line_color=GRIS_OSC,
                          annotation_text=f"Promedio {pct(m_f)}", annotation_position="top")
        fig.update_xaxes(tickformat=".0%" if col_m == "Margen" else "$,.0f",
                         title="Margen" if col_m == "Margen" else "Utilidad (USD)")
        graf(fig, "Subcategorías: utilidad total o margen (lollipop)", 520)
    with col_b:
        mediana_v = sub["Ventas"].median()
        grandes_perd = sub[(sub["Utilidad"] < 0) & (sub["Ventas"] >= mediana_v)]
        titulo("Hay subcategorías que venden mucho y aun así pierden: están abajo de la línea 0"
               if len(grandes_perd) else "Con estos filtros, las subcategorías grandes son rentables")
        fig = px.scatter(sub, x="Ventas", y="Utilidad", size=sub["Desc"] + 0.02, size_max=45,
                         color="Resultado", text="Sub-Category",
                         color_discrete_map={"Pierde": ROJO, "Gana": AZUL_CLARO},
                         hover_data={"Desc": ":.1%", "Ventas": ":$,.0f", "Utilidad": ":$,.0f"})
        fig.update_traces(textposition="top center", textfont_size=11)
        fig.add_hline(y=0, line_dash="dash", line_color=GRIS_OSC)
        fig.update_xaxes(tickformat="$,.0f", title="Ventas totales")
        fig.update_yaxes(tickformat="$,.0f", title="Utilidad total")
        graf(fig, "Ventas vs. utilidad por subcategoría (burbujas)", 520)
        st.caption("Tamaño de la burbuja = descuento promedio de la subcategoría.")

    titulo("Los descuentos altos tiñen de rojo a casi todas las subcategorías")
    orden = sub.sort_values("Utilidad")["Sub-Category"].tolist()
    if col_m == "Utilidad":
        hm = f.pivot_table(index="Sub-Category", columns="Nivel_Desc", values="Profit",
                           aggfunc="sum", observed=True)
        fmt_t, fmt_h = "%{z:$,.0f}", "%{y} · %{x}<br>Utilidad: %{z:$,.0f}<extra></extra>"
    else:
        g = f.groupby(["Sub-Category", "Nivel_Desc"], observed=True).agg(P=("Profit", "sum"), S=("Sales", "sum"))
        hm = (g["P"] / g["S"]).unstack()
        fmt_t, fmt_h = "%{z:.0%}", "%{y} · %{x}<br>Margen: %{z:.1%}<extra></extra>"
    hm = hm.reindex(index=orden, columns=[n for n in NIVELES if n in hm.columns])
    lim = float(np.nanmax(np.abs(hm.values))) if hm.notna().any().any() else 1
    fig = go.Figure(go.Heatmap(z=hm.values, x=hm.columns, y=hm.index, colorscale=ESCALA_DIV,
                               zmid=0, zmin=-lim, zmax=lim, texttemplate=fmt_t,
                               hovertemplate=fmt_h, showscale=False, xgap=2, ygap=2))
    fig.update_xaxes(title="Nivel de descuento", side="top", showline=False)
    graf(fig, "Subcategoría × nivel de descuento (mapa de calor)", 520)

    if len(grandes_perd):
        det = "; ".join(f"**{r['Sub-Category']}** (ventas {usd(r['Ventas'])}, utilidad {usd(r['Utilidad'])}, "
                        f"descuento promedio {pct(r['Desc'], 0)})" for _, r in grandes_perd.iterrows())
        info(f"Subcategorías con ventas por encima de la mediana ({usd(mediana_v)}) y aun así con pérdida: {det}.")
    elif (sub["Utilidad"] < 0).any():
        pl = sub[sub["Utilidad"] < 0]
        info("Subcategorías con pérdida (aunque de ventas bajas): " +
                ", ".join(f"**{r['Sub-Category']}** ({usd(r['Utilidad'])})" for _, r in pl.iterrows()) + ".")
    else:
        info("Con los filtros actuales ninguna subcategoría pierde dinero en conjunto.")

# ----------------------------------------------------------------------------
# TAB 3: ZONAS
# ----------------------------------------------------------------------------
with tab3:
    md(
        "**Qué muestra esta pestaña:** si las pérdidas se reparten en todo el país o se concentran en "
        "pocas regiones y estados. En el mapa, **rojo = pérdida** y verde = ganancia. "
        "El control de abajo (cuántos estados mostrar) solo cambia el gráfico de barras de esta pestaña."
    )
    est = (f.groupby(["State", "Estado_cod", "Region"])
           .agg(Ventas=("Sales", "sum"), Utilidad=("Profit", "sum"), Desc=("Discount", "mean"))
           .reset_index())
    est["Margen"] = est["Utilidad"] / est["Ventas"]
    reg = f.groupby("Region").agg(Ventas=("Sales", "sum"), Utilidad=("Profit", "sum"),
                                  Desc=("Discount", "mean")).reset_index()
    reg["Margen"] = reg["Utilidad"] / reg["Ventas"]

    col_a, col_b = st.columns([3, 2])
    with col_a:
        peor_est = est.nsmallest(1, "Utilidad").iloc[0]
        titulo(f"Las pérdidas se concentran: {peor_est['State']} es el estado que más dinero pierde "
               f"({usd(peor_est['Utilidad'])})" if peor_est["Utilidad"] < 0
               else "Con estos filtros ningún estado pierde dinero en conjunto")
        lim = float(est["Utilidad"].abs().max())
        fig = px.choropleth(est.dropna(subset=["Estado_cod"]), locations="Estado_cod",
                            locationmode="USA-states", color="Utilidad", scope="usa",
                            color_continuous_scale=ESCALA_DIV, range_color=[-lim, lim],
                            hover_name="State",
                            hover_data={"Estado_cod": False, "Utilidad": ":$,.0f", "Margen": ":.1%"})
        fig.update_layout(coloraxis_colorbar=dict(title="Utilidad", thickness=12, tickformat="$,.0s"),
                          geo=dict(bgcolor="white", lakecolor="white", showlakes=False))
        graf(fig, "Utilidad por estado (mapa coroplético)", 430)
    with col_b:
        reg_s = reg.sort_values("Utilidad", ascending=False)
        peor_reg = reg.sort_values("Margen").iloc[0]
        titulo(f"La región con menor margen es {peor_reg['Region']} ({pct(peor_reg['Margen'])})")
        fig = go.Figure(go.Waterfall(
            x=list(reg_s["Region"]) + ["Total"], y=list(reg_s["Utilidad"]) + [0],
            measure=["relative"] * len(reg_s) + ["total"],
            increasing=dict(marker=dict(color=VERDE)), decreasing=dict(marker=dict(color=ROJO)),
            totals=dict(marker=dict(color=AZUL)), connector=dict(line=dict(color=GRIS)),
            text=[usd(v) for v in reg_s["Utilidad"]] + [usd(reg["Utilidad"].sum())],
            textposition="outside",
            hovertemplate="%{x}: %{y:$,.0f}<extra></extra>",
        ))
        fig.update_yaxes(visible=False)
        graf(fig, "Utilidad por región (cascada)", 430)
        st.caption("Cascada: cada región suma (o resta) a la utilidad total.")

    n_est = st.slider("¿Cuántos estados peores mostrar en el ranking?", 3, 15, 8, key="n_est")
    peores = est.nsmallest(n_est, "Utilidad").sort_values("Utilidad", ascending=False)
    titulo(f"Los {n_est} estados con peor utilidad: dónde se pierde (rojo) o se gana poco")
    fig = go.Figure(go.Bar(
        y=peores["State"], x=peores["Utilidad"], orientation="h",
        marker_color=[ROJO if v < 0 else AZUL_CLARO for v in peores["Utilidad"]],
        text=[f"{usd(u)} · desc. {pct(d, 0)}" for u, d in zip(peores["Utilidad"], peores["Desc"])],
        textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{x:$,.0f}<extra></extra>"))
    fig.add_vline(x=0, line_color=GRIS_OSC, line_width=1)
    lo, hi = min(0, peores["Utilidad"].min()), max(0, peores["Utilidad"].max())
    pad = (hi - lo) * 0.3
    fig.update_xaxes(visible=False, range=[lo - (pad if lo < 0 else 0), hi + (pad if hi > 0 else 0)])
    fig.update_layout(margin=dict(l=10, r=120, t=10, b=10))
    graf(fig, "Estados con peor utilidad (barras)", max(300, 40 * n_est), margin=dict(l=10, r=140, t=10, b=10))

    perd = est[est["Utilidad"] < 0].sort_values("Utilidad")
    if len(perd):
        tot_loss = perd["Utilidad"].sum()
        top5 = perd.head(5)["Utilidad"].sum()
        info(f"**{len(perd)} de {len(est)} estados** pierden dinero en conjunto (pérdida total {usd(tot_loss)}). "
                f"Los {min(5, len(perd))} peores concentran **{pct(top5 / tot_loss, 0)}** de esa pérdida: "
                + ", ".join(perd.head(5)["State"]) + ". "
                f"La región de menor margen es **{peor_reg['Region']}** ({pct(peor_reg['Margen'])}) con "
                f"descuento promedio de {pct(peor_reg['Desc'], 0)}.")
    else:
        info(f"Con estos filtros ningún estado pierde dinero. La región de menor margen es "
                f"**{peor_reg['Region']}** ({pct(peor_reg['Margen'])}).")

# ----------------------------------------------------------------------------
# TAB 4: PREGUNTA PROPIA
# ----------------------------------------------------------------------------
with tab4:
    st.subheader("Pregunta propia: ¿el margen se está deteriorando en el tiempo, y lo explica el descuento?")
    md(
        "**Cómo surgió:** la Dirección Financiera dice que los márgenes *están bajando* en algunas regiones. "
        "Las otras pestañas comparan grupos en un solo corte; aquí añadimos la dimensión **tiempo** para "
        "comprobar si realmente hay una caída, en qué región ocurre y si va de la mano con un mayor uso de descuentos.\n\n"
        "**Para qué le sirve a la gerencia:** saber *cuándo* y *dónde* empezó el deterioro permite poner "
        "topes de descuento donde y cuando más urgen, en vez de aplicar una política igual para todos."
    )
    gran = st.selectbox("Granularidad del tiempo (solo cambia esta pestaña):", ["Año", "Trimestre"], key="gran")
    col_t = "Año_dt" if gran == "Año" else "Trim_dt"

    def etiqueta(d):
        d = pd.Timestamp(d)
        return str(d.year) if gran == "Año" else f"T{(d.month - 1) // 3 + 1} {d.year}"

    tot = (f.groupby(col_t).agg(Ventas=("Sales", "sum"), Utilidad=("Profit", "sum"),
                                Desc=("Discount", "mean")).reset_index())
    tot["Margen"] = tot["Utilidad"] / tot["Ventas"]
    tot["Etiqueta"] = tot[col_t].map(etiqueta)

    gr = (f.groupby([col_t, "Region"]).agg(Ventas=("Sales", "sum"), Utilidad=("Profit", "sum"))
          .reset_index())
    gr["Margen"] = gr["Utilidad"] / gr["Ventas"]
    peor_r = reg.sort_values("Margen").iloc[0]["Region"]
    grises = [AZUL, AZUL_CLARO, GRIS, "#8C96A1"]
    cmap = {}
    for r in sorted(f["Region"].unique()):
        cmap[r] = ROJO if r == peor_r else grises[len(cmap) % len(grises)]

    piv = gr.pivot(index=col_t, columns="Region", values="Margen")
    cambio = (piv.iloc[-1] - piv.iloc[-2]).dropna() if len(piv) >= 2 else pd.Series(dtype=float)
    caidas = cambio[cambio < 0].sort_values()
    det_caidas = "; ".join(f"{r} (de {pct(piv[r].iloc[-2])} a {pct(piv[r].iloc[-1])})" for r in caidas.index[:2])

    col_a, col_b = st.columns(2)
    with col_a:
        titulo(f"En el último periodo cae el margen en {det_caidas}" if len(caidas)
               else f"{peor_r} es la región con menor margen")
        fig = px.line(gr, x=col_t, y="Margen", color="Region", markers=True, color_discrete_map=cmap)
        fig.update_traces(line_width=2.5)
        for tr in fig.data:
            if tr.name == peor_r:
                tr.line.width = 4
        fig.add_hline(y=0, line_color=GRIS_OSC, line_width=1)
        fig.update_yaxes(tickformat=".0%", title="Margen")
        fig.update_xaxes(title="", tickformat="%Y" if gran == "Año" else "%b %Y",
                         dtick="M12" if gran == "Año" else None)
        graf(fig, "Margen por región en el tiempo (línea)", 400, legend=True)
    with col_b:
        ini, fin = tot.iloc[0], tot.iloc[-1]
        titulo(f"El margen total pasó de {pct(ini['Margen'])} a {pct(fin['Margen'])}, con descuento promedio "
               f"de {pct(ini['Desc'])} a {pct(fin['Desc'])}")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=tot["Desc"], y=tot["Margen"], mode="lines+markers+text",
                                 text=tot["Etiqueta"], textposition="top center",
                                 line=dict(color=AZUL_CLARO, width=2), marker=dict(size=9, color=AZUL),
                                 hovertemplate="%{text}<br>Desc. prom.: %{x:.1%}<br>Margen: %{y:.1%}<extra></extra>",
                                 showlegend=False))
        ult = tot.iloc[[-1]]
        fig.add_trace(go.Scatter(x=ult["Desc"], y=ult["Margen"], mode="markers",
                                 marker=dict(size=14, color=ROJO), hoverinfo="skip", showlegend=False))
        fig.update_xaxes(tickformat=".1%", title="Descuento promedio")
        fig.update_yaxes(tickformat=".1%", title="Margen")
        graf(fig, "Descuento promedio vs. margen por periodo (dispersión conectada)", 400)
        st.caption("Dispersión conectada: el punto rojo es el periodo más reciente.")

    mix = (f.groupby([col_t, "Nivel_Desc"], observed=True)["Sales"].sum().reset_index())
    alto_t = (f.assign(Alto=f["Sales"].where(f["Discount"] > 0.2, 0)).groupby(col_t)[["Alto", "Sales"]].sum())
    peso = alto_t["Alto"] / alto_t["Sales"]
    titulo(f"Las ventas con descuento mayor a 20% pasaron de {pct(peso.iloc[0])} a {pct(peso.iloc[-1])} del total")
    fig = px.area(mix, x=col_t, y="Sales", color="Nivel_Desc", groupnorm="percent",
                  color_discrete_map=COLOR_NIVEL, category_orders={"Nivel_Desc": NIVELES})
    fig.update_yaxes(ticksuffix="%", title="% de las ventas")
    fig.update_xaxes(title="", tickformat="%Y" if gran == "Año" else "%b %Y",
                     dtick="M12" if gran == "Año" else None)
    if gran == "Año":
        anios_x = sorted(mix[col_t].unique())
        fig.update_xaxes(tickmode="array", tickvals=anios_x, ticktext=[str(pd.Timestamp(x).year) for x in anios_x])
    graf(fig, "Peso de cada nivel de descuento en las ventas (área)", 360, legend=True)

    if len(tot) >= 2:
        a, b = tot.iloc[0], tot.iloc[-1]
        sentido = "cayó" if b["Margen"] < a["Margen"] else "subió"
        info(
            f"Entre **{a['Etiqueta']}** y **{b['Etiqueta']}**, el margen {sentido} de **{pct(a['Margen'])}** a "
            f"**{pct(b['Margen'])}**, mientras el descuento promedio pasó de **{pct(a['Desc'])}** a "
            f"**{pct(b['Desc'])}**. La región con peor margen del periodo es **{peor_r}**."
            + (f" En el último periodo cayó el margen en {det_caidas}." if len(caidas) else "")
            if len(tot) >= 3 else
            f"Entre **{a['Etiqueta']}** y **{b['Etiqueta']}**, el margen {sentido} de **{pct(a['Margen'])}** a "
            f"**{pct(b['Margen'])}** y el descuento promedio pasó de **{pct(a['Desc'])}** a **{pct(b['Desc'])}**."
        )
    else:
        info("Con estos filtros solo hay un periodo: amplía el rango de años para ver la evolución.")

# ----------------------------------------------------------------------------
# TAB 5: CONCLUSIONES Y RECOMENDACIONES
# ----------------------------------------------------------------------------
with tab5:
    st.subheader("Conclusiones y recomendaciones para la gerencia")
    st.caption("Las cifras se recalculan con los filtros de la barra lateral. Para la lectura completa, "
               "deja los filtros en su valor inicial.")

    alto = f[f["Discount"] > 0.2]
    bajo = f[f["Discount"] <= 0.2]
    md("#### Respuesta a la pregunta principal")
    md(
        f"Los descuentos quitan rentabilidad sobre todo **por encima de 20%**. Las ventas con descuento "
        f"mayor a 20% son **{pct(alto['Sales'].sum() / f['Sales'].sum(), 0)}** de las ventas pero dejan una "
        f"utilidad de **{usd(alto['Profit'].sum())}** (margen {pct(margen(alto))}); las de 20% o menos dejan "
        f"**{usd(bajo['Profit'].sum())}** (margen {pct(margen(bajo))})."
    )

    md("#### Recomendaciones")
    # 1. Tope de descuento
    md("**1. Poner un tope al descuento.**")
    tope = st.slider("Tope de descuento a simular (%)", 0, 70, 20, step=5, key="tope")
    sobre = f[f["Discount"] > tope / 100]
    efecto = -sobre["Profit"].sum()
    md(
        f"Con tope de **{tope}%**, afectaría a **{len(sobre):,}** líneas ({pct(len(sobre) / len(f), 0)} del total), "
        f"cuya utilidad acumulada es **{usd(sobre['Profit'].sum())}**. Si esas ventas no se hicieran con descuento "
        f"mayor al tope (y se asumiera que no se concretan), el efecto neto sobre la utilidad sería de "
        f"**{usd(efecto)}**."
    )

    # 2. Productos
    md("**2. Revisar la política de precios de las subcategorías con pérdida.**")
    sub_r = f.groupby("Sub-Category").agg(Ventas=("Sales", "sum"), Utilidad=("Profit", "sum"),
                                          Desc=("Discount", "mean")).reset_index()
    perd_sub = sub_r[sub_r["Utilidad"] < 0].sort_values("Utilidad")
    if len(perd_sub):
        md("Subcategorías con pérdida: " + "; ".join(
            f"**{r['Sub-Category']}** ({usd(r['Utilidad'])} sobre ventas de {usd(r['Ventas'])}, "
            f"descuento promedio {pct(r['Desc'], 0)})" for _, r in perd_sub.iterrows()) +
            f". En conjunto pierden {usd(perd_sub['Utilidad'].sum())}.")
    else:
        md("Con los filtros actuales ninguna subcategoría pierde dinero en conjunto.")

    # 3. Zonas
    md("**3. Concentrar el control de descuentos en las zonas que más pierden.**")
    perd_est = est[est["Utilidad"] < 0].sort_values("Utilidad")
    if len(perd_est):
        top3 = perd_est.head(3)
        md(
            f"{len(perd_est)} estados pierden dinero ({usd(perd_est['Utilidad'].sum())} en total). Los tres peores: "
            + ", ".join(f"**{r['State']}** ({usd(r['Utilidad'])})" for _, r in top3.iterrows()) +
            f". La región de menor margen es **{peor_reg['Region']}** ({pct(peor_reg['Margen'])})."
        )
    else:
        md(f"Ningún estado pierde con los filtros actuales; la región de menor margen es "
                    f"**{peor_reg['Region']}** ({pct(peor_reg['Margen'])}).")

    # 4. Seguimiento temporal
    md("**4. Monitorear el margen por periodo.**")
    tot_a = f.groupby("Año").agg(S=("Sales", "sum"), P=("Profit", "sum"), D=("Discount", "mean"))
    if len(tot_a) >= 2:
        m0, m1 = tot_a["P"].iloc[0] / tot_a["S"].iloc[0], tot_a["P"].iloc[-1] / tot_a["S"].iloc[-1]
        md(
            f"El margen anual pasó de **{pct(m0)}** en {tot_a.index[0]} a **{pct(m1)}** en {tot_a.index[-1]}, con descuento "
            f"promedio de {pct(tot_a['D'].iloc[0])} a {pct(tot_a['D'].iloc[-1])}. Conviene reportar mensualmente el "
            f"margen junto al descuento promedio."
        )
    else:
        md("Amplía el rango de años para ver la evolución del margen.")

    md("#### Comparar categorías: ¿utilidad total o margen?")
    cat_r = f.groupby("Category").agg(Ventas=("Sales", "sum"), Utilidad=("Profit", "sum")).reset_index()
    cat_r["Margen"] = cat_r["Utilidad"] / cat_r["Ventas"]
    md(
        "El **margen** es mejor para comparar porque neutraliza el tamaño de cada categoría: " +
        "; ".join(f"{r['Category']}: utilidad {usd(r['Utilidad'])}, margen {pct(r['Margen'])}"
                   for _, r in cat_r.iterrows()) + "."
    )


# ----------------------------------------------------------------------------
# Botón "?" junto a la cámara de cada gráfico: al pasar el mouse muestra el nombre del gráfico
# ----------------------------------------------------------------------------
_ICONO = ("M11 18h2v-2h-2v2zm1-16C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8"
          "s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm0-14c-2.21 0-4 1.79-4 4h2c0-1.1.9-2 2-2s2 .9 2 2c0 2-3 1.75-3 5h2c0-2.25 "
          "3-2.5 3-5 0-2.21-1.79-4-4-4z")
_JS = (
    """
<script>
(function () {
  var ICONO = "%s";
  function anadir() {
    try {
      var doc = window.parent.document;
      // La app está en español: evita que el navegador la "traduzca" y cambie las cifras
      doc.documentElement.lang = 'es';
      doc.documentElement.setAttribute('translate', 'no');
      doc.querySelectorAll('.js-plotly-plot').forEach(function (gd) {
        var nombre = gd.layout && gd.layout.meta;
        var bar = gd.querySelector('.modebar');
        if (!nombre || !bar) return;
        var btn = bar.querySelector('.chart-help-btn');
        if (!btn) {
          var grupo = doc.createElement('div');
          grupo.className = 'modebar-group';
          btn = doc.createElement('a');
          btn.className = 'modebar-btn chart-help-btn';
          btn.setAttribute('rel', 'tooltip');
          btn.innerHTML = '<svg viewBox="0 0 24 24" class="icon" height="1em" width="1em"><path d="' + ICONO + '"></path></svg>';
          grupo.appendChild(btn);
          var primero = bar.querySelector('.modebar-group');
          if (primero && primero.nextSibling) { bar.insertBefore(grupo, primero.nextSibling); }
          else { bar.appendChild(grupo); }
        }
        btn.setAttribute('data-title', String(nombre));
      });
    } catch (e) {}
  }
  anadir();
  setInterval(anadir, 500);
})();
</script>
""" % _ICONO
)

if hasattr(st, "iframe"):          # versiones nuevas de Streamlit
    st.iframe(_JS, height=1)
else:                              # versiones anteriores
    import streamlit.components.v1 as components
    components.html(_JS, height=0)
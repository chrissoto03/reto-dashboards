"""
Dashboard interactivo de sismos en vivo (USGS Earthquake API)
Curso BIS08 · Estructuras de Datos · Clase especial Streamlit

Flujo ETL: Extract (API en vivo) -> Transform (pandas) -> Present (Streamlit)
Correr con:  streamlit run dashboard.py
"""

import altair as alt
import pandas as pd
import requests
import streamlit as st

# ----------------------------------------------------------------------
# Configuración de la página
# ----------------------------------------------------------------------
st.set_page_config(page_title="Sismos en vivo · USGS", page_icon="🌎", layout="wide")

API_BASE = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary"
PERIODOS = {
    "Último día": "all_day",
    "Última semana": "all_week",
    "Último mes": "all_month",
}


# ----------------------------------------------------------------------
# PASO 1 · EXTRACT: petición GET a la API + conversión JSON -> DataFrame
# ----------------------------------------------------------------------
@st.cache_data(ttl=600, show_spinner="Consultando la API del USGS...")
def cargar_datos(feed: str) -> pd.DataFrame:
    """Descarga los sismos del feed indicado y devuelve un DataFrame limpio.

    - Se cachea 10 minutos (ttl=600) para no llamar a la API cada vez que
      el usuario mueve un filtro.
    - Lanza excepciones si algo sale mal; la interfaz las captura abajo.
    """
    url = f"{API_BASE}/{feed}.geojson"
    respuesta = requests.get(url, timeout=15)   # timeout: evita quedarse colgado
    respuesta.raise_for_status()                # error si el status no es 200
    datos = respuesta.json()                    # JSON -> diccionario de Python

    filas = []
    for f in datos["features"]:
        p = f.get("properties", {})
        lon, lat, prof = f["geometry"]["coordinates"]
        filas.append(
            {
                "fecha_hora": p.get("time"),
                "magnitud": p.get("mag"),
                "lugar": p.get("place"),
                "profundidad_km": prof,
                "lat": lat,
                "lon": lon,
                "tipo": p.get("type"),
            }
        )

    df = pd.DataFrame(filas)
    if df.empty:
        return df

    # ---- TRANSFORM ----
    df = df.dropna(subset=["magnitud", "lugar"])
    df = df[df["tipo"] == "earthquake"]  # quitamos explosiones, canteras, etc.
    df["fecha_hora"] = pd.to_datetime(df["fecha_hora"], unit="ms", utc=True).dt.tz_localize(None)
    df["fecha"] = df["fecha_hora"].dt.floor("D")
    # "5 km SW of Town, California" -> "California"
    df["region"] = df["lugar"].str.split(", ").str[-1].str.strip()
    return df.reset_index(drop=True)


# ----------------------------------------------------------------------
# PASO 2 · Estructura de la página
# ----------------------------------------------------------------------
st.title("🌎 Sismos en el mundo, en vivo")
st.write(
    "Este dashboard consulta **en tiempo real** la API pública del Servicio Geológico de "
    "Estados Unidos (USGS) y muestra dónde y qué tan fuerte ha temblado. "
    "Usá los filtros de la barra lateral para explorar los datos."
)

# ---- Barra lateral: filtros ----
st.sidebar.header("Filtros")
periodo = st.sidebar.selectbox("Periodo a consultar", list(PERIODOS.keys()), index=1)

# Carga de datos con manejo de errores (que el programa no "truene")
try:
    df = cargar_datos(PERIODOS[periodo])
except requests.exceptions.Timeout:
    st.error("⏱️ La API tardó demasiado en responder. Intentá de nuevo en unos minutos.")
    st.stop()
except requests.exceptions.RequestException as e:
    st.error(f"No se pudo conectar con la API: {e}")
    st.stop()
except (KeyError, ValueError) as e:
    st.error(f"La API respondió con un formato inesperado: {e}")
    st.stop()

if df.empty:
    st.warning("La API no devolvió sismos para este periodo.")
    st.stop()

mag_min, mag_max = float(df["magnitud"].min()), float(df["magnitud"].max())
rango_mag = st.sidebar.slider(
    "Rango de magnitud",
    min_value=round(mag_min, 1),
    max_value=round(mag_max, 1),
    value=(max(round(mag_min, 1), 2.5), round(mag_max, 1)),
    step=0.1,
    help="La magnitud mide la energía liberada. Arriba de 5 ya son sismos que pueden causar daños.",
)

regiones = ["Todas"] + df["region"].value_counts().index.tolist()
region_sel = st.sidebar.selectbox("Región / país", regiones, help="Ordenadas de más a menos sismos.")

st.sidebar.caption(
    f"Datos descargados de la API el {pd.Timestamp.utcnow():%d/%m/%Y %H:%M} UTC "
    "(se refrescan cada 10 min)."
)

# ---- Aplicar filtros ----
filtrado = df[df["magnitud"].between(rango_mag[0], rango_mag[1])]
if region_sel != "Todas":
    filtrado = filtrado[filtrado["region"] == region_sel]

if filtrado.empty:
    st.warning("Ningún sismo cumple esos filtros. Probá ampliar el rango de magnitud.")
    st.stop()

# ---- Resumen en números ----
st.subheader(f"Resumen · {periodo.lower()} · {region_sel}")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Sismos", f"{len(filtrado):,}")
c2.metric("Magnitud máxima", f"{filtrado['magnitud'].max():.1f}")
c3.metric("Magnitud promedio", f"{filtrado['magnitud'].mean():.2f}")
c4.metric("Profundidad promedio", f"{filtrado['profundidad_km'].mean():.0f} km")

# ---- Visualizaciones (reaccionan a los filtros) ----
st.subheader("Visualizaciones")
col_a, col_b = st.columns(2)

with col_a:
    st.markdown("**Sismos por día**")
    por_dia = filtrado.groupby("fecha").size().reset_index(name="cantidad")
    graf_dia = (
        alt.Chart(por_dia)
        .mark_bar(color="#e4572e")
        .encode(
            x=alt.X("fecha:T", title="Fecha"),
            y=alt.Y("cantidad:Q", title="Número de sismos"),
            tooltip=["fecha:T", "cantidad:Q"],
        )
    )
    st.altair_chart(graf_dia, width="stretch")

with col_b:
    st.markdown("**Distribución de magnitudes**")
    graf_hist = (
        alt.Chart(filtrado)
        .mark_bar(color="#2e86ab")
        .encode(
            x=alt.X("magnitud:Q", bin=alt.Bin(step=0.5), title="Magnitud"),
            y=alt.Y("count():Q", title="Número de sismos"),
        )
    )
    st.altair_chart(graf_hist, width="stretch")

st.markdown("**Mapa de sismos** (el tamaño del punto depende de la magnitud)")
mapa = filtrado.assign(tamano=(filtrado["magnitud"].clip(lower=1) ** 2) * 3000)
st.map(mapa, latitude="lat", longitude="lon", size="tamano")

# ---- Tabla de detalle ----
st.subheader("Detalle de los sismos")
tabla = (
    filtrado[["fecha_hora", "magnitud", "region", "lugar", "profundidad_km"]]
    .sort_values("magnitud", ascending=False)
    .rename(
        columns={
            "fecha_hora": "Fecha y hora (UTC)",
            "magnitud": "Magnitud",
            "region": "Región",
            "lugar": "Lugar",
            "profundidad_km": "Profundidad (km)",
        }
    )
)
st.dataframe(tabla, width="stretch", hide_index=True)

# ---- Conclusión (se calcula con los datos filtrados) ----
st.subheader("Conclusión")
mas_fuerte = filtrado.loc[filtrado["magnitud"].idxmax()]
top_region = filtrado["region"].value_counts().idxmax()
pct_someros = (filtrado["profundidad_km"] < 70).mean() * 100

st.info(
    f"Con los filtros actuales hay **{len(filtrado):,} sismos**. "
    f"El más fuerte fue de magnitud **{mas_fuerte['magnitud']:.1f}** en *{mas_fuerte['lugar']}*. "
    f"La zona con más actividad es **{top_region}**. "
    f"Además, el **{pct_someros:.0f}%** son sismos someros (menos de 70 km de profundidad), "
    "que suelen sentirse más en la superficie. "
    "En general, la gran mayoría de los sismos son de magnitud baja o moderada y "
    "los muy fuertes son poco frecuentes, como muestra el histograma."
)

st.caption("Fuente: USGS Earthquake Hazards Program · https://earthquake.usgs.gov/earthquakes/feed/")

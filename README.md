## Investigación previa

**¿Qué es una API REST y cómo se hace un GET con `requests`?**
Una API REST es un servicio web que entrega datos mediante peticiones HTTP a una URL.
Con `requests.get(url, timeout=15)` se hace la petición y `respuesta.json()` devuelve la respuesta como diccionario de Python.

**¿Qué es JSON y cómo se convierte en DataFrame?**
JSON es un formato de texto con estructura de claves y valores (diccionarios y listas).
Se recorren los registros, se arma una lista de diccionarios (una fila cada uno) y se pasa a `pd.DataFrame(lista)`.

**¿Qué puede salir mal con una API real y cómo se evita?**
Puede no responder, tardar demasiado, devolver un error HTTP o cambiar su formato.
En el código se usa `timeout`, `raise_for_status()` y bloques `try/except`, que muestran un mensaje en pantalla con `st.error` en lugar de romper el programa.

**¿Qué hacen `st.title()`, `st.write()`, `st.dataframe()` y `st.selectbox()`?**
`st.title()` muestra el título principal, `st.write()` muestra texto o datos, `st.dataframe()` muestra una tabla interactiva y `st.selectbox()` crea una lista desplegable cuyo valor elegido se guarda en una variable.

**¿Diferencia entre un gráfico fijo y uno que reacciona a un filtro?**
Un gráfico de notebook muestra siempre los mismos datos. En Streamlit, cada vez que el usuario cambia un filtro el script se vuelve a ejecutar, los datos se filtran de nuevo y el gráfico se redibuja con el resultado.

**¿Cómo se corre una app de Streamlit?**
Con `streamlit run dashboard.py` (o `python -m streamlit run dashboard.py`), no con `python dashboard.py`, porque Streamlit necesita levantar su propio servidor web.

**¿Qué hace `st.cache_data` y por qué importa?**
Guarda en memoria el resultado de una función para no repetirla. Como Streamlit re-ejecuta el script con cada cambio de filtro, sin caché se volvería a llamar a la API cada vez. Con `ttl=600` los datos se reutilizan 10 minutos.

# Dashboard de sismos en vivo

**Curso BIS08 · Estructuras de Datos · Clase especial: Dashboards interactivos con Streamlit**
**Autor/a:** cristofer soto vargas

Dashboard interactivo que consulta en vivo la API pública del USGS y permite
explorar los sismos del último día, semana o mes, filtrando por magnitud y región.

## API utilizada

- **Nombre:** USGS Earthquake Hazards Program – GeoJSON Summary Feed
- **URL:** https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_week.geojson
- **Documentación:** https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php
- No requiere clave (API key). Los datos se descargan en vivo cada vez que se abre
  la app (se guardan en caché 10 minutos con `@st.cache_data`).

## Qué muestra

- **Filtros (barra lateral):** periodo, rango de magnitud y región/país.
- **Métricas:** número de sismos, magnitud máxima, magnitud promedio, profundidad promedio.
- **Visualizaciones:** sismos por día, histograma de magnitudes y mapa mundial.
- **Tabla** con el detalle de cada sismo.
- **Conclusión** que se recalcula según los filtros elegidos.

## Cómo correrlo

1. Tener Python 3.9 o superior.
2. Instalar las dependencias:

   ```bash
   pip install -r requirements.txt
   ```

3. Ejecutar la app (**no** con `python dashboard.py`):

   ```bash
   streamlit run dashboard.py
   ```

4. Se abre automáticamente en el navegador en http://localhost:8501

## Manejo de errores

Si la API no responde, tarda más de 15 segundos o cambia su formato, la app muestra
un mensaje claro en lugar de romperse.

## Captura del dashboard

DASHBOARD
-1
![alt text](captura-1.png)
-2
![alt text](captura-2.png)


## Estructura del repositorio

```
dashboard.py        # código: Extract + Transform + Present
requirements.txt    # dependencias
README.md           # este archivo
captura.png         # captura de pantalla
```

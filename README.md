# 📊 Canales-RM — Monitoreo de Caudales - Canales Cuenca del Río Maipo

Sistema automatizado de extracción y visualización interactiva de caudales, dotaciones, turbiedad, precipitaciones y nieve reportados por las principales organizaciones de usuarios de agua de la Región Metropolitana:

* **Junta de Vigilancia de la 1ª Sección del Río Maipo (JVRM)**
* **Sociedad del Canal de Maipo (SCM)**
* **Asociación de Canalistas de Pirque**

🌐 **Explorar Dashboard Interactivo (GitHub Pages):**  
`https://<mfefrradalora>.github.io/Canales-RM/` *(reemplaza `<tu-usuario>` por tu nombre de usuario u organización de GitHub)*

---

## ⚙️ Funcionamiento

* **Frecuencia de actualización:** Todos los días a las **00:00 y 12:00 hrs** (hora de Chile continental, ajustando automáticamente horario de verano/invierno mediante GitHub Actions).
* **Almacenamiento histórico:** Los datos acumulados sin duplicados se guardan en la carpeta `/data` en formato CSV.
* **Visualización:** En cada ejecución se genera `docs/index.html` con gráficos interactivos (zoom, filtros por canal/estación y rangos temporales).

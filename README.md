# 📊 Canales-RM — Monitoreo de Caudales

Sistema automatizado de extracción y visualización de caudales, dotaciones, turbiedad, precipitaciones y nieve reportados por las principales organizaciones de usuarios de agua de la Región Metropolitana:

* **Junta de Vigilancia de la 1ª Sección del Río Maipo (JVRM)**
* **Sociedad del Canal de Maipo (SCM)**
* **Asociación de Canalistas de Pirque**

🌐 **Explorar (GitHub Pages):**  
[`https://mferradalora.github.io/Canales-RM/`](https://mferradalora.github.io/Canales-RM/)

---

## ⚙️ Funcionamiento

* **Frecuencia de actualización:** Todos los días a las **00:00, 08:00 y 16:00 hrs**.
* **Almacenamiento histórico:** Los datos acumulados sin duplicados se guardan en la carpeta `/data` en formato CSV.
* **Visualización:** En cada ejecución se genera `docs/index.html` con gráficos interactivos (zoom, filtros por canal/estación y rangos temporales).

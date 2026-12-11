import os
import json
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd

os.makedirs("docs", exist_ok=True)

def cargar_jvrm():
    resultado = {"caudales": {}, "dotaciones": {}, "turbiedad": {}, "lluvia": {}, "lluvia_acum": {}, "nieve": {}}

    if os.path.exists("data/caudales_jvrm.csv"):
        df = pd.read_csv("data/caudales_jvrm.csv")
        df["Fecha_Hora"] = pd.to_datetime(df["Fecha_Hora"], errors="coerce")
        df = df.dropna(subset=["Fecha_Hora"]).sort_values("Fecha_Hora").drop_duplicates("Fecha_Hora")
        fechas = df["Fecha_Hora"].dt.strftime("%Y-%m-%d %H:%M").tolist()

        def limpiar_col(col):
            return [None if pd.isna(v) else round(float(v), 3) for v in pd.to_numeric(df[col], errors="coerce")]

        resultado["caudales"] = {
            "fechas": fechas,
            "series": {
                "Q Total (m³/s)": limpiar_col("Q_Tot_m3s"),
                "Q Sin Reg (m³/s)": limpiar_col("Q_SinReg_m3s"),
                "Q Rep 1 (m³/s)": limpiar_col("Q_Rep1_m3s"),
                "Q Rep 2 (m³/s)": limpiar_col("Q_Rep2_m3s"),
                "Aporte Total (m³/s)": limpiar_col("Aporte_Total_m3s"),
            }
        }
        resultado["dotaciones"] = {
            "fechas": fechas,
            "series": {
                "Dot Sin Reg (l/s/acc)": limpiar_col("Dot_SinReg_ls_acc"),
                "Dot 1 (l/s/acc)": limpiar_col("Dot1_ls_acc"),
                "Dot 2 (l/s/acc)": limpiar_col("Dot2_ls_acc"),
            }
        }
        resultado["turbiedad"] = {
            "fechas": fechas,
            "series": {
                "Turbiedad (UNT)": limpiar_col("Turbiedad_UNT")
            }
        }

    if os.path.exists("data/lluvia_jvrm.csv"):
        df_l = pd.read_csv("data/lluvia_jvrm.csv")
        df_l["Fecha_Hora"] = pd.to_datetime(df_l["Fecha_Hora"], errors="coerce")
        df_l = df_l.dropna(subset=["Fecha_Hora"]).sort_values("Fecha_Hora").drop_duplicates("Fecha_Hora")
        fechas_l = df_l["Fecha_Hora"].dt.strftime("%Y-%m-%d %H:%M").tolist()

        nombres_lluvia = {
            'La_Obra_JVRM_mm': 'La Obra (JVRM)',
            'La_Obra_EMOS_DGA_mm': 'La Obra EMOS (DGA)',
            'BT_San_Carlos_SCM_mm': 'BT San Carlos (SCM)',
            'BT_El_Clarillo_mm': 'BT El Clarillo',
            'BT_Los_Morros_mm': 'BT Los Morros',
            'Isla_Lonquen_mm': 'Isla Lonquén',
            'Qta_Normal_mm': 'Qta Normal',
            'Embalse_EEY_mm': 'Embalse EEY',
        }
        series_l, series_acum = {}, {}
        for col in [c for c in df_l.columns if c != "Fecha_Hora"]:
            s = pd.to_numeric(df_l[col], errors="coerce")
            label = nombres_lluvia.get(col, col.replace("_mm", "").replace("_", " "))
            series_l[label] = [None if pd.isna(v) else round(float(v), 2) for v in s]
            series_acum[label] = [round(float(v), 2) for v in s.fillna(0).cumsum()]

        resultado["lluvia"] = {"fechas": fechas_l, "series": series_l}
        resultado["lluvia_acum"] = {"fechas": fechas_l, "series": series_acum}

    if os.path.exists("data/nieve_jvrm.csv"):
        df_n = pd.read_csv("data/nieve_jvrm.csv")
        df_n["Fecha_Hora"] = pd.to_datetime(df_n["Fecha_Hora"], errors="coerce")
        df_n = df_n.dropna(subset=["Fecha_Hora"]).sort_values("Fecha_Hora").drop_duplicates("Fecha_Hora")
        fechas_n = df_n["Fecha_Hora"].dt.strftime("%Y-%m-%d %H:%M").tolist()
        nombres_nieve = {'Embalse_El_Yeso_cm': 'Embalse El Yeso', 'Volcan_Maipo_cm': 'Volcán Maipo'}
        series_n = {}
        for col in [c for c in df_n.columns if c != "Fecha_Hora"]:
            s = pd.to_numeric(df_n[col], errors="coerce")
            label = nombres_nieve.get(col, col.replace("_cm", "").replace("_", " "))
            series_n[label] = [None if pd.isna(v) else round(float(v), 2) for v in s]
        resultado["nieve"] = {"fechas": fechas_n, "series": series_n}

    return resultado

def cargar_scm():
    canales_data = {}
    if not os.path.exists("data/caudales_scm.csv"):
        return canales_data

    df = pd.read_csv("data/caudales_scm.csv")
    df["datetime"] = pd.to_datetime(
        df["Fecha_Reportada"] + " " + df["Hora_Reportada"],
        format="%d/%m/%Y %H:%M",
        errors="coerce"
    )
    df = df.dropna(subset=["datetime"]).sort_values("datetime")

    for canal in sorted(df["Nombre_Canal"].unique()):
        sub = df[df["Nombre_Canal"] == canal].drop_duplicates(subset=["datetime"])
        if "REGADOR" in canal.upper():
            vals = sub["Caudal_Flow"]
            unidad = "l/s/regador"
        else:
            vals = sub["Caudal_Flow"] / 1000.0
            unidad = "m³/s"

        canales_data[canal] = {
            "fechas": sub["datetime"].dt.strftime("%Y-%m-%d %H:%M").tolist(),
            "valores": [None if pd.isna(v) else round(float(v), 3) for v in vals],
            "unidad": unidad
        }
    return canales_data

def cargar_pirque():
    estaciones_data = {}
    if not os.path.exists("data/caudales_pirque.csv"):
        return estaciones_data

    df = pd.read_csv("data/caudales_pirque.csv")
    df["Fecha"] = pd.to_datetime(df["Fecha"], errors="coerce")
    df = df.dropna(subset=["Fecha", "Caudal"]).sort_values("Fecha")

    for est in sorted(df["Estacion"].unique()):
        sub = df[df["Estacion"] == est].drop_duplicates(subset=["Fecha"])
        unidad = sub["Unidad"].iloc[-1] if "Unidad" in sub.columns and not sub["Unidad"].isna().all() else "L/s"
        estaciones_data[est] = {
            "fechas": sub["Fecha"].dt.strftime("%Y-%m-%d %H:%M").tolist(),
            "valores": [round(float(v), 2) for v in sub["Caudal"]],
            "unidad": unidad
        }
    return estaciones_data

def cargar_acm():
    canales_data = {}
    if not os.path.exists("data/caudales_acm.csv"):
        return canales_data

    df = pd.read_csv("data/caudales_acm.csv")
    col_fecha = "Fecha_Hora" if "Fecha_Hora" in df.columns else "Fecha"
    col_canal = "Nombre_Canal" if "Nombre_Canal" in df.columns else "Estacion"
    col_valor = "Caudal_ls" if "Caudal_ls" in df.columns else "Caudal"

    df[col_fecha] = pd.to_datetime(df[col_fecha], errors="coerce")
    df[col_valor] = pd.to_numeric(df[col_valor], errors="coerce")
    df = df.dropna(subset=[col_fecha, col_valor]).sort_values(col_fecha)

    for canal in sorted(df[col_canal].unique()):
        sub = df[df[col_canal] == canal].drop_duplicates(subset=[col_fecha])
        canales_data[canal] = {
            "fechas": sub[col_fecha].dt.strftime("%Y-%m-%d %H:%M").tolist(),
            "valores": [round(float(v), 2) for v in sub[col_valor]],
            "unidad": "L/s"
        }
    return canales_data

def generar_html():
    ahora_chile = datetime.now(ZoneInfo("America/Santiago")).strftime("%d/%m/%Y %H:%M hrs (Chile)")
    repo_slug = os.getenv("GITHUB_REPOSITORY", "Canales-RM")
    repo_url = f"https://github.com/{repo_slug}" if "/" in repo_slug else "#"

    datos_completos = {
        "actualizacion": ahora_chile,
        "jvrm": cargar_jvrm(),
        "scm": cargar_scm(),
        "pirque": cargar_pirque(),
        "acm": cargar_acm()
    }
    json_str = json.dumps(datos_completos, ensure_ascii=False)

    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Canales-RM</title>
  <script src="https://cdn.plot.ly/plotly-2.32.0.min.js"></script>
  <style>
    :root {{
      --bg: #f4f7fa;
      --card: #ffffff;
      --primary: #0f4c81;
      --accent: #0284c7;
      --text: #1e293b;
      --muted: #64748b;
      --border: #e2e8f0;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    header {{
      background: linear-gradient(135deg, var(--primary), #1e3a8a);
      color: white;
      padding: 1.5rem 2rem;
      box-shadow: 0 2px 8px rgba(0,0,0,0.1);
    }}
    header h1 {{ font-size: 1.55rem; margin-bottom: 0.25rem; }}
    header p {{ font-size: 0.9rem; opacity: 0.92; }}
    header a {{ color: #bae6fd; text-decoration: none; }}
    header a:hover {{ text-decoration: underline; }}
    .container {{ max-width: 1400px; margin: 0 auto; padding: 1.5rem; }}
    .tabs {{
      display: flex;
      gap: 0.5rem;
      flex-wrap: wrap;
      margin-bottom: 1.5rem;
      border-bottom: 2px solid var(--border);
      padding-bottom: 0.5rem;
    }}
    .tab-btn {{
      background: var(--card);
      border: 1px solid var(--border);
      padding: 0.65rem 1.25rem;
      border-radius: 8px;
      cursor: pointer;
      font-weight: 600;
      color: var(--text);
      transition: all 0.2s;
    }}
    .tab-btn:hover {{ border-color: var(--accent); color: var(--accent); }}
    .tab-btn.active {{
      background: var(--primary);
      color: white;
      border-color: var(--primary);
    }}
    .section {{ display: none; }}
    .section.active {{ display: block; }}
    .info-box {{
      background: var(--card);
      border: 1px solid var(--border);
      border-left: 4px solid var(--accent);
      border-radius: 10px;
      padding: 1.1rem 1.4rem;
      margin-bottom: 1.25rem;
      font-size: 0.9rem;
      color: var(--text);
      box-shadow: 0 1px 3px rgba(0,0,0,0.03);
    }}
    .info-box p {{
      margin-bottom: 0.75rem;
    }}
    .info-box ul {{
      list-style: none;
      padding-left: 0;
      display: flex;
      flex-direction: column;
      gap: 0.55rem;
    }}
    .info-box li {{
      position: relative;
      padding-left: 1.25rem;
    }}
    .info-box li::before {{
      content: "•";
      position: absolute;
      left: 0;
      top: -0.05rem;
      color: #00a8e8;
      font-size: 1.25rem;
      line-height: 1.2;
    }}
    .controls {{
      background: var(--card);
      padding: 1rem 1.25rem;
      border-radius: 10px;
      border: 1px solid var(--border);
      margin-bottom: 1.25rem;
      display: flex;
      flex-wrap: wrap;
      gap: 1rem;
      align-items: center;
      justify-content: space-between;
    }}
    select {{
      padding: 0.5rem 0.75rem;
      border: 1px solid var(--border);
      border-radius: 6px;
      font-size: 0.95rem;
      min-width: 240px;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(560px, 1fr));
      gap: 1.25rem;
    }}
    @media (max-width: 640px) {{
      .grid {{ grid-template-columns: 1fr; }}
    }}
    .card {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1rem;
      box-shadow: 0 1px 3px rgba(0,0,0,0.04);
    }}
    .card-header {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      margin-bottom: 0.5rem;
      border-bottom: 1px solid var(--border);
      padding-bottom: 0.4rem;
    }}
    .card-title {{ font-weight: 700; font-size: 1rem; color: var(--primary); }}
    .card-badge {{
      font-size: 0.85rem;
      background: #e0f2fe;
      color: #0369a1;
      padding: 0.15rem 0.6rem;
      border-radius: 999px;
      font-weight: 600;
    }}
    .plot-box {{ width: 100%; height: 340px; }}
    .kpi-row {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
      gap: 1rem;
      margin-bottom: 1.25rem;
    }}
    .kpi {{
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 1rem;
    }}
    .kpi-label {{ font-size: 0.8rem; color: var(--muted); text-transform: uppercase; }}
    .kpi-val {{ font-size: 1.4rem; font-weight: 700; color: var(--primary); margin-top: 0.2rem; }}
    .kpi-sub {{ font-size: 0.78rem; color: var(--muted); }}
    footer {{
      text-align: center;
      padding: 1.5rem;
      font-size: 0.82rem;
      color: var(--muted);
    }}
  </style>
</head>
<body>
  <header>
    <h1>Canales-RM — Monitoreo de Caudales</h1>
    <p>Junta de Vigilancia Río Maipo (1ª Sec.) • Sociedad del Canal de Maipo • Asociación de Canalistas de Pirque • Asociación de Canales de Maipo</p>
    <p style="margin-top:0.35rem; font-size:0.82rem;">
      Última actualización: <strong>{ahora_chile}</strong> • 
      <a href="{repo_url}" target="_blank" rel="noopener noreferrer">Repositorio GitHub Canales-RM</a>
    </p>
    <p style="margin-top:0.25rem; font-size:0.82rem;">
      Fuentes: <a href="https://jvriomaipo.cl/" target="_blank" rel="noopener noreferrer">https://jvriomaipo.cl/</a>, <a href="https://www.scmaipo.cl/canalistas/" target="_blank" rel="noopener noreferrer">https://www.scmaipo.cl/canalistas/</a>, <a href="https://canaldepirque.cl/caudales/" target="_blank" rel="noopener noreferrer">https://canaldepirque.cl/caudales/</a> y <a href="https://asocanalesmaipo.cl/" target="_blank" rel="noopener noreferrer">https://asocanalesmaipo.cl/</a>
    </p>
  </header>

  <div class="container">
    <div class="tabs">
      <button class="tab-btn active" onclick="switchTab('jvrm', this)">Junta de Vigilancia Río Maipo (JVRM)</button>
      <button class="tab-btn" onclick="switchTab('scm', this)">Sociedad del Canal de Maipo (SCM)</button>
      <button class="tab-btn" onclick="switchTab('pirque', this)">Canal Pirque</button>
      <button class="tab-btn" onclick="switchTab('acm', this)">ACM</button>
    </div>

    <!-- SECCIÓN JVRM -->
    <div id="sec-jvrm" class="section active">
      <div class="info-box">
        <p>La información que se indica en el cuadro anterior son publicados en tiempo real, por lo que se encuentran sujetos a revisión y/o corrección una vez que sean contrastados con los registros del Juez de Aguas. Recuerda que los datos corresponden a:</p>
        <ul>
          <li><strong>Maipo Sin Regulación:</strong> Caudal estimado a nivel de La Obra, descontando el efecto de la regulación del Embalse El Yeso.</li>
          <li><strong>Total:</strong> Río medido en el sector de La Obra(tramo de río entre las bocatomas La Sirena e Eyzaguirre).</li>
          <li><strong>Repartible 1:</strong> Río total menos el caudal descargado desde el embalse El Yeso y desde los esteros San Nicolás, Manzanito y drenes Los Azulillos.</li>
          <li><strong>Dotación repartible 1:</strong> Caudal Repartible 1, dividido entre las acciones distribuidas desde La Obra hacia aguas abajo (8105,632 acciones).</li>
          <li><strong>Repartible 2:</strong> Porción del Repartible 1 correspondiente a los canales de regadío, menos el caudal de aporte al agua potable de Santiago, todo ello según el Acuerdo de redistribución de 2021 y/o las medidas extraordinarias de distribución dispuestas por el Directorio y ratificadas en Asamblea Extraordinaria el año 2024. Si no se computan aportes a la Sanitaria este valor deja de tener sentido práctico y debe remitirse únicamente al Repartible 1.</li>
          <li><strong>Dotación Repartible 2:</strong> Es el caudal Repartible 2 dividido entre las acciones correspondientes a los regantes (5841,849 acciones). Si no se computan aportes a la Sanitaria este valor deja de tener sentido práctico y debe remitirse únicamente a la Dotación Repartible 1.</li>
        </ul>
      </div>

      <div class="kpi-row" id="jvrm-kpis"></div>
      <div class="grid">
        <div class="card">
          <div class="card-header"><span class="card-title">Caudales JVRM (m³/s)</span></div>
          <div id="plot-jvrm-caudales" class="plot-box"></div>
        </div>
        <div class="card">
          <div class="card-header"><span class="card-title">Dotaciones JVRM (l/s/acc)</span></div>
          <div id="plot-jvrm-dotaciones" class="plot-box"></div>
        </div>
        <div class="card">
          <div class="card-header"><span class="card-title">Turbiedad Río Maipo (UNT)</span></div>
          <div id="plot-jvrm-turbiedad" class="plot-box"></div>
        </div>
        <div class="card">
          <div class="card-header"><span class="card-title">Altura de Nieve (cm)</span></div>
          <div id="plot-jvrm-nieve" class="plot-box"></div>
        </div>
        <div class="card">
          <div class="card-header"><span class="card-title">Precipitación por Evento (mm)</span></div>
          <div id="plot-jvrm-lluvia" class="plot-box"></div>
        </div>
        <div class="card">
          <div class="card-header"><span class="card-title">Precipitación Acumulada (mm)</span></div>
          <div id="plot-jvrm-lluvia-acum" class="plot-box"></div>
        </div>
      </div>
    </div>

    <!-- SECCIÓN SCM -->
    <div id="sec-scm" class="section">
      <div class="controls">
        <div>
          <label for="filter-scm"><strong>Filtrar canal:</strong></label>
          <select id="filter-scm" onchange="renderSCM()">
            <option value="ALL">Mostrar todos los canales</option>
          </select>
        </div>
        <span style="font-size:0.85rem; color:var(--muted);">Usa el zoom arrastrando sobre cualquier gráfico; doble clic para restaurar.</span>
      </div>
      <div class="grid" id="grid-scm"></div>
    </div>

    <!-- SECCIÓN PIRQUE -->
    <div id="sec-pirque" class="section">
      <div class="controls">
        <div>
          <label for="filter-pirque"><strong>Filtrar estación:</strong></label>
          <select id="filter-pirque" onchange="renderPirque()">
            <option value="ALL">Mostrar todas las estaciones</option>
          </select>
        </div>
        <span style="font-size:0.85rem; color:var(--muted);">Telemetría CaptaHydro — Asociación de Canalistas de Pirque</span>
      </div>
      <div class="grid" id="grid-pirque"></div>
    </div>

    <!-- SECCIÓN ACM -->
    <div id="sec-acm" class="section">
      <div class="controls">
        <div>
          <label for="filter-acm"><strong>Filtrar canal:</strong></label>
          <select id="filter-acm" onchange="renderACM()">
            <option value="ALL">Mostrar todos los canales</option>
          </select>
        </div>
        <span style="font-size:0.85rem; color:var(--muted);">Telemetría CaptaHydro — Asociación de Canales de Maipo</span>
      </div>
      <div class="grid" id="grid-acm"></div>
    </div>
  </div>

  <footer>
    Proyecto <strong>Canales-RM</strong> • Datos públicos recopilados automáticamente desde JVRM, SCM, Asociación de Canalistas de Pirque y Asociación de Canales de Maipo.
  </footer>

  <script>
    const DATA = {json_str};

    const LAYOUT_BASE = {{
      margin: {{ t: 20, r: 20, b: 45, l: 55 }},
      hovermode: 'x unified',
      xaxis: {{
        type: 'date',
        rangeselector: {{
          buttons: [
            {{ count: 7, label: '7d', step: 'day', stepmode: 'backward' }},
            {{ count: 1, label: '1m', step: 'month', stepmode: 'backward' }},
            {{ count: 3, label: '3m', step: 'month', stepmode: 'backward' }},
            {{ step: 'all', label: 'Todo' }}
          ]
        }},
        gridcolor: '#f1f5f9'
      }},
      yaxis: {{ gridcolor: '#f1f5f9' }},
      legend: {{ orientation: 'h', y: -0.22 }},
      plot_bgcolor: '#ffffff',
      paper_bgcolor: '#ffffff'
    }};

    const CONFIG_PLOT = {{ responsive: true, displaylogo: false }};

    function switchTab(tab, btn) {{
      document.querySelectorAll('.section').forEach(s => s.classList.remove('active'));
      document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
      document.getElementById('sec-' + tab).classList.add('active');
      btn.classList.add('active');
      window.dispatchEvent(new Event('resize'));
    }}

    function ultimoValorValido(fechas, valores) {{
      for (let i = valores.length - 1; i >= 0; i--) {{
        if (valores[i] !== null && valores[i] !== undefined) {{
          return {{ fecha: fechas[i], valor: valores[i] }};
        }}
      }}
      return {{ fecha: '-', valor: 'S/D' }};
    }}

    function plotMultiSerie(divId, dataset, yTitle) {{
      if (!dataset || !dataset.fechas || dataset.fechas.length === 0) return;
      const traces = Object.entries(dataset.series).map(([nombre, vals]) => ({{
        x: dataset.fechas,
        y: vals,
        name: nombre,
        type: 'scatter',
        mode: 'lines+markers',
        marker: {{ size: 4 }},
        line: {{ width: 2 }}
      }}));
      const layout = JSON.parse(JSON.stringify(LAYOUT_BASE));
      layout.yaxis.title = yTitle;
      Plotly.newPlot(divId, traces, layout, CONFIG_PLOT);
    }}

    function initJVRM() {{
      const j = DATA.jvrm;
      const kpiContainer = document.getElementById('jvrm-kpis');
      if (j.caudales && j.caudales.fechas) {{
        const qTot = ultimoValorValido(j.caudales.fechas, j.caudales.series['Q Total (m³/s)']);
        const dot1 = ultimoValorValido(j.dotaciones.fechas, j.dotaciones.series['Dot 1 (l/s/acc)']);
        const turb = ultimoValorValido(j.turbiedad.fechas, j.turbiedad.series['Turbiedad (UNT)']);
        const nieveYeso = j.nieve.series ? ultimoValorValido(j.nieve.fechas, j.nieve.series['Embalse El Yeso']) : {{valor: 'S/D', fecha: '-'}};

        kpiContainer.innerHTML = `
          <div class="kpi"><div class="kpi-label">Caudal Total JVRM</div><div class="kpi-val">${{qTot.valor}} m³/s</div><div class="kpi-sub">${{qTot.fecha}}</div></div>
          <div class="kpi"><div class="kpi-label">Dotación 1ª Sección</div><div class="kpi-val">${{dot1.valor}} l/s/acc</div><div class="kpi-sub">${{dot1.fecha}}</div></div>
          <div class="kpi"><div class="kpi-label">Turbiedad</div><div class="kpi-val">${{turb.valor}} UNT</div><div class="kpi-sub">${{turb.fecha}}</div></div>
          <div class="kpi"><div class="kpi-label">Nieve Embalse El Yeso</div><div class="kpi-val">${{nieveYeso.valor}} cm</div><div class="kpi-sub">${{nieveYeso.fecha}}</div></div>
        `;
      }}
      plotMultiSerie('plot-jvrm-caudales', j.caudales, 'Caudal (m³/s)');
      plotMultiSerie('plot-jvrm-dotaciones', j.dotaciones, 'Dotación (l/s/acc)');
      plotMultiSerie('plot-jvrm-turbiedad', j.turbiedad, 'Turbiedad (UNT)');
      plotMultiSerie('plot-jvrm-nieve', j.nieve, 'Altura (cm)');
      plotMultiSerie('plot-jvrm-lluvia', j.lluvia, 'Precipitación (mm)');
      plotMultiSerie('plot-jvrm-lluvia-acum', j.lluvia_acum, 'Acumulado (mm)');
    }}

    function renderGridSingleSerie(dataObj, filtro, gridId, colorLinea) {{
      const grid = document.getElementById(gridId);
      grid.innerHTML = '';
      const keys = Object.keys(dataObj).filter(k => filtro === 'ALL' || k === filtro);

      keys.forEach((nombre, idx) => {{
        const item = dataObj[nombre];
        const ult = ultimoValorValido(item.fechas, item.valores);
        const plotId = `${{gridId}}-chart-${{idx}}`;

        const card = document.createElement('div');
        card.className = 'card';
        card.innerHTML = `
          <div class="card-header">
            <span class="card-title">${{nombre}}</span>
            <span class="card-badge">${{ult.valor}} ${{item.unidad}} (${{ult.fecha}})</span>
          </div>
          <div id="${{plotId}}" class="plot-box"></div>
        `;
        grid.appendChild(card);

        const layout = JSON.parse(JSON.stringify(LAYOUT_BASE));
        layout.yaxis.title = item.unidad;
        layout.showlegend = false;

        Plotly.newPlot(plotId, [{{
          x: item.fechas,
          y: item.valores,
          name: nombre,
          type: 'scatter',
          mode: 'lines+markers',
          marker: {{ size: 4, color: colorLinea }},
          line: {{ width: 2, color: colorLinea }}
        }}], layout, CONFIG_PLOT);
      }});
    }}

    function initSelectors() {{
      const selScm = document.getElementById('filter-scm');
      Object.keys(DATA.scm).forEach(c => {{
        const opt = document.createElement('option');
        opt.value = c; opt.textContent = c;
        selScm.appendChild(opt);
      }});

      const selPirque = document.getElementById('filter-pirque');
      Object.keys(DATA.pirque).forEach(e => {{
        const opt = document.createElement('option');
        opt.value = e; opt.textContent = e;
        selPirque.appendChild(opt);
      }});

      const selAcm = document.getElementById('filter-acm');
      Object.keys(DATA.acm).forEach(c => {{
        const opt = document.createElement('option');
        opt.value = c; opt.textContent = c;
        selAcm.appendChild(opt);
      }});
    }}

    function renderSCM() {{
      renderGridSingleSerie(DATA.scm, document.getElementById('filter-scm').value, 'grid-scm', '#0284c7');
    }}

    function renderPirque() {{
      renderGridSingleSerie(DATA.pirque, document.getElementById('filter-pirque').value, 'grid-pirque', '#0d9488');
    }}

    function renderACM() {{
      renderGridSingleSerie(DATA.acm, document.getElementById('filter-acm').value, 'grid-acm', '#2563eb');
    }}

    initJVRM();
    initSelectors();
    renderSCM();
    renderPirque();
    renderACM();
  </script>
</body>
</html>
"""
    with open("docs/index.html", "w", encoding="utf-8") as f:
        f.write(html)
    print("✅ [Canales-RM] Portal web generado exitosamente en 'docs/index.html'.")

if __name__ == "__main__":
    generar_html()

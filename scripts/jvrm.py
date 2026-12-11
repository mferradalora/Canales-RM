import os
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import pandas as pd

os.makedirs("data", exist_ok=True)

ARCHIVOS = {
    'caudales': 'data/caudales_jvrm.csv',
    'lluvia': 'data/lluvia_jvrm.csv',
    'nieve': 'data/nieve_jvrm.csv'
}

MESES_ES = {
    'ene': '01', 'feb': '02', 'mar': '03', 'abr': '04',
    'may': '05', 'jun': '06', 'jul': '07', 'ago': '08',
    'sep': '09', 'oct': '10', 'nov': '11', 'dic': '12'
}

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'application/json, text/javascript, */*; q=0.01',
    'X-Requested-With': 'XMLHttpRequest',
    'Referer': 'https://jvriomaipo.cl/'
}

def crear_sesion():
    session = requests.Session()
    retry = Retry(
        total=3,
        backoff_factor=3,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    session.headers.update(HEADERS)
    return session

SESION = crear_sesion()

def normalizar_fecha(fecha_str):
    if not fecha_str or not isinstance(fecha_str, str):
        return fecha_str
    try:
        fecha_str = fecha_str.replace('\\', '').strip()
        partes = fecha_str.split(' ')
        fecha_partes = partes[0].split('/')
        dia = fecha_partes[0].zfill(2)
        mes_raw = fecha_partes[1].lower()
        mes = mes_raw.zfill(2) if mes_raw.isdigit() else MESES_ES.get(mes_raw[:3], '01')
        anio = f"20{fecha_partes[2]}" if len(fecha_partes[2]) == 2 else fecha_partes[2]

        if len(partes) > 1:
            hora_partes = partes[1].split(':')
            hora = hora_partes[0].zfill(2)
            minuto = hora_partes[1].zfill(2) if len(hora_partes) > 1 else '00'
        else:
            hora, minuto = "08", "00"

        return f"{anio}-{mes}-{dia} {hora}:{minuto}:00"
    except Exception:
        return fecha_str

def guardar_dataframe(df_nuevos, archivo_csv):
    if df_nuevos.empty:
        return
    if os.path.exists(archivo_csv):
        df_existente = pd.read_csv(archivo_csv)
        if "Fecha_Texto" in df_existente.columns:
            df_existente = df_existente.drop(columns=["Fecha_Texto"])
        df_final = pd.concat([df_existente, df_nuevos], ignore_index=True)
        df_final = df_final.drop_duplicates(subset=["Fecha_Hora"], keep="last")
    else:
        df_final = df_nuevos

    df_final = df_final.sort_values(by="Fecha_Hora").reset_index(drop=True)
    df_final.to_csv(archivo_csv, index=False, encoding="utf-8")
    print(f"✅ [Canales-RM | JVRM] Guardado '{archivo_csv}': {len(df_final)} registros.")

def extraer_caudales():
    url = f"https://jvriomaipo.cl/?json=1&t={int(time.time() * 1000)}"
    try:
        r = SESION.get(url, timeout=30)
        r.raise_for_status()
        data = r.json()
        if not data.get("exito") or "datos" not in data:
            print("⚠️ API Caudales JVRM sin datos válidos.")
            return
        registros = [{
            "Fecha_Hora": normalizar_fecha(e.get("fecha", "")),
            "Q_Tot_m3s": e.get("valor_AC", "-"),
            "Q_SinReg_m3s": e.get("valor_AA", "-"),
            "Dot_SinReg_ls_acc": e.get("valor_AB", "-"),
            "Q_Rep1_m3s": e.get("valor_AE", "-"),
            "Dot1_ls_acc": e.get("valor_AF", "-"),
            "Q_Rep2_m3s": e.get("valor_AG", "-"),
            "Dot2_ls_acc": e.get("valor_AH", "-"),
            "Aporte_Total_m3s": e.get("valor_AD", "-"),
            "Turbiedad_UNT": e.get("valor_GD", "-")
        } for e in data["datos"]]
        guardar_dataframe(pd.DataFrame(registros), ARCHIVOS['caudales'])
    except Exception as e:
        print(f"❌ Error Caudales JVRM: {e}")

def extraer_lluvia():
    url = f"https://jvriomaipo.cl/caudal-del-maipo/?json=1&type=lluvia&t={int(time.time() * 1000)}"
    try:
        r = SESION.get(url, timeout=30)
        r.raise_for_status()
        data = r.json()
        if not data.get("exito") or "datos" not in data:
            print("⚠️ API Lluvia JVRM sin datos válidos.")
            return
        registros = [{
            "Fecha_Hora": normalizar_fecha(e.get("fecha", "")),
            "La_Obra_JVRM_mm": e.get("valor_C", "-"),
            "La_Obra_EMOS_DGA_mm": e.get("valor_D", "-"),
            "BT_San_Carlos_SCM_mm": e.get("valor_E", "-"),
            "BT_El_Clarillo_mm": e.get("valor_F", "-"),
            "BT_Los_Morros_mm": e.get("valor_G", "-"),
            "Isla_Lonquen_mm": e.get("valor_H", "-"),
            "Qta_Normal_mm": e.get("valor_I", "-"),
            "Embalse_EEY_mm": e.get("valor_J", "-")
        } for e in data["datos"]]
        guardar_dataframe(pd.DataFrame(registros), ARCHIVOS['lluvia'])
    except Exception as e:
        print(f"❌ Error Lluvia JVRM: {e}")

def extraer_nieve():
    url = f"https://jvriomaipo.cl/caudal-del-maipo/?json=1&type=nieve&t={int(time.time() * 1000)}"
    try:
        r = SESION.get(url, timeout=30)
        r.raise_for_status()
        data = r.json()
        if not data.get("exito") or "datos" not in data:
            print("⚠️ API Nieve JVRM sin datos válidos.")
            return
        registros = [{
            "Fecha_Hora": normalizar_fecha(e.get("fecha", "")),
            "Embalse_El_Yeso_cm": e.get("valor_C", "-"),
            "Volcan_Maipo_cm": e.get("valor_D", "-")
        } for e in data["datos"]]
        guardar_dataframe(pd.DataFrame(registros), ARCHIVOS['nieve'])
    except Exception as e:
        print(f"❌ Error Nieve JVRM: {e}")

if __name__ == "__main__":
    extraer_caudales()
    time.sleep(3)
    extraer_lluvia()
    time.sleep(3)
    extraer_nieve()

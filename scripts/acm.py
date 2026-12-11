import os
import sys
import requests
import pandas as pd
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

os.makedirs("data", exist_ok=True)

ARCHIVO_CSV = "data/caudales_acm.csv"
URL_API = "https://amaruserver.captahydro.com/graphql"
ORG_ID = 31  # Asociación Canales de Maipo

HEADERS = {
    "accept": "*/*",
    "accept-language": "es-ES,es;q=0.9",
    "content-type": "application/json",
    "origin": "https://amaru2.captahydro.com",
    "referer": "https://amaru2.captahydro.com/",
    "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
}

QUERY_ACM = """
query PublicOrganization($input: PublicOrganizationInput!) {
  publicOrganization(input: $input) {
    id
    name
    devices {
      nodes {
        id
        name
        telemetry {
          flow {
            data
            decimals
            unit
          }
          level {
            data
            decimals
            unit
          }
        }
      }
      pageInfo {
        count
        limit
        offset
        pageNumber
        totalCount
      }
    }
  }
}
"""

def consultar_api():
    payload = {
        "query": QUERY_ACM,
        "variables": {"input": {"id": ORG_ID}}
    }
    try:
        r = requests.post(URL_API, json=payload, headers=HEADERS, timeout=25)
        if r.status_code == 200:
            data = r.json()
            if "errors" in data:
                print(f"❌ Error GraphQL ACM: {data['errors']}")
                return None
            return (data.get("data") or {}).get("publicOrganization")
        else:
            print(f"❌ Error HTTP {r.status_code} en API ACM")
    except Exception as e:
        print(f"❌ Error de conexión ACM: {e}")
    return None

def extraer_y_guardar():
    ahora_chile = datetime.now(ZoneInfo("America/Santiago"))
    fecha_captura = ahora_chile.strftime("%Y-%m-%d")
    hora_captura = ahora_chile.strftime("%H:%M:%S")

    org_data = consultar_api()
    if not org_data:
        sys.exit(1)

    nodos = (org_data.get("devices") or {}).get("nodes") or []
    if not nodos:
        print("⚠️ No se encontraron dispositivos en Asociación Canales de Maipo.")
        return

    registros = []
    tz_chile = ZoneInfo("America/Santiago")

    for dev in nodos:
        dev_id = str(dev.get("id", ""))
        dev_name = str(dev.get("name", "Canal Tronco")).strip()
        telemetry = dev.get("telemetry") or {}

        flow_list = (telemetry.get("flow") or {}).get("data") or []
        level_list = (telemetry.get("level") or {}).get("data") or []

        niveles_por_ts = {int(ts): val for ts, val in level_list if len([ts, val]) == 2}

        for item in flow_list:
            if len(item) < 2:
                continue
            ts_ms, caudal_ls = int(item[0]), item[1]
            nivel_cm = niveles_por_ts.get(ts_ms, None)

            dt_utc = datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc)
            dt_chile = dt_utc.astimezone(tz_chile)
            fecha_hora_iso = dt_chile.strftime("%Y-%m-%d %H:%M:%S")

            registros.append({
                "Fecha_Captura": fecha_captura,
                "Hora_Captura": hora_captura,
                "ID_Canal": dev_id,
                "Nombre_Canal": dev_name,
                "Fecha_Hora": fecha_hora_iso,
                "Caudal_ls": round(float(caudal_ls), 2) if caudal_ls is not None else None,
                "Caudal_m3s": round(float(caudal_ls) / 1000.0, 4) if caudal_ls is not None else None,
                "Nivel_cm": round(float(nivel_cm), 2) if nivel_cm is not None else None
            })

    if not registros:
        print("⚠️ No se procesaron registros telemétricos para ACM.")
        return

    df_nuevos = pd.DataFrame(registros)

    if os.path.exists(ARCHIVO_CSV):
        df_existente = pd.read_csv(ARCHIVO_CSV)
        df_final = pd.concat([df_existente, df_nuevos], ignore_index=True)
        df_final = df_final.drop_duplicates(subset=["ID_Canal", "Fecha_Hora"], keep="last")
    else:
        df_final = df_nuevos

    df_final = df_final.sort_values(by=["ID_Canal", "Fecha_Hora"]).reset_index(drop=True)
    df_final.to_csv(ARCHIVO_CSV, index=False, encoding="utf-8")
    print(f"✅ [Canales-RM | ACM] Guardado '{ARCHIVO_CSV}': {len(df_final)} registros.")

if __name__ == "__main__":
    extraer_y_guardar()

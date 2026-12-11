import os
import sys
import requests
import pandas as pd

os.makedirs("data", exist_ok=True)
ARCHIVO_CSV = "data/caudales_acm.csv"
URL = "https://amaruserver.captahydro.com/graphql"

GRAPHQL_QUERY = """
query GetPublicOrganization($input: PublicOrganizationInput!, $pagination: PaginationInput) {
  publicOrganization(input: $input) {
    id
    name
    devices(pagination: $pagination) {
      nodes {
        name
        id
        telemetry {
          flow { data decimals unit __typename }
          level { data decimals unit __typename }
          __typename
        }
        __typename
      }
      __typename
    }
    __typename
  }
}
"""

def consultar_y_guardar():
    payload = {
        "operationName": "GetPublicOrganization",
        "query": GRAPHQL_QUERY,
        "variables": {
            "input": {"id": 31},  # Asociación Canales de Maipo
            "pagination": {"limit": 50, "offset": 0}
        }
    }

    try:
        response = requests.post(URL, json=payload, headers={"Content-Type": "application/json"}, timeout=20)
        response.raise_for_status()
        data = response.json()
        if "errors" in data:
            print(f"❌ Error GraphQL ACM: {data['errors']}")
            sys.exit(1)
        nodos = data['data']['publicOrganization']['devices']['nodes']
    except Exception as e:
        print(f"❌ Error ACM: {e}")
        sys.exit(1)

    registros_totales = []
    for nodo in nodos:
        nombre_estacion = nodo.get('name', 'Canal Tronco')
        telemetry = nodo.get('telemetry') or {}
        flow = telemetry.get('flow')

        if flow and flow.get('data'):
            unidad = flow.get('unit', 'L/s')
            for punto in flow.get('data'):
                if isinstance(punto, list) and len(punto) >= 2:
                    registros_totales.append({
                        'Estacion': nombre_estacion,
                        'Timestamp': punto[0],
                        'Caudal': punto[1],
                        'Unidad': unidad
                    })
                elif isinstance(punto, dict):
                    registros_totales.append({
                        'Estacion': nombre_estacion,
                        'Timestamp': punto.get('x'),
                        'Caudal': punto.get('y'),
                        'Unidad': unidad
                    })

    if not registros_totales:
        print("⚠️ No se encontraron registros válidos para ACM.")
        return

    df_nuevo = pd.DataFrame(registros_totales)
    df_nuevo['Fecha'] = pd.to_datetime(df_nuevo['Timestamp'], unit='ms')
    df_nuevo = df_nuevo[['Estacion', 'Fecha', 'Caudal', 'Unidad', 'Timestamp']]

    if os.path.exists(ARCHIVO_CSV):
        df_existente = pd.read_csv(ARCHIVO_CSV)
        if 'Fecha' in df_existente.columns:
            df_existente['Fecha'] = pd.to_datetime(df_existente['Fecha'])
        df_final = pd.concat([df_existente, df_nuevo], ignore_index=True)
        df_final = df_final.drop_duplicates(subset=['Estacion', 'Timestamp'], keep='last')
    else:
        df_final = df_nuevo

    df_final = df_final.sort_values(by=['Estacion', 'Fecha']).reset_index(drop=True)
    df_final.to_csv(ARCHIVO_CSV, index=False, encoding='utf-8')
    print(f"✅ [Canales-RM | ACM] Guardado '{ARCHIVO_CSV}': {len(df_final)} registros.")

if __name__ == "__main__":
    consultar_y_guardar()

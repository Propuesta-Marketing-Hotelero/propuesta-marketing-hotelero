"""5.1. Segmentación de clientes de la cadena hotelera.

Guarda este archivo en la raíz del repositorio, junto a la carpeta data.
Ejecuta: python3 segmentacion_clientes.py

Cada fila de entrada es una reserva. Cada fila del resultado es un cliente.
"""

from pathlib import Path
import json

import matplotlib
matplotlib.use("Agg")  # Guarda gráficos sin abrir ventanas.
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import sklearn
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import silhouette_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


# 1. CONFIGURACIÓN: las rutas funcionan aunque ejecutes desde otra carpeta.
RAIZ = Path(__file__).resolve().parent
RUTA_CSV = RAIZ / "data" / "base_datos_marketing_hotelero_30000_actualizada.csv"
SALIDA = RAIZ / "resultados" / "segmentacion"
FECHA_CORTE = "2026-09-30"  # Incluye todo este día. No depende de la fecha actual.
SEMILLA = 42
K_MAXIMO = 8
N_SEGMENTOS = None  # None elige por silueta. Puedes fijar un k evaluado, p. ej. 4.
MUESTRA_SILUETA = 2000  # Para evaluar; KMeans se entrena con TODOS los clientes elegibles.

SERVICIOS = [
    "servicio_spa", "servicio_restaurante", "servicio_excursiones",
    "servicio_aparcamiento", "servicio_infantil", "servicio_gimnasio",
]
NUMERICAS = [
    "num_reservas", "gasto_medio_estancia", "noches_media",
    "tamano_grupo_medio", "proporcion_digital", *SERVICIOS,
]
CATEGORICAS = ["nacionalidad", "nivel_fidelizacion_corte"]
LOGARITMICAS = ["num_reservas", "gasto_medio_estancia"]


def moda(serie):
    """Categoría más frecuente; en empate, primera por orden alfabético."""
    valores = serie.mode()
    return valores.iloc[0] if len(valores) else "Sin datos"


# 2. CARGA Y COMPROBACIONES BÁSICAS.
def cargar_reservas(ruta, fecha_corte):
    datos = pd.read_csv(ruta, encoding="utf-8-sig")
    necesarias = {
        "id_reserva", "id_cliente", "nombre_apellidos", "email_ficticio",
        "fecha_reserva", "fecha_llegada", "fecha_salida", "estado_reserva",
        "nacionalidad", "nivel_fidelizacion", "tipo_viaje", "hotel",
        "tipo_canal", "noches", "tamano_grupo", "importe_total",
        "dias_antes_cancelacion", *SERVICIOS,
    }
    faltan = necesarias - set(datos.columns)
    if faltan:
        raise ValueError(f"Faltan columnas: {sorted(faltan)}")

    filas_originales = len(datos)
    datos = datos.drop_duplicates().copy()  # Solo duplicados completamente iguales.
    if datos[["id_cliente", "id_reserva"]].isna().any().any():
        raise ValueError("Hay reservas sin identificador de cliente o reserva.")
    if datos["id_reserva"].duplicated().any():
        raise ValueError("Hay un mismo id_reserva con información contradictoria.")

    for columna in ["fecha_reserva", "fecha_llegada", "fecha_salida"]:
        datos[columna] = pd.to_datetime(datos[columna], errors="raise").dt.normalize()
        if datos[columna].isna().any():
            raise ValueError(f"Hay fechas vacías en {columna}.")
    if (datos["fecha_reserva"] > datos["fecha_llegada"]).any():
        raise ValueError("Hay reservas realizadas después de la llegada.")
    if (datos["fecha_salida"] <= datos["fecha_llegada"]).any():
        raise ValueError("Hay salidas anteriores o iguales a la llegada.")

    for columna in ["noches", "tamano_grupo", "importe_total", "dias_antes_cancelacion", *SERVICIOS]:
        datos[columna] = pd.to_numeric(datos[columna], errors="raise")
    for columna in ["noches", "tamano_grupo", "importe_total", *SERVICIOS]:
        if (datos[columna].dropna() < 0).any():
            raise ValueError(f"Hay valores negativos en {columna}.")
    for columna in SERVICIOS:
        if not datos[columna].dropna().isin([0, 1]).all():
            raise ValueError(f"{columna} debe contener 0, 1 o un valor ausente.")
    if not datos["tipo_canal"].isin(["Digital", "Tradicional"]).all():
        raise ValueError("Hay canales vacíos o diferentes de Digital y Tradicional.")
    if not datos["estado_reserva"].isin(["Completada", "Cancelada", "No-show"]).all():
        raise ValueError("Revisa los valores de estado_reserva.")

    # Nacionalidad e identidad deben ser estables en las reservas de un cliente.
    estables = ["nombre_apellidos", "email_ficticio", "nacionalidad"]
    if (datos.groupby("id_cliente")[estables].nunique() > 1).any().any():
        raise ValueError("Hay identidades o nacionalidades contradictorias por cliente.")

    canceladas = datos["estado_reserva"].eq("Cancelada")
    if datos.loc[canceladas, "dias_antes_cancelacion"].isna().any():
        raise ValueError("Falta la antelación de alguna cancelación.")
    datos["fecha_cancelacion"] = datos["fecha_llegada"] - pd.to_timedelta(
        datos["dias_antes_cancelacion"], unit="D"
    )
    if (datos.loc[canceladas, "fecha_cancelacion"] < datos.loc[canceladas, "fecha_reserva"]).any():
        raise ValueError("Hay cancelaciones anteriores a la reserva.")

    # Conservamos solo reservas que ya existían al llegar a la fecha de corte.
    conocidas = datos.loc[datos["fecha_reserva"] <= fecha_corte].copy()
    conocidas["completada_al_corte"] = (
        conocidas["estado_reserva"].eq("Completada")
        & conocidas["fecha_salida"].le(fecha_corte)
    )
    conocidas["cancelada_al_corte"] = (
        conocidas["estado_reserva"].eq("Cancelada")
        & conocidas["fecha_cancelacion"].le(fecha_corte)
    )
    conocidas["no_show_al_corte"] = (
        conocidas["estado_reserva"].eq("No-show")
        & conocidas["fecha_llegada"].le(fecha_corte)
    )
    conocidas["es_digital"] = conocidas["tipo_canal"].eq("Digital").astype(int)
    if conocidas.empty:
        raise ValueError("No hay reservas conocidas en la fecha de corte.")

    revision = {
        "filas_originales": filas_originales,
        "duplicados_exactos_eliminados": filas_originales - len(datos),
        "reservas_conocidas_al_corte": len(conocidas),
        "reservas_posteriores_excluidas": len(datos) - len(conocidas),
        "estancias_completadas_al_corte": int(conocidas["completada_al_corte"].sum()),
        "marcadas_completadas_con_salida_posterior": int((
            conocidas["estado_reserva"].eq("Completada")
            & conocidas["fecha_salida"].gt(fecha_corte)
        ).sum()),
    }
    return conocidas, revision


# 3. TRANSFORMAR LAS RESERVAS EN UNA FILA POR CLIENTE.
def crear_perfiles(reservas, fecha_corte):
    clientes = reservas.groupby("id_cliente").agg(
        nombre_apellidos=("nombre_apellidos", "first"),
        email_ficticio=("email_ficticio", "first"),
        nacionalidad=("nacionalidad", "first"),
        num_reservas=("id_reserva", "nunique"),
        num_cancelaciones=("cancelada_al_corte", "sum"),
        num_no_show=("no_show_al_corte", "sum"),
        proporcion_digital=("es_digital", "mean"),
    )
    completadas = reservas.loc[reservas["completada_al_corte"]].copy()
    consumo = completadas.groupby("id_cliente").agg(
        num_estancias=("id_reserva", "nunique"),
        gasto_total_estancias=("importe_total", lambda s: s.sum(min_count=1)),
        gasto_medio_estancia=("importe_total", "mean"),
        noches_media=("noches", "mean"),
        tamano_grupo_medio=("tamano_grupo", "mean"),
        tipo_viaje_habitual=("tipo_viaje", moda),
        hotel_habitual=("hotel", moda),
        ultima_salida=("fecha_salida", "max"),
    )
    # La media de una variable 0/1 es la proporción de estancias con ese servicio.
    servicios = completadas.groupby("id_cliente")[SERVICIOS].mean()
    clientes = clientes.join(consumo).join(servicios)
    clientes["num_estancias"] = clientes["num_estancias"].fillna(0).astype(int)
    sin_estancia = clientes["num_estancias"].eq(0)
    clientes.loc[sin_estancia, "gasto_total_estancias"] = 0
    clientes[["tipo_viaje_habitual", "hotel_habitual"]] = clientes[
        ["tipo_viaje_habitual", "hotel_habitual"]
    ].fillna("Sin estancia")
    clientes["tasa_cancelacion"] = clientes["num_cancelaciones"] / clientes["num_reservas"]
    clientes["reservas_pendientes_al_corte"] = (
        clientes["num_reservas"] - clientes["num_estancias"]
        - clientes["num_cancelaciones"] - clientes["num_no_show"]
    )
    clientes["nivel_fidelizacion_corte"] = pd.cut(
        clientes["num_estancias"], bins=[-1, 0, 2, 5, np.inf],
        labels=["Nuevo", "Silver", "Gold", "Platinum"],
    ).astype(str)
    clientes["fecha_corte"] = fecha_corte.strftime("%Y-%m-%d")
    # Los promedios sin estancia permanecen vacíos: no equivalen a consumo cero.
    return clientes


# 4. PREPARACIÓN DE LAS VARIABLES Y KMEANS.
def segmentar(clientes):
    elegibles = clientes.loc[clientes["num_estancias"] > 0].copy()
    if len(elegibles) < 3:
        raise ValueError("Se necesitan al menos tres clientes con estancias completadas.")
    entrada = elegibles[NUMERICAS + CATEGORICAS].copy()
    # Reduce la influencia de cantidades muy grandes sin borrar esos clientes.
    entrada[LOGARITMICAS] = np.log1p(entrada[LOGARITMICAS])
    entrada[CATEGORICAS] = entrada[CATEGORICAS].fillna("Sin datos")
    if entrada[NUMERICAS].isna().all().any():
        raise ValueError("Una variable numérica no tiene ningún dato para el clustering.")

    preparacion = ColumnTransformer([
        ("numericas", Pipeline([
            ("imputar", SimpleImputer(strategy="median")),
            ("escalar", StandardScaler()),
        ]), NUMERICAS),
        ("categoricas", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAS),
    ])
    X = preparacion.fit_transform(entrada)
    # No estandarizamos las columnas one-hot: un país poco frecuente no adquiere
    # un peso enorme por tener poca varianza. Todas las categorías se conservan.
    max_k = min(K_MAXIMO, len(elegibles) - 1, len(np.unique(X, axis=0)))
    if max_k < 2:
        raise ValueError("Los perfiles disponibles no permiten formar dos grupos distintos.")
    modelos, evaluacion = {}, []
    for k in range(2, max_k + 1):
        modelo = KMeans(n_clusters=k, random_state=SEMILLA, n_init=20)
        etiquetas = modelo.fit_predict(X)
        silueta = silhouette_score(
            X, etiquetas, sample_size=min(MUESTRA_SILUETA, len(X)), random_state=SEMILLA
        )
        tamanos = np.bincount(etiquetas, minlength=k)
        evaluacion.append({
            "k": k, "silueta": silueta, "inercia": modelo.inertia_,
            "clientes_grupo_menor": int(tamanos.min()),
        })
        modelos[k] = modelo
        print(f"k={k}: silueta={silueta:.4f}, grupo menor={tamanos.min()} clientes")

    metricas = pd.DataFrame(evaluacion)
    mejor_k = int(metricas.loc[metricas["silueta"].idxmax(), "k"])
    k_elegido = mejor_k if N_SEGMENTOS is None else N_SEGMENTOS
    if k_elegido not in modelos:
        raise ValueError(f"N_SEGMENTOS debe estar entre 2 y {max_k}, o ser None.")
    metricas["seleccionado"] = metricas["k"].eq(k_elegido)

    # El 0 es un grupo operativo; no es un cluster entrenado con consumo inventado.
    resultado = clientes.copy()
    resultado["segmento"] = 0
    resultado.loc[elegibles.index, "segmento"] = modelos[k_elegido].labels_ + 1
    resultado["nombre_segmento"] = "Segmento " + resultado["segmento"].astype(str)
    resultado.loc[resultado["segmento"].eq(0), "nombre_segmento"] = "Sin estancia completada"
    detalles = {
        "k_mejor_silueta": mejor_k,
        "k_elegido": int(k_elegido),
        "silueta_elegida": float(metricas.loc[metricas["seleccionado"], "silueta"].iloc[0]),
        "clientes_evaluacion_silueta": min(MUESTRA_SILUETA, len(X)),
        "valores_numericos_imputados": int(entrada[NUMERICAS].isna().sum().sum()),
        "variables_numericas": NUMERICAS,
        "variables_categoricas": CATEGORICAS,
        "transformacion_log1p": LOGARITMICAS,
        "semilla": SEMILLA,
        "n_init": 20,
    }
    return resultado, metricas, detalles


# 5. RESUMIR LOS GRUPOS EN SUS UNIDADES ORIGINALES.
def resumir_segmentos(clientes):
    medias = [*NUMERICAS, "num_estancias", "gasto_total_estancias", "tasa_cancelacion"]
    resumen = clientes.groupby("segmento")[medias].mean()
    resumen.insert(0, "clientes", clientes.groupby("segmento").size())
    resumen.insert(1, "porcentaje_clientes", resumen["clientes"] / len(clientes) * 100)
    for columna in ["nombre_segmento", "tipo_viaje_habitual", "nacionalidad", "nivel_fidelizacion_corte"]:
        resumen[columna] = clientes.groupby("segmento")[columna].agg(moda)
    # Ayuda a interpretar la moda: que gane 'Pareja' no significa que todo el grupo lo sea.
    resumen["porcentaje_tipo_viaje_habitual"] = clientes.groupby("segmento")[
        "tipo_viaje_habitual"
    ].agg(lambda s: s.eq(moda(s)).mean() * 100)
    return resumen


# 6. GRÁFICOS PARA REVISAR K Y EXPLICAR LOS RESULTADOS.
def guardar_graficos(metricas, resumen, carpeta):
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, ejes = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
    k = int(metricas.loc[metricas["seleccionado"], "k"].iloc[0])
    for eje, campo, titulo in zip(ejes, ["inercia", "silueta"], ["Método del codo", "Silueta (muestra de clientes)"]):
        eje.plot(metricas["k"], metricas[campo], "o-", color="#087F8C")
        eje.axvline(k, linestyle="--", color="#D97925", label=f"k elegido = {k}")
        eje.set(xlabel="Número de segmentos", ylabel=campo.capitalize(), title=titulo)
        eje.set_xticks(metricas["k"])
        eje.legend()
    fig.savefig(carpeta / "evaluacion_k.png", dpi=170)
    plt.close(fig)

    fig, ejes = plt.subplots(1, 2, figsize=(11, 4.6), constrained_layout=True)
    etiquetas = ["Sin estancia" if s == 0 else f"Segmento {s}" for s in resumen.index]
    colores = ["#A0A8B0" if s == 0 else "#087F8C" for s in resumen.index]
    barras = ejes[0].bar(etiquetas, resumen["clientes"], color=colores)
    ejes[0].bar_label(barras, padding=3, fmt="%.0f")
    ejes[0].set(title="Clientes por grupo", ylabel="Número de clientes")
    ejes[0].margins(y=0.16)
    con_estancia = resumen.loc[resumen.index > 0]
    ejes[1].bar([f"Segmento {s}" for s in con_estancia.index], con_estancia["gasto_medio_estancia"], color="#D97925")
    ejes[1].set(title="Gasto medio por estancia de cada cliente", ylabel="Euros (media de clientes)")
    for eje in ejes:
        eje.tick_params(axis="x", rotation=35)
    fig.savefig(carpeta / "segmentos.png", dpi=170)
    plt.close(fig)


def main():
    fecha_corte = pd.Timestamp(FECHA_CORTE).normalize()
    reservas, revision = cargar_reservas(RUTA_CSV, fecha_corte)
    clientes = crear_perfiles(reservas, fecha_corte)
    clientes, metricas, detalles = segmentar(clientes)
    resumen = resumir_segmentos(clientes)

    SALIDA.mkdir(parents=True, exist_ok=True)
    clientes.reset_index().to_csv(SALIDA / "clientes_segmentados.csv", index=False, encoding="utf-8-sig")
    resumen.reset_index().round(4).to_csv(SALIDA / "resumen_segmentos.csv", index=False, encoding="utf-8-sig")
    metricas.to_csv(SALIDA / "evaluacion_k.csv", index=False, encoding="utf-8-sig")
    guardar_graficos(metricas, resumen, SALIDA)
    informe = {
        "archivo_entrada": RUTA_CSV.name,
        "fecha_corte": FECHA_CORTE,
        **revision,
        "clientes_totales": len(clientes),
        "clientes_con_cluster": int(clientes["segmento"].gt(0).sum()),
        "clientes_sin_estancia_completada": int(clientes["segmento"].eq(0).sum()),
        **detalles,
        "versiones": {"pandas": pd.__version__, "numpy": np.__version__, "scikit_learn": sklearn.__version__},
        "nota": "Segmentación descriptiva al corte, sobre datos sintéticos. Los IDs de cluster no son categorías comerciales ni etiquetas históricas.",
    }
    (SALIDA / "informe_ejecucion.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\nFecha de corte: {FECHA_CORTE}")
    print(f"Clientes: {len(clientes)}; con cluster: {informe['clientes_con_cluster']}; sin estancia: {informe['clientes_sin_estancia_completada']}")
    print(f"Segmentos elegidos: {detalles['k_elegido']}; silueta: {detalles['silueta_elegida']:.4f}")
    if detalles["silueta_elegida"] < 0.25:
        print("La silueta es baja: los perfiles se solapan. Interpreta los grupos como una exploración.")
    print(resumen[["clientes", "num_estancias", "gasto_medio_estancia", "noches_media", "tamano_grupo_medio", "tipo_viaje_habitual"]].round(2).to_string())
    print(f"\nResultados guardados en: {SALIDA}")


if __name__ == "__main__":
    main()

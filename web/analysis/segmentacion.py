"""Segmentación retrospectiva por cliente y actualización de sus resultados en la web."""
from pathlib import Path
import json
import hashlib
import sys
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score, davies_bouldin_score, adjusted_rand_score
from sklearn.preprocessing import StandardScaler

SERVICIOS = ['servicio_spa', 'servicio_restaurante', 'servicio_excursiones', 'servicio_aparcamiento', 'servicio_infantil', 'servicio_gimnasio']
NOMBRES = ['Spa', 'Restaurante', 'Excursiones', 'Aparcamiento', 'Actividades infantiles', 'Gimnasio']
VARIABLES = ['frecuencia', 'gasto_medio', 'recencia', 'noches', 'grupo', 'ninos', 'digital'] + SERVICIOS
ETIQUETAS = dict(zip(VARIABLES, ['Frecuencia de estancias', 'Importe por estancia', 'Tiempo sin regresar', 'Duración de estancia', 'Tamaño del grupo', 'Viajes con niños', 'Uso de canales digitales'] + NOMBRES))


def segmentar(datos):
    requeridas = ['id_cliente', 'id_reserva', 'estado_reserva', 'fecha_llegada', 'fecha_salida', 'fecha_reserva', 'importe_total', 'noches', 'tamano_grupo', 'ninos', 'tipo_canal'] + SERVICIOS
    faltan = sorted(set(requeridas) - set(datos.columns))
    if faltan:
        raise ValueError('Faltan columnas: ' + ', '.join(faltan))
    df = datos.copy()
    if df.id_reserva.isna().any() or df.id_reserva.duplicated().any():
        raise ValueError('Cada reserva debe tener un identificador único y no vacío.')
    for col in ['fecha_llegada', 'fecha_salida', 'fecha_reserva']:
        df[col] = pd.to_datetime(df[col], errors='raise')
    c = df[df.estado_reserva.eq('Completada')].copy()
    if c.empty or c[requeridas].isna().any().any():
        raise ValueError('Se necesitan estancias completadas con las variables de segmentación informadas.')
    if c.id_cliente.nunique() < 3:
        raise ValueError('Se necesitan al menos tres clientes con estancias completadas.')
    numericas = ['importe_total', 'noches', 'tamano_grupo', 'ninos'] + SERVICIOS
    for col in numericas:
        c[col] = pd.to_numeric(c[col], errors='raise')
        if not np.isfinite(c[col]).all() or c[col].lt(0).any():
            raise ValueError('Valor inválido en ' + col)
    if not c[SERVICIOS].isin([0, 1]).all().all():
        raise ValueError('Las variables de servicios deben ser 0 o 1.')
    if not c.tipo_canal.isin(['Digital', 'Tradicional']).all():
        raise ValueError('Hay canales sin clasificar como Digital o Tradicional.')
    if c.fecha_salida.le(c.fecha_llegada).any() or c.fecha_reserva.gt(c.fecha_llegada).any():
        raise ValueError('Hay fechas de reserva o estancia incoherentes.')
    corte = c.fecha_salida.max() + pd.Timedelta(days=1)
    g = c.groupby('id_cliente', sort=True)
    clientes = g.agg(frecuencia=('id_reserva', 'size'), gasto_total=('importe_total', 'sum'), gasto_medio=('importe_total', 'mean'), noches=('noches', 'mean'), grupo=('tamano_grupo', 'mean'), ninos=('ninos', 'mean'), ultima=('fecha_salida', 'max'))
    clientes['recencia'] = (corte - clientes.ultima).dt.days
    clientes[SERVICIOS] = g[SERVICIOS].mean()
    clientes['digital'] = c.assign(digital=c.tipo_canal.eq('Digital').astype(int)).groupby('id_cliente').digital.mean()
    X = clientes[VARIABLES].copy()
    for col in ['frecuencia', 'gasto_medio', 'recencia']:
        X[col] = np.log1p(X[col])
    variables = X.columns[X.nunique().gt(1)].tolist()
    if not variables:
        raise ValueError('Los clientes son idénticos en todas las variables: no se pueden formar grupos.')
    Z = StandardScaler().fit_transform(X[variables])
    max_k = min(6, len(clientes) - 1, len(np.unique(Z, axis=0)))
    muestra = np.random.default_rng(42).choice(len(clientes), min(1500, len(clientes)), replace=False)
    candidatos, modelos = [], {}
    for k in range(2, max_k + 1):
        modelo = KMeans(n_clusters=k, random_state=42, n_init=10).fit(Z)
        etiquetas = modelo.labels_
        # No evaluamos soluciones degeneradas ni muestras que omitan un grupo.
        if len(np.unique(etiquetas)) != k or len(np.unique(etiquetas[muestra])) != k:
            continue
        score = float(silhouette_score(Z[muestra], etiquetas[muestra]))
        candidatos.append({'k': k, 'silhouette': score, 'davies_bouldin': float(davies_bouldin_score(Z, etiquetas)), 'inertia': float(modelo.inertia_), 'sizes': np.bincount(etiquetas).tolist()})
        modelos[k] = modelo
    if not candidatos:
        raise ValueError('No hay una partición válida: revisa la variabilidad y el número de clientes.')
    ganador = max(candidatos, key=lambda x: x['silhouette'])
    etiquetas = modelos[ganador['k']].labels_
    clientes['cluster'] = etiquetas
    # Ordenamos los identificadores por perfil para facilitar su lectura entre ejecuciones.
    orden = clientes.groupby('cluster')[['ninos', 'gasto_medio']].mean().sort_values(['ninos', 'gasto_medio'], ascending=False).index
    mapa = {int(original): nuevo for nuevo, original in enumerate(orden)}
    clientes['cluster'] = clientes.cluster.map(mapa)
    centroides = clientes.groupby('cluster')[VARIABLES].mean()
    desviaciones = clientes[VARIABLES].std().replace(0, 1)
    segmentos = []
    for i, fila in centroides.iterrows():
        grupo = clientes[clientes.cluster.eq(i)]
        diferencias = ((fila - clientes[VARIABLES].mean()) / desviaciones).sort_values(ascending=False)
        if ganador['k'] == 2:
            nombre = 'Viajes con niños' if fila.ninos >= .5 else 'Viajes principalmente sin niños'
        else:
            nombre = ETIQUETAS[diferencias.index[0]]
        accion = ('Proponer actividades infantiles y revisar servicios para el grupo familiar.' if fila.ninos >= .5 else 'Adaptar experiencias al interés declarado y revisar servicios ya contratados.')
        segmentos.append({'id': int(i), 'name': nombre, 'count': len(grupo), 'share': len(grupo)/len(clientes), 'frequency': float(fila.frecuencia), 'spend': float(fila.gasto_medio), 'nights': float(fila.noches), 'recency': float(fila.recencia), 'children': float(fila.ninos), 'group_size': float(fila.grupo), 'digital_share': float(fila.digital), 'characteristics': [ETIQUETAS[x] for x in diferencias.index[:3]], 'action': accion, 'services': {n: float(fila[s]) for s,n in zip(SERVICIOS,NOMBRES)}, 'mean_features': {ETIQUETAS[v]: float(fila[v]) for v in VARIABLES}})
    pca = PCA(n_components=min(2, len(variables)), random_state=42).fit(Z)
    coordenadas = pca.transform(Z)
    puntos_idx = np.random.default_rng(42).choice(len(clientes), min(650, len(clientes)), replace=False)
    puntos = [{'x': float(coordenadas[j,0]), 'y': float(coordenadas[j,1]) if coordenadas.shape[1]>1 else 0., 'segment': int(clientes.iloc[j].cluster), 'spend': float(clientes.iloc[j].gasto_medio), 'frequency': int(clientes.iloc[j].frecuencia), 'id': str(clientes.index[j])} for j in puntos_idx]
    estabilidad = [float(adjusted_rand_score(etiquetas, KMeans(n_clusters=ganador['k'], random_state=s, n_init=10).fit_predict(Z))) for s in [7,21]]
    metadata = {'k': ganador['k'], 'silhouette': ganador['silhouette'], 'scores': candidatos, 'features': variables, 'feature_labels': [ETIQUETAS[v] for v in variables], 'constant_features_excluded': sorted(set(VARIABLES)-set(variables)), 'clients': len(clientes), 'excluded': int(df.id_cliente.nunique()-len(clientes)), 'pca_variance': float(pca.explained_variance_ratio_.sum()), 'pca_components': int(pca.n_components_), 'cutoff': str(corte.date()), 'sample_size': len(muestra), 'plot_sample_size': len(puntos), 'davies_bouldin': ganador['davies_bouldin'], 'stability_ari': estabilidad, 'seed':42, 'scope':'Descripción retrospectiva de clientes con estancias completadas; sin validación comercial.'}
    return clientes, segmentos, metadata, puntos


def actualizar_web(source=None):
    root = Path(__file__).resolve().parents[1]
    input_path = Path(source) if source is not None else root/'data/reservas.csv'
    df = pd.read_csv(input_path)
    clientes, segmentos, metadata, puntos = segmentar(df)
    destino = root/'dist/results.json'
    if not destino.exists():
        raise FileNotFoundError('Falta dist/results.json. Ejecuta primero analysis/analisis.py.')
    resultado = json.loads(destino.read_text(encoding='utf-8'))
    if resultado.get('audit', {}).get('sha256') != hashlib.sha256(input_path.read_bytes()).hexdigest():
        raise ValueError('La base ha cambiado respecto al análisis general. Ejecuta primero analysis/analisis.py con esa base.')
    records = {c['id']:c for c in resultado['clients']}
    if set(records) != set(clientes.index):
        raise ValueError('La base y los resultados actuales no tienen los mismos clientes elegibles. Ejecuta primero analysis/analisis.py.')
    for cid, fila in clientes.iterrows():
        records[cid].update(segment=int(fila.cluster),frequency=int(fila.frecuencia),spend=round(float(fila.gasto_medio),2),recency=int(fila.recencia))
    resultado.update(segments=segmentos,clustering=metadata,points=puntos)
    from segmentacion_marketing import construir_marketing
    resultado['marketing'] = construir_marketing(df)
    texto = json.dumps(resultado, ensure_ascii=False, allow_nan=False, separators=(',',':'))
    destino.write_text(texto, encoding='utf-8')
    # Mantener coherencia de los grupos en fichas, campañas y recuperación.
    history = root/'dist/history.json'
    if history.exists():
        historial = json.loads(history.read_text(encoding='utf-8'))
        for cid, ficha in historial['customers'].items():
            ficha['segment'] = int(clientes.loc[cid,'cluster']) if cid in clientes.index else None
        for ficha in historial['recovery']:
            ficha['segment'] = int(clientes.loc[ficha['client'],'cluster']) if ficha['client'] in clientes.index else None
        history.write_text(json.dumps(historial,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf-8')
    resumen_path = root/'analysis/resultados.json'
    if resumen_path.exists():
        resumen = json.loads(resumen_path.read_text(encoding='utf-8'))
        resumen.update(segments=segmentos,clustering=metadata)
        resumen_path.write_text(json.dumps(resumen,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf-8')
        (root/'dist/downloads/resultados_analisis.json').write_text(resumen_path.read_text(encoding='utf-8'),encoding='utf-8')
    export = clientes.drop(columns='ultima').copy()
    export['perfil'] = export.cluster.map({s['id']:s['name'] for s in segmentos})
    from identidades import preparar_identidades
    identities=preparar_identidades(df)['people']
    export.insert(0,'huesped_ficticio',[identities[cid]['label'] for cid in export.index])
    export.to_csv(root/'dist/downloads/segmentos_clientes.csv',encoding='utf-8-sig',index=False)
    (root/'dist/downloads/evaluacion_segmentacion.json').write_text(json.dumps(metadata,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf-8')
    from segmentacion_marketing import actualizar_marketing
    actualizar_marketing(input_path)
    print(json.dumps({'clientes':len(clientes),'excluidos':metadata['excluded'],'k':metadata['k'],'silhouette':metadata['silhouette'],'grupos':[{'nombre':s['name'],'clientes':s['count']} for s in segmentos]},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    actualizar_web(Path(sys.argv[1]) if len(sys.argv)>1 else None)

"""Análisis reproducible del proyecto Hotel Intelligence. Ejecutar desde la raíz del proyecto."""
from pathlib import Path
import json, hashlib, sys
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score, mean_absolute_error, mean_squared_error
from sklearn.linear_model import Ridge
from sklearn.model_selection import TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.decomposition import PCA

ROOT = Path(__file__).resolve().parents[1]
source = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'data/reservas.csv'
out = ROOT / 'dist'
df = pd.read_csv(source)
for col in ['fecha_reserva', 'fecha_llegada', 'fecha_salida']:
    df[col] = pd.to_datetime(df[col], errors='raise')
services = ['servicio_spa','servicio_restaurante','servicio_excursiones','servicio_aparcamiento','servicio_infantil','servicio_gimnasio']
service_names = ['Spa','Restaurante','Excursiones','Aparcamiento','Actividades infantiles','Gimnasio']
loyalty = np.select([df.num_estancias_cadena_previas.eq(0), df.num_estancias_cadena_previas.le(2), df.num_estancias_cadena_previas.le(5)], ['Nuevo','Silver','Gold'], default='Platinum')
audit = {
 'filas':len(df),'clientes':df.id_cliente.nunique(),'variables':len(df.columns),
 'duplicados':int(df.duplicated().sum()),'ids_duplicados':int(df.id_reserva.duplicated().sum()),
 'fechas_invalidas':int((df.fecha_salida.le(df.fecha_llegada)|df.fecha_reserva.gt(df.fecha_llegada)).sum()),
 'noches_incoherentes':int(((df.fecha_salida-df.fecha_llegada).dt.days!=df.noches).sum()),
 'antelacion_incoherente':int(((df.fecha_llegada-df.fecha_reserva).dt.days!=df.antelacion_dias).sum()),
 'importes_incoherentes':int((~np.isclose(df.gasto_alojamiento+df.gasto_servicios,df.importe_total,atol=.02)).sum()),
 'historial_hotel_supera_cadena':int(df.num_estancias_hotel_previas.gt(df.num_estancias_cadena_previas).sum()),
 'nivel_incoherente':int((df.nivel_fidelizacion!=loyalty).sum()),
 'repetidor_incoherente':int((df.cliente_repetidor.eq('Sí') != df.num_estancias_cadena_previas.gt(0)).sum()),
 'reserva_previa_incoherente':int((df.num_reserva_cliente-1!=df.num_reservas_previas).sum()),
 'ausentes':{k:int(v) for k,v in df.isna().sum().items() if v},
 'inicio':str(df.fecha_llegada.min().date()),'fin':str(df.fecha_llegada.max().date()),
 'sha256':hashlib.sha256(source.read_bytes()).hexdigest()
}
# NPS y días de cancelación son ausencias estructurales o falta de respuesta, no ceros.
completed = df[df.estado_reserva.eq('Completada')].copy()
cutoff = df.fecha_salida.max() + pd.Timedelta(days=1)
g = completed.groupby('id_cliente')
clients = g.agg(frecuencia=('id_reserva','size'),gasto_total=('importe_total','sum'),gasto_medio=('importe_total','mean'),noches=('noches','mean'),grupo=('tamano_grupo','mean'),ninos=('ninos','mean'),ultima=('fecha_salida','max'))
clients['recencia'] = (cutoff-clients.ultima).dt.days
for col in services: clients[col] = g[col].mean()
clients['digital'] = completed.assign(v=completed.tipo_canal.eq('Digital').astype(int)).groupby('id_cliente').v.mean()
features = ['frecuencia','gasto_medio','recencia','noches','grupo','ninos','digital'] + services
X = clients[features].copy()
for col in ['frecuencia','gasto_medio','recencia']: X[col] = np.log1p(X[col])
scaler = StandardScaler()
Z = scaler.fit_transform(X)
models, scores = {}, []
for k in range(2,7):
    model = KMeans(n_clusters=k,random_state=42,n_init=10).fit(Z)
    score = silhouette_score(Z,model.labels_,sample_size=min(1500,len(Z)),random_state=42)
    models[k] = model
    scores.append({'k':k,'silhouette':round(float(score),4)})
best = max(scores,key=lambda x:x['silhouette'])['k']
clients['cluster'] = models[best].labels_
pca = PCA(n_components=2,random_state=42).fit(Z)
coords = pca.transform(Z)
centroids = clients.groupby('cluster')[features].mean()
std = clients[features].std().replace(0,1)
labels = {'frecuencia':'Clientes recurrentes','gasto_medio':'Estancias de alto importe','recencia':'Clientes por reactivar','noches':'Estancias largas','grupo':'Viajes en grupo','ninos':'Viajes con niños','digital':'Afinidad digital','servicio_spa':'Bienestar','servicio_restaurante':'Gastronomía','servicio_excursiones':'Experiencias y excursiones','servicio_aparcamiento':'Movilidad','servicio_infantil':'Perfil familiar','servicio_gimnasio':'Vida activa'}
segments = []
for i, row in centroids.iterrows():
    c = clients[clients.cluster.eq(i)]
    contrast = ((row-clients[features].mean())/std).sort_values(ascending=False)
    primary = contrast.index[0]
    segments.append({'id':int(i),'name':labels[primary], 'count':len(c),'share':len(c)/len(clients),'frequency':float(c.frecuencia.mean()),'spend':float(c.gasto_medio.mean()),'nights':float(c.noches.mean()),'recency':float(c.recencia.mean()),'children':float(c.ninos.mean()),'characteristics':[labels[v] for v in contrast.index[:3]],'services':dict(zip(service_names,[float(row[v]) for v in services]))})
# Demanda = número de estancias completadas por mes de llegada, no ocupación.
months = pd.period_range(df.fecha_llegada.min().to_period('M'),df.fecha_llegada.max().to_period('M'),freq='M')
def temporal_features(periods, values):
    return np.array([[p.ordinal-months[0].ordinal,np.sin(2*np.pi*p.month/12),np.cos(2*np.pi*p.month/12),values[p-12]] for p in periods],dtype=float)
def forecast(hotel):
    c = completed if hotel=='Todos' else completed[completed.hotel.eq(hotel)]
    s = c.groupby(c.fecha_llegada.dt.to_period('M')).size().reindex(months,fill_value=0)
    values = s.to_dict()
    valid = months[12:]
    train, test = valid[:-12], valid[-12:]
    trainX, trainy = temporal_features(train,values),s.loc[train].to_numpy()
    candidates = []
    for alpha in [1.,10.,100.]:
        errs = []
        for a,b in TimeSeriesSplit(n_splits=3).split(trainX):
            m = make_pipeline(StandardScaler(),Ridge(alpha=alpha)).fit(trainX[a],trainy[a])
            errs.append(mean_absolute_error(trainy[b],np.maximum(0,m.predict(trainX[b]))))
        candidates.append((float(np.mean(errs)),alpha))
    alpha = min(candidates)[1]
    model = make_pipeline(StandardScaler(),Ridge(alpha=alpha)).fit(trainX,trainy)
    pred = np.maximum(0,model.predict(temporal_features(test,values)))
    actual = s.loc[test].to_numpy()
    baseline = np.array([values[p-12] for p in test])
    mae = float(mean_absolute_error(actual,pred)); base_mae = float(mean_absolute_error(actual,baseline))
    selected = 'Ridge' if mae<base_mae else 'Referencia estacional'
    # La elección se basa en test retrospectivo, sin un segundo test independiente.
    future = pd.period_range(months[-1]+1,periods=3,freq='M')
    model.fit(temporal_features(valid,values),s.loc[valid].to_numpy())
    fp = np.maximum(0,model.predict(temporal_features(future,values))) if selected=='Ridge' else np.array([values[p-12] for p in future])
    return {'alpha':alpha,'cv_mae':min(candidates)[0],'selected':selected,'train_end':str(train[-1]),'test_start':str(test[0]),'test_end':str(test[-1]),'mae':mae,'rmse':float(np.sqrt(mean_squared_error(actual,pred))),'baseline_mae':base_mae,'baseline_rmse':float(np.sqrt(mean_squared_error(actual,baseline))),'test':[{'month':str(p),'actual':int(a),'ridge':round(float(b),2),'baseline':int(c)} for p,a,b,c in zip(test,actual,pred,baseline)],'future':[{'month':str(p),'value':round(float(v),2)} for p,v in zip(future,fp)]}
hotels = ['Todos']+sorted(df.hotel.unique().tolist())
forecasts = {h:forecast(h) for h in hotels}
# Agregados mensuales por hotel. Los totales monetarios excluyen cancelaciones y no-shows.
aggregates = []
for (hotel,period), d in df.groupby(['hotel',df.fecha_llegada.dt.to_period('M')]):
    c = d[d.estado_reserva.eq('Completada')]
    rated = c.valoracion.dropna()
    nps = c.nps.dropna()
    aggregates.append({'hotel':hotel,'month':str(period),'year':period.year,'bookings':len(d),'completed':len(c),'cancelled':int(d.cancelada.sum()),'noshow':int(d.estado_reserva.eq('No-show').sum()),'digital':int(d.tipo_canal.eq('Digital').sum()),'traditional':int(d.tipo_canal.eq('Tradicional').sum()),'revenue':round(float(c.importe_total.sum()),2),'repeat':int(d.cliente_repetidor.eq('Sí').sum()),'rating_sum':float(rated.sum()),'rating_n':len(rated),'nps_promoters':int(nps.ge(9).sum()),'nps_detractors':int(nps.le(6).sum()),'nps_n':len(nps),'services':{name:int(c[col].sum()) for name,col in zip(service_names,services)}})
# Clientes sin nombres ni correos para la interfaz y exportación.
latest = df.sort_values(['fecha_llegada','fecha_reserva','id_reserva']).groupby('id_cliente').tail(1).set_index('id_cliente')
customer_records = []
for cid,c in clients.iterrows():
    last = latest.loc[cid]
    customer_records.append({'id':cid,'segment':int(c.cluster),'frequency':int(c.frecuencia),'spend':round(float(c.gasto_medio),2),'recency':int(c.recencia),'children':int(last.ninos),'trip':last.tipo_viaje,'hotel':last.hotel,'level':last.nivel_fidelizacion,'existing':[name for name,col in zip(service_names,services) if last[col]==1]})
# Muestra de puntos para legibilidad; todos los clientes sí intervienen en el clustering.
rng = np.random.default_rng(42)
idx = rng.choice(len(clients),min(650,len(clients)),replace=False)
points = [{'x':round(float(coords[j,0]),3),'y':round(float(coords[j,1]),3),'segment':int(clients.iloc[j].cluster),'spend':round(float(clients.iloc[j].gasto_medio),2),'frequency':int(clients.iloc[j].frecuencia),'id':str(clients.index[j])} for j in idx]
result = {'audit':audit,'hotels':hotels,'aggregates':aggregates,'segments':segments,'clients':customer_records,'points':points,'clustering':{'k':best,'scores':scores,'silhouette':max(x['silhouette'] for x in scores),'features':features,'clients':len(clients),'excluded':int(df.id_cliente.nunique()-len(clients)),'pca_variance':float(pca.explained_variance_ratio_.sum()),'cutoff':str(cutoff.date())},'forecasts':forecasts,'service_names':service_names}
out.mkdir(exist_ok=True)
(out/'results.json').write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf8')
(ROOT/'analysis/resultados.json').write_text(json.dumps({'audit':audit,'clustering':result['clustering'],'segments':segments,'forecasts':forecasts},ensure_ascii=False,indent=2,allow_nan=False),encoding='utf8')
clients.drop(columns='ultima').to_csv(out/'downloads/segmentos_clientes.csv',index=True)
pd.DataFrame(aggregates).drop(columns='services').to_csv(out/'downloads/indicadores_mensuales.csv',index=False)
print(json.dumps({'audit':audit,'k':best,'scores':scores,'segments':segments,'forecasts':{h:{k:f[k] for k in ['selected','mae','baseline_mae','train_end','test_start','test_end']} for h,f in forecasts.items()}},ensure_ascii=False,indent=2))

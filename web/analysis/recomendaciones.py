"""Prepara el historial y las afinidades que utiliza el recomendador explicable de la web."""
from pathlib import Path
import hashlib
import json
import sys
import pandas as pd
from segmentacion_marketing import SERVICIOS, EDADES
from identidades import preparar_identidades


def preparar_recomendaciones(df, marketing):
    x=df.copy()
    for col in ['fecha_reserva','fecha_llegada','fecha_salida']:
        x[col]=pd.to_datetime(x[col],errors='raise')
    if x.id_reserva.duplicated().any():
        raise ValueError('No se pueden contar reservas duplicadas como historial del cliente.')
    completed=x[x.estado_reserva.eq('Completada')]
    grouped=completed.groupby('id_cliente')
    counts=grouped.size()
    totals=grouped.importe_total.sum()
    use=grouped[list(SERVICIOS)].sum()
    last=x.sort_values(['fecha_llegada','fecha_reserva','id_reserva']).groupby('id_cliente').tail(1).set_index('id_cliente')
    identities=preparar_identidades(df)
    people={}
    for cid,b in last.iterrows():
        n=int(counts.get(cid,0))
        age=int(b.edad_cliente)
        age_group=EDADES[0] if age<=25 else EDADES[1] if age<=35 else EDADES[2] if age<=45 else EDADES[3] if age<=60 else EDADES[4]
        people[cid]={'id':cid,'name':identities['people'][cid]['name'],'label':identities['people'][cid]['label'],'age':age,'age_group':age_group,'trip':b.tipo_viaje,'children':int(b.ninos),'hotel':b.hotel,'stays':n,'average_spend':float(totals.get(cid,0)/n) if n else 0,'history_use':{name:int(use.loc[cid,col]) if cid in use.index else 0 for col,name in SERVICIOS.items()},'last_reservation':b.id_reserva,'last_arrival':str(b.fecha_llegada.date()),'last_status':b.estado_reserva,'last_services':[name for col,name in SERVICIOS.items() if b[col]==1],'relationship':'Sin estancias completadas' if n==0 else 'Primera estancia' if n==1 else 'Ya ha vuelto' if n<=3 else 'Cliente habitual' if n<=5 else 'Alta frecuencia'}
    trip_groups=marketing['dimensions'][0]['groups']
    trips={g['label']:{'count':g['count'],'services':g['services']} for g in trip_groups}
    cross=[{'age':r['age'],'trip':r['trip'],'count':r['count'],'services':r['services']} for r in marketing['cross']]
    examples=[]
    tests=[('En familia',lambda p:p['trip']=='Familia' and p['children']>0 and p['stays']>0),('En pareja',lambda p:p['trip']=='Pareja' and p['stays']>0),('Por trabajo',lambda p:p['trip']=='Negocios' and p['stays']>0),('Sin estancias',lambda p:p['stays']==0)]
    for title,condition in tests:
        candidate=next((p for cid,p in sorted(people.items()) if condition(p)),None)
        if candidate:examples.append({'label':title,'id':candidate['id']})
    loyalty_groups={}
    for label,minimum,maximum in [('Nuevo',0,0),('Silver',1,2),('Gold',3,5),('Platinum',6,100000)]:
        cohort=[p for p in people.values() if minimum<=p['stays']<=maximum]
        loyalty_groups[label]={'count':len(cohort),'services':{name:sum(p['history_use'][name]>0 for p in cohort)/len(cohort) if cohort else 0 for name in SERVICIOS.values()}}
    return {'loyalty_groups':loyalty_groups,'people':people,'services':list(SERVICIOS.values()),'trip_groups':trips,'cross':cross,'examples':examples,'source_note':'Historial completo de la base sintética. Servicios usados: solo estancias completadas. Las preferencias de contexto corresponden a la última reserva registrada. No es una evaluación temporal de acierto.'}


def actualizar_recomendaciones(source=None):
    root=Path(__file__).resolve().parents[1]
    source=Path(source) if source else root/'data/reservas.csv'
    results=json.loads((root/'dist/results.json').read_text(encoding='utf-8'))
    if results['audit']['sha256']!=hashlib.sha256(source.read_bytes()).hexdigest():
        raise ValueError('La base ha cambiado: regenera primero el análisis general.')
    df=pd.read_csv(source)
    identities=preparar_identidades(df)
    (root/'dist/identities.json').write_text(json.dumps(identities,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    model=preparar_recomendaciones(df,results['marketing'])
    (root/'dist/recommendations.json').write_text(json.dumps(model,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf-8')
    print(f"Recomendador: {len(model['people'])} clientes ficticios, seis servicios e historial de estancias completadas.")


if __name__=='__main__':
    actualizar_recomendaciones(sys.argv[1] if len(sys.argv)>1 else None)

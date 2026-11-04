"""Exporta historiales sintéticos sin nombres ni correos y aplica reglas de recuperación."""
from pathlib import Path
import json
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
x = pd.read_csv(ROOT/'data/reservas.csv')
for col in ['fecha_reserva','fecha_llegada','fecha_salida']:
    x[col] = pd.to_datetime(x[col])
services=['servicio_spa','servicio_restaurante','servicio_excursiones','servicio_aparcamiento','servicio_infantil','servicio_gimnasio']
names=['Spa','Restaurante','Excursiones','Aparcamiento','Actividades infantiles','Gimnasio']
r=json.loads((ROOT/'dist/results.json').read_text(encoding='utf-8'))
segments={c['id']:c['segment'] for c in r['clients']}
asof=pd.Timestamp('2026-11-04')
customers={}
recovery=[]
returned=0
for cid,g in x.groupby('id_cliente'):
    g=g.sort_values(['fecha_llegada','fecha_reserva','id_reserva'])
    completed=g[g.estado_reserva.eq('Completada')]
    last=g.iloc[-1]
    history=[]
    for _,b in g.iterrows():
        cancelled_at=(b.fecha_llegada-pd.Timedelta(days=float(b.dias_antes_cancelacion))) if b.estado_reserva=='Cancelada' else None
        history.append({'id':b.id_reserva,'booked':str(b.fecha_reserva.date()),'arrival':str(b.fecha_llegada.date()),'departure':str(b.fecha_salida.date()),'hotel':b.hotel,'status':b.estado_reserva,'amount':float(b.importe_total),'nights':int(b.noches),'trip':b.tipo_viaje,'children':int(b.ninos),'level':b.nivel_fidelizacion,'services':[n for col,n in zip(services,names) if b[col]==1],'cancelled_at':str(cancelled_at.date()) if cancelled_at is not None else None,'rating':None if pd.isna(b.valoracion) else float(b.valoracion)})
    n=len(completed)
    # Nivel actual derivado de estancias completadas a la fecha de corte.
    level='Nuevo' if n==0 else 'Silver' if n<=2 else 'Gold' if n<=5 else 'Platinum'
    customers[cid]={'id':cid,'segment':segments.get(cid),'completed':n,'total':round(float(completed.importe_total.sum()),2),'average':round(float(completed.importe_total.mean()),2) if n else 0,'level':level,'history':history}
    cancellations=[b for b in history if b['status']=='Cancelada' and b['cancelled_at']<=str(asof.date())]
    if cancellations:
        cancellation=max(cancellations,key=lambda b:(b['cancelled_at'],b['id']))
        # Un regreso cuenta cuando llegó después de cancelar y terminó antes del corte.
        has_returned=any(b['status']=='Completada' and b['arrival']>cancellation['cancelled_at'] and b['departure']<=str(asof.date()) for b in history)
        if has_returned: returned+=1
        else:
            recovery.append({'client':cid,'reservation':cancellation['id'],'hotel':cancellation['hotel'],'cancelled_at':cancellation['cancelled_at'],'arrival':cancellation['arrival'],'amount':cancellation['amount'],'days':int((asof-pd.Timestamp(cancellation['cancelled_at'])).days),'segment':segments.get(cid),'trip':cancellation['trip'],'children':cancellation['children']})
recovery.sort(key=lambda x:x['cancelled_at'],reverse=True)
result={'asof':str(asof.date()),'customers':customers,'recovery':recovery,'recovery_audit':{'cancelled_reservations':int(x.estado_reserva.eq('Cancelada').sum()),'customers_with_cancellations':int(x.loc[x.estado_reserva.eq('Cancelada'),'id_cliente'].nunique()),'returned_excluded':returned,'eligible':len(recovery)},'note':'Fecha de cancelación estimada: fecha de llegada menos días de antelación de la cancelación. No consta consentimiento de marketing: solo simulación académica.'}
(ROOT/'dist/history.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'),allow_nan=False),encoding='utf-8')
print(json.dumps(result['recovery_audit']))

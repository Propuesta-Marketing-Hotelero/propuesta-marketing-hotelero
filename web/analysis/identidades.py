"""Nombres de la base sintética para la interfaz; los IDs se conservan solo como claves internas."""
from collections import Counter
import json
from pathlib import Path
import pandas as pd


def preparar_identidades(df):
    x=df.copy()
    for col in ['fecha_llegada','fecha_reserva']:
        x[col]=pd.to_datetime(x[col])
    last=x.sort_values(['fecha_llegada','fecha_reserva','id_reserva']).groupby('id_cliente').tail(1).set_index('id_cliente').sort_index()
    bases={cid:f'{b.nombre_apellidos} · {int(b.edad_cliente)} años · {b.hotel} · {b.nacionalidad}' for cid,b in last.iterrows()}
    repetitions=Counter(bases.values());seen=Counter();people={}
    for cid,b in last.iterrows():
        base=bases[cid];seen[base]+=1
        label=base+(f' · ficha {seen[base]}' if repetitions[base]>1 else '')
        people[cid]={'name':b.nombre_apellidos,'label':label,'age':int(b.edad_cliente),'hotel':b.hotel,'country':b.nacionalidad,'trip':b.tipo_viaje,'last_status':b.estado_reserva,'children':int(b.ninos)}
    return {'people':people,'note':'Todos los nombres proceden de la base sintética. Se añade edad, hotel y país para distinguir a clientes distintos con el mismo nombre.'}


if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    result=preparar_identidades(pd.read_csv(root/'data/reservas.csv'))
    (root/'dist/identities.json').write_text(json.dumps(result,ensure_ascii=False,separators=(',',':')),encoding='utf-8')

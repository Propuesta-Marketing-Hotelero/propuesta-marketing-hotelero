"""Perfiles comerciales por viaje, edad, recurrencia y gasto, a partir de estancias completadas."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np
import pandas as pd

SERVICIOS = {'servicio_spa':'Spa','servicio_restaurante':'Restaurante','servicio_excursiones':'Excursiones','servicio_aparcamiento':'Aparcamiento','servicio_infantil':'Actividades infantiles','servicio_gimnasio':'Gimnasio'}
EDADES = ['18–25 años','26–35 años','36–45 años','46–60 años','61 años o más']
VIAJES = ['Familia','Pareja','Negocios','Grupo amigos','Solo']
ACCIONES = {
 'Familia':('Momentos en familia','Proponer una estancia que combine comodidad para el grupo y actividades para compartir.','Una escapada que disfrute toda la familia.','Antes de la llegada · Oferta familiar'),
 'Pareja':('Escapadas para dos','Preparar experiencias para dos y ofrecer servicios complementarios acordes con sus preferencias.','Unos días para desconectar juntos.','Antes de la llegada · Experiencia para dos'),
 'Negocios':('Estancias de trabajo','Destacar servicios que faciliten la estancia y ofrecer opciones ajustadas a los horarios del viaje.','Tu próxima estancia de trabajo, más cómoda.','Antes de la llegada · Servicios prácticos'),
 'Grupo amigos':('Experiencias para compartir','Proponer actividades compartidas y servicios que se puedan disfrutar en grupo.','La próxima experiencia se vive en buena compañía.','Antes de la llegada · Experiencia de grupo'),
 'Solo':('Viajar a tu ritmo','Ofrecer una experiencia flexible basada en el interés declarado y en los servicios ya utilizados.','Tu viaje, a tu manera.','Antes de la llegada · Propuesta individual')}


def construir_marketing(df):
    c = df[df.estado_reserva.eq('Completada')].copy()
    for col in ['fecha_llegada','fecha_salida']:
        c[col] = pd.to_datetime(c[col])
    g = c.groupby('id_cliente')
    ultima = c.sort_values(['fecha_salida','fecha_llegada','id_reserva']).groupby('id_cliente').tail(1).set_index('id_cliente')
    p = g.agg(estancias=('id_reserva','size'),gasto=('importe_total','mean'),gasto_total=('importe_total','sum'),noches=('noches','mean'))
    p['edad'] = ultima.edad_cliente
    p['viaje'] = ultima.tipo_viaje
    p['edad_grupo'] = pd.cut(p.edad,[17,25,35,45,60,np.inf],labels=EDADES).astype(str)
    if p.edad.lt(18).any() or p.edad.isna().any() or not p.viaje.isin(VIAJES).all():
        raise ValueError('Revisa las edades o los tipos de viaje: no corresponden a los perfiles definidos.')
    p['relacion'] = pd.cut(p.estancias,[0,1,3,5,np.inf],labels=['Primera estancia','Ya han vuelto','Habituales','Alta frecuencia']).astype(str)
    q = p.gasto.quantile([.25,.5,.75]).to_numpy()
    p['valor'] = np.select([p.gasto.le(q[0]),p.gasto.le(q[1]),p.gasto.le(q[2])],['Gasto contenido','Gasto intermedio','Gasto medio-alto'],default='Mayor gasto')
    uso = g[list(SERVICIOS)].max().astype(int)
    total = len(p)

    def resumen(sub):
        servicios = {name:float(uso.loc[sub.index,col].mean()) if len(sub) else 0 for col,name in SERVICIOS.items()}
        return {'count':len(sub),'share':len(sub)/total,'spend':float(sub.gasto.mean()) if len(sub) else 0,'revenue':float(sub.gasto_total.sum()),'nights':float(sub.noches.mean()) if len(sub) else 0,'frequency':float(sub.estancias.mean()) if len(sub) else 0,'services':servicios}

    dimensiones=[]
    configs=[('viaje','Por tipo de viaje',VIAJES,'Cómo viajan','Tipo de viaje de la última estancia completada.'),('edad_grupo','Por edad',EDADES,'En qué etapa están','Edad registrada en la última estancia completada. La edad por sí sola no determina las preferencias.'),('relacion','Por relación con el hotel',['Primera estancia','Ya han vuelto','Habituales','Alta frecuencia'],'Cómo vuelve cada cliente','Etapas comerciales según estancias completadas: 1, 2–3, 4–5 y 6 o más. Son distintas de los niveles Silver, Gold y Platinum de la base.'),('valor','Por gasto',['Gasto contenido','Gasto intermedio','Gasto medio-alto','Mayor gasto'],'Cuánto gastan por estancia','Se divide el importe medio por estancia en cuatro tramos según los cuartiles de esta base. Incluye alojamiento y servicios; no es beneficio ni disposición a pagar.')]
    for key,title,labels,heading,note in configs:
        grupos=[]
        for i,label in enumerate(labels):
            sub=p[p[key].eq(label)]
            r=resumen(sub)
            top=sorted(r['services'],key=r['services'].get,reverse=True)[:2]
            if key=='viaje':name,action,message,moment=ACCIONES[label]
            elif key=='edad_grupo':
                name=label;action='Partir de '+top[0].lower()+' y '+top[1].lower()+', los servicios utilizados por más clientes de esta franja, y cruzar después con el tipo de viaje para concretar el paquete.';message={'18–25 años':'Tu próxima escapada empieza con un plan a tu medida.','26–35 años':'Haz de tu próxima escapada una experiencia para recordar.','36–45 años':'Una estancia que se adapta a tus planes.','46–60 años':'Tiempo para disfrutar, experiencias para elegir.','61 años o más':'Diseña tu próxima estancia con nosotros.'}[label];moment='Antes de la llegada · Personalización por preferencias'
            elif key=='relacion':
                name=label
                action={'Primera estancia':'Diseñar una bienvenida y facilitar que el cliente descubra los servicios del hotel.','Ya han vuelto':'Reconocer su regreso y proponer una experiencia basada en sus visitas anteriores.','Habituales':'Preparar una propuesta de fidelización y reconocer sus preferencias habituales.','Alta frecuencia':'Ofrecer un trato personalizado y valorar ventajas por su relación continuada con la cadena.'}[label]
                message={'Primera estancia':'Tu primera estancia es el comienzo.','Ya han vuelto':'Nos encantará volver a recibirte.','Habituales':'Cada visita merece una nueva experiencia.','Alta frecuencia':'Gracias por seguir eligiéndonos.'}[label];moment='Después de la estancia · Fidelización'
            else:
                name=label;action={'Gasto contenido':'Probar un paquete sencillo con precio total claro y servicios opcionales fáciles de comparar.','Gasto intermedio':'Proponer un complemento afín a sus preferencias y mostrar el coste añadido de forma clara.','Gasto medio-alto':'Diseñar una estancia con varias experiencias y contrastar cuáles aportan más valor al cliente.','Mayor gasto':'Preparar experiencias diferenciales y atención personalizada, revisando antes el historial individual.'}[label];message='Una propuesta que encaje con tu próxima estancia.';moment='Antes de la llegada · Paquete de servicios'
            grupos.append(dict(id=str(i),label=label,name=name,action=action,message=message,moment=moment,top_services=top,**r))
        dimensiones.append({'id':key,'title':title,'heading':heading,'note':note,'groups':grupos})
    cruces=[]
    for edad in EDADES:
        for viaje in VIAJES:
            sub=p[p.edad_grupo.eq(edad)&p.viaje.eq(viaje)]
            cruces.append(dict(age=edad,trip=viaje,**resumen(sub)))
    return {'total':total,'excluded':int(df.id_cliente.nunique()-total),'dimensions':dimensiones,'cross':cruces,'age_labels':EDADES,'trip_labels':VIAJES,'quartiles':[float(v) for v in q],'note':'Cada vista reparte a las mismas personas con un criterio diferente. No se deben sumar las audiencias de vistas distintas. Son perfiles comerciales, no grupos nuevos aprendidos por K-means.','clients':p.reset_index().rename(columns={'id_cliente':'id'}).to_dict(orient='records')}


def actualizar_marketing(source=None):
    root=Path(__file__).resolve().parents[1]
    source=Path(source) if source is not None else root/'data/reservas.csv'
    path=root/'dist/results.json'
    data=json.loads(path.read_text(encoding='utf-8'))
    if data['audit']['sha256'] != hashlib.sha256(source.read_bytes()).hexdigest():
        raise ValueError('La base ha cambiado: ejecuta primero analysis/analisis.py.')
    marketing=construir_marketing(pd.read_csv(source))
    data['marketing']=marketing
    path.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')),encoding='utf-8')
    downloads=root/'dist/downloads'
    from identidades import preparar_identidades
    identities=preparar_identidades(pd.read_csv(source))['people']
    export=pd.DataFrame(marketing['clients'])
    export.insert(0,'huesped_ficticio',export['id'].map(lambda cid:identities[cid]['label']))
    export.drop(columns='id').to_csv(downloads/'perfiles_marketing_clientes.csv',index=False,encoding='utf-8-sig')
    (downloads/'perfiles_marketing_resumen.json').write_text(json.dumps({k:v for k,v in marketing.items() if k!='clients'},ensure_ascii=False,allow_nan=False,indent=2),encoding='utf-8')
    from recomendaciones import actualizar_recomendaciones
    actualizar_recomendaciones(source)
    print(json.dumps({d['title']:{g['name']:g['count'] for g in d['groups']} for d in marketing['dimensions']},ensure_ascii=False,indent=2))


if __name__=='__main__':
    actualizar_marketing(sys.argv[1] if len(sys.argv)>1 else None)

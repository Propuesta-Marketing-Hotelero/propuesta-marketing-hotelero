/* Reglas de recomendación: función pura compartida por la web y las comprobaciones. */
(function(root){
'use strict';
const interests={Bienestar:'Spa',Gastronomía:'Restaurante',Naturaleza:'Excursiones',Deporte:'Gimnasio'};
function recommend(person,model,options={}){
 const simulated=Boolean(options.simulated),included=new Set(options.included||[]),withChildren=Boolean(options.children),car=Boolean(options.car),interest=interests[options.interest],objective=options.objective||'Personalizar la estancia';
 const trip=model.trip_groups[person.trip]||{count:0,services:{}},cross=model.cross.find(g=>g.age===person.age_group&&g.trip===person.trip),useCross=Boolean(cross&&cross.count>=30),offers=[],excluded=[];
 for(const service of model.services){
  if(included.has(service)){excluded.push({service,reason:'Ya está incluido en esta propuesta.'});continue}
  if(service==='Actividades infantiles'&&!withChildren){excluded.push({service,reason:'No se ha indicado que viajen niños.'});continue}
  if(service==='Aparcamiento'&&!car){excluded.push({service,reason:'No se ha indicado que necesite aparcamiento.'});continue}
  const times=simulated?0:person.history_use[service]||0,personal=person.stays?times/person.stays:0,peer=trip.services[service]||0,similar=useCross?cross.services[service]||0:peer,level=person.stays===0?'Nuevo':person.stays<=2?'Silver':person.stays<=5?'Gold':'Platinum',cohort=model.loyalty_groups?.[level],loyaltyRate=cohort?.count>=30?cohort.services[service]||0:peer;
  let score=.45*(simulated?loyaltyRate:personal)+.35*peer+.2*similar;
  const reasons=[],tags=[];
  if(service===interest){score+=1;reasons.push('Coincide con el interés elegido para esta estancia.');tags.push('Interés declarado')}
  if(service==='Actividades infantiles'&&withChildren){score+=.9;reasons.push('Se ha indicado que en esta propuesta viajan niños.');tags.push('Para viajar en familia')}
  if(service==='Aparcamiento'&&car){score+=.6;reasons.push('Se ha indicado que necesita aparcamiento.');tags.push('Necesidad confirmada')}
  if(simulated&&cohort?.count>=30&&person.stays>0)reasons.push('Entre los clientes de fidelidad '+level+', el '+Math.round(loyaltyRate*100)+' % contrató este servicio alguna vez.');
  if(times){reasons.push('Lo contrató en '+times+' de sus '+person.stays+' estancias completadas.');tags.push('Ya lo ha disfrutado')}
  if(objective==='Favorecer una nueva visita'&&times)score+=.25;
  if(!simulated&&objective==='Retomar una reserva cancelada'&&person.last_status==='Cancelada'&&person.last_services.includes(service)){score+=.3;reasons.push('Figuraba en la reserva cancelada: es una pista de interés, no un servicio consumido.');tags.push('Interés por retomar')}
  if(simulated&&useCross)reasons.push('Lo utilizó el '+Math.round(similar*100)+' % de los '+cross.count+' viajeros del mismo tipo y franja de edad ('+person.age_group+').');else if(trip.count)reasons.push('Lo ha utilizado el '+Math.round(peer*100)+' % de los '+trip.count+' clientes del mismo tipo de viaje en alguna estancia.');
  if(!reasons.length)reasons.push('Propuesta exploratoria: pregunta por sus preferencias antes de ofrecerla.');
  offers.push({service,score,reasons,tags:tags.length?tags:['Afinidad con su tipo de viaje'],historical_uses:times,peer_count:trip.count,peer_rate:peer,cross_used:useCross});
 }
 offers.sort((a,b)=>b.score-a.score||model.services.indexOf(a.service)-model.services.indexOf(b.service));
 return {offers:offers.slice(0,3),excluded,objective,evidence:simulated?'Simulación por perfiles comerciales':person.stays?'Historial y perfiles comerciales':'Perfil comercial; todavía no tiene estancias completadas',weights:{history:.45,trip:.35,cross:.2},cross_used:useCross};
}
const api={recommend};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.RecommendationEngine=api;
})(typeof window!=='undefined'?window:globalThis);

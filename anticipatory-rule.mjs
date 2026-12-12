// Decision support: a triggered rule is not an official public warning.
export function evaluateRule(rule,now=new Date()){
 const required=k=>{const s=String(rule[k]??'').trim();if(!s)throw Error('Falta '+k);return s;};
 const numeric=k=>{const s=required(k),v=Number(s);if(!Number.isFinite(v))throw Error('Valor inválido: '+k);return v;};
 const timestamp=k=>{const s=required(k),n=Date.parse(s);if(!Number.isFinite(n)||!/(Z|[+-]\d{2}:\d{2})$/.test(s))throw Error('Fecha UTC o con zona horaria requerida: '+k);return n;};
 const country=required('country');if(!['El Salvador','República Dominicana','Perú','Panamá'].includes(country))throw Error('País no admitido');
 const territory=required('territory'),hazard=required('hazard'),unit=required('unit'),source=required('source'),protocol=required('protocol'),action=required('action'),owner=required('owner');
 const direction=required('direction');if(!['superior','inferior'].includes(direction))throw Error('Dirección inválida');
 const issued=timestamp('issued'),validUntil=timestamp('validUntil'),event=timestamp('event');
 const nowMs=now.getTime();if(!Number.isFinite(nowMs)||issued>validUntil||event<issued||event>validUntil)throw Error('Cronología inválida');
 const threshold=numeric('threshold');
 const raw=String(rule.indicator??'').trim(),indicator=raw===''?null:numeric('indicator');
 const status=issued>nowMs?'Aún no emitido':validUntil<nowMs||event<nowMs?'Vencido':indicator===null?'Sin dato':(direction==='superior'?indicator>=threshold:indicator<=threshold)?'Umbral alcanzado — revisión humana':'Umbral no alcanzado';
 return {country,territory,hazard,unit,source,protocol,action,owner,direction,issued:new Date(issued).toISOString(),validUntil:new Date(validUntil).toISOString(),event:new Date(event).toISOString(),threshold,indicator,status,leadHours:(event-nowMs)/3600000,checkedAt:now.toISOString(),officialAlert:false};
}

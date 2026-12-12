import {evaluateRule} from './anticipatory-rule.mjs';
import {encodeCsv} from './csv.mjs';
const $=id=>document.getElementById(id),form=$('rule-form'),status=$('rule-status');
let result=null;
const fields=['territory','hazard','unit','source','protocol','action','owner','direction','issued','validUntil','event','threshold','indicator'];
function reset(){result=null;status.textContent='';$('rule-export').disabled=true;}
form.addEventListener('input',reset);$('country').addEventListener('change',reset);
form.addEventListener('submit',e=>{e.preventDefault();reset();try{
 const r=evaluateRule({country:$('country').value,...Object.fromEntries(fields.map(k=>[k,$('rule-'+k).value]))});result=r;
 status.textContent=r.status+' · '+r.hazard+' · '+r.territory+' · anticipación '+r.leadHours.toFixed(1)+' h · responsable: '+r.owner+' · acción propuesta: '+r.action+'. No constituye una alerta oficial.';
 $('rule-export').disabled=false;
}catch(e){status.textContent=e.message;}});
$('rule-export').addEventListener('click',()=>{if(!result)return;const keys=Object.keys(result),csv=encodeCsv([keys,keys.map(k=>result[k]??'')]);const u=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=u;a.download='DeltaX-EarlyWarning-evaluacion.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);});

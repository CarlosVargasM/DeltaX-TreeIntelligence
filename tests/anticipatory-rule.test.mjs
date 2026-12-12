import test from 'node:test';
import assert from 'node:assert/strict';
import {evaluateRule} from '../anticipatory-rule.mjs';
const base={country:'Perú',territory:'fixture',hazard:'sequía',unit:'mm',source:'fixture',protocol:'fixture',action:'revisión',owner:'equipo',direction:'inferior',issued:'2026-01-01T00:00:00Z',event:'2026-01-03T00:00:00Z',validUntil:'2026-01-04T00:00:00Z',threshold:10,indicator:10};
const now=new Date('2026-01-02T00:00:00Z');
test('threshold equality, time and nonofficial status',()=>{
 const r=evaluateRule(base,now);assert.equal(r.status,'Umbral alcanzado — revisión humana');assert.equal(r.leadHours,24);assert.equal(r.officialAlert,false);
});
test('unknown, expired and future issue',()=>{
 assert.equal(evaluateRule({...base,indicator:''},now).status,'Sin dato');
 assert.equal(evaluateRule(base,new Date('2026-01-05T00:00:00Z')).status,'Vencido');
 assert.equal(evaluateRule(base,new Date('2025-12-31T00:00:00Z')).status,'Aún no emitido');
 assert.throws(()=>evaluateRule({...base,source:''},now),/Falta source/);
});

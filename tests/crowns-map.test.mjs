import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {rings,projection,nearest,verifyLayer} from '../crowns-map.mjs';
const load=p=>JSON.parse(readFileSync(new URL('../'+p,import.meta.url),'utf8'));
test('published crown layers exactly reconcile with all park summaries',()=>{
    const data=load('data/trees.json'), manifest=load('data/crowns/manifest.json');
    const seen=new Set();
    assert.equal(manifest.total_candidates,data.individual_crowns.total_candidates);
    for(const record of data.records){
        const meta=manifest.layers.find(l=>l.site===record.site);
        const raw=readFileSync(new URL('../data/crowns/'+meta.file,import.meta.url));
        assert.equal(createHash('sha256').update(raw).digest('hex'),meta.sha256);
        const features=verifyLayer(JSON.parse(raw),record,data.archive.logical_sha256);
        const proj=projection(record.geometry,600,300);
        const coords=features.map(f=>proj(f.geometry.coordinates));
        for(let i=0;i<features.length;i++){
            const p=features[i].properties;
            assert(!seen.has(p.id));seen.add(p.id);
            assert(p.height_m>0 && p.segment_area_m2>0 && p.equivalent_crown_diameter_m>0);
            assert.equal(p.species,null);
            assert.equal(p.individual_age_years,null);
            assert.equal(p.tree_validated,false);
            assert.equal(p.age_reference_is_individual_estimate,false);
            assert(coords[i].every(Number.isFinite));
            assert(coords[i][0]>=0 && coords[i][0]<=600 && coords[i][1]>=0 && coords[i][1]<=300);
        }
        assert(nearest(coords,...coords[0])>=0);
        assert(rings(record.geometry).length>0);
    }
    assert.equal(seen.size,manifest.total_candidates);
});
test('mismatched archive or out-of-date data is rejected',()=>{
    assert.throws(()=>verifyLayer({type:'FeatureCollection',metadata:{site:'A',archive_logical_sha256:'old'},features:[]},{site:'A',candidate_count:0},'new'));
});

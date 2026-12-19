/** Plot every native georeferenced crown candidate, without inventing a basemap. */
export function rings(geometry) {
    if (geometry.type === 'Polygon') return geometry.coordinates;
    if (geometry.type === 'MultiPolygon') return geometry.coordinates.flat();
    throw new Error('Unsupported monitoring geometry');
}
export function projection(geometry, width, height, padding = 18) {
    const pts = rings(geometry).flat();
    const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const cos = Math.cos((y0 + y1) * Math.PI / 360);
    const dx = (x1 - x0) * cos, dy = y1 - y0;
    const scale = Math.min((width - 2 * padding) / dx, (height - 2 * padding) / dy);
    return ([lon, lat]) => [width / 2 + (lon - (x0 + x1) / 2) * cos * scale,
        height / 2 - (lat - (y0 + y1) / 2) * scale];
}
export function nearest(points, x, y) {
    let best = -1, d = Infinity;
    points.forEach(([px, py], i) => {
        const dist = (px - x) ** 2 + (py - y) ** 2;
        if (dist < d) { d = dist; best = i; }
    });
    return best;
}
export function verifyLayer(layer, record, hash) {
    if (layer.type !== 'FeatureCollection' || layer.metadata?.site !== record.site
        || layer.metadata.archive_logical_sha256 !== hash || layer.features.length !== record.candidate_count)
        throw new Error('Candidate data do not match the current summary');
    return layer.features;
}
const cache = new Map();
async function loadLayer(site, hash) {
    const key = hash + ':' + site;
    if (!cache.has(key)) {
        const request = fetch('data/crowns/' + encodeURIComponent(site) + '.geojson')
            .then(r => { if (!r.ok) throw Error('HTTP ' + r.status); return r.json(); })
            .catch(e => { cache.delete(key); throw e; });
        cache.set(key, request);
    }
    return cache.get(key);
}
function heightColor(h, max) {
    const t = Math.max(0, Math.min(1, h / max));
    return 'hsl(' + (165 - 115 * t) + ' 80% ' + (35 + 35 * t) + '%)';
}
export async function mountCrownMap(container, record, hash, lang, maxHeight) {
    const tr = (es, en) => lang === 'es' ? es : en;
    const fmt = (n, d = 2) => Number.isFinite(n)
        ? n.toLocaleString(lang === 'es' ? 'es-CL' : 'en-US', {maximumFractionDigits:d}) : '—';
    try {
        const features = verifyLayer(await loadLayer(record.site, hash), record, hash);
        if (!container.isConnected) return;
        const canvas = container.querySelector('canvas');
        const output = container.querySelector('output');
        let selected = -1, points = [];
        function draw() {
            const rect = canvas.getBoundingClientRect();
            if (!rect.width || !rect.height) return;
            const w = rect.width, h = rect.height, dpr = window.devicePixelRatio || 1;
            canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr);
            const c = canvas.getContext('2d');
            c.scale(dpr, dpr); c.fillStyle='#10171a'; c.fillRect(0,0,w,h);
            const proj = projection(record.geometry, w, h);
            c.beginPath();
            for (const ring of rings(record.geometry)) {
                ring.forEach((p,i) => { const [x,y]=proj(p); i ? c.lineTo(x,y) : c.moveTo(x,y); });
                c.closePath();
            }
            c.fillStyle='#182725'; c.fill('evenodd'); c.strokeStyle='#839a94'; c.lineWidth=1; c.stroke();
            points = features.map(f => proj(f.geometry.coordinates));
            for (let i=0; i<points.length; i++) {
                const [x,y]=points[i];
                c.fillStyle=heightColor(features[i].properties.height_m,maxHeight);
                c.fillRect(x-1,y-1,2,2);
            }
            if (selected >= 0) {
                const [x,y]=points[selected];
                c.beginPath(); c.arc(x,y,6,0,Math.PI*2); c.strokeStyle='#fff'; c.lineWidth=1.5; c.stroke();
            }
        }
        function select(i) {
            if (i<0 || i>=features.length) return;
            selected=i; const f=features[i], p=f.properties;
            const ref=p.age_height_reference_range_years?.map(n=>fmt(n,0)).join('–') || '—';
            output.textContent = [
                p.id, tr('Altura','Height') + ' ' + fmt(p.height_m) + ' m',
                tr('Área de segmento','Segment area') + ' ' + fmt(p.segment_area_m2) + ' m²',
                tr('Diámetro equivalente','Equivalent diameter') + ' ' + fmt(p.equivalent_crown_diameter_m) + ' m',
                f.geometry.coordinates.map(n=>fmt(n,6)).join(' / '),
                tr('Especie','Species') + ': ' + tr('no identificada','unidentified'),
                tr('Escenario de edad por altura','Height-based age scenario') + ': ' + ref + (ref==='—'?'':' '+tr('años','years')),
                p.boundary_censored ? tr('Segmento afectado por límite','Boundary-censored segment') : ''
            ].filter(Boolean).join(' · ');
            draw();
        }
        canvas.addEventListener('click', e => {
            const r=canvas.getBoundingClientRect();
            select(nearest(points,e.clientX-r.left,e.clientY-r.top));
        });
        canvas.addEventListener('keydown', e => {
            if (e.key==='ArrowRight' || e.key==='ArrowDown') {e.preventDefault(); select(Math.min(features.length-1,selected+1));}
            else if (e.key==='ArrowLeft' || e.key==='ArrowUp') {e.preventDefault(); select(Math.max(0,selected-1));}
        });
        const observer=new ResizeObserver(()=>{if(container.isConnected) draw(); else observer.disconnect();});
        observer.observe(canvas);
        draw();
        output.textContent=tr('Selecciona una copa; las flechas permiten recorrer los datos.','Select a crown; arrow keys let you browse the data.');
    } catch (e) {
        if(container.isConnected) container.querySelector('output').textContent=tr('Capa no disponible: ','Layer unavailable: ')+e.message;
    }
}

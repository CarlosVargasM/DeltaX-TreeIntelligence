import { parseCsv, encodeCsv } from './csv.mjs';
import { analyze } from './analysis.mjs';

const form = document.querySelector('form');
const file = document.querySelector('#file');
const country = document.querySelector('#country');
const output = document.querySelector('output');
const table = document.querySelector('table');
const download = document.querySelector('#download');
let result;
let revision = 0;

function reset() {
    revision += 1;
    result = undefined;
    table.hidden = true;
    download.disabled = true;
}

form.addEventListener('input', () => {
    reset();
    output.textContent = 'Analiza el archivo para actualizar los resultados.';
});

form.addEventListener('submit', async event => {
    event.preventDefault();
    reset();
    const request = revision;
    const selected = file.files[0];
    try {
        if (!selected || selected.size > 5_000_000) throw new Error('Selecciona un CSV de hasta 5 MB.');
        const content = await selected.text();
        if (request !== revision) return;
        const columns = document.body.dataset.columns.split(',');
        result = analyze(parseCsv(content, columns));
        table.tHead.replaceChildren();
        table.tBodies[0].replaceChildren();
        const header = table.tHead.insertRow();
        for (const title of result.columns) {
            const cell = document.createElement('th');
            cell.scope = 'col';
            cell.textContent = title;
            header.append(cell);
        }
        for (const values of result.rows.slice(0, 500)) {
            const row = table.tBodies[0].insertRow();
            for (const value of values) {
                row.insertCell().textContent = typeof value === 'number' ?
                    value.toLocaleString('es', { maximumFractionDigits: 4 }) : value;
            }
        }
        output.textContent = [country.value, result.summary,
            result.rows.length > 500 ? 'Vista de las primeras 500 filas' : ''].filter(Boolean).join(' · ');
        table.hidden = false;
        download.disabled = false;
    } catch (error) {
        if (request === revision) output.textContent = error.message;
    }
});

download.addEventListener('click', () => {
    if (!result) return;
    const rows = [['país', ...result.columns], ...result.rows.map(row => [country.value, ...row])];
    const url = URL.createObjectURL(new Blob([encodeCsv(rows)], { type: 'text/csv;charset=utf-8' }));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'DeltaX-' + document.body.dataset.project + '.csv';
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
});

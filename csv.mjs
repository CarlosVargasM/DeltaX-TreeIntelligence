export function parseCsv(text, required) {
    const source = text.replace(/^\uFEFF/, '');
    const records = [];
    let row = [];
    let field = '';
    let quoted = false;
    let closed = false;
    for (let i = 0; i <= source.length; i++) {
        const char = source[i];
        if (quoted) {
            if (char === '"') {
                if (source[i + 1] === '"') {
                    field += '"';
                    i++;
                } else {
                    quoted = false;
                    closed = true;
                }
            } else if (char === undefined) {
                throw new Error('El CSV contiene comillas sin cerrar.');
            } else {
                field += char;
            }
        } else if (char === ',' || char === '\n' || char === '\r' || char === undefined) {
            row.push(field.trim());
            field = '';
            closed = false;
            if (char !== ',') {
                if (row.some(Boolean)) records.push(row);
                row = [];
                if (char === '\r' && source[i + 1] === '\n') i++;
            }
        } else if (char === '"' && !field && !closed) {
            quoted = true;
        } else if (closed || char === '"') {
            throw new Error('El CSV contiene un campo entrecomillado inválido.');
        } else {
            field += char;
        }
    }
    const headers = records.shift() ?? [];
    const missing = required.filter(name => !headers.includes(name));
    if (missing.length) throw new Error('Faltan columnas: ' + missing.join(', '));
    if (new Set(headers).size !== headers.length) throw new Error('Hay encabezados repetidos.');
    if (!records.length) throw new Error('El archivo no contiene registros.');
    return records.map((values, index) => {
        if (values.length !== headers.length) throw new Error('Cantidad incorrecta de campos en el registro ' + (index + 1));
        return Object.fromEntries(headers.map((header, i) => [header, values[i]]));
    });
}

export function encodeCsv(rows) {
    return rows.map(row => row.map(value => {
        let text = String(value);
        if (typeof value === 'string' && /^[\s]*[=+@-]/.test(text)) text = "'" + text;
        return '"' + text.replaceAll('"', '""') + '"';
    }).join(',')).join('\r\n');
}

export function number(row, key, index, { min = 0, max = Infinity, integer = false } = {}) {
    const raw = row[key];
    const value = Number(raw);
    if (!raw || !/^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?$/i.test(raw) ||
        !Number.isFinite(value) || value < min || value > max || (integer && !Number.isSafeInteger(value))) {
        throw new Error('Valor inválido en ' + key + ', registro ' + (index + 1));
    }
    return value;
}

export function label(row, key, index) {
    if (!row[key]) throw new Error('Falta ' + key + ' en el registro ' + (index + 1));
    return row[key];
}

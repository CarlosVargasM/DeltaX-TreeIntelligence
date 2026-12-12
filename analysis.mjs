import { label, number } from './csv.mjs';

export function analyze(input) {
    let activated = 0;
    const rows = input.map((row, i) => {
        const direction = label(row, 'direccion', i).toLowerCase();
        if (!['superior', 'inferior'].includes(direction)) throw new Error('Dirección inválida en el registro ' + (i + 1));
        const indicator = number(row, 'indicador', i, { min: -Infinity });
        const threshold = number(row, 'umbral', i, { min: -Infinity });
        const triggered = direction === 'superior' ? indicator >= threshold : indicator <= threshold;
        activated += Number(triggered);
        return [label(row, 'territorio', i), label(row, 'amenaza', i), label(row, 'fecha', i),
            indicator, threshold, direction, triggered ? 'Umbral alcanzado' : 'Umbral pendiente',
            label(row, 'accion', i), label(row, 'fuente', i)];
    });
    return { columns: ['Territorio', 'Amenaza', 'Fecha', 'Indicador', 'Umbral', 'Dirección', 'Estado', 'Acción prevista', 'Fuente'],
        rows, summary: activated + ' de ' + rows.length + ' evaluaciones alcanzaron el umbral' };
}

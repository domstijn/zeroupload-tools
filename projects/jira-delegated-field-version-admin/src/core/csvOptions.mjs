/**
 * Strict RFC 4180 CSV parser (BOM/CRLF aware, exact column & quote checks) & formula-safe exporter.
 */

const FORMULA_PREFIX_RE = /^[=+\-@\t\r\n]/;

function parseCsvRows(rawText) {
  let text = String(rawText ?? '');
  if (text.startsWith('\uFEFF')) {
    text = text.slice(1);
  }
  const rows = [];
  let row = [];
  let cell = '';
  let inQuotes = false;
  let justClosedQuote = false;
  let atCellStart = true;
  let lineNum = 1;
  let rowStartLine = 1;

  for (let i = 0; i < text.length; i += 1) {
    const ch = text[i];
    if (inQuotes) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          cell += '"';
          i += 1;
        } else {
          inQuotes = false;
          justClosedQuote = true;
        }
      } else {
        if (ch === '\n') lineNum += 1;
        cell += ch;
      }
      continue;
    }

    if (justClosedQuote) {
      if (ch === ',') {
        row.push(cell);
        cell = '';
        justClosedQuote = false;
        atCellStart = true;
        continue;
      }
      if (ch === '\r' || ch === '\n') {
        if (ch === '\r' && text[i + 1] === '\n') i += 1;
        row.push(cell);
        rows.push({ lineNumber: rowStartLine, cells: row });
        row = [];
        cell = '';
        justClosedQuote = false;
        atCellStart = true;
        lineNum += 1;
        rowStartLine = lineNum;
        continue;
      }
      if (ch === ' ' || ch === '\t') {
        continue;
      }
      throw new Error(`MALFORMED_CSV_QUOTES: Unexpected character after closing quote at line ${rowStartLine}`);
    }

    if (ch === '"') {
      if (!atCellStart) {
        throw new Error(`MALFORMED_CSV_QUOTES: Unescaped quote inside unquoted cell at line ${rowStartLine}`);
      }
      inQuotes = true;
      atCellStart = false;
    } else if (ch === ',') {
      row.push(cell);
      cell = '';
      atCellStart = true;
    } else if (ch === '\r') {
      if (text[i + 1] === '\n') i += 1;
      row.push(cell);
      rows.push({ lineNumber: rowStartLine, cells: row });
      row = [];
      cell = '';
      atCellStart = true;
      lineNum += 1;
      rowStartLine = lineNum;
    } else if (ch === '\n') {
      row.push(cell);
      rows.push({ lineNumber: rowStartLine, cells: row });
      row = [];
      cell = '';
      atCellStart = true;
      lineNum += 1;
      rowStartLine = lineNum;
    } else {
      cell += ch;
      atCellStart = false;
    }
  }

  if (inQuotes) {
    throw new Error(`MALFORMED_CSV_QUOTES: Unterminated quote starting at line ${rowStartLine}`);
  }
  if (cell.length > 0 || row.length > 0) {
    row.push(cell);
    rows.push({ lineNumber: rowStartLine, cells: row });
  }
  return rows;
}

function parseBoolStrict(rawVal, lineNumber) {
  const s = String(rawVal ?? '').trim().toLowerCase();
  if (s === '' || s === 'false' || s === '0' || s === 'no') return false;
  if (s === 'true' || s === '1' || s === 'yes') return true;
  throw new Error(`MALFORMED_CSV_BOOLEAN: Invalid disabled value '${rawVal}' at line ${lineNumber}`);
}

export function parseOptionsCsv(csvText, { isCascading = false, allowEmpty = false } = {}) {
  const rawRows = parseCsvRows(csvText);
  if (rawRows.length === 0) {
    throw new Error('MALFORMED_CSV_EMPTY: CSV input contains no header row');
  }

  const headerCells = rawRows[0].cells.map((c) => c.trim().toLowerCase());
  const valIdx = headerCells.indexOf('value');
  if (valIdx === -1) {
    throw new Error('MALFORMED_CSV_HEADER: Missing required "value" column at line 1');
  }
  const parentIdx = headerCells.indexOf('parent_value');
  const disabledIdx = headerCells.indexOf('disabled');

  const parsed = [];
  const seenKeys = new Set();
  const rootParents = new Set();

  for (let i = 1; i < rawRows.length; i += 1) {
    const { lineNumber, cells } = rawRows[i];
    if (cells.length === 1 && cells[0].trim() === '') continue;
    if (cells.length !== headerCells.length) {
      throw new Error(
        `MALFORMED_CSV_COLUMNS: Expected ${headerCells.length} columns, got ${cells.length} at line ${lineNumber}`
      );
    }

    const rawParent = parentIdx >= 0 ? String(cells[parentIdx] ?? '').trim() : '';
    const parentValue = isCascading && rawParent.length > 0 ? rawParent : null;
    const value = String(cells[valIdx] ?? '').trim();
    if (value.length === 0) {
      throw new Error(`MALFORMED_CSV_EMPTY_VALUE: Empty option value at line ${lineNumber}`);
    }
    const disabled = disabledIdx >= 0 ? parseBoolStrict(cells[disabledIdx], lineNumber) : false;

    const key = JSON.stringify([parentValue, value]);
    if (seenKeys.has(key)) {
      throw new Error(
        `DUPLICATE_OPTION_VALUE: Duplicate option '${value}' (parent '${parentValue ?? 'root'}') at line ${lineNumber}`
      );
    }
    seenKeys.add(key);

    if (parentValue === null) rootParents.add(value);
    parsed.push({ parentValue, value, disabled, rowNumber: lineNumber });
  }

  if (parsed.length === 0 && !allowEmpty) {
    throw new Error('MALFORMED_CSV_EMPTY_ROWS: CSV contains a header but zero option data rows');
  }

  if (isCascading) {
    for (const item of parsed) {
      if (item.parentValue !== null && !rootParents.has(item.parentValue)) {
        throw new Error(
          `ORPHAN_CASCADING_PARENT: Parent option '${item.parentValue}' not declared before child '${item.value}' at line ${item.rowNumber}`
        );
      }
    }
  }

  return parsed;
}

function escapeCsvCell(raw, { neutralizeFormulas = true } = {}) {
  let str = raw === undefined || raw === null ? '' : String(raw);
  if (neutralizeFormulas && FORMULA_PREFIX_RE.test(str)) {
    str = `'${str}`;
  }
  if (str.includes(',') || str.includes('"') || str.includes('\n') || str.includes('\r')) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function exportOptionsCsv(options = []) {
  const lines = ['parent_value,value,disabled'];
  for (const opt of options) {
    const p = escapeCsvCell(opt.parentValue ?? '', { neutralizeFormulas: true });
    const v = escapeCsvCell(opt.value ?? '', { neutralizeFormulas: true });
    const d = opt.disabled ? 'true' : 'false';
    lines.push(`${p},${v},${d}`);
  }
  return lines.join('\n') + '\n';
}

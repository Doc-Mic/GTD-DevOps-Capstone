export function rangeError(startYear: number, endYear: number): string {
  if (!Number.isInteger(startYear) || !Number.isInteger(endYear)) {
    return 'Choose both years to evaluate this selection.';
  }
  return startYear > endYear ? 'The end year must be the same as or later than the start year.' : '';
}

export function yearRange(start: number, end: number): string {
  return start === end ? String(start) : [start, end].join('–');
}

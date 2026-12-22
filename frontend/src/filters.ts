export function rangeError(startYear: number, endYear: number): string {
  return startYear > endYear ? 'The end year must be the same as or later than the start year.' : '';
}

export function yearRange(start: number, end: number): string {
  return start === end ? String(start) : [start, end].join('–');
}

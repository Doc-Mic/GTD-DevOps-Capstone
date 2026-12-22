import test from 'node:test';
import assert from 'node:assert/strict';
import { rangeError, yearRange } from '../src/filters.ts';

test('reverse ranges are rejected', () => assert.match(rangeError(2017, 2014), /end year/));
test('a missing or fractional year cannot be submitted for scoring', () => {
  assert.match(rangeError(NaN, 2017), /both years/);
  assert.match(rangeError(1970, 2014.5), /both years/);
});
test('one year is valid and appears once', () => {
  assert.equal(rangeError(1993, 1993), '');
  assert.equal(yearRange(1993, 1993), '1993');
});
test('a range keeps both endpoints', () => assert.equal(yearRange(1970, 2017), '1970–2017'));

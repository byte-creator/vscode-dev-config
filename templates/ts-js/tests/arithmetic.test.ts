import { describe, expect, it } from 'vitest';
import { add } from '../src/arithmetic.js';
import { multiply } from '../src/javascript.js';

describe('TypeScript and JavaScript', () => {
  it('adds positive numbers', () => {
    expect(add(2, 3)).toBe(5);
  });

  it('adds opposite numbers', () => {
    expect(add(-2, 2)).toBe(0);
  });

  it('multiplies numbers in checked JavaScript', () => {
    expect(multiply(2, 3)).toBe(6);
  });
});

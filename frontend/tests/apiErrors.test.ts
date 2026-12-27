import { describe, expect, it } from 'vitest';
import { detailObjectMessage } from '../src/utils/apiErrors';

describe('detailObjectMessage', () => {
  it('appends string errors from a rejected configuration', () => {
    expect(detailObjectMessage({ message: 'Configuration rejected.', errors: ['a must be less than b', 'c'] })).toBe(
      'Configuration rejected.: a must be less than b; c'
    );
  });
  it('returns only the message when there are no usable errors', () => {
    expect(detailObjectMessage({ message: 'x' })).toBe('x');
    expect(detailObjectMessage({ message: 'x', errors: [] })).toBe('x');
    expect(detailObjectMessage({ message: 'x', errors: [{ loc: 1 }] })).toBe('x');
  });
});

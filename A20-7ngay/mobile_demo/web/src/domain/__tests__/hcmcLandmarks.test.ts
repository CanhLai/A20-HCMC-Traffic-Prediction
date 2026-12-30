import { describe, expect, it } from 'vitest';
import { normalizeVietnamese, searchLandmarks } from '../../data/hcmcLandmarks';

describe('hcmcLandmarks search', () => {
  it('normalizes Vietnamese accents including đ/Đ', () => {
    expect(normalizeVietnamese('Đinh Độc Lập')).toBe('dinh doc lap');
    expect(normalizeVietnamese('Đại học Bách Khoa')).toBe('dai hoc bach khoa');
  });

  it('finds Bến Thành when typed without accents (U03)', () => {
    const res = searchLandmarks('ben thanh');
    expect(res.length).toBeGreaterThan(0);
    expect(res[0].name).toBe('Chợ Bến Thành');
  });

  it('finds Dinh Độc Lập with đ or d', () => {
    expect(searchLandmarks('doc lap')[0].id).toBe('dinh-doc-lap');
    expect(searchLandmarks('độc lập')[0].id).toBe('dinh-doc-lap');
  });

  it('returns empty array for unknown query', () => {
    expect(searchLandmarks('ha noi hoan kiem')).toEqual([]);
  });
});

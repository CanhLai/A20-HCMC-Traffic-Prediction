import { describe, expect, it } from 'vitest';
import { arePointsTooClose, geoJsonLineToLatLngs } from '../geo';

describe('geo helpers', () => {
  it('converts GeoJSON [lon, lat] to Leaflet [lat, lon] exactly once', () => {
    const out = geoJsonLineToLatLngs([
      [106.68, 10.8],
      [106.688, 10.805],
    ]);
    expect(out).toEqual([
      [10.8, 106.68],
      [10.805, 106.688],
    ]);
  });

  it('rejects swapped [lat, lon] coordinates where lat exceeds 90', () => {
    expect(() =>
      geoJsonLineToLatLngs([
        [10.8, 106.68],
        [10.805, 106.688],
      ]),
    ).toThrow();
  });

  it('detects identical or overly close A/B points', () => {
    expect(arePointsTooClose({ lat: 10.7725, lon: 106.698 }, { lat: 10.7725, lon: 106.698 })).toBe(true);
    expect(arePointsTooClose({ lat: 10.7725, lon: 106.698 }, { lat: 10.8014, lon: 106.7111 })).toBe(false);
  });
});

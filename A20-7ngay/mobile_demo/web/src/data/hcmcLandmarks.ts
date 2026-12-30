import type { HcmcLandmark } from '../domain/types';

/**
 * 8 verified public landmarks in Ho Chi Minh City for P0 local search.
 * Coordinates verified against Wikipedia / Mapcarta / Geoview / HCMUT (see M0-BASELINE-AUDIT.md).
 * Never triggers external autocomplete requests.
 */
export const HCMC_LANDMARKS: HcmcLandmark[] = [
  {
    id: 'ben-thanh',
    name: 'Chợ Bến Thành',
    district: 'Quận 1',
    coords: { lat: 10.7725, lon: 106.698 },
    aliases: ['cho ben thanh', 'ben thanh market', 'quach thi trang'],
    source: 'Wikipedia / Mapcarta',
  },
  {
    id: 'dinh-doc-lap',
    name: 'Dinh Độc Lập',
    district: 'Quận 1',
    coords: { lat: 10.777, lon: 106.6954 },
    aliases: ['dinh doc lap', 'hoi truong thong nhat', 'independence palace'],
    source: 'Wikipedia / Mapcarta',
  },
  {
    id: 'nha-tho-duc-ba',
    name: 'Nhà thờ Đức Bà Sài Gòn',
    district: 'Quận 1',
    coords: { lat: 10.7797, lon: 106.6992 },
    aliases: ['nha tho duc ba', 'duc ba', 'cong xa paris', 'notre dame'],
    source: 'Wikipedia / Latitude.to',
  },
  {
    id: 'tan-son-nhat',
    name: 'Sân bay Tân Sơn Nhất',
    district: 'Tân Bình',
    coords: { lat: 10.8189, lon: 106.6519 },
    aliases: ['san bay tan son nhat', 'tsn', 'tan son nhat airport', 'sgn'],
    source: 'Wikipedia',
  },
  {
    id: 'bach-khoa',
    name: 'Đại học Bách Khoa TP.HCM',
    district: 'Quận 10',
    coords: { lat: 10.7721, lon: 106.6578 },
    aliases: ['dh bach khoa', 'dai hoc bach khoa', 'hcmut', 'ly thuong kiet'],
    source: 'HCMUT (268 Lý Thường Kiệt)',
  },
  {
    id: 'hang-xanh',
    name: 'Ngã tư Hàng Xanh',
    district: 'Bình Thạnh',
    coords: { lat: 10.8014, lon: 106.7111 },
    aliases: ['nga tu hang xanh', 'hang xanh', 'dien bien phu', 'xvnt'],
    source: 'Geoview',
  },
  {
    id: 'ben-xe-mien-dong',
    name: 'Bến xe Miền Đông (cũ)',
    district: 'Bình Thạnh',
    coords: { lat: 10.8149, lon: 106.7113 },
    aliases: ['ben xe mien dong', 'bxmd', 'dinh bo linh'],
    source: 'Wikipedia (292 Đinh Bộ Lĩnh)',
  },
  {
    id: 'cau-sai-gon',
    name: 'Cầu Sài Gòn',
    district: 'Bình Thạnh - TP. Thủ Đức',
    coords: { lat: 10.7989, lon: 106.7272 },
    aliases: ['cau sai gon', 'saigon bridge', 'song sai gon'],
    source: 'Wikipedia',
  },
];

/**
 * Normalizes Vietnamese text for accent-insensitive search, including đ/Đ.
 */
export function normalizeVietnamese(input: string): string {
  return input
    .toLowerCase()
    .replace(/đ/g, 'd')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9\s]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

export function searchLandmarks(query: string): HcmcLandmark[] {
  const normalized = normalizeVietnamese(query);
  if (!normalized) {
    return HCMC_LANDMARKS;
  }
  const tokens = normalized.split(' ');
  return HCMC_LANDMARKS.filter((place) => {
    const haystack = normalizeVietnamese(
      [place.name, place.district, ...place.aliases].join(' '),
    );
    return tokens.every((tok) => haystack.includes(tok));
  });
}

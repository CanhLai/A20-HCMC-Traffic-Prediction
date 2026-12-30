import type {
  CapabilitiesResponse,
  CompareApiResponse,
  DemoRoutesResponse,
  LatLon,
  UiErrorState,
  VehicleMode,
} from '../domain/types';

export interface CompareRequestPayload {
  input_type: 'sample' | 'custom';
  mode: VehicleMode;
  as_of: string;
  scenario_id?: string;
  origin?: LatLon;
  destination?: LatLon;
}

const REQUEST_TIMEOUT_MS = 12_000;

export async function fetchCapabilities(signal?: AbortSignal): Promise<CapabilitiesResponse> {
  const res = await fetch('/api/capabilities', { method: 'GET', signal });
  if (!res.ok) {
    throw new Error('CAPABILITIES_UNAVAILABLE');
  }
  return (await res.json()) as CapabilitiesResponse;
}

export async function fetchDemoRoutes(signal?: AbortSignal): Promise<DemoRoutesResponse> {
  const res = await fetch('/api/demo-routes', { method: 'GET', signal });
  if (!res.ok) {
    throw new Error('DEMO_ROUTES_UNAVAILABLE');
  }
  return (await res.json()) as DemoRoutesResponse;
}

// Only use local copy. Providers or proxies may echo sensitive details in error bodies.
export function mapHttpErrorToUiError(status: number, code?: string): UiErrorState {
  if (code === 'BACKEND_UNAVAILABLE') {
    return {
      code: 'BACKEND_UNAVAILABLE',
      title: 'Chưa sẵn sàng mô hình AI dự báo',
      detail:
        'Backend mô hình (DK_BACKEND=model) chưa khả dụng hoặc gặp lỗi. Ứng dụng không tự chuyển về mock.',
      canUseSample: false,
      canRetry: true,
      canEditPoints: true,
    };
  }
  if (code === 'ROUTING_NOT_CONFIGURED') {
    return {
      code: 'ROUTING_NOT_CONFIGURED',
      title: 'Chưa thể kết nối dịch vụ tìm đường',
      detail:
        'Máy chủ chưa cấu hình API định tuyến thật. Bạn có thể giữ điểm để sửa hoặc xác nhận chuyển sang tuyến mẫu minh họa.',
      canUseSample: true,
      canRetry: false,
      canEditPoints: true,
    };
  }
  if (code === 'AUTH_ERROR' || status === 401 || status === 403) {
    return {
      code: 'AUTH_ERROR',
      title: 'Chưa thể xác thực dịch vụ tìm đường',
      detail:
        'Máy chủ chưa có quyền truy cập dịch vụ tìm đường. Bạn vẫn có thể xem tuyến mẫu minh họa.',
      canUseSample: true,
      canRetry: false,
      canEditPoints: true,
    };
  }
  if (code === 'RATE_LIMITED' || status === 429) {
    return {
      code: 'RATE_LIMITED',
      title: 'Dịch vụ đang tạm giới hạn lượt gọi',
      detail:
        'Vui lòng chờ ít giây rồi thử lại hoặc xem tuyến mẫu minh họa.',
      canUseSample: true,
      canRetry: true,
      canEditPoints: true,
    };
  }
  if (code === 'TIMEOUT' || status === 504) {
    return {
      code: 'TIMEOUT',
      title: 'Hết thời gian chờ phản hồi',
      detail:
        'Dịch vụ tìm đường phản hồi quá lâu. Bạn có thể thử lại hoặc chỉnh lại chuyến đi.',
      canUseSample: true,
      canRetry: true,
      canEditPoints: true,
    };
  }
  if (code === 'NO_ROUTE_FOR_MODE' || status === 422) {
    return {
      code: 'NO_ROUTE_FOR_MODE',
      title: 'Không tìm thấy tuyến cho phương tiện này',
      detail:
        'Hãy sửa điểm đi/đến hoặc tự chọn phương tiện khác. Ứng dụng không tự đổi loại xe.',
      canUseSample: true,
      canRetry: false,
      canEditPoints: true,
    };
  }
  if (code === 'INVALID_ROUTE_GEOMETRY') {
    return {
      code: 'DK72_INVALID_RESULT',
      title: 'Dữ liệu tuyến trả về không hợp lệ',
      detail:
        'Hình học GeoJSON từ dịch vụ định tuyến không đạt kiểm tra DK7.2.',
      canUseSample: true,
      canRetry: true,
      canEditPoints: true,
    };
  }
  if (code === 'INVALID_REQUEST' || status === 400) {
    return {
      code: 'INVALID_REQUEST',
      title: 'Thông tin chuyến đi chưa hợp lệ',
      detail: 'Vui lòng kiểm tra lại điểm đi/đến, loại xe và giờ xuất phát.',
      canUseSample: true,
      canRetry: false,
      canEditPoints: true,
    };
  }
  if (code === 'UPSTREAM_ERROR' || status >= 500) {
    return {
      code: 'UPSTREAM_ERROR',
      title: 'Không thể lấy tuyến từ dịch vụ tìm đường',
      detail:
        'Dịch vụ định tuyến gặp sự cố tạm thời. Bạn có thể thử lại hoặc tự chọn mở tuyến mẫu minh họa.',
      canUseSample: true,
      canRetry: true,
      canEditPoints: true,
    };
  }
  return {
    code: 'SERVER_ERROR',
    title: 'Không thể xử lý yêu cầu lúc này',
    detail: 'Dữ liệu dự báo chưa sẵn sàng. Bạn có thể thử lại hoặc quay lại chỉnh điểm.',
    canUseSample: true,
    canRetry: true,
    canEditPoints: true,
  };
}

// A scenario lookup uses the local prediction API, never a routing provider.
export function mapScenarioError(status: number, code?: string): UiErrorState {
  const error = mapHttpErrorToUiError(status, code);
  if (error.code === 'BACKEND_UNAVAILABLE') return error;
  const auth = status === 401 || status === 403;
  return {
    ...error,
    title: auth ? 'Chưa có quyền truy cập dự báo' :
      status >= 500 ? 'Dịch vụ dự báo tạm thời không khả dụng' : error.title,
    detail: auth ? 'Kiểm tra quyền truy cập máy chủ rồi thử lại.' :
      'Không nhận được dự báo hợp lệ. Kiểm tra máy chủ rồi thử lại.',
    canUseSample: false,
    canRetry: true,
    canEditPoints: false,
  };
}

export class ApiRequestError extends Error {
  public readonly uiError: UiErrorState;
  constructor(uiError: UiErrorState) {
    super(uiError.title);
    this.name = 'ApiRequestError';
    this.uiError = uiError;
  }
}

export async function requestCompare(
  payload: CompareRequestPayload,
  externalSignal?: AbortSignal,
): Promise<CompareApiResponse> {
  const controller = new AbortController();
  let timedOut = false;

  const timer = window.setTimeout(() => {
    timedOut = true;
    controller.abort();
  }, REQUEST_TIMEOUT_MS);

  const forwardAbort = () => controller.abort();
  if (externalSignal) {
    if (externalSignal.aborted) {
      window.clearTimeout(timer);
      controller.abort();
    } else {
      externalSignal.addEventListener('abort', forwardAbort, { once: true });
    }
  }

  try {
    const response = await fetch('/api/compare', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    if (!response.ok) {
      let body: { code?: string } = {};
      try {
        body = (await response.json()) as { code?: string };
      } catch {
        // Ignore non-JSON error bodies and map by HTTP status safely.
      }
      throw new ApiRequestError(
        payload.scenario_id
          ? mapScenarioError(response.status, body?.code)
          : mapHttpErrorToUiError(response.status, body?.code),
      );
    }

    const data = (await response.json()) as CompareApiResponse;
    return data;
  } catch (err) {
    if (err instanceof ApiRequestError) {
      throw err;
    }
    if (err instanceof DOMException && err.name === 'AbortError') {
      if (timedOut) {
        throw new ApiRequestError({
          code: 'TIMEOUT',
          title: 'Hết thời gian chờ phản hồi',
          detail: 'Máy chủ phản hồi chậm. Bạn có thể bấm Thử lại hoặc chỉnh lại chuyến đi.',
          canUseSample: true,
          canRetry: true,
          canEditPoints: true,
        });
      }
      throw err;
    }
    if (err instanceof SyntaxError) {
      throw new ApiRequestError({
        code: 'DK72_INVALID_RESULT',
        title: 'Dữ liệu phản hồi không hợp lệ',
        detail: 'Không đọc được kết quả so sánh. Ứng dụng không hiển thị số giả thay thế.',
        canUseSample: true,
        canRetry: true,
        canEditPoints: true,
      });
    }
    throw new ApiRequestError({
      code: 'NETWORK_ERROR',
      title: 'Không thể kết nối tới máy chủ cục bộ',
      detail: 'Kiểm tra kết nối mạng hoặc đảm bảo máy chủ M1 đang chạy rồi thử lại.',
      canUseSample: false,
      canRetry: true,
      canEditPoints: true,
    });
  } finally {
    window.clearTimeout(timer);
    if (externalSignal) {
      externalSignal.removeEventListener('abort', forwardAbort);
    }
  }
}

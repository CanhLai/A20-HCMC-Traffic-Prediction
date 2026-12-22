from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title='A20 - HCMC Traffic', layout='wide')
st.title('A20 — Dự báo giao thông TP.HCM')

mode = None  # Điền mode sau khi kiểm tra handoff của Lai.
outputs = {
    'route_eta_proxy': ('reports/predictions.csv', 'ETA proxy theo tuyến (phút)'),
    'segment_eta_proxy': ('reports/predictions.csv', 'ETA proxy theo đoạn (phút)'),
    'segment_speed': ('reports/speed_predictions.csv', 'Tốc độ theo đoạn (km/h)'),
    'segment_los': ('reports/los_predictions.csv', 'Mức giao thông LOS theo đoạn'),
}
if mode in outputs and Path(outputs[mode][0]).is_file():
    path, label = outputs[mode]
    st.caption(label)
    st.dataframe(pd.read_csv(path).head(50), use_container_width=True)
elif Path('data/sample/synthetic_predictions.csv').exists():
    df = pd.read_csv('data/sample/synthetic_predictions.csv')

    st.warning(
        'ĐANG DÙNG DỮ LIỆU SYNTHETIC — CHỈ PHỤC VỤ DEMO, '
        'KHÔNG PHẢI KẾT QUẢ THỰC NGHIỆM'
    )
    st.subheader('Dữ liệu dự báo mẫu')
    st.dataframe(df.head(50), use_container_width=True)

    metrics = Path('data/sample/synthetic_metrics.csv')
    if metrics.exists():
        metrics_df = pd.read_csv(metrics)
        st.subheader('Metrics mẫu — không phải kết quả thực')
        st.dataframe(metrics_df, use_container_width=True)

else:
    st.info(
        'DEMO SKELETON / CHƯA CÓ KẾT QUẢ — '
        'không dùng để báo cáo MAE'
    )
    st.write('Đang chờ dữ liệu từ Thịnh và kết quả mô hình từ Lai.')

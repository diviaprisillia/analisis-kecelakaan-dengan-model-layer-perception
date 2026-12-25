import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium  
import plotly.express as px
from folium.plugins import MarkerCluster

# Konfigurasi halaman
st.set_page_config(page_title="🚨 Dashboard Kecelakaan Surabaya", layout="wide")

# Header utama
st.markdown("""
    <div style='text-align: center;'>
        <h1 style='color:crimson;'>🚨 Dashboard Kecelakaan Surabaya 2024</h1>
        <p style='color: gray; font-size:18px;'>Analisis visual interaktif untuk memantau persebaran dan tren kecelakaan</p>
    </div>
""", unsafe_allow_html=True)

# Load data
@st.cache_data
def load_data(path='Kecelakaan_2024.xlsx'):
    df = pd.read_excel(path)
    df['TANGGAL'] = pd.to_datetime(df['TANGGAL'], errors='coerce')
    df.fillna({'KECAMATAN': 'Tidak Diketahui', 'WILAYAH': 'Tidak Diketahui'}, inplace=True)
    df.rename(columns={'LATITUDE': 'LAT', 'LONGITUDE': 'LON'}, inplace=True)

    # Pastikan kolom numerik benar-benar numerik
    cols_korban = ['KORBAN TERDAMPAK', 'KORBAN LUKA', 'KORBAN MENINGGAL']
    for col in cols_korban:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
    
    return df

df = load_data()

# Sidebar Filters
with st.sidebar:
    st.title("🔎 Filter Kejadian")
    st.markdown("""
        <p style='font-size:16px;'>Gunakan filter di bawah untuk menyaring data sesuai kebutuhan.</p>
    """, unsafe_allow_html=True)
    unique_wilayah = ['Semua'] + sorted(df['WILAYAH'].dropna().unique())
    wilayah_filter = st.selectbox("Pilih Wilayah:", unique_wilayah)
    unique_kecamatan = ['Semua'] + sorted(df['KECAMATAN'].dropna().unique())
    kecamatan_filter = st.selectbox("Pilih Kecamatan:", unique_kecamatan)
    start_date = st.date_input("Tanggal Mulai:", df['TANGGAL'].min().date())
    end_date = st.date_input("Tanggal Akhir:", df['TANGGAL'].max().date())

# Filter data
filtered_df = df[(df['TANGGAL'].dt.date >= start_date) & (df['TANGGAL'].dt.date <= end_date)]
if wilayah_filter != 'Semua':
    filtered_df = filtered_df[filtered_df['WILAYAH'] == wilayah_filter]
if kecamatan_filter != 'Semua':
    filtered_df = filtered_df[filtered_df['KECAMATAN'] == kecamatan_filter]

# Statistik Ringkasan
st.markdown("---")
st.subheader("📊 Statistik Kecelakaan")
col_a, col_b, col_c = st.columns(3)
col_a.metric("Total Kejadian", len(filtered_df))
col_b.metric("Total Korban", int(filtered_df['KORBAN TERDAMPAK'].sum()))
col_c.metric("Total Luka", int(filtered_df['KORBAN LUKA'].sum()))

# Tab Layout
st.markdown("---")
tab1, tab2 = st.tabs(["🗺️ Peta Interaktif", "📈 Statistik Visual"])

# Tab Peta Interaktif
with tab1:
    st.markdown("""<h4 style='margin-top:0;'>Sebaran Lokasi Kejadian</h4>""", unsafe_allow_html=True)
    fmap = folium.Map(location=(-7.2756, 112.7572), zoom_start=12, tiles='cartodbpositron')
    marker_cluster = MarkerCluster().add_to(fmap)

    for _, row in filtered_df.iterrows():
        lat, lon = row['LAT'], row['LON']
        if pd.notna(lat) and pd.notna(lon):
            popup_info = f"""
                <b>Tanggal:</b> {row.get('TANGGAL', '')}<br>
                <b>Kecamatan:</b> {row.get('KECAMATAN', '')}<br>
                <b>Wilayah:</b> {row.get('WILAYAH', '')}<br>
                <b>Jenis:</b> {row.get('JENIS KEJADIAN', '')}<br>
                <b>Sub Jenis:</b> {row.get('SUB JENIS', '')}<br>
                <b>Korban Luka:</b> {row.get('KORBAN LUKA', 0)}
            """
            folium.CircleMarker(
                location=(lat, lon),
                radius=6,
                color='red',
                fill=True,
                fill_color='red',
                fill_opacity=0.7,
                popup=folium.Popup(popup_info, max_width=300)
            ).add_to(marker_cluster)

    st_folium(fmap, width=1150, height=600) 

# Tab Visualisasi
with tab2:
    col1, col2 = st.columns([1.6, 1.4])

    with col1:
        st.markdown("""<h5 style='margin-bottom:0;'>📍 Distribusi Kecelakaan per Kecamatan</h5>""", unsafe_allow_html=True)
        if 'KECAMATAN' in filtered_df.columns:
            kec_plot = filtered_df['KECAMATAN'].value_counts().reset_index()
            kec_plot.columns = ['Kecamatan', 'Jumlah']
            fig = px.bar(kec_plot, x='Jumlah', y='Kecamatan', orientation='h',
                         color='Jumlah', color_continuous_scale='Reds', height=400)
            st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("""<h5 style='margin-bottom:0;'>🧭 Proporsi Jenis Kejadian</h5>""", unsafe_allow_html=True)
        if 'SUB JENIS' in filtered_df.columns:
            jenis_plot = filtered_df['SUB JENIS'].value_counts().reset_index()
            jenis_plot.columns = ['Jenis', 'Jumlah']
            fig2 = px.pie(jenis_plot, values='Jumlah', names='Jenis', hole=0.4,
                          color_discrete_sequence=px.colors.sequential.Reds)
            st.plotly_chart(fig2, use_container_width=True)

    st.markdown("---")

    st.markdown("""<h5 style='margin-bottom:0;'>📅 Tren Kejadian Kecelakaan per Bulan</h5>""", unsafe_allow_html=True)
    if 'TANGGAL' in filtered_df.columns:
        kejadian_per_bulan = filtered_df.groupby(filtered_df['TANGGAL'].dt.to_period('M')).size().reset_index(name='Jumlah')
        kejadian_per_bulan['TANGGAL'] = kejadian_per_bulan['TANGGAL'].dt.to_timestamp()

        fig3 = px.line(kejadian_per_bulan, x='TANGGAL', y='Jumlah', markers=True,
                       labels={'TANGGAL': 'Bulan', 'Jumlah': 'Jumlah Kejadian'},
                       title="Tren Kejadian Kecelakaan per Bulan")
        fig3.update_traces(line_color='orange')
        fig3.update_layout(xaxis_title="Bulan", yaxis_title="Jumlah Kejadian")
        st.plotly_chart(fig3, use_container_width=True)

    st.markdown("""<h5 style='margin-bottom:0;'>🧍‍♂️ Jumlah Korban Berdasarkan Sub Jenis</h5>""", unsafe_allow_html=True)
    if all(col in filtered_df.columns for col in ['SUB JENIS', 'KORBAN TERDAMPAK', 'KORBAN LUKA', 'KORBAN MENINGGAL']):
        korban_summary = filtered_df.groupby('SUB JENIS')[['KORBAN TERDAMPAK', 'KORBAN LUKA', 'KORBAN MENINGGAL']].sum().reset_index()
        korban_summary = korban_summary.sort_values(by='KORBAN TERDAMPAK', ascending=False)

        fig4 = px.bar(korban_summary,
                      y='SUB JENIS',
                      x=['KORBAN TERDAMPAK', 'KORBAN LUKA', 'KORBAN MENINGGAL'],
                      orientation='h',
                      labels={'value': 'Jumlah Korban', 'SUB JENIS': 'Sub Jenis'},
                      height=500,
                      color_discrete_sequence=px.colors.qualitative.Set2)
        fig4.update_layout(barmode='stack', legend_title_text='Kategori')
        st.plotly_chart(fig4, use_container_width=True)

    st.markdown("---")
    st.subheader("📋 Data Tersaring")
    st.dataframe(filtered_df, use_container_width=True, height=400)
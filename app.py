import streamlit as st
import pandas as pd
import math
import os
import re
from collections import Counter

# Cấu hình trang web
st.set_page_config(page_title="AI Gợi Ý Phim Netflix", page_icon="🎬", layout="wide")

# CSS tùy chỉnh giao diện thanh lọc ngang
st.markdown("""
    <style>
    div[data-baseweb="select"] > div {
        background-color: #2c2f33;
        color: white;
        border-radius: 4px;
    }
    .stButton > button {
        width: 100%;
        height: 40px;
        margin-top: 28px;
        background-color: #55595c;
        color: white;
        font-weight: bold;
        border: none;
        border-radius: 4px;
    }
    .stButton > button:hover {
        background-color: #e50914;
        color: white;
    }
    </style>
""", unsafe_allow_html=True)

# 1. Tải dữ liệu Netflix
@st.cache_data
def load_data():
    if os.path.exists("netflix_titles.csv"):
        df = pd.read_csv("netflix_titles.csv")
        df["type"] = df["type"].fillna("Khác")
        df["listed_in"] = df["listed_in"].fillna("")
        df["country"] = df["country"].fillna("Khác")
        df["release_year"] = df["release_year"].fillna(0).astype(int).astype(str)
        df["description"] = df["description"].fillna("")
        df["format"] = df["type"].replace({"Movie": "Phim lẻ", "TV Show": "Phim bộ"})
        df["combined_features"] = (
            df["format"] + " " +
            df["listed_in"] + " " +
            df["country"] + " " +
            df["release_year"]
        )
        return df, "Netflix Dataset (netflix_titles.csv)"
    return pd.DataFrame(), "Không tìm thấy file netflix_titles.csv"

# 2. Tự xây dựng TF-IDF (không cần scikit-learn)
def tokenize(text):
    return re.findall(r"[a-zA-Z0-9À-ỹ]+", str(text).lower())

@st.cache_data
def build_tfidf_model(text_list):
    n_docs = len(text_list)
    tokenized_docs = [tokenize(text) for text in text_list]

    df_counts = Counter()
    for tokens in tokenized_docs:
        for word in set(tokens):
            df_counts[word] += 1

    idf = {word: math.log((1 + n_docs) / (1 + count)) + 1 for word, count in df_counts.items()}

    vectors = []
    for tokens in tokenized_docs:
        tf = Counter(tokens)
        vec = {word: count * idf[word] for word, count in tf.items()}
        norm = math.sqrt(sum(val * val for val in vec.values()))
        if norm > 0:
            vec = {word: val / norm for word, val in vec.items()}
        vectors.append(vec)
    return vectors, idf

# 3. Hàm AI gợi ý phim: LỌC CỨNG cả 4 tiêu chí -> AI chấm điểm sắp xếp
def recommend_by_filters(sel_format, sel_genre, sel_country, sel_year, df, vectors, idf, top_n=10):
    filtered_df = df.copy()
    if sel_format != "Tất cả":
        filtered_df = filtered_df[filtered_df["format"] == sel_format]
    if sel_genre != "Tất cả":
        filtered_df = filtered_df[filtered_df["listed_in"].str.contains(re.escape(sel_genre), case=False, na=False)]
    if sel_country != "Tất cả":
        filtered_df = filtered_df[filtered_df["country"].str.contains(re.escape(sel_country), case=False, na=False)]
    if sel_year != "Tất cả":
        filtered_df = filtered_df[filtered_df["release_year"] == sel_year]

    if filtered_df.empty:
        return pd.DataFrame()

    if sel_genre == "Tất cả":
        res = filtered_df.head(top_n)[["title", "format", "listed_in", "country", "release_year", "description"]].copy()
        res["Độ phù hợp (%)"] = 100.0
        return res

    # Dùng AI (TF-IDF + Cosine Similarity) chấm điểm độ tương đồng trong tập phim đã lọc
    q_tokens = tokenize(sel_genre)
    q_tf = Counter(q_tokens)
    q_vec = {w: count * idf.get(w, 1.0) for w, count in q_tf.items()}
    q_norm = math.sqrt(sum(val * val for val in q_vec.values()))
    if q_norm > 0:
        q_vec = {w: val / q_norm for w, val in q_vec.items()}

    scores = []
    for idx in filtered_df.index:
        doc_vec = vectors[idx]
        score = sum(val * doc_vec.get(w, 0.0) for w, val in q_vec.items())
        if score > 0:  # Chỉ lấy các phim có điểm tương đồng > 0%
            scores.append((idx, score))

    if not scores:
        return pd.DataFrame()

    scores.sort(key=lambda x: x[1], reverse=True)
    top_scores = scores[:top_n]

    movie_indices = [i[0] for i in top_scores]
    sim_percents = [round(i[1] * 100, 1) for i in top_scores]

    results = df.loc[movie_indices][["title", "format", "listed_in", "country", "release_year", "description"]].copy()
    results["Độ phù hợp (%)"] = sim_percents
    return results

# --- GIAO DIỆN CHÍNH ---
st.title("🎬 Hệ Thống AI Gợi Ý & Lọc Phim")

df, data_source = load_data()
if df.empty:
    st.error("❌ Chưa tìm thấy file `netflix_titles.csv` trong thư mục dự án!")
    st.stop()

vectors, idf = build_tfidf_model(df["combined_features"].tolist())
st.caption(f"Nguồn dữ liệu: **{data_source}** | Tổng số phim: **{len(df)}**")

# Chuẩn bị danh sách cho 4 ô lọc
all_formats = ["Tất cả"] + sorted(df["format"].unique().tolist())
all_genres = ["Tất cả"] + sorted(list({g.strip() for row in df["listed_in"] for g in row.split(",") if g.strip()}))
all_countries = ["Tất cả"] + sorted(list({c.strip() for row in df["country"] for c in row.split(",") if c.strip() and c.strip() != "Khác"}))
all_years = ["Tất cả"] + sorted([y for y in df["release_year"].unique() if y != "0"], reverse=True)

# --- THANH LỌC & GỢI Ý PHIM DUY NHẤT ---
col1, col2, col3, col4, col5 = st.columns([2, 2, 2, 1.5, 1.5])
with col1:
    sel_format = st.selectbox("Định dạng", all_formats)
with col2:
    sel_genre = st.selectbox("Thể loại", all_genres)
with col3:
    sel_country = st.selectbox("Quốc gia", all_countries)
with col4:
    sel_year = st.selectbox("Năm", all_years)
with col5:
    btn_recommend = st.button("Gợi ý phim")

top_n = st.slider("Số lượng phim AI gợi ý:", min_value=5, max_value=30, value=10)

if btn_recommend:
    results = recommend_by_filters(sel_format, sel_genre, sel_country, sel_year, df, vectors, idf, top_n)

    st.divider()
    if results.empty:
        st.warning("Không tìm thấy phim nào khớp hoàn toàn với tất cả tiêu chí bạn chọn. Hãy thử đổi Định dạng / Quốc gia / Năm sang 'Tất cả' nhé!")
    else:
        st.subheader(f"✨ Top {len(results)} phim AI gợi ý phù hợp nhất với lựa chọn của bạn:")

        display_df = results[["title", "format", "listed_in", "country", "release_year", "Độ phù hợp (%)", "description"]].rename(columns={
            "title": "Tên phim",
            "format": "Định dạng",
            "listed_in": "Thể loại",
            "country": "Quốc gia",
            "release_year": "Năm",
            "description": "Mô tả nội dung"
        })
        st.dataframe(display_df, width="stretch", hide_index=True)

        st.write("**Biểu đồ độ phù hợp theo AI (TF-IDF + Cosine Similarity):**")
        chart_data = display_df.set_index("Tên phim")["Độ phù hợp (%)"]
        st.bar_chart(chart_data)
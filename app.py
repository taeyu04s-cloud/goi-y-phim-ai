import streamlit as st
import pandas as pd
import math
import os
from collections import Counter

# Cấu hình trang web
st.set_page_config(page_title="AI Gợi Ý Phim", page_icon="🎬", layout="wide")

# 1. Hàm tải dữ liệu
@st.cache_data
def load_data():
    if os.path.exists("movies.csv"):
        df = pd.read_csv("movies.csv")
        df = df.head(5000).copy()
        df["genres"] = df["genres"].fillna("").str.replace("|", " ", regex=False)
        return df, "MovieLens (movies.csv)"
    else:
        sample_data = {
            "movieId": list(range(1, 16)),
            "title": [
                "Toy Story (1995)", "Jumanji (1995)", "Grumpier Old Men (1995)",
                "Toy Story 2 (1999)", "Finding Nemo (2003)", "The Lion King (1994)",
                "The Dark Knight (2008)", "Inception (2010)", "Interstellar (2014)",
                "The Matrix (1999)", "Avatar (2009)", "The Avengers (2012)",
                "Iron Man (2008)", "The Notebook (2004)", "Titanic (1997)"
            ],
            "genres": [
                "Adventure Animation Children Comedy Fantasy",
                "Adventure Children Fantasy",
                "Comedy Romance",
                "Adventure Animation Children Comedy Fantasy",
                "Adventure Animation Children Comedy",
                "Adventure Animation Children Drama Musical",
                "Action Crime Drama IMAX",
                "Action Crime Drama Mystery Sci-Fi Thriller",
                "Sci-Fi IMAX Drama Adventure",
                "Action Sci-Fi Thriller",
                "Action Adventure Sci-Fi IMAX",
                "Action Adventure Sci-Fi IMAX",
                "Action Adventure Sci-Fi",
                "Drama Romance",
                "Drama Romance"
            ]
        }
        return pd.DataFrame(sample_data), "Dữ liệu mẫu tích hợp sẵn"

# 2. Tự xây dựng TF-IDF (không cần scikit-learn)
@st.cache_data
def build_tfidf_vectors(genres_list):
    n_docs = len(genres_list)
    tokenized_docs = [text.lower().split() for text in genres_list]

    # Tính DF (số phim chứa mỗi thể loại)
    df_counts = Counter()
    for tokens in tokenized_docs:
        for word in set(tokens):
            df_counts[word] += 1

    # Tính IDF cho từng từ khóa
    idf = {word: math.log((1 + n_docs) / (1 + count)) + 1 for word, count in df_counts.items()}

    # Tạo vector TF-IDF đã chuẩn hóa độ dài (L2 norm) cho từng phim
    vectors = []
    for tokens in tokenized_docs:
        tf = Counter(tokens)
        vec = {word: count * idf[word] for word, count in tf.items()}
        norm = math.sqrt(sum(val * val for val in vec.values()))
        if norm > 0:
            vec = {word: val / norm for word, val in vec.items()}
        vectors.append(vec)

    return vectors

# 3. Tính độ tương đồng Cosine và gợi ý Top N phim
def recommend_movies(title, df, vectors, top_n=5):
    matches = df.index[df["title"] == title].tolist()
    if not matches:
        return pd.DataFrame()

    idx = matches[0]
    target_vec = vectors[idx]

    sim_scores = []
    for i, vec in enumerate(vectors):
        if i == idx:
            continue
        # Tích vô hướng của 2 vector đã chuẩn hóa chính là Cosine Similarity
        score = sum(val * vec.get(word, 0.0) for word, val in target_vec.items())
        sim_scores.append((i, score))

    sim_scores.sort(key=lambda x: x[1], reverse=True)
    top_scores = sim_scores[:top_n]

    movie_indices = [i[0] for i in top_scores]
    scores = [round(i[1] * 100, 1) for i in top_scores]

    results = df.iloc[movie_indices][["title", "genres"]].copy()
    results["Độ tương đồng (%)"] = scores
    results.rename(columns={"title": "Tên phim", "genres": "Thể loại"}, inplace=True)
    return results

# --- GIAO DIỆN CHÍNH ---
st.title("🎬 Hệ Thống AI Gợi Ý Phim (Content-Based Filtering)")
st.markdown("Sử dụng thuật toán **TF-IDF** kết hợp **Cosine Similarity** để tìm các bộ phim có thể loại tương đồng nhất.")

df, data_source = load_data()
vectors = build_tfidf_vectors(df["genres"].tolist())

st.caption(f"Nguồn dữ liệu đang dùng: **{data_source}** | Tổng số phim: **{len(df)}**")
st.divider()

col1, col2 = st.columns([3, 1])
with col1:
    selected_movie = st.selectbox("Chọn một bộ phim bạn yêu thích:", df["title"].values)
with col2:
    top_n = st.slider("Số lượng phim gợi ý:", min_value=3, max_value=10, value=5)

movie_info = df[df["title"] == selected_movie].iloc[0]
st.info(f"**Phim đã chọn:** {movie_info['title']}  |  **Thể loại:** `{movie_info['genres']}`")

if st.button("✨ Gợi ý phim tương tự", type="primary"):
    recommendations = recommend_movies(selected_movie, df, vectors, top_n)

    if recommendations.empty:
        st.warning("Không tìm thấy phim phù hợp.")
    else:
        st.subheader(f"Top {top_n} bộ phim tương tự nhất:")
        st.dataframe(recommendations, use_container_width=True, hide_index=True)

        st.write("**Biểu đồ độ tương đồng (%):**")
        chart_data = recommendations.set_index("Tên phim")["Độ tương đồng (%)"]
        st.bar_chart(chart_data)
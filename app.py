import streamlit as st
import pandas as pd
import math
import os
import re
import json
import urllib.request
import urllib.parse
from collections import Counter

# Cấu hình trang web
st.set_page_config(page_title="AI Gợi Ý Phim Netflix / Netflix AI Recommender", page_icon="🎬", layout="wide")

# Từ điển đa ngôn ngữ cho giao diện
LANG = {
    "Tiếng Việt": {
        "title": "🎬 Hệ Thống AI Gợi Ý & Lọc Phim",
        "source_label": "Nguồn dữ liệu",
        "total_label": "Tổng số phim",
        "format": "Định dạng",
        "genre": "Thể loại",
        "country": "Quốc gia",
        "year": "Năm",
        "all": "Tất cả",
        "movie": "Phim lẻ",
        "tv_show": "Phim bộ",
        "other": "Khác",
        "btn_recommend": "Gợi ý phim",
        "slider_label": "Số lượng phim AI gợi ý:",
        "empty_warning": "Không tìm thấy phim nào khớp hoàn toàn với tất cả tiêu chí bạn chọn. Hãy thử đổi Định dạng / Quốc gia / Năm sang 'Tất cả' nhé!",
        "result_header": "✨ Top {n} phim AI gợi ý phù hợp nhất với lựa chọn của bạn:",
        "chart_title": "**Biểu đồ độ phù hợp theo AI (Tần suất từ TF-IDF + Độ tương đồng Cosine):**",
        "missing_file": "❌ Chưa tìm thấy file `netflix_titles.csv` trong thư mục dự án!",
        "translating_msg": "Đang dịch tên phim và mô tả sang Tiếng Việt...",
        "col_title": "Tên phim",
        "col_format": "Định dạng",
        "col_genre": "Thể loại",
        "col_country": "Quốc gia",
        "col_year": "Năm",
        "col_score": "Độ phù hợp (%)",
        "col_desc": "Mô tả nội dung",
    },
    "English": {
        "title": "🎬 AI Movie Recommendation & Filter System",
        "source_label": "Dataset",
        "total_label": "Total titles",
        "format": "Format",
        "genre": "Genre",
        "country": "Country",
        "year": "Release Year",
        "all": "All",
        "movie": "Movie",
        "tv_show": "TV Show",
        "other": "Other",
        "btn_recommend": "Recommend",
        "slider_label": "Number of AI recommendations:",
        "empty_warning": "No titles found matching all your selected criteria. Try changing Format / Country / Year to 'All'!",
        "result_header": "✨ Top {n} AI-recommended titles matching your preferences:",
        "chart_title": "**AI Similarity Score Chart (TF-IDF + Cosine Similarity):**",
        "missing_file": "❌ `netflix_titles.csv` not found in the project folder!",
        "translating_msg": "",
        "col_title": "Title",
        "col_format": "Format",
        "col_genre": "Genre",
        "col_country": "Country",
        "col_year": "Year",
        "col_score": "Match Score (%)",
        "col_desc": "Description",
    }
}

# Từ điển dịch Thể loại phim (Netflix Dataset)
GENRE_VI = {
    "Action & Adventure": "Hành động & Phiêu lưu",
    "Anime Features": "Phim lẻ Anime",
    "Anime Series": "Phim bộ Anime",
    "British TV Shows": "Chương trình truyền hình Anh",
    "Children & Family Movies": "Phim thiếu nhi & Gia đình",
    "Classic & Cult TV": "Truyền hình kinh điển",
    "Classic Movies": "Phim kinh điển",
    "Comedies": "Phim hài",
    "Crime TV Shows": "Phim bộ tội phạm",
    "Cult Movies": "Phim sùng bái (Cult)",
    "Documentaries": "Phim tài liệu",
    "Docuseries": "Loạt phim tài liệu",
    "Dramas": "Chính kịch (Drama)",
    "Faith & Spirituality": "Tâm linh & Tín ngưỡng",
    "Horror Movies": "Phim kinh dị",
    "Independent Movies": "Phim độc lập",
    "International Movies": "Phim quốc tế",
    "International TV Shows": "Phim bộ quốc tế",
    "Kids' TV": "Truyền hình thiếu nhi",
    "Korean TV Shows": "Phim bộ Hàn Quốc",
    "LGBTQ Movies": "Phim LGBTQ+",
    "Movies": "Phim lẻ",
    "Music & Musicals": "Âm nhạc & Nhạc kịch",
    "Reality TV": "Truyền hình thực tế",
    "Romantic Movies": "Phim lãng mạn",
    "Romantic TV Shows": "Phim bộ lãng mạn",
    "Sci-Fi & Fantasy": "Khoa học viễn tưởng & Giả tưởng",
    "Science & Nature TV": "Khoa học & Thiên nhiên",
    "Spanish-Language TV Shows": "Phim bộ tiếng Tây Ban Nha",
    "Sports Movies": "Phim thể thao",
    "Stand-Up Comedy": "Hài độc thoại",
    "Stand-Up Comedy & Talk Shows": "Hài độc thoại & Talk show",
    "TV Action & Adventure": "Phim bộ hành động & Phiêu lưu",
    "TV Comedies": "Phim bộ hài",
    "TV Dramas": "Phim bộ chính kịch",
    "TV Horror": "Phim bộ kinh dị",
    "TV Mysteries": "Phim bộ bí ẩn",
    "TV Sci-Fi & Fantasy": "Phim bộ viễn tưởng & Giả tưởng",
    "TV Shows": "Chương trình truyền hình",
    "TV Thrillers": "Phim bộ giật gân",
    "Teen TV Shows": "Phim bộ tuổi teen",
    "Thrillers": "Giật gân / Ly kỳ",
}

# Từ điển dịch Quốc gia phổ biến (Netflix Dataset)
COUNTRY_VI = {
    "United States": "Mỹ",
    "India": "Ấn Độ",
    "United Kingdom": "Anh",
    "Canada": "Canada",
    "France": "Pháp",
    "Japan": "Nhật Bản",
    "Spain": "Tây Ban Nha",
    "South Korea": "Hàn Quốc",
    "Germany": "Đức",
    "Mexico": "Mexico",
    "China": "Trung Quốc",
    "Australia": "Úc",
    "Egypt": "Ai Cập",
    "Turkey": "Thổ Nhĩ Kỳ",
    "Hong Kong": "Hồng Kông",
    "Nigeria": "Nigeria",
    "Italy": "Ý",
    "Brazil": "Brazil",
    "Argentina": "Argentina",
    "Belgium": "Bỉ",
    "Indonesia": "Indonesia",
    "Taiwan": "Đài Loan",
    "Thailand": "Thái Lan",
    "Philippines": "Philippines",
    "Poland": "Ba Lan",
    "South Africa": "Nam Phi",
    "Sweden": "Thụy Điển",
    "Netherlands": "Hà Lan",
    "Denmark": "Đan Mạch",
    "Ireland": "Ireland",
    "Switzerland": "Thụy Sĩ",
    "Norway": "Na Uy",
    "Finland": "Phần Lan",
    "Iceland": "Iceland",
    "Austria": "Áo",
    "Russia": "Nga",
    "New Zealand": "New Zealand",
    "Singapore": "Singapore",
    "Malaysia": "Malaysia",
    "Vietnam": "Việt Nam",
    "Colombia": "Colombia",
    "Chile": "Chile",
    "Israel": "Israel",
    "Czech Republic": "Séc",
    "Hungary": "Hungary",
    "Portugal": "Bồ Đào Nha",
    "Greece": "Hy Lạp",
    "Pakistan": "Pakistan",
    "Lebanon": "Li-băng",
    "Saudi Arabia": "Ả Rập Xê Út",
    "United Arab Emirates": "UAE",
    "Other": "Khác",
}

def translate_genre_str(genre_str, lang):
    if lang != "Tiếng Việt":
        return genre_str
    parts = [g.strip() for g in str(genre_str).split(",") if g.strip()]
    return ", ".join([GENRE_VI.get(p, p) for p in parts])

def translate_country_str(country_str, lang):
    if lang != "Tiếng Việt":
        return country_str
    parts = [c.strip() for c in str(country_str).split(",") if c.strip()]
    return ", ".join([COUNTRY_VI.get(p, p) for p in parts])

# Hàm dịch văn bản (Tên phim / Mô tả) có 2 lớp dự phòng (MyMemory -> Google Translate)
def translate_en_to_vi(text):
    if not text or not str(text).strip():
        return text

    text_str = str(text).strip()

    # Dùng session_state để chỉ cache những câu dịch THÀNH CÔNG (không cache lỗi)
    if "trans_cache" not in st.session_state:
        st.session_state["trans_cache"] = {}

    if text_str in st.session_state["trans_cache"]:
        return st.session_state["trans_cache"][text_str]

    q = urllib.parse.quote(text_str)

    # Lớp 1: MyMemory Translate API (ổn định hơn trên Streamlit Cloud)
    try:
        url1 = f"https://api.mymemory.translated.net/get?q={q}&langpair=en|vi"
        req1 = urllib.request.Request(url1, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req1, timeout=6) as resp:
            data1 = json.loads(resp.read().decode("utf-8"))
            translated = data1.get("responseData", {}).get("translatedText", "")
            if translated and "MYMEMORY WARNING" not in translated.upper():
                st.session_state["trans_cache"][text_str] = translated
                return translated
    except Exception:
        pass

    # Lớp 2: Google Translate endpoint (dự phòng)
    try:
        url2 = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=vi&dt=t&q={q}"
        req2 = urllib.request.Request(url2, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req2, timeout=6) as resp:
            data2 = json.loads(resp.read().decode("utf-8"))
            translated = "".join(item[0] for item in data2[0] if item[0])
            if translated:
                st.session_state["trans_cache"][text_str] = translated
                return translated
    except Exception:
        pass

    return text_str

# CSS tùy chỉnh giao diện thanh lọc ngang & bảng tự xuống dòng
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
    .movie-table {
        width: 100%;
        border-collapse: collapse;
        font-size: 14px;
    }
    .movie-table th {
        background-color: #2c2f33;
        color: white;
        padding: 10px;
        text-align: left;
        border: 1px solid #444;
    }
    .movie-table td {
        padding: 10px;
        border: 1px solid #444;
        vertical-align: top;
        white-space: normal;
        word-wrap: break-word;
    }
    .movie-table td:last-child {
        min-width: 300px;
        max-width: 500px;
    }
    </style>
""", unsafe_allow_html=True)

# 1. Tải dữ liệu Netflix
@st.cache_data
def load_data():
    if os.path.exists("netflix_titles.csv"):
        df = pd.read_csv("netflix_titles.csv")
        df["type"] = df["type"].fillna("Other")
        df["listed_in"] = df["listed_in"].fillna("")
        df["country"] = df["country"].fillna("Other")
        df["release_year"] = df["release_year"].fillna(0).astype(int).astype(str)
        df["description"] = df["description"].fillna("")
        df["combined_features"] = (
            df["type"] + " " +
            df["listed_in"] + " " +
            df["country"] + " " +
            df["release_year"]
        )
        return df, "Netflix Dataset (netflix_titles.csv)"
    return pd.DataFrame(), "netflix_titles.csv not found"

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
def recommend_by_filters(raw_format, raw_genre, raw_country, sel_year, all_label, df, vectors, idf, top_n=10):
    filtered_df = df.copy()
    if raw_format != all_label:
        filtered_df = filtered_df[filtered_df["type"] == raw_format]
    if raw_genre != all_label:
        filtered_df = filtered_df[filtered_df["listed_in"].str.contains(re.escape(raw_genre), case=False, na=False)]
    if raw_country != all_label:
        filtered_df = filtered_df[filtered_df["country"].str.contains(re.escape(raw_country), case=False, na=False)]
    if sel_year != all_label:
        filtered_df = filtered_df[filtered_df["release_year"] == sel_year]

    if filtered_df.empty:
        return pd.DataFrame()

    if raw_genre == all_label:
        res = filtered_df.head(top_n)[["title", "type", "listed_in", "country", "release_year", "description"]].copy()
        res["score"] = 100.0
        return res

    # Dùng AI (TF-IDF + Cosine Similarity) chấm điểm độ tương đồng trong tập phim đã lọc
    q_tokens = tokenize(raw_genre)
    q_tf = Counter(q_tokens)
    q_vec = {w: count * idf.get(w, 1.0) for w, count in q_tf.items()}
    q_norm = math.sqrt(sum(val * val for val in q_vec.values()))
    if q_norm > 0:
        q_vec = {w: val / q_norm for w, val in q_vec.items()}

    scores = []
    for idx in filtered_df.index:
        doc_vec = vectors[idx]
        score = sum(val * doc_vec.get(w, 0.0) for w, val in q_vec.items())
        if score > 0:
            scores.append((idx, score))

    if not scores:
        return pd.DataFrame()

    scores.sort(key=lambda x: x[1], reverse=True)
    top_scores = scores[:top_n]

    movie_indices = [i[0] for i in top_scores]
    sim_percents = [round(i[1] * 100, 1) for i in top_scores]

    results = df.loc[movie_indices][["title", "type", "listed_in", "country", "release_year", "description"]].copy()
    results["score"] = sim_percents
    return results

# --- GIAO DIỆN CHÍNH + NÚT CHỌN NGÔN NGỮ ---
title_col, lang_col = st.columns([5, 1.2])
with lang_col:
    selected_lang = st.selectbox("🌐 Language / Ngôn ngữ", ["Tiếng Việt", "English"])

t = LANG[selected_lang]

with title_col:
    st.title(t["title"])

df, data_source = load_data()
if df.empty:
    st.error(t["missing_file"])
    st.stop()

vectors, idf = build_tfidf_model(df["combined_features"].tolist())
st.caption(f"{t['source_label']}: **{data_source}** | {t['total_label']}: **{len(df)}**")

# Chuẩn bị danh sách cho 4 ô lọc theo ngôn ngữ đã chọn
format_map = {
    t["all"]: t["all"],
    t["movie"]: "Movie",
    t["tv_show"]: "TV Show"
}
all_formats = list(format_map.keys())

raw_genres = sorted(list({g.strip() for row in df["listed_in"] for g in row.split(",") if g.strip()}))
genre_map = {t["all"]: t["all"]}
for g in raw_genres:
    label = GENRE_VI.get(g, g) if selected_lang == "Tiếng Việt" else g
    genre_map[label] = g
all_genres = list(genre_map.keys())

raw_countries = sorted(list({c.strip() for row in df["country"] for c in row.split(",") if c.strip() and c.strip() != "Other"}))
country_map = {t["all"]: t["all"]}
for c in raw_countries:
    label = COUNTRY_VI.get(c, c) if selected_lang == "Tiếng Việt" else c
    country_map[label] = c
all_countries = list(country_map.keys())

all_years = [t["all"]] + sorted([y for y in df["release_year"].unique() if y != "0"], reverse=True)

# --- THANH LỌC & GỢI Ý PHIM DUY NHẤT ---
col1, col2, col3, col4, col5 = st.columns([2, 2, 2, 1.5, 1.5])
with col1:
    sel_format_display = st.selectbox(t["format"], all_formats)
    sel_format_raw = format_map[sel_format_display]
with col2:
    sel_genre_display = st.selectbox(t["genre"], all_genres)
    sel_genre_raw = genre_map[sel_genre_display]
with col3:
    sel_country_display = st.selectbox(t["country"], all_countries)
    sel_country_raw = country_map[sel_country_display]
with col4:
    sel_year = st.selectbox(t["year"], all_years)
with col5:
    btn_recommend = st.button(t["btn_recommend"])

top_n = st.slider(t["slider_label"], min_value=5, max_value=30, value=10)

if btn_recommend:
    results = recommend_by_filters(sel_format_raw, sel_genre_raw, sel_country_raw, sel_year, t["all"], df, vectors, idf, top_n)

    st.divider()
    if results.empty:
        st.warning(t["empty_warning"])
    else:
        st.subheader(t["result_header"].format(n=len(results)))

        # Đổi nhãn Định dạng, Thể loại và Quốc gia theo ngôn ngữ
        results["type_display"] = results["type"].replace({
            "Movie": t["movie"],
            "TV Show": t["tv_show"],
            "Other": t["other"]
        })
        results["genre_display"] = results["listed_in"].apply(lambda x: translate_genre_str(x, selected_lang))
        results["country_display"] = results["country"].apply(lambda x: translate_country_str(x, selected_lang))

        # Dịch Tên phim và Mô tả sang Tiếng Việt nếu người dùng đang chọn Tiếng Việt
        if selected_lang == "Tiếng Việt":
            with st.spinner(t["translating_msg"]):
                results["title_display"] = results["title"].apply(translate_en_to_vi)
                results["desc_display"] = results["description"].apply(translate_en_to_vi)
        else:
            results["title_display"] = results["title"]
            results["desc_display"] = results["description"]

        display_df = results[["title_display", "type_display", "genre_display", "country_display", "release_year", "score", "desc_display"]].rename(columns={
            "title_display": t["col_title"],
            "type_display": t["col_format"],
            "genre_display": t["col_genre"],
            "country_display": t["col_country"],
            "release_year": t["col_year"],
            "score": t["col_score"],
            "desc_display": t["col_desc"]
        })

        # Hiển thị bảng dạng HTML để tự động xuống dòng, đọc trọn vẹn phần mô tả
        st.markdown(
            display_df.to_html(index=False, classes="movie-table", escape=False),
            unsafe_allow_html=True
        )

        st.write("")
        st.write(t["chart_title"])
        chart_data = display_df.set_index(t["col_title"])[t["col_score"]]
        st.bar_chart(chart_data)
import os
import pandas as pd
import streamlit as st
from PIL import Image

# ========= CONFIG =========
CSV_PATH = "tweets_with_paths.csv"
IMAGE_COL = "image_paths"
TEXT_COL_CANDIDATES = ["full_text", "text", "tweet_text", "content"]

st.set_page_config(page_title="Tweet + Image Viewer", layout="wide")

@st.cache_data
def load_df(path):
    df = pd.read_csv(path)
    return df

def detect_text_col(df):
    for c in TEXT_COL_CANDIDATES:
        if c in df.columns:
            return c
    # fallback: first object col
    obj_cols = [c for c in df.columns if df[c].dtype == "object"]
    return obj_cols[0] if obj_cols else None

def split_paths(s):
    if not isinstance(s, str) or not s.strip():
        return []
    return [p.strip() for p in s.split("|") if p.strip()]

def safe_open_image(path):
    if not path or not os.path.exists(path):
        return None
    try:
        return Image.open(path)
    except:
        return None

# ========= LOAD =========
df = load_df(CSV_PATH)
if IMAGE_COL not in df.columns:
    st.error(f"Kolom '{IMAGE_COL}' tidak ada. Kolom tersedia: {list(df.columns)}")
    st.stop()

text_col = detect_text_col(df)

# ========= SESSION STATE =========
if "row_idx" not in st.session_state:
    st.session_state.row_idx = 0
if "img_idx" not in st.session_state:
    st.session_state.img_idx = 0
if "filtered_idx" not in st.session_state:
    st.session_state.filtered_idx = None  # list of row indices

def get_df_view():
    if st.session_state.filtered_idx is None:
        return df, list(range(len(df)))
    idxs = st.session_state.filtered_idx
    return df.iloc[idxs].reset_index(drop=True), idxs

df_view, orig_idxs = get_df_view()

# ========= SIDEBAR CONTROLS =========
st.sidebar.header("Controls")

query = st.sidebar.text_input("Filter contains (text)", value="")
if st.sidebar.button("Apply filter"):
    if text_col:
        mask = df[text_col].fillna("").astype(str).str.contains(query, case=False, regex=False)
        st.session_state.filtered_idx = df.index[mask].tolist()
        st.session_state.row_idx = 0
        st.session_state.img_idx = 0
    else:
        st.sidebar.error("Tidak menemukan kolom teks untuk filter.")

if st.sidebar.button("Clear filter"):
    st.session_state.filtered_idx = None
    st.session_state.row_idx = 0
    st.session_state.img_idx = 0

jump = st.sidebar.number_input("Jump to row (1-based)", min_value=1, max_value=max(1, len(df_view)), value=1)
if st.sidebar.button("Go"):
    st.session_state.row_idx = int(jump) - 1
    st.session_state.img_idx = 0

st.sidebar.divider()
st.sidebar.caption("Shortcut: pakai tombol di bawah (Prev/Next).")

# ========= NAV BUTTONS =========
c1, c2, c3, c4 = st.columns([1,1,1,1])

def clamp():
    st.session_state.row_idx = max(0, min(st.session_state.row_idx, len(df_view) - 1))

with c1:
    if st.button("⟵ Prev Tweet"):
        st.session_state.row_idx -= 1
        st.session_state.img_idx = 0
        clamp()

with c2:
    if st.button("Next Tweet ⟶"):
        st.session_state.row_idx += 1
        st.session_state.img_idx = 0
        clamp()

row = df_view.iloc[st.session_state.row_idx]
paths = split_paths(row.get(IMAGE_COL, ""))
num_imgs = len(paths)

with c3:
    if st.button("⟵ Prev Img"):
        st.session_state.img_idx -= 1
        st.session_state.img_idx = max(0, st.session_state.img_idx)

with c4:
    if st.button("Next Img ⟶"):
        st.session_state.img_idx += 1
        st.session_state.img_idx = min(max(0, num_imgs - 1), st.session_state.img_idx)

# ========= DISPLAY =========
st.markdown(f"### Row {st.session_state.row_idx + 1} / {len(df_view)}")
if st.session_state.filtered_idx is not None:
    st.caption(f"Filtered from original rows: {orig_idxs[st.session_state.row_idx]}")

left, right = st.columns([1, 1])

with left:
    st.subheader("Tweet Text")
    tweet_text = row.get(text_col, "") if text_col else ""
    st.write(tweet_text if isinstance(tweet_text, str) else "")

    # tampilkan metadata yang sering ada (aman kalau tidak ada)
    meta_keys = ["tweet_id", "created_at", "username", "label", "query"]
    meta = {k: row.get(k, "") for k in meta_keys if k in row.index}
    if meta:
        st.subheader("Metadata")
        st.json(meta)

with right:
    st.subheader("Image")
    if num_imgs == 0:
        st.info("No image for this row.")
    else:
        st.caption(f"Image {st.session_state.img_idx + 1} / {num_imgs}")
        img_path = paths[st.session_state.img_idx]
        img = safe_open_image(img_path)
        if img is None:
            st.warning(f"Image not found / cannot open: {img_path}")
        else:
            st.image(img, use_container_width=True)
        st.code(img_path, language="text")
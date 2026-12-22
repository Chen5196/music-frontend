
import os
import requests
import streamlit as st
from dotenv import load_dotenv

# 本機開發時載入 .env；雲端部署則優先讀取 st.secrets / 環境變數
load_dotenv()


def get_fastapi_url() -> str | None:
    url = None
    try:
        if "FASTAPI_URL" in st.secrets:
            url = st.secrets["FASTAPI_URL"]
    except Exception:
        url = None

    url = url or os.getenv("FASTAPI_URL")
    if not url:
        return None
    return str(url).rstrip("/")


FASTAPI_URL = get_fastapi_url()

st.set_page_config(page_title="音樂推薦系統", layout="wide")
st.title("🎵 音樂推薦系統")

if not FASTAPI_URL:
    st.error(
        "尚未設定 `FASTAPI_URL`。請在本機 `.env` 或 Streamlit Community Cloud 的 "
        "**Settings → Secrets** 填入 `FASTAPI_URL = \"https://你的後端.onrender.com\"`。"
    )
    st.stop()


@st.cache_data(ttl=60)
def fetch_users(base_url: str, timeout: int = 15):
    resp = requests.get(f"{base_url}/users/", timeout=timeout)
    resp.raise_for_status()
    return resp.json()


tab1, tab2 = st.tabs(["探索所有歌曲", "推薦與歌曲清單"])

# Tab 1: 探索所有歌曲
with tab1:
    st.subheader("探索所有歌曲")
    st.write("請輸入您想查詢的歌曲範圍：")

    skip_input = st.number_input(
        "從第幾首開始查詢 (Skip)：",
        min_value=0,
        value=0,
        step=1,
        help="輸入要跳過的歌曲數量，從 0 開始",
    )
    limit_input = st.number_input(
        "顯示多少首歌曲 (Limit)：",
        min_value=1,
        value=10,
        step=1,
        help="輸入要顯示的歌曲數量，至少為 1",
    )

    if st.button(f"🔍 取得歌曲 (跳過 {skip_input} 首，顯示 {limit_input} 首)"):
        data = None
        request_ok = False

        try:
            songs_response = requests.get(
                f"{FASTAPI_URL}/songs",
                params={"skip": skip_input, "limit": limit_input},
                timeout=30,
            )
            if songs_response.status_code == 200:
                data = songs_response.json()
                request_ok = True
            else:
                st.error(
                    f"後端回傳錯誤狀態碼：`{songs_response.status_code}` — "
                    f"{songs_response.text[:200]}"
                )
        except requests.exceptions.RequestException as e:
            st.error(f"無法連線至後端伺服器: {e}")

        if request_ok:
            if data:
                st.write(f"以下是從 **{skip_input}** 首開始，共 **{len(data)}** 首歌曲：")
                cols = st.columns(5)
                for idx, item in enumerate(data):
                    song = item["song"]
                    artist_name = item["artist_name"]
                    col = cols[idx % 5]

                    with col:
                        st.markdown(
                            f"""
                            <div style='border: 1px solid #ddd; padding: 16px; border-radius: 12px; margin-bottom: 12px; background-color: #f9f9f9; height: 220px; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 2px 2px 5px rgba(0,0,0,0.1);'>
                                <h4 style='margin: 0; font-size: 18px; color: #333;'>🎵 {song['song_title']}</h4>
                                <p style='margin: 0; font-size: 14px; color: #555;'><b>藝人:</b> {artist_name}</p>
                                <p style='margin: 0; font-size: 12px; color: #777;'>歌曲 ID: <code>{song['song_id']}</code></p>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
            else:
                st.info("ℹ️ 系統目前沒有歌曲資料，或您輸入的範圍無結果。")

# Tab 2: 推薦與歌曲清單
with tab2:
    st.header("🎧 使用者推薦與歌曲瀏覽")
    user_ids = []

    try:
        user_ids = fetch_users(FASTAPI_URL)[:10]
    except requests.exceptions.ConnectionError:
        st.error("❌ 無法連線到後端服務，請檢查網路或 FastAPI 狀態。")
    except requests.exceptions.HTTPError as e:
        code = e.response.status_code if e.response is not None else "unknown"
        st.warning(f"⚠️ 無法取得使用者列表，推薦功能可能受限。HTTP 狀態碼：`{code}`")
    except Exception as e:
        st.error(f"❌ 取得使用者 ID 時發生錯誤：`{e}`")

    selected_user = st.selectbox(
        "請選擇一位使用者來獲取推薦：",
        user_ids if user_ids else ["無可用使用者"],
    )

    if st.button("🚀 取得推薦歌曲") and selected_user and selected_user != "無可用使用者":
        data = None
        request_ok = False

        try:
            rec_response = requests.get(
                f"{FASTAPI_URL}/users/{selected_user}/recommendations",
                timeout=30,
            )
            if rec_response.status_code == 200:
                data = rec_response.json()
                request_ok = True
            else:
                st.error(
                    f"❌ 推薦請求失敗，HTTP 狀態碼：`{rec_response.status_code}`"
                )
        except requests.exceptions.ConnectionError:
            st.error("❌ 無法連線到 FastAPI 後端服務，請確認 Render 後端是否已啟動。")
        except requests.exceptions.Timeout:
            st.error("❌ 請求逾時，後端伺服器回應時間過長（若 Render 剛喚醒可再試一次）。")
        except Exception as e:
            st.error(f"❌ 發生未預期的錯誤：`{e}`")

        if request_ok:
            if data:
                st.write(f"以下是為使用者 **{selected_user}** 推薦的歌曲：")
                cols = st.columns(5)
                for idx, item in enumerate(data):
                    song = item["song"]
                    artist_name = item["artist_name"]
                    col = cols[idx % 5]

                    with col:
                        st.markdown(
                            f"""
                            <div style='border: 1px solid #ddd; padding: 16px; border-radius: 12px; margin-bottom: 12px; background-color: #f9f9f9; box-shadow: 2px 2px 5px rgba(0,0,0,0.1);'>
                                <h4 style='margin-bottom: 4px; font-size: 20px; color: #333;'>🎵 {song['song_title']}</h4>
                                <p style='margin: 0; font-size: 16px; color: #555;'><b>藝人：{artist_name}</b></p>
                            </div>
                            """,
                            unsafe_allow_html=True,
                        )
            else:
                st.info(f"ℹ️ 目前沒有為使用者 `{selected_user}` 找到推薦歌曲。")
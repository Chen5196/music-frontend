# main.py

import os
import streamlit as st
import requests
from dotenv import load_dotenv

# 載入 .env 檔案中的環境變數
load_dotenv()
FASTAPI_URL = os.getenv("FASTAPI_URL")

# 設定網頁標題與佈局模式
st.set_page_config(page_title="音樂推薦系統", layout="wide")
st.title("🎵 音樂推薦系統")
# main.py

# ... (前面已載入套件與設定)

# 建立兩個 tab
tab1, tab2 = st.tabs(["探索所有歌曲", "推薦與歌曲清單"])

# Tab 1: 探索所有歌曲
with tab1:
    st.subheader("探索所有歌曲")
    st.write("請輸入您想查詢的歌曲範圍：")
    
    # 用戶輸入 skip 數量，預設值為 0，最小值為 0
    skip_input = st.number_input(
        "從第幾首開始查詢 (Skip)：",
        min_value=0, value=0, step=1, help="輸入要跳過的歌曲數量，從 0 開始"
    )
    
    # 用戶輸入 limit 數量，預設值為 10，最小值為 1
    limit_input = st.number_input(
        "顯示多少首歌曲 (Limit)：",
        min_value=1, value=10, step=1, help="輸入要顯示的歌曲數量，至少為 1"
    )
    # main.py

# ... (前面已載入 Tab 1 設定)

            # 修改按鈕文本以反映動態查詢
    if st.button(f"🔍 取得歌曲 (跳過 {skip_input} 首，顯示 {limit_input} 首)"):
        try:
            # 向 /songs 端點發送請求，並使用用戶輸入的 skip 和 limit
            songs_response = requests.get(
                 f"{FASTAPI_URL}/songs",
                params={"skip": skip_input, "limit": limit_input}
            )
            if songs_response.status_code == 200:
                data = songs_response.json()
                
        except requests.exceptions.RequestException as e:
            st.error(f"無法連線至後端伺服器: {e}")

        # 顯示結果
        if data:  # 檢查是否有歌曲資料
            st.write(f"以下是從 **{skip_input}** 首開始，共 **{limit_input}** 首歌曲：")
            
            # 建立 5 個並排的欄位，用於網格佈局，展現歌曲卡片
            cols = st.columns(5)
            for idx, item in enumerate(data):
                song = item["song"]
                artist_name = item["artist_name"]
                col = cols[idx % 5]
                
                with col:  # 在當前確到別的欄位中放置歌曲卡片
                    # 使用 st.markdown() 和 HTML/CSS 創建歌曲卡片
                    st.markdown(f"""
                        <div style='border: 1px solid #ddd; padding: 16px; border-radius: 12px; margin-bottom: 12px; background-color: #f9f9f9; height: 220px; display: flex; flex-direction: column; justify-content: space-between; box-shadow: 2px 2px 5px rgba(0,0,0,0.1);'>
                            <h4 style='margin: 0; font-size: 18px; color: #333;'>🎵 {song['song_title']}</h4>
                            <p style='margin: 0; font-size: 14px; color: #555;'><b>藝人:</b> {artist_name}</p>
                            <p style='margin: 0; font-size: 12px; color: #777;'>歌曲 ID: `{song['song_id']}`</p>
                        </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("ℹ️ 系統目前沒有歌曲資料，或您輸入的範圍無結果。")

# main.py

# ...

# Tab 2: 推薦與歌曲清單
with tab2:
    st.header("🎧 使用者推薦與歌曲瀏覽")
    user_ids = []

    try:
        # 嘗試從 FastAPI 後端獲取前 10 位使用者 ID，作為下拉選單的選項
        user_list_resp = requests.get(f"{FASTAPI_URL}/users/")
        if user_list_resp.status_code == 200:
            user_ids = user_list_resp.json()[:10]
        else:
            st.warning(f"⚠️ 無法取得使用者列表，推薦功能可能受限。HTTP 狀態碼：`{user_list_resp.status_code}`")
    except requests.exceptions.ConnectionError:
        st.error("❌ 無法連線到後端服務，請檢查網路或 FastAPI 狀態。")
    except Exception as e:
        st.error(f"❌ 取得使用者 ID 時發生錯誤：`{e}`")

    # 讓使用者從下拉選單中選擇一位使用者
    # 如果 user_ids 為空，選單會是空的，並提示使用者
    selected_user = st.selectbox("請選擇一位使用者來獲取推薦：",user_ids if user_ids else ["無可用使用者"])
    data = None
    # 點擊按鈕且有使用者被選擇時才執行推薦請求
    if st.button("🚀 取得推薦歌曲") and selected_user and selected_user != "無可用使用者":
        try:
            # 向 FastAPI 後端的特定使用者推薦端點發送請求
            rec_response = requests.get(f"{FASTAPI_URL}/users/{selected_user}/recommendations")
            if rec_response.status_code == 200:
                data = rec_response.json()
        except requests.exceptions.ConnectionError:
            st.error("❌ 無法連線到 FastAPI 後端服務，請確認後端是否已啟動（Port 9200 或 FastAPI 服務）。")
        except requests.exceptions.Timeout:
            st.error("❌ 請求逾時，後端伺服器回應時間過長，請稍後再試。")
        except Exception as e:
            st.error(f"❌ 發生未預期的錯誤：`{e}`")
        # ...
        if data: # 檢查是否有推薦歌曲
            st.write(f"以下是為使用者 **{selected_user}** 推薦的歌曲：")
            
            cols = st.columns(5) # 建立 5 個並排的欄位
            
            # 週歷推薦歌曲並格式化顯示
            for idx, item in enumerate(data):
                song = item["song"]
                artist_name = item["artist_name"]
                col = cols[idx % 5]
                
                with col: # 在當前循環到的欄位中放置歌曲卡片
                    # st.markdown() 創建「歌曲卡片」
                    st.markdown(f"""
                        <div style='border: 1px solid #ddd; padding: 16px; border-radius: 12px; margin-bottom: 12px; background-color: #f9f9f9; box-shadow: 2px 2px 5px rgba(0,0,0,0.1);'>
                            <h4 style='margin-bottom: 4px; font-size: 20px; color: #333;'>🎵 {song['song_title']} </h4>
                            <p style='margin: 0; font-size: 16px; color: #555;'><b>藝人：{artist_name}</b></p>
                        </div>
                    """, unsafe_allow_html=True) # 必須設定為 True 才能渲染 HTML
        else:
            st.info(f"ℹ️ 目前沒有為使用者 `{selected_user}` 找到推薦歌曲。")

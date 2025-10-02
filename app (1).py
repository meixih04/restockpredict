import streamlit as st
import pandas as pd

st.set_page_config(page_title="补货与物流方式计算", layout="wide")

st.title("📦 补货与物流方式计算系统")

# Step 1: 上传三个文件
st.sidebar.header("上传文件")
file_restock = st.sidebar.file_uploader("上传 restock_final_sold_vs_sold(1).xlsx", type=["xlsx"])
file_mapping = st.sidebar.file_uploader("上传 在仓在途.csv", type=["csv"])
file_batch = st.sidebar.file_uploader("上传 表格-SKU码-批总量(1).xlsx", type=["xlsx"])

def calc_10day_sales(row):
    """
    根据日均销量和增长系数，计算未来10天的累计销量
    day1 = 日均销量 * (1+增长系数)
    day2 = 日均销量 * (1+增长系数)^2
    ...
    day10 = 日均销量 * (1+增长系数)^10
    """
    daily_sales = row["日均销量"]
    growth = row["增长系数"]
    total = 0
    for day in range(1, 11):
        total += daily_sales * (1 + growth) ** day
    return total

if file_restock and file_mapping and file_batch:
    # 读取文件
    df_restock = pd.read_excel(file_restock)
    df_mapping = pd.read_csv(file_mapping)
    df_batch = pd.read_excel(file_batch)

    st.subheader("📄 原始数据预览")
    st.write("👉 restock_final_sold_vs_sold(1).xlsx")
    st.dataframe(df_restock.head())
    st.write("👉 在仓在途.csv")
    st.dataframe(df_mapping.head())
    st.write("👉 表格-SKU码-批总量(1).xlsx")
    st.dataframe(df_batch.head())

    # Step 2: 计算10日累计销量
    df_restock = df_restock.copy()
    df_restock["10日累计销量"] = df_restock.apply(calc_10day_sales, axis=1)

    # 判断是否需要空运补货
    df_restock["是否需要空运"] = (df_restock["最终补货量"] > 0) & (df_restock["10日累计销量"] > df_restock["当前库存"])
    df_restock["物流方式"] = df_restock["是否需要空运"].apply(lambda x: "空运(20天)" if x else "海运/待定(30天)")

    # 只筛选需要空运的数据
    df_air = df_restock[df_restock["是否需要空运"]].copy()

    # 关联 Variation Name 和 Seller SKU
    df_air = df_air.merge(df_mapping, left_on="Variation Name", right_on="name", how="left")

    # 提取 SKU编码（Seller SKU 前6位）
    df_air["SKU编码"] = df_air["Seller SKU"].str[:6]

    # 关联 SKU 批总量
    df_air = df_air.merge(df_batch, on="SKU编码", how="left")

    # 输出结果
    st.subheader("✈️ 需要空运补货的产品")
    st.dataframe(df_air)

    # 提供下载
    @st.cache_data
    def convert_df(df):
        return df.to_csv(index=False).encode("utf-8-sig")

    csv = convert_df(df_air)
    st.download_button(
        label="📥 下载空运补货清单 CSV",
        data=csv,
        file_name="空运补货清单.csv",
        mime="text/csv",
    )
else:
    st.warning("请在左侧上传三个文件以继续计算。")

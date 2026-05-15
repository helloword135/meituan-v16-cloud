import streamlit as st
import pandas as pd
from io import BytesIO

from business_dashboard_v16 import (
    get_supabase_client,
    init_database,
    load_history_from_cloud,
    upsert_daily_to_cloud,
    calculate_dashboard,
    get_history_status,
    delete_project_data,
)


st.set_page_config(
    page_title="美团BI计算工具 V16 云历史库版",
    layout="wide"
)

st.title("美团BI计算工具 V16 云历史库版")
st.caption("上传当天导出文件，系统自动保存到云历史库；后续生成经营看板时不需要反复上传历史数据库。")

with st.sidebar:
    st.header("项目设置")
    project_code = st.text_input(
        "项目/城市编码",
        value="yucheng",
        help="用于区分不同城市或不同用户的数据，例如 yucheng、yongcheng。"
    )

    st.warning("不同城市必须使用不同项目编码，否则历史数据会混在一起。")

    if st.button("初始化云数据库表"):
        try:
            client = get_supabase_client()
            init_database(client)
            st.success("初始化完成。")
        except Exception as e:
            st.error("初始化失败。")
            st.exception(e)

    if st.button("查看云历史库状态"):
        try:
            client = get_supabase_client()
            status = get_history_status(client, project_code)
            st.write(status)
        except Exception as e:
            st.error("读取状态失败。")
            st.exception(e)

    danger = st.checkbox("我确认要清空当前项目历史库")
    if danger:
        if st.button("清空当前项目历史库", type="primary"):
            try:
                client = get_supabase_client()
                delete_project_data(client, project_code)
                st.success(f"已清空项目 {project_code} 的历史数据。")
            except Exception as e:
                st.error("清空失败。")
                st.exception(e)


st.subheader("第一步：上传当天导出文件")
daily_file = st.file_uploader(
    "上传当天导出Excel文件",
    type=["xlsx", "xls"],
    key="daily_file"
)

st.subheader("第二步：上传BD门店明细")
bd_file = st.file_uploader(
    "上传BD门店明细.xlsx",
    type=["xlsx", "xls"],
    key="bd_file"
)

col1, col2, col3 = st.columns(3)

with col1:
    save_to_cloud = st.button("保存当天数据到云历史库", type="primary")

with col2:
    generate_dashboard = st.button("生成经营看板")

with col3:
    download_history = st.button("下载当前云历史库")


if save_to_cloud:
    if daily_file is None:
        st.error("请先上传当天导出文件。")
    else:
        try:
            client = get_supabase_client()
            inserted_count = upsert_daily_to_cloud(client, project_code, daily_file)
            st.success(f"当天数据已保存/覆盖到云历史库，共处理 {inserted_count} 行。")
            status = get_history_status(client, project_code)
            st.write("当前云历史库状态：")
            st.write(status)
        except Exception as e:
            st.error("保存失败，请检查文件字段或 Supabase 配置。")
            st.exception(e)


if generate_dashboard:
    if bd_file is None:
        st.error("请先上传BD门店明细.xlsx。")
    else:
        try:
            client = get_supabase_client()
            history_df = load_history_from_cloud(client, project_code)

            if history_df.empty:
                st.error("当前项目云历史库为空，请先上传当天导出文件并保存。")
            else:
                bd_df = pd.read_excel(bd_file)
                result = calculate_dashboard(history_df, bd_df)

                st.success("经营看板生成完成。")
                st.subheader("经营看板预览")
                st.dataframe(result, use_container_width=True)

                output = BytesIO()
                with pd.ExcelWriter(output, engine="openpyxl") as writer:
                    result.to_excel(writer, index=False, sheet_name="经营看板")
                output.seek(0)

                st.download_button(
                    label="下载 business_dashboard.xlsx",
                    data=output.getvalue(),
                    file_name="business_dashboard.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )

        except Exception as e:
            st.error("生成失败，请检查BD门店明细或历史库字段。")
            st.exception(e)


if download_history:
    try:
        client = get_supabase_client()
        history_df = load_history_from_cloud(client, project_code)

        if history_df.empty:
            st.warning("当前项目云历史库为空。")
        else:
            st.subheader("当前云历史库预览")
            st.dataframe(history_df, use_container_width=True)

            output = BytesIO()
            with pd.ExcelWriter(output, engine="openpyxl") as writer:
                history_df.to_excel(writer, index=False, sheet_name="history")
            output.seek(0)

            st.download_button(
                label="下载 history.xlsx",
                data=output.getvalue(),
                file_name="history.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )

    except Exception as e:
        st.error("下载历史库失败。")
        st.exception(e)

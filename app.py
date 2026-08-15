import pandas as pd
import streamlit as st
import altair as alt
import matplotlib.pyplot as plt


st.set_page_config(layout="wide", page_title="StartUp Analysis")


# Data Loading & Preprocessing
df = pd.read_csv('startup_cleaned.csv')
df['date'] = pd.to_datetime(df['date'], errors='coerce')
df['month'] = df['date'].dt.month
df['year'] = df['date'].dt.year

df['round'] = df['round'].str.replace(r'\s*/\s*', ' / ', regex=True).str.strip()
df['startup'] = df['startup'].str.replace(r'["\']', "", regex=True).str.strip()


# 1. Overall Analysis View
def load_overall_analysis():
    st.title("Overall Analysis")

    # Key Metrics
    total_funding = df['amount'].sum()
    max_funding = df['amount'].max()
    avg_funding = df['amount'].mean()
    funded_startups = df['startup'].nunique()

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total", f"{total_funding:,.0f} Cr")
    with col2:
        st.metric("Max", f"{max_funding:,.1f} Cr")
    with col3:
        st.metric("Avg", f"{avg_funding:,.0f} Cr")
    with col4:
        st.metric("Funded Startups", funded_startups)

    st.markdown("---")

    # Funding Trend Analysis
    st.subheader("Funding Trend Analysis")
    trend_type = st.radio("Select Trend View", ["Monthly", "Quarterly", "Yearly"], horizontal=True)
    selected_option = st.selectbox('Select Type', ['Total', 'Count'], key='overall_type')

    temp_df = df.copy()
    temp_df['date'] = pd.to_datetime(temp_df['date'])

    if trend_type == "Monthly":
        temp_df['period'] = temp_df['date'].dt.to_period('M').astype(str)
    elif trend_type == "Quarterly":
        temp_df['period'] = temp_df['date'].dt.to_period('Q').astype(str)
    else:
        temp_df['period'] = temp_df['date'].dt.year.astype(str)

    if selected_option == 'Total':
        trend_data = temp_df.groupby('period')['amount'].sum()
    else:
        trend_data = temp_df.groupby('period')['amount'].count()

    st.line_chart(trend_data)

    st.markdown("---")

    # Top Sectors & Top Cities
    col_sec, col_city = st.columns(2)

    with col_sec:
        st.subheader("Top Sectors")
        top_sectors = df.groupby('vertical')['amount'].sum().sort_values(ascending=False).head(5)
        st.bar_chart(top_sectors)

    with col_city:
        st.subheader("Top Cities")
        top_cities = df.groupby('city')['amount'].sum().sort_values(ascending=False).head(5)
        st.bar_chart(top_cities)

    st.markdown("---")

    # Funding Stage Breakdown
    st.subheader("Funding Stage Breakdown")
    col_stage1, col_stage2 = st.columns(2)

    with col_stage1:
        st.markdown("**Top Funding Rounds by Total Capital (Cr)**")
        stage_funding = (
            df.groupby("round")["amount"]
            .sum()
            .reset_index()
            .sort_values(by="amount", ascending=False)
            .head(6)
        )

        stage_bar = (
            alt.Chart(stage_funding)
            .mark_bar()
            .encode(
                x=alt.X("amount:Q", title="Total Amount (Cr)"),
                y=alt.Y("round:N", title="Round Type", sort="-x"),
                color=alt.Color("round:N", legend=None),
            )
            .properties(height=300)
        )
        st.altair_chart(stage_bar, use_container_width=True)

    with col_stage2:
        st.markdown("**Round Count Share**")
        stage_count = (
            df.groupby("round")["startup"]
            .count()
            .reset_index()
            .rename(columns={"startup": "count"})
            .sort_values(by="count", ascending=False)
            .head(6)
        )

        stage_donut = (
            alt.Chart(stage_count)
            .mark_arc(innerRadius=50)
            .encode(
                theta=alt.Theta(field="count", type="quantitative"),
                color=alt.Color(field="round", type="nominal", title="Round Type"),
                tooltip=["round", "count"],
            )
            .properties(height=300)
        )
        st.altair_chart(stage_donut, use_container_width=True)


# 2. Startup Details View
def load_startup_details(startup):
    startup_df = df[df['startup'] == startup]

    st.title(startup)

    if startup_df.empty:
        st.warning("No funding data found for this startup.")
        return

    sector = startup_df['vertical'].iloc[0] if 'vertical' in startup_df.columns and not startup_df['vertical'].dropna().empty else "N/A"
    city = startup_df['city'].iloc[0] if 'city' in startup_df.columns and not startup_df['city'].dropna().empty else "N/A"
    total_startup_funding = round(startup_df['amount'].sum(), 2)
    num_rounds = startup_df.shape[0]

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Funding", f"{total_startup_funding:,} Cr")
    with col2:
        st.metric("Funding Rounds", num_rounds)
    with col3:
        st.metric("Primary Sector", str(sector))
    with col4:
        st.metric("City", str(city))

    st.markdown("---")

    if num_rounds > 1:
        st.subheader("Funding per Round")
        round_chart_data = startup_df.set_index('round')['amount']
        st.bar_chart(round_chart_data)
        st.markdown("---")

    st.subheader("Funding History & Investors")
    display_cols = ['date', 'round', 'investors', 'amount', 'city']
    available_cols = [col for col in display_cols if col in startup_df.columns]
    st.dataframe(startup_df[available_cols].reset_index(drop=True), use_container_width=True)

    st.markdown("---")

    st.subheader("Funding Analysis")
    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("**Funding Over Time**")
        timeline = startup_df.sort_values('date')
        fig, ax = plt.subplots()
        ax.bar(timeline['date'].dt.strftime('%Y-%m'), timeline['amount'])
        ax.set_ylabel("Amount (Cr)")
        plt.xticks(rotation=45)
        st.pyplot(fig)

    with col_b:
        st.markdown("**Investors Share**")
        fig2, ax2 = plt.subplots()
        investor_counts = startup_df['investors'].value_counts()
        ax2.pie(investor_counts, labels=investor_counts.index, autopct="%1.1f%%")
        st.pyplot(fig2)

def load_investor_details(investor_name):
    st.title(investor_name)
    investor_df = df[df['investors'].str.contains(investor_name, na=False)]

    if investor_df.empty:
        st.warning("No funding data found for this investor.")
        return

    total_invested = investor_df['amount'].sum()
    num_startups = investor_df['startup'].nunique()

    top_startups = investor_df.groupby('startup')['amount'].sum().sort_values(ascending=False).head(5)

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Investment", f"{total_invested:,.2f} Cr")
    with col2:
        st.metric("Unique Startups", num_startups)
    with col3:
        top_sector = investor_df['vertical'].mode()[0] if not investor_df['vertical'].dropna().empty else "N/A"
        st.metric("Top Sector", top_sector)

    st.markdown("---")
    st.subheader("Top Startups Invested In")

    df_top = top_startups.reset_index()
    chart = (
        alt.Chart(df_top)
        .mark_bar(color='#4fa8e0')
        .encode(
            x=alt.X('amount:Q', title='Amount (Cr)'),
            y=alt.Y('startup:N', sort='-x', title='Startup')
        )
        .properties(height=200)
    )
    st.altair_chart(chart, use_container_width=True)

    st.markdown("---")

    st.subheader("Recent Investments")
    display_cols = ['date', 'startup', 'vertical', 'round', 'amount']
    available_cols = [col for col in display_cols if col in investor_df.columns]
    st.dataframe(investor_df[available_cols].reset_index(drop=True), use_container_width=True)


def load_startup_comparison():
    st.title("Startup Comparison")

    df_clean = df.copy()
    df_clean["startup"] = (
        df_clean["startup"]
        .str.replace(r'["\']', "", regex=True)
        .str.strip()
    )

    startup_list = sorted(df_clean["startup"].dropna().unique().tolist())

    col_select1, col_select2 = st.columns(2)
    with col_select1:
        startup1 = st.selectbox("Select First Startup", startup_list, index=0)
    with col_select2:
        default_index = 1 if len(startup_list) > 1 else 0
        startup2 = st.selectbox("Select Second Startup", startup_list, index=default_index)

    if startup1 == startup2:
        st.info("Select two different startups to perform a side-by-side comparison.")
        return

    df1 = df_clean[df_clean["startup"] == startup1]
    df2 = df_clean[df_clean["startup"] == startup2]

    st.markdown("---")

    # Key Metrics Comparison
    st.subheader("Key Metrics Comparison")
    m1, m2 = st.columns(2)

    with m1:
        st.markdown(f"### {startup1}")
        st.metric("Total Funding", f"{df1['amount'].sum():,.2f} Cr")
        st.metric("Funding Rounds", df1.shape[0])
        st.metric(
            "Primary Sector",
            df1["vertical"].iloc[0] if not df1.empty and not df1['vertical'].dropna().empty else "N/A"
        )
        st.metric("City", df1["city"].iloc[0] if not df1.empty and not df1['city'].dropna().empty else "N/A")

    with m2:
        st.markdown(f"### {startup2}")
        st.metric("Total Funding", f"{df2['amount'].sum():,.2f} Cr")
        st.metric("Funding Rounds", df2.shape[0])
        st.metric(
            "Primary Sector",
            df2["vertical"].iloc[0] if not df2.empty and not df2['vertical'].dropna().empty else "N/A"
        )
        st.metric("City", df2["city"].iloc[0] if not df2.empty and not df2['city'].dropna().empty else "N/A")

    st.markdown("---")

    # Comparison Graphs
    st.subheader("Visual Comparison")
    col_g1, col_g2 = st.columns(2)

    with col_g1:
        st.markdown("**Total Funding Comparison (Cr)**")
        comparison_data = pd.DataFrame(
            {
                "Startup": [startup1, startup2],
                "Total Amount (Cr)": [df1["amount"].sum(), df2["amount"].sum()],
            }
        )

        bar_chart = (
            alt.Chart(comparison_data)
            .mark_bar()
            .encode(
                x=alt.X("Startup:N", axis=alt.Axis(labelAngle=0)),
                y=alt.Y("Total Amount (Cr):Q"),
                color=alt.Color("Startup:N", legend=None),
            )
            .properties(height=300)
        )
        st.altair_chart(bar_chart, use_container_width=True)

    with col_g2:
        st.markdown("**Funding Over Time**")
        df1_time = df1[["date", "amount"]].copy()
        df1_time["Startup"] = startup1

        df2_time = df2[["date", "amount"]].copy()
        df2_time["Startup"] = startup2

        combined_time = pd.concat([df1_time, df2_time])
        combined_time["date"] = pd.to_datetime(combined_time["date"])

        line_chart = (
            alt.Chart(combined_time)
            .mark_line(point=True)
            .encode(
                x=alt.X("date:T", title="Date"),
                y=alt.Y("amount:Q", title="Amount (Cr)"),
                color="Startup:N",
            )
            .properties(height=300)
        )
        st.altair_chart(line_chart, use_container_width=True)

    st.markdown("---")

    # Investment History Comparison
    st.subheader("Investment History Comparison")
    c1, c2 = st.columns(2)

    display_cols = ["date", "round", "investors", "amount"]
    avail1 = [col for col in display_cols if col in df1.columns]
    avail2 = [col for col in display_cols if col in df2.columns]

    with c1:
        st.write(f"**{startup1}**")
        st.dataframe(df1[avail1].reset_index(drop=True), use_container_width=True)

    with c2:
        st.write(f"**{startup2}**")
        st.dataframe(df2[avail2].reset_index(drop=True), use_container_width=True)


option = st.sidebar.selectbox(
    "Select Option",
    ["Overall Analysis", "Startup Analysis", "Investor Analysis", "Startup Comparison"]
)

if option == "Overall Analysis":
    load_overall_analysis()

elif option == "Startup Analysis":
    selected_startup = st.sidebar.selectbox("Select StartUp", sorted(df['startup'].dropna().unique().tolist()))
    if st.sidebar.button("Find StartUp Details"):
        load_startup_details(selected_startup)

elif option == "Investor Analysis":
    raw_investors = df['investors'].dropna().str.split(',').explode().str.strip()
    investor_list = sorted(list(set(raw_investors[raw_investors != ''])))

    selected_investor = st.sidebar.selectbox("Select Investor", investor_list)
    if st.sidebar.button("Find Investor Details"):
        load_investor_details(selected_investor)

elif option == "Startup Comparison":
    load_startup_comparison()
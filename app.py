import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import os

# Import core analytics engine
from data_processor import load_and_validate_data, calculate_diagnostics, get_department_summary, get_job_role_summary

# Set page layout and config
st.set_page_config(
    page_title="Palo Alto Networks - Burnout & Engagement Diagnostics",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom premium CSS for styling
st.markdown("""
    <style>
        /* General page layout modifications */
        .main {
            background-color: #0d1117;
            color: #c9d1d9;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        
        /* Metric Card styling */
        .metric-container {
            background: linear-gradient(135deg, #161b22 0%, #0d1117 100%);
            border: 1px solid #30363d;
            border-radius: 12px;
            padding: 20px;
            text-align: center;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
            transition: all 0.3s ease;
            margin-bottom: 10px;
        }
        .metric-container:hover {
            transform: translateY(-2px);
            border-color: #ff5722;
        }
        .metric-value {
            font-size: 2.2rem;
            font-weight: 700;
            color: #ffffff;
            margin-bottom: 5px;
        }
        .metric-label {
            font-size: 0.9rem;
            font-weight: 500;
            color: #8b949e;
            text-transform: uppercase;
            letter-spacing: 0.05em;
        }
        
        /* Alerts styling */
        .alert-card {
            background-color: #1c1515;
            border-left: 6px solid #f85149;
            border-radius: 6px;
            padding: 15px;
            margin-bottom: 15px;
            border-top: 1px solid #30363d;
            border-right: 1px solid #30363d;
            border-bottom: 1px solid #30363d;
        }
        .alert-title {
            font-weight: 700;
            color: #f85149;
            margin-bottom: 8px;
            font-size: 1.1rem;
            display: flex;
            align-items: center;
        }
        .alert-text {
            color: #c9d1d9;
            font-size: 0.95rem;
            line-height: 1.5;
        }
        
        /* Custom titles and sections */
        .section-header {
            font-size: 1.8rem;
            font-weight: 600;
            color: #ffffff;
            border-bottom: 2px solid #21262d;
            padding-bottom: 8px;
            margin-top: 25px;
            margin-bottom: 20px;
        }
        
        .sub-header {
            font-size: 1.3rem;
            font-weight: 500;
            color: #58a6ff;
            margin-top: 15px;
            margin-bottom: 10px;
        }
    </style>
""", unsafe_allow_html=True)

# Load data with caching for fast navigation
@st.cache_data
def get_processed_data():
    file_path = "palo_alto_networks.csv"
    if not os.path.exists(file_path):
        # Fallback if app run in different directory
        file_path = "C:/Users/SACHIN/.gemini/antigravity-ide/scratch/palo_alto_networks_burnout_diagnostic/palo_alto_networks.csv"
    raw_df = load_and_validate_data(file_path)
    return calculate_diagnostics(raw_df)

try:
    df_all = get_processed_data()
except Exception as e:
    st.error(f"Error loading dataset: {e}")
    st.stop()

# --- SIDEBAR FILTERS ---
st.sidebar.image("https://raw.githubusercontent.com/wikipedia/commons/e/e0/Palo_Alto_Networks_logo.svg", width=180)
st.sidebar.markdown("### 🛡️ Diagnostic Control Panel")

# 1. Department Filter
departments = sorted(df_all['Department'].unique())
selected_depts = st.sidebar.multiselect(
    "Select Department(s)",
    options=departments,
    default=departments
)

# 2. Job Role Filter
roles_in_selected_depts = sorted(df_all[df_all['Department'].isin(selected_depts)]['JobRole'].unique()) if selected_depts else []
selected_roles = st.sidebar.multiselect(
    "Select Job Role(s)",
    options=roles_in_selected_depts,
    default=roles_in_selected_depts
)

# 3. Overtime Filter
ot_option = st.sidebar.radio(
    "Overtime Requirement",
    options=["All Employees", "Works Overtime (Yes)", "No Overtime (No)"]
)

# 4. Tenure Range Selector
min_tenure = int(df_all['YearsAtCompany'].min())
max_tenure = int(df_all['YearsAtCompany'].max())
selected_tenure_range = st.sidebar.slider(
    "Years at Company (Tenure)",
    min_value=min_tenure,
    max_value=max_tenure,
    value=(min_tenure, max_tenure)
)

# 5. Engagement Index Threshold Selector
engagement_threshold = st.sidebar.slider(
    "Engagement Index Filter (%)",
    min_value=0,
    max_value=100,
    value=(0, 100)
)

# Apply filters
df = df_all.copy()
if selected_depts:
    df = df[df['Department'].isin(selected_depts)]
if selected_roles:
    df = df[df['JobRole'].isin(selected_roles)]
    
if ot_option == "Works Overtime (Yes)":
    df = df[df['OverTime'] == 'Yes']
elif ot_option == "No Overtime (No)":
    df = df[df['OverTime'] == 'No']
    
df = df[(df['YearsAtCompany'] >= selected_tenure_range[0]) & (df['YearsAtCompany'] <= selected_tenure_range[1])]
df = df[(df['EngagementIndex'] >= engagement_threshold[0]) & (df['EngagementIndex'] <= engagement_threshold[1])]

# --- MAIN APP INTERFACE ---
st.markdown("<h1 style='color: #ffffff; margin-bottom: 5px;'>Employee Engagement, Satisfaction, & Burnout Diagnostics</h1>", unsafe_allow_html=True)
st.markdown("<p style='color: #8b949e; font-size: 1.15rem; margin-top: 0px;'>Proactive Risk Engine and Workforce Well-Being Dashboard | Palo Alto Networks HR Diagnostics</p>", unsafe_allow_html=True)

# Safety check if filters return empty
if len(df) == 0:
    st.warning("⚠️ No employee records match the active control panel filters. Adjust your selections.")
    st.stop()

# --- TOP LEVEL KPIS ---
kpi_cols = st.columns(5)

with kpi_cols[0]:
    st.markdown(f"""
        <div class="metric-container">
            <div class="metric-value">{len(df)}</div>
            <div class="metric-label">Monitored Staff</div>
        </div>
    """, unsafe_allow_html=True)
    
with kpi_cols[1]:
    avg_eng = df['EngagementIndex'].mean()
    st.markdown(f"""
        <div class="metric-container">
            <div class="metric-value">{avg_eng:.1f}%</div>
            <div class="metric-label">Avg Engagement</div>
        </div>
    """, unsafe_allow_html=True)
    
with kpi_cols[2]:
    high_burnout_pct = (df['BurnoutRisk'] == 'High').mean() * 100
    # Dynamic border color for burnout KPI
    color = "#f85149" if high_burnout_pct > 10 else "#58a6ff"
    st.markdown(f"""
        <div class="metric-container" style="border-left: 4px solid {color};">
            <div class="metric-value" style="color: {color};">{high_burnout_pct:.1f}%</div>
            <div class="metric-label">High Burnout Risk</div>
        </div>
    """, unsafe_allow_html=True)

with kpi_cols[3]:
    avg_stability = df['SatisfactionStability'].mean()
    st.markdown(f"""
        <div class="metric-container">
            <div class="metric-value">{avg_stability:.1f}%</div>
            <div class="metric-label">Satisfaction Stability</div>
        </div>
    """, unsafe_allow_html=True)

with kpi_cols[4]:
    avg_wlb = df['WorkLifeBalance'].mean()
    st.markdown(f"""
        <div class="metric-container">
            <div class="metric-value">{avg_wlb:.2f} / 4</div>
            <div class="metric-label">Work-Life Balance</div>
        </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Create structural tabs
tab1, tab2, tab3, tab4 = st.tabs([
    "📊 Engagement Health & Satisfaction", 
    "🔥 Burnout & Workload Risk", 
    "📈 Role & Career Stagnation", 
    "🚨 Manager Action Panel"
])

# ==================== TAB 1: ENGAGEMENT HEALTH ====================
with tab1:
    st.markdown("<div class='section-header'>Engagement Indices & Satisfaction Profiling</div>", unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("<div class='sub-header'>Satisfaction Dimensions Distribution</div>", unsafe_allow_html=True)
        # Reshape satisfaction columns to visualize distribution
        satisfactions = ['EnvironmentSatisfaction', 'JobSatisfaction', 'RelationshipSatisfaction', 'JobInvolvement']
        dist_data = []
        for col in satisfactions:
            counts = df[col].value_counts().reindex([1, 2, 3, 4], fill_value=0)
            pcts = (counts / len(df) * 100).round(1)
            for score in [1, 2, 3, 4]:
                dist_data.append({
                    'Dimension': col.replace('Satisfaction', ' Satisfaction'),
                    'Score': f"Level {score}",
                    'Percentage': pcts[score]
                })
        
        df_dist = pd.DataFrame(dist_data)
        
        # Plot stacked bar chart
        fig_dist = px.bar(
            df_dist,
            x='Percentage',
            y='Dimension',
            color='Score',
            orientation='h',
            color_discrete_map={
                'Level 1': '#f85149', # Red (Low)
                'Level 2': '#ff7b72', # Light Red/Orange
                'Level 3': '#58a6ff', # Light Blue
                'Level 4': '#388bfd'  # Darker Blue (High)
            },
            title="Proportion of Satisfaction Ratings (Scale 1-4)",
            category_orders={'Score': ['Level 1', 'Level 2', 'Level 3', 'Level 4']}
        )
        fig_dist.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#c9d1d9',
            xaxis=dict(gridcolor='#21262d', title_text="Percentage of Employees (%)"),
            yaxis=dict(title_text=""),
            legend=dict(title_text="Rating Score")
        )
        st.plotly_chart(fig_dist, use_container_width=True)
        
    with col2:
        st.markdown("<div class='sub-header'>Engagement Index (Staying vs. Leaving)</div>", unsafe_allow_html=True)
        # Compare engagement between attrition groups
        attrition_labels = {0: "Stayed (Active)", 1: "Left (Attrition)"}
        df_attr = df.copy()
        df_attr['AttritionStatus'] = df_attr['Attrition'].map(attrition_labels)
        
        fig_box = px.box(
            df_attr,
            x='AttritionStatus',
            y='EngagementIndex',
            color='AttritionStatus',
            color_discrete_map={
                "Stayed (Active)": "#58a6ff",
                "Left (Attrition)": "#f85149"
            },
            points="all",
            title="Engagement Index distribution by Historical Attrition"
        )
        fig_box.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#c9d1d9',
            yaxis=dict(gridcolor='#21262d', title_text="Engagement Index (%)"),
            xaxis=dict(title_text="Status"),
            showlegend=False
        )
        st.plotly_chart(fig_box, use_container_width=True)
        
    st.markdown("<div class='sub-header'>Engagement Index by Department & Job Role</div>", unsafe_allow_html=True)
    dept_role_eng = df.groupby(['Department', 'JobRole'])['EngagementIndex'].mean().reset_index()
    fig_bar_roles = px.bar(
        dept_role_eng.sort_values(by='EngagementIndex', ascending=True),
        x='EngagementIndex',
        y='JobRole',
        color='Department',
        color_discrete_sequence=px.colors.qualitative.Safe,
        title="Average Engagement Index by Job Role",
        orientation='h'
    )
    fig_bar_roles.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font_color='#c9d1d9',
        xaxis=dict(gridcolor='#21262d', title_text="Average Engagement Index (%)"),
        yaxis=dict(title_text="")
    )
    st.plotly_chart(fig_bar_roles, use_container_width=True)

# ==================== TAB 2: BURNOUT & WORKLOAD ====================
with tab2:
    st.markdown("<div class='section-header'>Burnout Diagnostics & Workload Pressure Analysis</div>", unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 1.2])
    
    with col1:
        st.markdown("<div class='sub-header'>Burnout Risk Breakdown</div>", unsafe_allow_html=True)
        # Burnout risk pie chart
        burnout_counts = df['BurnoutRisk'].value_counts().reindex(['Low', 'Medium', 'High'], fill_value=0).reset_index()
        
        fig_pie = px.pie(
            burnout_counts,
            values='count',
            names='BurnoutRisk',
            color='BurnoutRisk',
            color_discrete_map={
                'Low': '#388bfd',
                'Medium': '#ff7b72',
                'High': '#f85149'
            },
            hole=0.4,
            title="Distribution of Staff Burnout Risk"
        )
        fig_pie.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            font_color='#c9d1d9',
            legend=dict(orientation="h", yanchor="bottom", y=-0.2, xanchor="center", x=0.5)
        )
        st.plotly_chart(fig_pie, use_container_width=True)
        
    with col2:
        st.markdown("<div class='sub-header'>Work-Life Balance vs. Overtime Intensity</div>", unsafe_allow_html=True)
        # Grouped bar chart comparing engagement and WLB by overtime
        df_ot_wlb = df.groupby(['OverTime', 'WorkLifeBalance']).size().reset_index(name='Count')
        df_ot_wlb['Work-Life Balance'] = df_ot_wlb['WorkLifeBalance'].map({
            1: "1 - Poor", 2: "2 - Fair", 3: "3 - Good", 4: "4 - Excellent"
        })
        
        fig_ot_bar = px.bar(
            df_ot_wlb,
            x='Work-Life Balance',
            y='Count',
            color='OverTime',
            barmode='group',
            color_discrete_map={'Yes': '#ff7b72', 'No': '#58a6ff'},
            title="Staff Count by Work-Life Balance and Overtime Status",
            category_orders={'Work-Life Balance': ["1 - Poor", "2 - Fair", "3 - Good", "4 - Excellent"]}
        )
        fig_ot_bar.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#c9d1d9',
            yaxis=dict(gridcolor='#21262d', title_text="Employee Count"),
            xaxis=dict(title_text="")
        )
        st.plotly_chart(fig_ot_bar, use_container_width=True)

    st.markdown("<div class='sub-header'>High Burnout Risk Concentration by Job Role</div>", unsafe_allow_html=True)
    # Highlight roles with highest percentage of High Burnout Risk
    role_burnout = df.groupby('JobRole').apply(
        lambda x: (x['BurnoutRisk'] == 'High').mean() * 100
    ).reset_index(name='HighBurnoutPct').sort_values(by='HighBurnoutPct', ascending=False)
    
    fig_burn_role = px.bar(
        role_burnout,
        x='HighBurnoutPct',
        y='JobRole',
        orientation='h',
        color='HighBurnoutPct',
        color_continuous_scale='Reds',
        title="Percentage of Staff at 'High Burnout Risk' by Role"
    )
    fig_burn_role.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font_color='#c9d1d9',
        xaxis=dict(gridcolor='#21262d', title_text="High Burnout Risk Concentration (%)"),
        yaxis=dict(title_text=""),
        coloraxis_showscale=False
    )
    st.plotly_chart(fig_burn_role, use_container_width=True)

# ==================== TAB 3: ROLE & CAREER STAGNATION ====================
with tab3:
    st.markdown("<div class='section-header'>Role Stagnation and Career-Stage Impact</div>", unsafe_allow_html=True)
    
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("<div class='sub-header'>The Mid-Career Stagnation Dip</div>", unsafe_allow_html=True)
        # Engagement by Job Level
        lvl_eng = df.groupby('JobLevel')['EngagementIndex'].mean().reset_index()
        fig_lvl = px.line(
            lvl_eng,
            x='JobLevel',
            y='EngagementIndex',
            markers=True,
            color_discrete_sequence=['#ff5722'],
            title="Engagement Index across Job Seniority Levels (1 to 5)"
        )
        fig_lvl.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#c9d1d9',
            xaxis=dict(gridcolor='#21262d', tickmode='linear', tick0=1, dtick=1, title_text="Job Level (Seniority)"),
            yaxis=dict(gridcolor='#21262d', title_text="Avg Engagement Index (%)")
        )
        st.plotly_chart(fig_lvl, use_container_width=True)
        st.caption("🔍 Note the engagement dip at Job Level 3—a common point of professional stagnation.")
        
    with col2:
        st.markdown("<div class='sub-header'>Tenure and Stagnation Points</div>", unsafe_allow_html=True)
        # Tenure vs Engagement Trend
        tenure_eng = df.groupby('YearsSinceLastPromotion')['EngagementIndex'].mean().reset_index()
        fig_promo = px.area(
            tenure_eng,
            x='YearsSinceLastPromotion',
            y='EngagementIndex',
            color_discrete_sequence=['rgba(88, 166, 255, 0.4)'],
            title="Average Engagement by Years Since Last Promotion"
        )
        fig_promo.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#c9d1d9',
            xaxis=dict(gridcolor='#21262d', title_text="Years Since Last Promotion"),
            yaxis=dict(gridcolor='#21262d', title_text="Avg Engagement Index (%)")
        )
        st.plotly_chart(fig_promo, use_container_width=True)
        st.caption("🔍 Sharp declines in engagement typically materialize at the 6-year stagnation mark without promotional progression.")

# ==================== TAB 4: MANAGER ACTION PANEL ====================
with tab4:
    st.markdown("<div class='section-header'>Manager Actions & Diagnostic Alerts</div>", unsafe_allow_html=True)
    
    # 1. Diagnostic Alert Cards
    st.markdown("### 🚨 Critical Retention Alerts")
    
    # Check for R&D Science burnout
    rd_scientists = df_all[(df_all['Department'] == 'Research & Development') & (df_all['JobRole'] == 'Research Scientist')]
    rd_sci_burnout = (rd_scientists['BurnoutRisk'] == 'High').mean() * 100
    
    alerts_found = 0
    if rd_sci_burnout > 10:
        alerts_found += 1
        st.markdown(f"""
            <div class="alert-card">
                <div class="alert-title">⚠️ R&D Research Scientists Burnout Concentration ({rd_sci_burnout:.1f}%)</div>
                <div class="alert-text">
                    <strong>Action Required:</strong> The concentration of R&D Research Scientists at High Burnout Risk exceeds the 10% critical threshold.
                    <br><em>Immediate Mitigation:</em> Enforce strict weekly overtime caps, redistributing standard workload tests to auxiliary lab assistants.
                </div>
            </div>
        """, unsafe_allow_html=True)
        
    # Check for Job Level 3 dip
    lvl3_eng = df_all[df_all['JobLevel'] == 3]['EngagementIndex'].mean()
    if lvl3_eng < 56:
        alerts_found += 1
        st.markdown(f"""
            <div class="alert-card" style="border-left-color: #ff9e64;">
                <div class="alert-title" style="color: #ff9e64;">⚠️ Job Level 3 Engagement Stagnation Valley ({lvl3_eng:.1f}%)</div>
                <div class="alert-text">
                    <strong>Action Required:</strong> Engagement scores show a mid-career dip at Job Level 3.
                    <br><em>Immediate Mitigation:</em> HR to initiate structural lateral mobility options and dedicated leadership track programs for Senior Staff Contributors.
                </div>
            </div>
        """, unsafe_allow_html=True)
        
    # Check for long commutes
    long_commuters = df_all[df_all['DistanceFromHome'] >= 15]
    lc_attrition = long_commuters['Attrition'].mean() * 100
    if lc_attrition > 18:
        alerts_found += 1
        st.markdown(f"""
            <div class="alert-card" style="border-left-color: #f0883e;">
                <div class="alert-title" style="color: #f0883e;">⚠️ High Commuter Attrition Risk ({lc_attrition:.1f}% Attrition)</div>
                <div class="alert-text">
                    <strong>Action Required:</strong> Employees commuting 15+ miles show elevated historical attrition rates.
                    <br><em>Immediate Mitigation:</em> Implement a hybrid-first policy guaranteeing at least 3 remote work days per week for employees in this commute bracket.
                </div>
            </div>
        """, unsafe_allow_html=True)
        
    if alerts_found == 0:
        st.success("✅ No critical alerts triggered for the selected filters. Engagement parameters are stable.")
        
    # 2. Priority Intervention Planner
    st.markdown("### 📋 Priority Intervention Framework by Job Role")
    st.markdown("This matrix flags teams requiring prioritization based on a joint evaluation of low engagement and burnout concentration.")
    
    role_metrics = df.groupby('JobRole').agg(
        TotalCount=('Age', 'count'),
        AvgEngagement=('EngagementIndex', 'mean'),
        HighBurnoutPct=('BurnoutRisk', lambda x: (x == 'High').mean() * 100),
        AvgWLB=('WorkLifeBalance', 'mean')
    ).reset_index()
    
    # Priority score = (100 - AvgEngagement) + HighBurnoutPct
    role_metrics['PriorityScore'] = ((100 - role_metrics['AvgEngagement']) + role_metrics['HighBurnoutPct']).round(2)
    role_metrics = role_metrics.sort_values(by='PriorityScore', ascending=False)
    
    # Format for display
    role_metrics['AvgEngagement'] = role_metrics['AvgEngagement'].map(lambda x: f"{x:.1f}%")
    role_metrics['HighBurnoutPct'] = role_metrics['HighBurnoutPct'].map(lambda x: f"{x:.1f}%")
    role_metrics['AvgWLB'] = role_metrics['AvgWLB'].map(lambda x: f"{x:.2f} / 4")
    
    # Rename columns for table readability
    role_display = role_metrics.rename(columns={
        'JobRole': 'Job Role',
        'TotalCount': 'Headcount',
        'AvgEngagement': 'Avg Engagement Index',
        'HighBurnoutPct': 'High Burnout %',
        'AvgWLB': 'Avg Work-Life Balance',
        'PriorityScore': 'Urgency Score'
    })
    
    st.dataframe(
        role_display[['Job Role', 'Headcount', 'Avg Engagement Index', 'High Burnout %', 'Avg Work-Life Balance', 'Urgency Score']],
        use_container_width=True,
        hide_index=True
    )
    st.caption("💡 *Urgency Score is computed based on low engagement and high burnout concentration. Higher scores represent higher prioritization for interventions.*")

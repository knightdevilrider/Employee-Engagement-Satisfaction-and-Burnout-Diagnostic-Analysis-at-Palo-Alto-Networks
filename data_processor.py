import os
import pandas as pd
import numpy as np
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def load_and_validate_data(file_path: str) -> pd.DataFrame:
    """
    Loads the employee CSV file, validates ordinal columns, handles missing values,
    and returns a clean pandas DataFrame.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Dataset file not found at: {file_path}")
    
    # Load dataset
    df = pd.read_csv(file_path)
    
    # Standardize column names (strip any spaces)
    df.columns = [col.strip() for col in df.columns]
    
    # Core ordinal columns to validate (expected range: 1 to 4)
    ordinal_cols = [
        'EnvironmentSatisfaction', 
        'JobSatisfaction', 
        'RelationshipSatisfaction', 
        'JobInvolvement', 
        'WorkLifeBalance'
    ]
    
    # Handle missing values
    for col in df.columns:
        null_count = df[col].isnull().sum()
        if null_count > 0:
            logging.warning(f"Column '{col}' has {null_count} missing values. Performing imputation.")
            if df[col].dtype in ['int64', 'float64']:
                # Impute numerical columns with median
                df[col] = df[col].fillna(df[col].median())
            else:
                # Impute categorical columns with mode
                df[col] = df[col].fillna(df[col].mode()[0])
                
    # Validate and clean ordinal columns
    for col in ordinal_cols:
        if col in df.columns:
            # Ensure they are numeric
            df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # Impute any coerced NaN with median
            if df[col].isnull().any():
                df[col] = df[col].fillna(df[col].median())
                
            # Clamp values to the strict 1-4 scale
            df[col] = df[col].clip(1, 4).astype(int)
            
    # Standardize textual categories for safety
    if 'OverTime' in df.columns:
        df['OverTime'] = df['OverTime'].astype(str).str.strip().str.capitalize()
        # Coerce to Yes/No defaults if invalid
        df.loc[~df['OverTime'].isin(['Yes', 'No']), 'OverTime'] = 'No'
        
    if 'BusinessTravel' in df.columns:
        df['BusinessTravel'] = df['BusinessTravel'].astype(str).str.strip().replace({
            'TravelRarely': 'Travel_Rarely',
            'TravelFrequently': 'Travel_Frequently',
            'NonTravel': 'Non-Travel'
        })
        # Check defaults
        valid_travel = ['Travel_Rarely', 'Travel_Frequently', 'Non-Travel']
        df.loc[~df['BusinessTravel'].isin(valid_travel), 'BusinessTravel'] = 'Travel_Rarely'
        
    return df

def calculate_diagnostics(df: pd.DataFrame) -> pd.DataFrame:
    """
    Computes all advanced employee engagement, burnout risk, workload stress,
    and satisfaction stability scores.
    """
    df = df.copy()
    
    # 1. Engagement Index (1-4 and 0-100% scale)
    # Average of JobInvolvement, JobSatisfaction, EnvironmentSatisfaction, RelationshipSatisfaction
    engagement_components = [
        'JobInvolvement', 
        'JobSatisfaction', 
        'EnvironmentSatisfaction', 
        'RelationshipSatisfaction'
    ]
    
    df['EngagementIndex_Raw'] = df[engagement_components].mean(axis=1)
    # Scale from 1-4 to 0-100: (Score - 1) / 3 * 100
    df['EngagementIndex'] = ((df['EngagementIndex_Raw'] - 1) / 3 * 100).round(2)
    
    # 2. Burnout Risk Categorization
    # High Risk: OverTime == Yes and WorkLifeBalance <= 2
    # Medium Risk: (OverTime == Yes and WorkLifeBalance > 2) OR (OverTime == No and WorkLifeBalance <= 2)
    # Low Risk: OverTime == No and WorkLifeBalance > 2
    def assign_burnout_risk(row):
        ot = row.get('OverTime', 'No')
        wlb = row.get('WorkLifeBalance', 3)
        
        if ot == 'Yes' and wlb <= 2:
            return 'High'
        elif (ot == 'Yes' and wlb > 2) or (ot == 'No' and wlb <= 2):
            return 'Medium'
        else:
            return 'Low'
            
    df['BurnoutRisk'] = df.apply(assign_burnout_risk, axis=1)
    
    # 3. Satisfaction Stability Score (0-100% scale)
    # Stability = 100 * (1 - StdDev / MaxStdDev) where MaxStdDev is 1.5 (pop std dev of [1, 1, 4, 4])
    # Pop std dev ddof=0 is used to match population standard deviation
    satisfaction_ratings = df[engagement_components].values
    stdevs = np.std(satisfaction_ratings, axis=1, ddof=0)
    
    # Max standard deviation on a 1-4 scale is 1.5
    max_std = 1.5
    df['SatisfactionStability'] = (100 * (1 - (stdevs / max_std))).round(2)
    
    # 4. Workload Stress Indicator (0-100% scale)
    # BusinessTravel: Non-Travel = 0, Travel_Rarely = 1, Travel_Frequently = 2
    # OverTime: No = 0, Yes = 2
    travel_map = {'Non-Travel': 0, 'Travel_Rarely': 1, 'Travel_Frequently': 2}
    ot_map = {'No': 0, 'Yes': 2}
    
    travel_score = df['BusinessTravel'].map(travel_map).fillna(1)
    ot_score = df['OverTime'].map(ot_map).fillna(0)
    
    combined_workload_score = travel_score + ot_score
    # Max possible combined workload score is 2 (Frequently) + 2 (Overtime) = 4
    df['WorkloadStress'] = ((combined_workload_score / 4) * 100).round(2)
    
    return df

def get_department_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Returns aggregated engagement and burnout risk KPIs by department.
    """
    summary = df.groupby('Department').agg(
        TotalEmployees=('Age', 'count'),
        AvgEngagement=('EngagementIndex', 'mean'),
        AvgWorkLifeBalance=('WorkLifeBalance', 'mean'),
        AvgStability=('SatisfactionStability', 'mean'),
        AvgWorkloadStress=('WorkloadStress', 'mean'),
        HighBurnoutPct=('BurnoutRisk', lambda x: (x == 'High').mean() * 100)
    ).reset_index()
    
    # Round metrics
    for col in ['AvgEngagement', 'AvgWorkLifeBalance', 'AvgStability', 'AvgWorkloadStress', 'HighBurnoutPct']:
        summary[col] = summary[col].round(2)
        
    return summary

def get_job_role_summary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Returns aggregated engagement and burnout risk KPIs by job role.
    """
    summary = df.groupby('JobRole').agg(
        TotalEmployees=('Age', 'count'),
        AvgEngagement=('EngagementIndex', 'mean'),
        AvgWorkLifeBalance=('WorkLifeBalance', 'mean'),
        AvgStability=('SatisfactionStability', 'mean'),
        AvgWorkloadStress=('WorkloadStress', 'mean'),
        HighBurnoutPct=('BurnoutRisk', lambda x: (x == 'High').mean() * 100)
    ).reset_index()
    
    # Round metrics
    for col in ['AvgEngagement', 'AvgWorkLifeBalance', 'AvgStability', 'AvgWorkloadStress', 'HighBurnoutPct']:
        summary[col] = summary[col].round(2)
        
    return summary.sort_values(by='AvgEngagement', ascending=True)

import unittest
import pandas as pd
import numpy as np
from data_processor import load_and_validate_data, calculate_diagnostics, get_department_summary

class TestDiagnostics(unittest.TestCase):
    
    def setUp(self):
        # Create a mock dataframe for testing calculations
        self.mock_data = pd.DataFrame({
            'Age': [30, 40, 25, 35],
            'BusinessTravel': ['Non-Travel', 'Travel_Rarely', 'Travel_Frequently', 'Travel_Rarely'],
            'Department': ['R&D', 'Sales', 'R&D', 'Sales'],
            'EnvironmentSatisfaction': [4, 1, 2, 3],
            'JobSatisfaction': [4, 1, 3, 3],
            'RelationshipSatisfaction': [4, 1, 2, 3],
            'JobInvolvement': [4, 1, 3, 3],
            'WorkLifeBalance': [4, 1, 2, 3],
            'OverTime': ['No', 'Yes', 'Yes', 'No'],
            'JobRole': ['Research Scientist', 'Sales Executive', 'Research Scientist', 'Sales Executive']
        })

    def test_engagement_index(self):
        processed = calculate_diagnostics(self.mock_data)
        
        # Row 0: All components are 4. Average = 4. Normalized = 100%
        self.assertEqual(processed.loc[0, 'EngagementIndex_Raw'], 4.0)
        self.assertEqual(processed.loc[0, 'EngagementIndex'], 100.0)
        
        # Row 1: All components are 1. Average = 1. Normalized = 0%
        self.assertEqual(processed.loc[1, 'EngagementIndex_Raw'], 1.0)
        self.assertEqual(processed.loc[1, 'EngagementIndex'], 0.0)
        
        # Row 3: All components are 3. Average = 3. Normalized = ((3-1)/3)*100 = 66.67%
        self.assertEqual(processed.loc[3, 'EngagementIndex_Raw'], 3.0)
        self.assertAlmostEqual(processed.loc[3, 'EngagementIndex'], 66.67, places=2)

    def test_burnout_risk(self):
        processed = calculate_diagnostics(self.mock_data)
        
        # Row 0: OverTime = No, WLB = 4 -> Low
        self.assertEqual(processed.loc[0, 'BurnoutRisk'], 'Low')
        
        # Row 1: OverTime = Yes, WLB = 1 -> High
        self.assertEqual(processed.loc[1, 'BurnoutRisk'], 'High')
        
        # Row 2: OverTime = Yes, WLB = 2 -> High
        self.assertEqual(processed.loc[2, 'BurnoutRisk'], 'High')
        
        # Row 3: OverTime = No, WLB = 3 -> Low
        self.assertEqual(processed.loc[3, 'BurnoutRisk'], 'Low')

    def test_satisfaction_stability(self):
        processed = calculate_diagnostics(self.mock_data)
        
        # Row 0: ratings [4, 4, 4, 4]. StdDev = 0. Stability = 100%
        self.assertEqual(processed.loc[0, 'SatisfactionStability'], 100.0)
        
        # Row 1: ratings [1, 1, 1, 1]. StdDev = 0. Stability = 100%
        self.assertEqual(processed.loc[1, 'SatisfactionStability'], 100.0)
        
        # Row 2: ratings [2, 3, 2, 3]. Mean = 2.5. StdDev = 0.5. Stability = 100 * (1 - 0.5/1.5) = 66.67%
        self.assertAlmostEqual(processed.loc[2, 'SatisfactionStability'], 66.67, places=2)

    def test_workload_stress(self):
        processed = calculate_diagnostics(self.mock_data)
        
        # Row 0: Non-Travel (0) + OverTime No (0) = 0. Workload Stress = 0%
        self.assertEqual(processed.loc[0, 'WorkloadStress'], 0.0)
        
        # Row 1: Travel_Rarely (1) + OverTime Yes (2) = 3. Workload Stress = 3/4 = 75%
        self.assertEqual(processed.loc[1, 'WorkloadStress'], 75.0)
        
        # Row 2: Travel_Frequently (2) + OverTime Yes (2) = 4. Workload Stress = 4/4 = 100%
        self.assertEqual(processed.loc[2, 'WorkloadStress'], 100.0)

    def test_aggregations(self):
        processed = calculate_diagnostics(self.mock_data)
        dept_summary = get_department_summary(processed)
        
        # Check that department groupings are created
        self.assertIn('R&D', dept_summary['Department'].values)
        self.assertIn('Sales', dept_summary['Department'].values)
        
        # Verify columns exist
        expected_cols = ['TotalEmployees', 'AvgEngagement', 'AvgWorkLifeBalance', 'AvgStability', 'AvgWorkloadStress', 'HighBurnoutPct']
        for col in expected_cols:
            self.assertIn(col, dept_summary.columns)

if __name__ == '__main__':
    unittest.main()

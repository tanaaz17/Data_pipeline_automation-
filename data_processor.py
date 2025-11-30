"""
Data Processing & Cleaning Module
Handles data extraction, transformation, and quality validation
"""

import pandas as pd
import numpy as np
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class DataProcessor:
    """Handles data cleaning, transformation, and validation"""
    
    def __init__(self):
        self.quality_report = {}
    
    def load_csv(self, file_path):
        """Load data from CSV file"""
        try:
            logger.info(f"Loading data from {file_path}")
            df = pd.read_csv(file_path)
            logger.info(f"Loaded {len(df)} records")
            return df
        except Exception as e:
            logger.error(f"Error loading CSV: {e}")
            raise
    
    def validate_data_quality(self, df):
        """Perform data quality checks"""
        logger.info("Running data quality validation")
        
        quality_checks = {
            'total_records': len(df),
            'duplicate_records': df.duplicated().sum(),
            'missing_values': df.isnull().sum().to_dict(),
            'date_range': {
                'min_date': df['order_date'].min() if 'order_date' in df else None,
                'max_date': df['order_date'].max() if 'order_date' in df else None
            }
        }
        
        # Check for negative values in numeric columns
        numeric_cols = ['quantity', 'unit_price', 'total_amount']
        for col in numeric_cols:
            if col in df.columns:
                negative_count = (df[col] < 0).sum()
                quality_checks[f'negative_{col}'] = negative_count
        
        self.quality_report = quality_checks
        
        # Log quality issues
        if quality_checks['duplicate_records'] > 0:
            logger.warning(f"Found {quality_checks['duplicate_records']} duplicate records")
        
        missing_summary = {k: v for k, v in quality_checks['missing_values'].items() if v > 0}
        if missing_summary:
            logger.warning(f"Missing values found: {missing_summary}")
        
        return quality_checks
    
    def clean_data(self, df):
        """Clean and transform raw data"""
        logger.info("Starting data cleaning process")
        
        df_clean = df.copy()
        initial_count = len(df_clean)
        
        # 1. Remove exact duplicates
        df_clean = df_clean.drop_duplicates(subset=['order_id'], keep='first')
        logger.info(f"Removed {initial_count - len(df_clean)} duplicate records")
        
        # 2. Handle missing values
        # Fill missing customer_id with 'UNKNOWN'
        if 'customer_id' in df_clean.columns:
            missing_customers = df_clean['customer_id'].isnull().sum()
            df_clean['customer_id'].fillna('UNKNOWN', inplace=True)
            logger.info(f"Filled {missing_customers} missing customer IDs")
        
        # Fill missing region with 'Unknown'
        if 'region' in df_clean.columns:
            missing_regions = df_clean['region'].isnull().sum()
            df_clean['region'].fillna('Unknown', inplace=True)
            logger.info(f"Filled {missing_regions} missing regions")
        
        # 3. Data type conversions
        if 'order_date' in df_clean.columns:
            df_clean['order_date'] = pd.to_datetime(df_clean['order_date'])
        
        # 4. Remove records with invalid data
        if 'quantity' in df_clean.columns:
            invalid_qty = (df_clean['quantity'] <= 0).sum()
            df_clean = df_clean[df_clean['quantity'] > 0]
            logger.info(f"Removed {invalid_qty} records with invalid quantity")
        
        if 'unit_price' in df_clean.columns:
            invalid_price = (df_clean['unit_price'] < 0).sum()
            df_clean = df_clean[df_clean['unit_price'] >= 0]
            logger.info(f"Removed {invalid_price} records with negative prices")
        
        # 5. Standardize text fields
        text_columns = ['product_name', 'category', 'payment_method']
        for col in text_columns:
            if col in df_clean.columns:
                df_clean[col] = df_clean[col].str.strip().str.title()
        
        # 6. Validate total_amount calculation
        if all(col in df_clean.columns for col in ['quantity', 'unit_price', 'total_amount']):
            df_clean['calculated_total'] = df_clean['quantity'] * df_clean['unit_price']
            df_clean['total_amount'] = df_clean['calculated_total'].round(2)
            df_clean.drop('calculated_total', axis=1, inplace=True)
        
        logger.info(f"Cleaning complete. Final record count: {len(df_clean)}")
        return df_clean
    
    def transform_for_database(self, df):
        """Transform data into database-ready format"""
        logger.info("Transforming data for database insertion")
        
        # Extract products dimension
        products = df[['product_id', 'product_name', 'category']].drop_duplicates()
        logger.info(f"Extracted {len(products)} unique products")
        
        # Extract customers dimension
        customers = df[df['customer_id'] != 'UNKNOWN'][['customer_id', 'region']].drop_duplicates()
        # Add first purchase date
        first_purchases = df.groupby('customer_id')['order_date'].min().reset_index()
        first_purchases.columns = ['customer_id', 'first_purchase_date']
        customers = customers.merge(first_purchases, on='customer_id', how='left')
        logger.info(f"Extracted {len(customers)} unique customers")
        
        # Prepare sales fact table
        sales = df[[
            'order_id', 'order_date', 'product_id', 'customer_id',
            'quantity', 'unit_price', 'total_amount', 'payment_method'
        ]].copy()
        
        # Replace UNKNOWN customer_id with NULL for foreign key
        sales.loc[sales['customer_id'] == 'UNKNOWN', 'customer_id'] = None
        
        return {
            'products': products,
            'customers': customers,
            'sales': sales
        }
    
    def get_quality_report(self):
        """Return data quality report"""
        return self.quality_report


# Example usage
if __name__ == "__main__":
    processor = DataProcessor()
    
    # Load data
    df = processor.load_csv('sales_data.csv')
    
    # Validate quality
    quality_report = processor.validate_data_quality(df)
    print("\n=== Data Quality Report ===")
    for key, value in quality_report.items():
        print(f"{key}: {value}")
    
    # Clean data
    df_clean = processor.clean_data(df)
    
    # Transform for database
    tables = processor.transform_for_database(df_clean)
    
    print("\n=== Transformed Tables ===")
    print(f"Products: {len(tables['products'])} records")
    print(f"Customers: {len(tables['customers'])} records")
    print(f"Sales: {len(tables['sales'])} records")

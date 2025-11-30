"""
E-Commerce Sales Data Generator
Generates sample CSV files for the pipeline demo
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random

# Set seed for reproducibility
np.random.seed(42)
random.seed(42)

def generate_sales_data(num_records=1000, start_date='2024-01-01'):
    """Generate synthetic e-commerce sales data"""
    
    # Product catalog
    products = [
        {'id': 'P001', 'name': 'Laptop', 'category': 'Electronics', 'base_price': 899.99},
        {'id': 'P002', 'name': 'Smartphone', 'category': 'Electronics', 'base_price': 599.99},
        {'id': 'P003', 'name': 'Headphones', 'category': 'Electronics', 'base_price': 149.99},
        {'id': 'P004', 'name': 'Running Shoes', 'category': 'Sports', 'base_price': 79.99},
        {'id': 'P005', 'name': 'Yoga Mat', 'category': 'Sports', 'base_price': 29.99},
        {'id': 'P006', 'name': 'Coffee Maker', 'category': 'Home', 'base_price': 89.99},
        {'id': 'P007', 'name': 'Desk Chair', 'category': 'Furniture', 'base_price': 249.99},
        {'id': 'P008', 'name': 'Water Bottle', 'category': 'Sports', 'base_price': 19.99},
    ]
    
    # Generate dates
    start = datetime.strptime(start_date, '%Y-%m-%d')
    dates = [start + timedelta(days=random.randint(0, 90)) for _ in range(num_records)]
    
    # Generate sales records
    records = []
    for i, date in enumerate(dates):
        product = random.choice(products)
        quantity = random.randint(1, 5)
        
        # Add some price variation and occasional missing data
        price = product['base_price'] * random.uniform(0.9, 1.1)
        customer_id = f"C{random.randint(1000, 9999)}"
        region = random.choice(['North', 'South', 'East', 'West'])
        
        # Introduce some data quality issues (5% missing values)
        if random.random() < 0.05:
            customer_id = None
        if random.random() < 0.03:
            region = None
            
        records.append({
            'order_id': f"ORD{10000 + i}",
            'order_date': date.strftime('%Y-%m-%d'),
            'product_id': product['id'],
            'product_name': product['name'],
            'category': product['category'],
            'quantity': quantity,
            'unit_price': round(price, 2),
            'total_amount': round(price * quantity, 2),
            'customer_id': customer_id,
            'region': region,
            'payment_method': random.choice(['Credit Card', 'PayPal', 'Debit Card'])
        })
    
    # Create DataFrame and introduce duplicates (2%)
    df = pd.DataFrame(records)
    duplicates = df.sample(n=int(num_records * 0.02))
    df = pd.concat([df, duplicates], ignore_index=True)
    
    return df

# Generate and save sample data
if __name__ == "__main__":
    # Generate sales data
    sales_df = generate_sales_data(num_records=1000)
    sales_df.to_csv('sales_data.csv', index=False)
    print(f"Generated {len(sales_df)} sales records")
    print("\nSample data:")
    print(sales_df.head())
    print("\nData info:")
    print(sales_df.info())

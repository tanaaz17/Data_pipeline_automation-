"""
AWS Lambda Function for Daily Data Ingestion Pipeline
Automatically processes CSV files from S3, cleans data, and loads to RDS
"""

import json
import boto3
import pandas as pd
from io import StringIO, BytesIO
from datetime import datetime
import os
import logging

# Initialize AWS clients
s3_client = boto3.client('s3')
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# Environment variables (set in Lambda configuration)
SOURCE_BUCKET = os.environ.get('SOURCE_BUCKET', 'ecommerce-raw-data')
ARCHIVE_BUCKET = os.environ.get('ARCHIVE_BUCKET', 'ecommerce-processed-data')
DB_HOST = os.environ.get('DB_HOST')
DB_NAME = os.environ.get('DB_NAME')
DB_USER = os.environ.get('DB_USER')
DB_PASSWORD = os.environ.get('DB_PASSWORD')


def lambda_handler(event, context):
    """
    Main Lambda handler function
    Triggered by S3 upload event or scheduled CloudWatch Events
    """
    
    try:
        logger.info("Lambda function started")
        
        # Handle S3 event trigger
        if 'Records' in event:
            for record in event['Records']:
                bucket = record['s3']['bucket']['name']
                key = record['s3']['object']['key']
                
                logger.info(f"Processing file: {key} from bucket: {bucket}")
                process_s3_file(bucket, key)
        
        # Handle scheduled trigger (daily batch processing)
        else:
            logger.info("Running scheduled daily ingestion")
            process_daily_batch()
        
        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'Data ingestion completed successfully',
                'timestamp': datetime.now().isoformat()
            })
        }
        
    except Exception as e:
        logger.error(f"Lambda execution failed: {str(e)}")
        return {
            'statusCode': 500,
            'body': json.dumps({
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            })
        }


def process_s3_file(bucket, key):
    """Process a single CSV file from S3"""
    
    try:
        # Download file from S3
        logger.info(f"Downloading {key} from {bucket}")
        response = s3_client.get_object(Bucket=bucket, Key=key)
        csv_content = response['Body'].read().decode('utf-8')
        
        # Load into DataFrame
        df = pd.read_csv(StringIO(csv_content))
        logger.info(f"Loaded {len(df)} records from CSV")
        
        # Clean and validate data
        df_clean = clean_data(df)
        logger.info(f"Cleaned data: {len(df_clean)} valid records")
        
        # Load to database
        load_to_database(df_clean)
        
        # Archive processed file
        archive_file(bucket, key)
        
        # Save processing metadata
        save_metadata(key, len(df), len(df_clean))
        
        logger.info(f"Successfully processed {key}")
        
    except Exception as e:
        logger.error(f"Error processing {key}: {str(e)}")
        raise


def clean_data(df):
    """Data cleaning logic"""
    
    df_clean = df.copy()
    
    # Remove duplicates
    initial_count = len(df_clean)
    df_clean = df_clean.drop_duplicates(subset=['order_id'], keep='first')
    logger.info(f"Removed {initial_count - len(df_clean)} duplicates")
    
    # Handle missing values
    df_clean['customer_id'].fillna('UNKNOWN', inplace=True)
    df_clean['region'].fillna('Unknown', inplace=True)
    
    # Convert data types
    df_clean['order_date'] = pd.to_datetime(df_clean['order_date'])
    
    # Remove invalid records
    df_clean = df_clean[df_clean['quantity'] > 0]
    df_clean = df_clean[df_clean['unit_price'] >= 0]
    
    # Standardize text
    text_cols = ['product_name', 'category', 'payment_method']
    for col in text_cols:
        if col in df_clean.columns:
            df_clean[col] = df_clean[col].str.strip().str.title()
    
    return df_clean


def load_to_database(df):
    """Load cleaned data to RDS PostgreSQL"""
    
    from sqlalchemy import create_engine
    
    # Create database connection
    connection_string = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:5432/{DB_NAME}"
    engine = create_engine(connection_string)
    
    try:
        # Extract and load dimensions
        products = df[['product_id', 'product_name', 'category']].drop_duplicates()
        products.to_sql('products', engine, if_exists='append', index=False, method='multi')
        logger.info(f"Loaded {len(products)} products")
        
        # Load customers
        customers = df[df['customer_id'] != 'UNKNOWN'][['customer_id', 'region']].drop_duplicates()
        if not customers.empty:
            customers.to_sql('customers', engine, if_exists='append', index=False, method='multi')
            logger.info(f"Loaded {len(customers)} customers")
        
        # Load sales facts
        sales = df[['order_id', 'order_date', 'product_id', 'customer_id',
                    'quantity', 'unit_price', 'total_amount', 'payment_method']].copy()
        sales.loc[sales['customer_id'] == 'UNKNOWN', 'customer_id'] = None
        sales.to_sql('sales', engine, if_exists='append', index=False, method='multi')
        logger.info(f"Loaded {len(sales)} sales records")
        
    except Exception as e:
        logger.error(f"Database load error: {str(e)}")
        raise
    finally:
        engine.dispose()


def archive_file(bucket, key):
    """Move processed file to archive bucket with date-based structure"""
    
    # Create archive path with date structure
    today = datetime.now()
    archive_key = f"processed/{today.year}/{today.month:02d}/{today.day:02d}/{key.split('/')[-1]}"
    
    # Copy to archive bucket
    copy_source = {'Bucket': bucket, 'Key': key}
    s3_client.copy_object(
        CopySource=copy_source,
        Bucket=ARCHIVE_BUCKET,
        Key=archive_key
    )
    
    # Delete from source
    s3_client.delete_object(Bucket=bucket, Key=key)
    
    logger.info(f"Archived {key} to {archive_key}")


def save_metadata(filename, raw_count, processed_count):
    """Save processing metadata to S3"""
    
    metadata = {
        'filename': filename,
        'processing_timestamp': datetime.now().isoformat(),
        'raw_record_count': raw_count,
        'processed_record_count': processed_count,
        'records_removed': raw_count - processed_count,
        'success': True
    }
    
    # Save metadata as JSON
    today = datetime.now()
    metadata_key = f"metadata/{today.year}/{today.month:02d}/{today.day:02d}/{filename}_metadata.json"
    
    s3_client.put_object(
        Bucket=ARCHIVE_BUCKET,
        Key=metadata_key,
        Body=json.dumps(metadata, indent=2),
        ContentType='application/json'
    )
    
    logger.info(f"Saved metadata to {metadata_key}")


def process_daily_batch():
    """Process all files in the source bucket (for scheduled runs)"""
    
    try:
        # List all CSV files in source bucket
        response = s3_client.list_objects_v2(Bucket=SOURCE_BUCKET)
        
        if 'Contents' not in response:
            logger.info("No files to process")
            return
        
        csv_files = [obj['Key'] for obj in response['Contents'] 
                     if obj['Key'].endswith('.csv')]
        
        logger.info(f"Found {len(csv_files)} files to process")
        
        for key in csv_files:
            process_s3_file(SOURCE_BUCKET, key)
        
        logger.info("Daily batch processing completed")
        
    except Exception as e:
        logger.error(f"Batch processing error: {str(e)}")
        raise


# Lambda configuration example (for reference)
"""
Environment Variables:
- SOURCE_BUCKET: ecommerce-raw-data
- ARCHIVE_BUCKET: ecommerce-processed-data
- DB_HOST: your-rds-endpoint.rds.amazonaws.com
- DB_NAME: ecommerce_db
- DB_USER: db_user
- DB_PASSWORD: (use AWS Secrets Manager)

IAM Role Permissions:
- S3: GetObject, PutObject, DeleteObject, ListBucket
- RDS: Connect to database
- CloudWatch: Create log groups and streams
- Secrets Manager: GetSecretValue (for DB credentials)

Trigger Options:
1. S3 Event Notification (real-time processing)
2. CloudWatch Events (scheduled daily at 2 AM UTC)

Memory: 512 MB
Timeout: 5 minutes
"""
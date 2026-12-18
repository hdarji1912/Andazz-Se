"""Initialize S3 bucket (with CORS) and DynamoDB table against a local AWS endpoint (moto_server / LocalStack)."""

from __future__ import annotations

import os
import sys

import boto3
from botocore.exceptions import ClientError

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.config import get_settings


def init_local_resources() -> None:
    settings = get_settings()
    s3_endpoint = settings.s3_endpoint_url or None
    ddb_endpoint = settings.dynamodb_endpoint_url or None

    if not s3_endpoint and not ddb_endpoint:
        print("Neither S3_ENDPOINT_URL nor DYNAMODB_ENDPOINT_URL is set. Skipping local emulator init.")
        return

    s3 = boto3.client("s3", region_name=settings.aws_region, endpoint_url=s3_endpoint)
    try:
        s3.head_bucket(Bucket=settings.s3_bucket_name)
        print(f"S3 bucket '{settings.s3_bucket_name}' already exists.")
    except ClientError:
        create_kwargs = {"Bucket": settings.s3_bucket_name}
        if settings.aws_region != "us-east-1":
            create_kwargs["CreateBucketConfiguration"] = {"LocationConstraint": settings.aws_region}
        s3.create_bucket(**create_kwargs)
        print(f"Created S3 bucket '{settings.s3_bucket_name}'.")

    s3.put_bucket_cors(
        Bucket=settings.s3_bucket_name,
        CORSConfiguration={
            "CORSRules": [
                {
                    "AllowedHeaders": ["*"],
                    "AllowedMethods": ["GET", "PUT", "POST", "HEAD", "DELETE"],
                    "AllowedOrigins": ["http://127.0.0.1:5173", "http://localhost:5173"],
                    "ExposeHeaders": ["ETag"],
                    "MaxAgeSeconds": 3000,
                }
            ]
        },
    )
    print(f"Configured CORS on S3 bucket '{settings.s3_bucket_name}'.")

    ddb = boto3.client("dynamodb", region_name=settings.aws_region, endpoint_url=ddb_endpoint)
    existing_tables = ddb.list_tables().get("TableNames", [])
    if settings.dynamodb_table_name in existing_tables:
        print(f"DynamoDB table '{settings.dynamodb_table_name}' already exists.")
    else:
        ddb.create_table(
            TableName=settings.dynamodb_table_name,
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
                {"AttributeName": "recipe_id", "AttributeType": "S"},
                {"AttributeName": "created_at", "AttributeType": "S"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "RecipeIdIndex",
                    "KeySchema": [{"AttributeName": "recipe_id", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "OwnerCreatedAtIndex",
                    "KeySchema": [
                        {"AttributeName": "PK", "KeyType": "HASH"},
                        {"AttributeName": "created_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            BillingMode="PAY_PER_REQUEST",
        )
        print(f"Created DynamoDB table '{settings.dynamodb_table_name}'.")


if __name__ == "__main__":
    init_local_resources()

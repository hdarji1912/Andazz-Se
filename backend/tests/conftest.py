"""Shared pytest fixtures using moto for real S3 and DynamoDB emulation."""

from __future__ import annotations

import os

import boto3
import pytest
from moto import mock_aws

os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")
os.environ.setdefault("AWS_SECURITY_TOKEN", "testing")
os.environ.setdefault("AWS_SESSION_TOKEN", "testing")
os.environ.setdefault("AWS_DEFAULT_REGION", "ap-south-1")

from app.config import Settings


@pytest.fixture
def test_settings() -> Settings:
    return Settings(
        app_env="test",
        aws_region="ap-south-1",
        s3_bucket_name="andaaz-se-test-bucket",
        dynamodb_table_name="AndaazSeRecipesTest",
        transcribe_region="ap-south-1",
        transcribe_poll_interval_seconds=1,
        transcribe_max_wait_seconds=15,
        bedrock_region="us-east-1",
        worker_function_name="",
    )


@pytest.fixture
def aws_resources(test_settings: Settings):
    """Provision real in-memory S3 bucket and DynamoDB table with GSIs via moto."""
    with mock_aws():
        s3_client = boto3.client("s3", region_name=test_settings.aws_region)
        s3_client.create_bucket(
            Bucket=test_settings.s3_bucket_name,
            CreateBucketConfiguration={"LocationConstraint": test_settings.aws_region},
        )

        dynamodb = boto3.resource("dynamodb", region_name=test_settings.aws_region)
        table = dynamodb.create_table(
            TableName=test_settings.dynamodb_table_name,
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
        yield {"s3": s3_client, "table": table, "settings": test_settings}

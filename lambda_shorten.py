"""
Lambda Function: URL Shortener (Create Short URL)
--------------------------------------------------
This function handles POST requests to create shortened URLs.
It generates a unique 6-character short code and stores the mapping
in DynamoDB along with a timestamp.

Environment Variables:
    TABLE_NAME: Name of the DynamoDB table (default: url-shortener)
    CLOUDFRONT_URL: Your CloudFront distribution URL
"""

import json
import random
import string
import os
from datetime import datetime, timezone

import boto3

# Initialize DynamoDB resource using the region from environment
dynamodb = boto3.resource(
    'dynamodb',
    region_name=os.environ.get('AWS_REGION', 'us-east-1')
)

# Reference the DynamoDB table via environment variable
table = dynamodb.Table(os.environ.get('TABLE_NAME', 'url-shortener'))

# Characters used for short code generation
# Excludes ambiguous characters: 0, O, l, 1 to avoid confusion
SAFE_CHARS = 'abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789'

# CloudFront distribution URL (replace with your actual URL)
CLOUDFRONT_URL = os.environ.get('CLOUDFRONT_URL', 'https://YOUR_CLOUDFRONT_URL')


def generate_short_code(length=6):
    """
    Generate a random short code of the given length.
    Uses only safe, unambiguous alphanumeric characters.
    
    Args:
        length (int): Length of the short code (default: 6)
    
    Returns:
        str: A random alphanumeric string
    """
    return ''.join(random.choices(SAFE_CHARS, k=length))


def build_response(status_code, body):
    """
    Build a standardized API Gateway response with CORS headers.
    
    Args:
        status_code (int): HTTP status code
        body (dict): Response body to serialize as JSON
    
    Returns:
        dict: API Gateway-compatible response object
    """
    return {
        'statusCode': status_code,
        'headers': {
            'Content-Type': 'application/json',
            'Access-Control-Allow-Origin': '*',
            'Access-Control-Allow-Methods': 'POST, OPTIONS',
            'Access-Control-Allow-Headers': 'Content-Type',
        },
        'body': json.dumps(body)
    }


def lambda_handler(event, context):
    """
    Main Lambda handler for creating short URLs.
    
    Expects a JSON body with:
        { "long_url": "https://example.com/very-long-url" }
    
    Returns:
        - 200: { "short_code": "abc123", "short_url": "https://cf-url/abc123" }
        - 400: If long_url is missing from the request body
        - 500: If an internal server error occurs
    """
    try:
        # Parse the request body from the API Gateway event
        body = json.loads(event.get('body', '{}'))
        long_url = body.get('long_url', '').strip()

        # Validate that a long URL was provided
        if not long_url:
            return build_response(400, {
                'error': 'Missing required field: long_url'
            })

        # Generate a unique 6-character short code
        short_code = generate_short_code()

        # Get the current timestamp in ISO 8601 format (UTC)
        created_at = datetime.now(timezone.utc).isoformat()

        # Store the URL mapping in DynamoDB
        table.put_item(Item={
            'short_code': short_code,
            'long_url': long_url,
            'created_at': created_at,
        })

        # Build the full short URL using the CloudFront distribution
        short_url = f"{CLOUDFRONT_URL}/{short_code}"

        # Return the created short URL
        return build_response(200, {
            'short_code': short_code,
            'short_url': short_url,
        })

    except json.JSONDecodeError:
        return build_response(400, {
            'error': 'Invalid JSON in request body'
        })
    except Exception as e:
        # Log the error for CloudWatch debugging
        print(f"[ERROR] Failed to shorten URL: {str(e)}")
        return build_response(500, {
            'error': 'Internal server error'
        })

"""
Lambda Function: URL Redirect (Resolve Short URL)
---------------------------------------------------
This function handles GET requests to redirect users from
a short URL to the original long URL. It looks up the short
code in DynamoDB and returns an HTTP 302 redirect.

Environment Variables:
    TABLE_NAME: Name of the DynamoDB table (default: url-shortener)
"""

import json
import os

import boto3

# Initialize DynamoDB resource using the region from environment
dynamodb = boto3.resource(
    'dynamodb',
    region_name=os.environ.get('AWS_REGION', 'us-east-1')
)

# Reference the DynamoDB table via environment variable
table = dynamodb.Table(os.environ.get('TABLE_NAME', 'url-shortener'))


def build_response(status_code, body=None, headers=None):
    """
    Build a standardized API Gateway response with CORS headers.
    
    Args:
        status_code (int): HTTP status code
        body (dict, optional): Response body to serialize as JSON
        headers (dict, optional): Additional headers to include
    
    Returns:
        dict: API Gateway-compatible response object
    """
    response_headers = {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Methods': 'GET, OPTIONS',
        'Access-Control-Allow-Headers': 'Content-Type',
    }

    # Merge any additional headers (e.g., Location for redirects)
    if headers:
        response_headers.update(headers)

    response = {
        'statusCode': status_code,
        'headers': response_headers,
    }

    # Only include body if provided
    if body is not None:
        response['headers']['Content-Type'] = 'application/json'
        response['body'] = json.dumps(body)

    return response


def lambda_handler(event, context):
    """
    Main Lambda handler for redirecting short URLs.
    
    Reads the short code from the URL path parameters,
    looks it up in DynamoDB, and redirects the user.
    
    Path: GET /{shortCode}
    
    Returns:
        - 302: Redirect to the original long URL
        - 404: If the short code is not found
        - 500: If an internal server error occurs
    """
    try:
        # Extract the short code from the URL path parameters
        path_params = event.get('pathParameters', {})
        short_code = path_params.get('shortCode', '')

        # Validate that a short code was provided
        if not short_code:
            return build_response(400, {
                'error': 'Missing short code in URL path'
            })

        # Look up the short code in DynamoDB
        response = table.get_item(Key={
            'short_code': short_code
        })

        # Check if the item was found
        item = response.get('Item')

        if not item:
            # Short code not found — return 404
            return build_response(404, {
                'error': 'Short URL not found',
                'short_code': short_code
            })

        # Extract the original long URL from the DynamoDB item
        long_url = item['long_url']

        # Return an HTTP 302 redirect to the original URL
        return build_response(302, headers={
            'Location': long_url,
        })

    except Exception as e:
        # Log the error for CloudWatch debugging
        print(f"[ERROR] Failed to redirect: {str(e)}")
        return build_response(500, {
            'error': 'Internal server error'
        })

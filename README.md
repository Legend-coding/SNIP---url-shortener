# ☁️ Serverless URL Shortener

> A fully serverless URL shortener built on AWS — shorten long URLs into clean, shareable links with zero server management.

---

## 📐 Architecture

This project uses a fully managed, serverless stack on AWS:

```
┌──────────────┐     ┌──────────────────┐     ┌─────────────┐
│   Frontend   │────▶│   API Gateway    │────▶│   Lambda    │
│  (S3 + CF)   │     │   (REST API)     │     │  (Python)   │
└──────────────┘     └──────────────────┘     └──────┬──────┘
                                                     │
                                                     ▼
                                              ┌─────────────┐
                                              │  DynamoDB   │
                                              │  (NoSQL DB) │
                                              └─────────────┘
```

| Service         | Role                                                  |
|-----------------|-------------------------------------------------------|
| **API Gateway** | Exposes REST endpoints for `/shorten` and `/{shortCode}` |
| **Lambda (x2)** | `lambda_shorten.py` creates short URLs; `lambda_redirect.py` resolves and redirects |
| **DynamoDB**    | Stores `{short_code, long_url, created_at}` mappings  |
| **S3**          | Hosts the static frontend (`index.html`)              |
| **CloudFront**  | CDN for fast global delivery of the frontend          |
| **IAM**         | Grants least-privilege permissions to Lambda functions |

---

## 🚀 Step-by-Step Setup

### 1. Create the DynamoDB Table

1. Open the **DynamoDB Console** → **Create table**
2. Table name: `url-shortener`
3. Partition key: `short_code` (String)
4. Leave sort key empty
5. Use default settings (On-demand capacity is recommended for low traffic)
6. Click **Create table**

### 2. Create the IAM Role for Lambda

1. Open the **IAM Console** → **Roles** → **Create role**
2. Trusted entity: **AWS Service** → **Lambda**
3. Attach the **AWSLambdaBasicExecutionRole** managed policy (for CloudWatch Logs)
4. Add an **inline policy** using the contents of `iam_policy.json`
   - Replace `REGION` with your AWS region (e.g., `us-east-1`)
   - Replace `ACCOUNT_ID` with your 12-digit AWS account ID
5. Name the role: `url-shortener-lambda-role`

### 3. Create the Lambda Functions

#### a) Shorten Function

1. Open the **Lambda Console** → **Create function**
2. Function name: `url-shortener-create`
3. Runtime: **Python 3.12**
4. Execution role: **Use existing role** → `url-shortener-lambda-role`
5. Paste the code from `lambda_shorten.py`
6. Add environment variables:
   - `TABLE_NAME` = `url-shortener`
   - `CLOUDFRONT_URL` = `https://your-cloudfront-domain.cloudfront.net`
7. Click **Deploy**

#### b) Redirect Function

1. Create another function: `url-shortener-redirect`
2. Runtime: **Python 3.12**
3. Same execution role: `url-shortener-lambda-role`
4. Paste the code from `lambda_redirect.py`
5. Add environment variable:
   - `TABLE_NAME` = `url-shortener`
6. Click **Deploy**

### 4. Create the API Gateway

1. Open the **API Gateway Console** → **Create API** → **REST API**
2. API name: `url-shortener-api`

3. **Create `/shorten` resource:**
   - Method: **POST**
   - Integration type: **Lambda Function** → `url-shortener-create`
   - Enable **Lambda Proxy Integration**

4. **Create `/{shortCode}` resource:**
   - Method: **GET**
   - Integration type: **Lambda Function** → `url-shortener-redirect`
   - Enable **Lambda Proxy Integration**

5. **Enable CORS** on both resources

6. **Deploy the API** to a stage (e.g., `prod`)

7. Copy the **Invoke URL** — you'll need it for the frontend

### 5. Host the Frontend on S3

1. Open the **S3 Console** → **Create bucket**
2. Bucket name: `url-shortener-frontend` (must be globally unique)
3. **Uncheck** "Block all public access"
4. Enable **Static website hosting** (index document: `index.html`)
5. Update `index.html`:
   - Replace `https://YOUR_API_GATEWAY_URL` with your actual API Gateway invoke URL
6. Upload `index.html` to the bucket
7. Add a **bucket policy** to allow public read access:

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "PublicReadGetObject",
            "Effect": "Allow",
            "Principal": "*",
            "Action": "s3:GetObject",
            "Resource": "arn:aws:s3:::url-shortener-frontend/*"
        }
    ]
}
```

### 6. Set Up CloudFront Distribution

1. Open the **CloudFront Console** → **Create distribution**
2. Origin domain: Your S3 static website endpoint (use the HTTP endpoint, not the bucket ARN)
3. Viewer protocol policy: **Redirect HTTP to HTTPS**
4. Default root object: `index.html`
5. Click **Create distribution**
6. Wait for the distribution to deploy (~5–10 minutes)
7. Update the `CLOUDFRONT_URL` environment variable in the shorten Lambda

---

## ⚙️ How It Works

### Shorten Flow

```
User pastes URL → Frontend POST /shorten → API Gateway → Lambda → DynamoDB
                                                          │
                                                          ▼
                                              Returns short_url to user
```

1. User enters a long URL in the frontend
2. Frontend sends a `POST` request to `/shorten` with `{ "long_url": "..." }`
3. API Gateway routes the request to `lambda_shorten`
4. Lambda generates a random 6-character code (avoiding ambiguous characters)
5. Lambda stores `{ short_code, long_url, created_at }` in DynamoDB
6. Lambda returns the full short URL to the frontend

### Redirect Flow

```
User visits short URL → CloudFront → API Gateway → Lambda → DynamoDB lookup
                                                     │
                                                     ▼
                                          HTTP 302 Redirect to long_url
```

1. User clicks or visits the short URL (e.g., `https://d1abc.cloudfront.net/Xk9mZp`)
2. API Gateway matches the `/{shortCode}` path
3. `lambda_redirect` queries DynamoDB for the short code
4. If found: returns an HTTP 302 redirect to the original URL
5. If not found: returns a 404 JSON error

---

## 📁 Project Structure

```
cloud/
├── lambda_shorten.py      # Lambda: Create short URL
├── lambda_redirect.py     # Lambda: Redirect to long URL
├── index.html             # Frontend (vanilla HTML/CSS/JS)
├── iam_policy.json        # IAM policy for Lambda role
├── README.md              # This file
└── .gitignore             # Git ignore rules
```

---

## ✅ What to Commit

| File                 | Commit? | Notes                              |
|----------------------|---------|------------------------------------|
| `lambda_shorten.py`  | ✅ Yes  | Shorten function source code       |
| `lambda_redirect.py` | ✅ Yes  | Redirect function source code      |
| `index.html`         | ✅ Yes  | Frontend (remove hardcoded URLs)   |
| `iam_policy.json`    | ✅ Yes  | IAM policy template                |
| `README.md`          | ✅ Yes  | Documentation                      |
| `.gitignore`         | ✅ Yes  | Repository hygiene                 |
| `.env`               | ❌ No   | May contain secrets / ARNs         |
| `__pycache__/`       | ❌ No   | Python bytecode                    |

> **⚠️ Never commit AWS credentials, account IDs, or real ARNs to version control.**

---

## 🎓 Viva Q&A

### Q1: Why serverless instead of EC2?

**A:** Serverless eliminates the need to provision, manage, or scale servers.

- **EC2** requires you to choose instance types, configure security groups, manage OS patches, and handle scaling manually (or via Auto Scaling Groups).
- **Serverless (Lambda)** automatically scales from zero to thousands of concurrent requests. You pay only for actual invocations — not idle time — making it ideal for unpredictable or low-traffic workloads like a URL shortener.
- It also reduces operational overhead, letting developers focus entirely on business logic.

---

### Q2: What is API Gateway and why is it needed?

**A:** API Gateway is a fully managed service that acts as the "front door" for your backend.

- It receives HTTP requests from the frontend, validates them, and routes them to the correct Lambda function.
- It provides built-in features like **throttling**, **CORS support**, **request/response transformation**, **authentication**, and **usage plans**.
- Without API Gateway, Lambda functions would have no HTTP endpoint — they can't be reached directly from a browser.

---

### Q3: Why DynamoDB and not MySQL/RDS?

**A:** DynamoDB is a better fit for this use case:

| Aspect         | DynamoDB                        | MySQL/RDS                        |
|----------------|---------------------------------|----------------------------------|
| Scaling        | Automatic, seamless             | Manual (read replicas, sharding) |
| Pricing        | Pay-per-request (on-demand)     | Hourly instance charges          |
| Management     | Fully managed, zero admin       | Requires patching, backups       |
| Latency        | Single-digit millisecond reads  | Depends on instance and queries  |
| Data model     | Key-value (perfect for lookups) | Relational (overkill here)       |

Our data model is a simple key-value lookup (`short_code → long_url`), which maps directly to DynamoDB's architecture. A relational database would add unnecessary complexity and cost.

---

### Q4: What is IAM and why did you configure it?

**A:** IAM (Identity and Access Management) controls **who can do what** in AWS.

- Every Lambda function runs under an **IAM Role** that defines its permissions.
- We follow the **principle of least privilege**: our Lambda functions can only `PutItem` and `GetItem` on the `url-shortener` table — nothing more.
- Without proper IAM configuration, Lambda would either have no access to DynamoDB (and fail) or have overly broad access (a security risk).

---

### Q5: What happens when someone visits the short URL?

**A:** Here's the complete flow:

1. The browser sends a `GET` request to `https://cloudfront-domain/Xk9mZp`
2. CloudFront forwards the request to API Gateway
3. API Gateway matches the `/{shortCode}` route and invokes `lambda_redirect`
4. The Lambda function extracts `Xk9mZp` from `event['pathParameters']['shortCode']`
5. It queries DynamoDB: `get_item(Key={'short_code': 'Xk9mZp'})`
6. DynamoDB returns the item with `long_url: "https://example.com/very-long-url"`
7. Lambda returns an HTTP **302 Redirect** response with `Location: https://example.com/very-long-url`
8. The browser follows the redirect and loads the original page — transparently to the user

---

### Q6: What would you improve with more time?

**A:** Several enhancements come to mind:

1. **Click Analytics** — Track visit counts, referrers, and geographic data using a separate DynamoDB attribute or a dedicated analytics table
2. **Custom Short Codes** — Allow users to choose vanity URLs (e.g., `/my-brand`)
3. **Expiration / TTL** — Set DynamoDB TTL so links auto-expire after a configurable period
4. **Rate Limiting** — Use API Gateway usage plans or WAF to prevent abuse
5. **Authentication** — Add Cognito-based user accounts so users can manage their links
6. **URL Validation** — Verify that the target URL is reachable before shortening
7. **QR Code Generation** — Auto-generate QR codes for each short URL using a Lambda layer
8. **Collision Detection** — Check if a generated short code already exists before writing to DynamoDB

---

## 📄 License

This project is for educational / academic purposes.

"""Provision the local Silo bucket and a bucket-scoped application identity."""
import os
import time

from minio import Minio
from minio.credentials import StaticProvider
from minio.minioadmin import MinioAdmin

endpoint = os.environ["AWS_S3_ENDPOINT_URL"].removeprefix("http://").removeprefix("https://")
root_user = os.environ["MINIO_ROOT_USER"]
root_password = os.environ["MINIO_ROOT_PASSWORD"]
app_user = os.environ["AWS_ACCESS_KEY_ID"]
app_password = os.environ["AWS_SECRET_ACCESS_KEY"]
bucket = os.environ["AWS_STORAGE_BUCKET_NAME"]
policy_name = "django-app-" + bucket.replace("_", "-")

# Root credentials are used only by this one-shot provisioning container.
s3_admin = Minio(
    endpoint=endpoint,
    access_key=root_user,
    secret_key=root_password,
    secure=False,
)
admin = MinioAdmin(
    endpoint=endpoint,
    credentials=StaticProvider(root_user, root_password),
    secure=False,
)

# PUT-style admin operations make this bootstrap repeatable. The same generated
# app credentials are retained in .env across normal Compose restarts.
policy = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "s3:GetBucketLocation",
                "s3:ListBucket",
                "s3:ListBucketMultipartUploads",
            ],
            "Resource": [f"arn:aws:s3:::{bucket}"],
        },
        {
            "Effect": "Allow",
            "Action": [
                "s3:AbortMultipartUpload",
                "s3:DeleteObject",
                "s3:GetObject",
                "s3:ListMultipartUploadParts",
                "s3:PutObject",
            ],
            "Resource": [f"arn:aws:s3:::{bucket}/*"],
        },
    ],
}

# Silo's readiness probe may pass before IAM is fully initialized. Retry bucket
# and IAM provisioning together; each operation is safe to repeat.
for attempt in range(60):
    try:
        if not s3_admin.bucket_exists(bucket):
            s3_admin.make_bucket(bucket)
        admin.policy_add(policy_name, policy=policy)
        admin.user_add(app_user, app_password)
        admin.policy_set(policy_name, user=app_user)
        break
    except Exception:
        if attempt == 59:
            raise
        time.sleep(2)

print(f"Silo bucket {bucket!r} and scoped application identity are ready.")

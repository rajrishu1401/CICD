import boto3, botocore, time

class S3Service:
    def __init__(self, prefix, region):
        self.s3 = boto3.client("s3", region_name=region)
        self.bucket_name = f"{prefix}-artifacts-cicd1401"
        self.region = region

    def create_bucket(self):
        try:
            if self.region == "us-east-1":
                self.s3.create_bucket(Bucket=self.bucket_name)
            else:
                self.s3.create_bucket(
                    Bucket=self.bucket_name,
                    CreateBucketConfiguration={'LocationConstraint': self.region}
                )
            print("Created bucket:", self.bucket_name)
        except botocore.exceptions.ClientError as e:
            if e.response['Error']['Code'] == 'BucketAlreadyOwnedByYou':
                print("Bucket already exists:", self.bucket_name)
            else:
                raise
        return self.bucket_name


AWS_REGION = "ap-south-1"
PREFIX = "cicd"

# GitHub (choose one: OAuth token or CodeStar connection)
GITHUB_OWNER = "rajrishu1401"
GITHUB_REPO = "blood-report-qr"
GITHUB_BRANCH = "main"
GITHUB_OAUTH_TOKEN = None   # or None if using CodeStar
CODESTAR_CONNECTION_ARN ="arn:aws:codeconnections:ap-south-1:961341512342:connection/01581337-7ef2-4a70-8416-b5e9273dabed"            # optional alternative to OAuth

# AMI for EC2 (replace with region-specific one)
AMI_ID = "ami-02d26659fd82cf299"

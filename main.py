from config import *
from services.s3_service import S3Service
from services.iam_service import IAMService
from services.cfn_service import CFNService
from services.codebuild_service import CodeBuildService
from services.codedeploy_service import CodeDeployService
from services.codepipeline_service import CodePipelineService
import boto3
import time

def get_codebuild_arn(cb_client, project_name, retries=10, wait=5):
    """Poll CodeBuild until the project exists, then return ARN"""
    for i in range(retries):
        resp = cb_client.batch_get_projects(names=[project_name])
        if resp['projects']:
            return resp['projects'][0]['arn']
        print(f"Waiting for CodeBuild project '{project_name}' to propagate... ({i+1}/{retries})")
        time.sleep(wait)
    raise Exception(f"CodeBuild project '{project_name}' not found after {retries*wait} seconds")

def main():

    s3 = S3Service(PREFIX, AWS_REGION)
    bucket = s3.create_bucket()
    print("S3 bucket created:", bucket)

    iam = IAMService(PREFIX)

    pipeline_role = iam.create_role(
        f"{PREFIX}-PipelineRole",
        {
            "Version": "2012-10-17",
            "Statement": [
                {"Effect": "Allow", "Principal": {"Service": "codepipeline.amazonaws.com"}, "Action": "sts:AssumeRole"}
            ]
        },
        [
            "arn:aws:iam::aws:policy/AWSCodePipeline_FullAccess",
            "arn:aws:iam::aws:policy/AmazonS3FullAccess",
            "arn:aws:iam::aws:policy/AWSCodeBuildAdminAccess",
            "arn:aws:iam::aws:policy/AWSCodeDeployFullAccess"
        ]
    )

    codebuild_role = iam.create_role(
        f"{PREFIX}-CodeBuildRole",
        {"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"codebuild.amazonaws.com"},"Action":"sts:AssumeRole"}]},
        [
            "arn:aws:iam::aws:policy/AWSCodeBuildDeveloperAccess",
            "arn:aws:iam::aws:policy/AmazonS3FullAccess",
            "arn:aws:iam::aws:policy/CloudWatchLogsFullAccess"
        ]
    )

    codedeploy_role = iam.create_role(
        f"{PREFIX}-CodeDeployRole",
        {"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"codedeploy.amazonaws.com"},"Action":"sts:AssumeRole"}]},
        ["arn:aws:iam::aws:policy/service-role/AWSCodeDeployRole"]
    )

    ec2_role = iam.create_role(
        f"{PREFIX}-EC2Role",
        {"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]},
        [
            "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore",
            "arn:aws:iam::aws:policy/AmazonS3FullAccess"
        ]   
    )

    profile_name = f"{PREFIX}-InstanceProfile"
    role_name = f"{PREFIX}-EC2Role"

    profile = iam.create_instance_profile(profile_name, role_name)
    iam.wait()

    print("Waiting 30s for IAM roles and instance profile propagation...")
    time.sleep(30)

    cfn = CFNService(PREFIX, AMI_ID, AWS_REGION, bucket)
    cfn_outputs = cfn.create_stack(profile_name, role_name)
    print("AutoScaling EC2 Outputs:", cfn_outputs)

    cd = CodeDeployService(PREFIX, AWS_REGION)
    asg_name = cfn_outputs["ASGName"]
    app, dg = cd.create_app_and_group(codedeploy_role, asg_name)
    print("CodeDeploy App & Deployment Group:", app, dg)


    cb = CodeBuildService(PREFIX, AWS_REGION)
    cb_project_name = cb.create_project(GITHUB_OWNER, GITHUB_REPO, GITHUB_BRANCH, codebuild_role, bucket)
    print("CodeBuild project created:", cb_project_name)

    codebuild_client = boto3.client("codebuild", region_name=AWS_REGION)
    cb_project_arn = get_codebuild_arn(codebuild_client, cb_project_name)
    print("CodeBuild project ARN:", cb_project_arn)


    cp = CodePipelineService(PREFIX, AWS_REGION)
    cp_name = cp.create_pipeline(
        pipeline_role, bucket,
        GITHUB_OWNER, GITHUB_REPO, GITHUB_BRANCH,
        GITHUB_OAUTH_TOKEN, cb_project_name, app, dg,
        CODESTAR_CONNECTION_ARN
    )

    print("\n✅ CICD Setup Complete")
    print("S3 bucket:", bucket)
    print("Pipeline:", cp_name)
    print("CodeBuild:", cb_project_name)
    print("CodeDeploy:", app, dg)
    print("EC2:", cfn_outputs)

if __name__ == "__main__":
    main()

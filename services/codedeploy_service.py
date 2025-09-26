import boto3

class CodeDeployService:
    def __init__(self, prefix, region):
        self.cd = boto3.client("codedeploy", region_name=region)
        self.app_name = f"{prefix}-codedeploy-app"
        self.dg_name = f"{prefix}-dg"

    def create_app_and_group(self, role_arn, asg_name):
        # Create the CodeDeploy application
        try:
            self.cd.create_application(
                applicationName=self.app_name,
                computePlatform='Server'
            )
            print(f"Created application {self.app_name}")
        except self.cd.exceptions.ApplicationAlreadyExistsException:
            print(f"Application {self.app_name} already exists")

        # Create the deployment group targeting ASG (in-place style)
        try:
            self.cd.create_deployment_group(
                applicationName=self.app_name,
                deploymentGroupName=self.dg_name,
                serviceRoleArn=role_arn,
                autoScalingGroups=[asg_name],  # Target ASG
                deploymentConfigName="CodeDeployDefault.AllAtOnce",  # or OneAtATime
                deploymentStyle={
                    "deploymentType": "IN_PLACE",
                    "deploymentOption": "WITHOUT_TRAFFIC_CONTROL"
                }
            )
            print(f"Created deployment group {self.dg_name}")
        except self.cd.exceptions.DeploymentGroupAlreadyExistsException:
            print(f"Deployment group {self.dg_name} already exists")

        return self.app_name, self.dg_name

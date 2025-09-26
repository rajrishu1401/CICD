import boto3
import time
import textwrap
import json
from botocore.exceptions import ClientError

class CFNService:
    def __init__(self, prefix, ami_id, region, bucket):
        self.cf = boto3.client("cloudformation", region_name=region)
        self.prefix = prefix
        self.stack_name = f"{prefix}-autoscaling-stack"
        self.ami_id = ami_id
        self.region = region
        self.bucket = bucket

    def create_stack(self,instance_profile_name, instance_role_name, key_name="MyKeyEx5",
                     vpc_id="vpc-03d3c648b28e6a536",
                     subnet1="subnet-0316fe14b6a9551f9",
                     subnet2="subnet-0a928bec4e0c21aab"):

        template = textwrap.dedent(f"""
        AWSTemplateFormatVersion: '2010-09-09'
        Resources:
          EC2InstanceProfile:
            Type: AWS::IAM::InstanceProfile
            Properties:
              Roles:
                - {instance_role_name}

          InstanceSecurityGroup:
            Type: AWS::EC2::SecurityGroup
            Properties:
              GroupDescription: Enable SSH and HTTP access
              VpcId: {vpc_id}
              SecurityGroupIngress:
                - IpProtocol: tcp
                  FromPort: 22
                  ToPort: 22
                  CidrIp: 0.0.0.0/0
                - IpProtocol: tcp
                  FromPort: 80
                  ToPort: 80
                  CidrIp: 0.0.0.0/0

          ALBSecurityGroup:
            Type: AWS::EC2::SecurityGroup
            Properties:
              GroupDescription: ALB SG
              VpcId: {vpc_id}
              SecurityGroupIngress:
                - IpProtocol: tcp
                  FromPort: 80
                  ToPort: 80
                  CidrIp: 0.0.0.0/0

          LaunchTemplate:
            Type: AWS::EC2::LaunchTemplate
            Properties:
              LaunchTemplateName: "{self.prefix}-launch-template"
              LaunchTemplateData:
                ImageId: {self.ami_id}
                InstanceType: t2.micro
                KeyName: {key_name}
                IamInstanceProfile:
                  Arn: !GetAtt EC2InstanceProfile.Arn
                NetworkInterfaces:
                  - AssociatePublicIpAddress: true
                    DeviceIndex: 0
                    Groups:
                      - !Ref InstanceSecurityGroup
                TagSpecifications:
                  - ResourceType: instance
                    Tags:
                      - Key: Name
                        Value: demo-cicd-ec2
                      - Key: CICD
                        Value: True
                UserData:
                  Fn::Base64: !Sub |
                    #!/bin/bash
                    sudo apt update
                    sudo apt install ruby-full -y
                    sudo apt install wget
                    cd /home/ubuntu
                    curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
                    sudo apt install unzip
                    unzip awscliv2.zip
                    sudo ./aws/install
                    aws s3 cp s3://aws-codedeploy-ap-south-1/latest/install . --region ap-south-1
                    chmod +x ./install
                    sudo ./install auto
                    sudo apt-get update
                    sudo service codedeploy-agent status
                    sudo apt-get install -y apache2

          ALB:
            Type: AWS::ElasticLoadBalancingV2::LoadBalancer
            Properties:
              Subnets:
                - {subnet1}
                - {subnet2}
              SecurityGroups:
                - !Ref ALBSecurityGroup

          TargetGroup:
            Type: AWS::ElasticLoadBalancingV2::TargetGroup
            Properties:
              VpcId: {vpc_id}
              Protocol: HTTP
              Port: 80
              TargetType: instance
              HealthCheckPath: /

          Listener:
            Type: AWS::ElasticLoadBalancingV2::Listener
            Properties:
              LoadBalancerArn: !Ref ALB
              Port: 80
              Protocol: HTTP
              DefaultActions:
                - Type: forward
                  TargetGroupArn: !Ref TargetGroup

          AutoScalingGroup:
            Type: AWS::AutoScaling::AutoScalingGroup
            DependsOn: LaunchTemplate
            Properties:
              VPCZoneIdentifier:
                - {subnet1}
                - {subnet2}
              MinSize: "2"
              MaxSize: "4"
              DesiredCapacity: "2"
              LaunchTemplate:
                LaunchTemplateName: "{self.prefix}-launch-template"
                Version: !GetAtt LaunchTemplate.LatestVersionNumber
              TargetGroupARNs:
                - !Ref TargetGroup
              Tags:
                - Key: Name
                  Value: demo-cicd-ec2
                  PropagateAtLaunch: true
                - Key: CICD
                  Value: True
                  PropagateAtLaunch: true

          ScalingPolicyCPU:
            Type: AWS::AutoScaling::ScalingPolicy
            Properties:
              AutoScalingGroupName: !Ref AutoScalingGroup
              PolicyType: TargetTrackingScaling
              TargetTrackingConfiguration:
                PredefinedMetricSpecification:
                  PredefinedMetricType: ASGAverageCPUUtilization
                TargetValue: 50.0

        Outputs:
          ALBDNS:
            Value: !GetAtt ALB.DNSName
          ASGName:
            Value: !Ref AutoScalingGroup
          TargetGroupARN:
            Value: !Ref TargetGroup
        """)

        # Delete old stack
        try:
            self.cf.describe_stacks(StackName=self.stack_name)
            print("Deleting previous failed stack...")
            self.cf.delete_stack(StackName=self.stack_name)
            waiter = self.cf.get_waiter('stack_delete_complete')
            waiter.wait(StackName=self.stack_name)
            print("Previous stack deleted.")
        except self.cf.exceptions.ClientError:
            pass

        time.sleep(20)  # Wait for IAM propagation

        # Create stack
        self.cf.create_stack(
          StackName=self.stack_name,
          TemplateBody=template,
          Capabilities=['CAPABILITY_NAMED_IAM']
        )

        print("Creating stack:", self.stack_name)

        # Wait for completion
        waiter = self.cf.get_waiter('stack_create_complete')
        waiter.wait(StackName=self.stack_name)
        print("Stack creation complete.")

        stack_info = self.cf.describe_stacks(StackName=self.stack_name)["Stacks"][0]
        return {o["OutputKey"]: o["OutputValue"] for o in stack_info.get("Outputs", [])}

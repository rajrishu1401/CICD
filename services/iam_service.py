import boto3, json, time, botocore

class IAMService:
    def __init__(self, prefix):
        self.iam = boto3.client("iam")
        self.prefix = prefix
        self.role_arns = {}

    def create_role(self, role_name, assume_policy, policies=None, inline=None):
        try:
            self.iam.create_role(
                RoleName=role_name,
                AssumeRolePolicyDocument=json.dumps(assume_policy)
            )
            print("Created role:", role_name)
        except botocore.exceptions.ClientError as e:
            if e.response['Error']['Code'] != 'EntityAlreadyExists':
                raise
            print("Role exists:", role_name)

        if policies:
            for p in policies:
                try:
                    self.iam.attach_role_policy(RoleName=role_name, PolicyArn=p)
                except Exception:
                    pass
        if inline:
            for name, doc in inline.items():
                self.iam.put_role_policy(RoleName=role_name, PolicyName=name,
                                         PolicyDocument=json.dumps(doc))

        arn = self.iam.get_role(RoleName=role_name)["Role"]["Arn"]
        self.role_arns[role_name] = arn
        return arn

    def create_instance_profile(self, profile_name, role_name):
        try:
            self.iam.create_instance_profile(InstanceProfileName=profile_name)
        except botocore.exceptions.ClientError as e:
            if e.response['Error']['Code'] != 'EntityAlreadyExists':
                raise
        try:
            self.iam.add_role_to_instance_profile(
                InstanceProfileName=profile_name, RoleName=role_name
            )
        except Exception:
            pass
        return profile_name

    def wait(self):
        print("Waiting for IAM roles to propagate...")
        time.sleep(10)

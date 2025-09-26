import boto3

class CodePipelineService:
    def __init__(self, prefix, region):
        self.cp = boto3.client("codepipeline", region_name=region)
        self.pipeline_name = f"{prefix}-pipeline"

    def create_pipeline(self, role_arn, bucket, repo_owner, repo_name, branch,
                        gh_token, cb_project, cd_app, cd_dg, codestar=None):
        stages = []

        # Source stage
        if codestar:
            source_action = {
                'name': 'Source',
                'actionTypeId': {'category': 'Source', 'owner': 'AWS',
                                 'provider': 'CodeStarSourceConnection', 'version': '1'},
                'configuration': {
                    'ConnectionArn': codestar,
                    'FullRepositoryId': f"{repo_owner}/{repo_name}",
                    'BranchName': branch,
                },
                'outputArtifacts': [{'name': 'SourceArtifact'}],
                'runOrder': 1
            }
        else:
            source_action = {
                'name': 'Source',
                'actionTypeId': {'category': 'Source', 'owner': 'ThirdParty',
                                 'provider': 'GitHub', 'version': '1'},
                'configuration': {'Owner': repo_owner, 'Repo': repo_name,
                                  'Branch': branch, 'OAuthToken': gh_token},
                'outputArtifacts': [{'name': 'SourceArtifact'}],
                'runOrder': 1
            }
        stages.append({'name': 'Source', 'actions': [source_action]})

        # Build
        build_action = {
            'name': 'Build',
            'actionTypeId': {'category': 'Build', 'owner': 'AWS',
                             'provider': 'CodeBuild', 'version': '1'},
            'configuration': {'ProjectName': cb_project},
            'inputArtifacts': [{'name': 'SourceArtifact'}],
            'outputArtifacts': [{'name': 'BuildArtifact'}]
        }
        stages.append({'name': 'Build', 'actions': [build_action]})

        # Deploy
        deploy_action = {
            'name': 'Deploy',
            'actionTypeId': {'category': 'Deploy', 'owner': 'AWS',
                             'provider': 'CodeDeploy', 'version': '1'},
            'configuration': {'ApplicationName': cd_app, 'DeploymentGroupName': cd_dg},
            'inputArtifacts': [{'name': 'BuildArtifact'}]
        }
        stages.append({'name': 'Deploy', 'actions': [deploy_action]})

        pipeline = {
            'pipeline': {
                'name': self.pipeline_name,
                'roleArn': role_arn,
                'artifactStore': {'type': 'S3', 'location': bucket},
                'stages': stages
            }
        }

        try:
            self.cp.create_pipeline(**pipeline)
            print("Created pipeline:", self.pipeline_name)
        except Exception as e:
            if "AlreadyExistsException" in str(e):
                print("Pipeline exists.")
        return self.pipeline_name

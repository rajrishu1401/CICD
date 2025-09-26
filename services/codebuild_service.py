import boto3
import json

class CodeBuildService:
    def __init__(self, prefix, region):
        self.cb = boto3.client("codebuild", region_name=region)
        self.project_name = f"{prefix}-codebuild"

    def create_project(self, repo_owner, repo_name, branch, role_arn, bucket):
        # Corrected: Simplified buildspec. Artifacts are handled by the main project definition.
        buildspec = {
            "version": "0.2",
            "phases": {
                "install": {"commands": ["echo Installing..."]},
                "build": {"commands": ["echo Packaging...", "zip -r deploy.zip . -x '.git/*'"]}
            },
            "artifacts": {
                "files": ["deploy.zip"]
            }
        }

        try:
            self.cb.create_project(
                name=self.project_name,
                source={
                    'type': 'GITHUB',
                    'location': f"https://github.com/{repo_owner}/{repo_name}.git",
                    # Note: You can still define the buildspec inline
                    #'buildspec': json.dumps(buildspec)
                },
                # This is the primary and correct way to define the output artifact
                artifacts={
                    'type': 'S3',
                    'location': bucket,
                    'packaging': 'ZIP',
                    'name': 'deploy.zip',
                    # Using NONE packaging means CodeBuild won't re-zip your file
                    'overrideArtifactName': True
                },
                environment={
                    'type': 'LINUX_CONTAINER',
                    'image': 'aws/codebuild/standard:6.0',
                    'computeType': 'BUILD_GENERAL1_SMALL'
                },
                serviceRole=role_arn,
                sourceVersion=branch
            )
            print("Created CodeBuild project:", self.project_name)
        except self.cb.exceptions.ResourceAlreadyExistsException:
            print("Project exists:", self.project_name)
        except Exception as e:
            print("Error creating CodeBuild project:", e)
            raise

        return self.project_name
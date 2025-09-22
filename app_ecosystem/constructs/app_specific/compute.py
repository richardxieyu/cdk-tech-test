from aws_cdk import (
    aws_ecs as ecs,
    aws_ec2 as ec2,
)
from constructs import Construct

from app_ecosystem.stacks.common_infra import CommonInfraStack


class AppSpecificComputeConstruct(Construct):
    def __init__(
        self,
        scope: Construct,
        id: str,
        common_infra: CommonInfraStack,
        app_config: dict,
        extra_env: dict = None, 
        **kwargs,
    ) -> None:
        super().__init__(scope, id, **kwargs)

        self.app_config = app_config

        # Create Fargate Task Definition as before
        self.ecs_task_definition = ecs.FargateTaskDefinition(
            self,
            f"{self.app_config['name'].title()}ECSTaskDefinition",
            memory_limit_mib=self.app_config["total_task_memory"],
            cpu=self.app_config["total_task_cpu"],
        )

        # -----------------------------
        # UPDATED: Support multiple containers per app
        # -----------------------------
        self.ecs_containers = []
        base_port = common_infra.networking.ecs_task_port

        for i, container_cfg in enumerate(self.app_config["containers"]):
            port = base_port + i  # Incremental port assignment

            container = self.ecs_task_definition.add_container(
                container_cfg["container_name"].title(),  # Updated: container name from containers list
                image=ecs.ContainerImage.from_registry(container_cfg["docker_image"]),  # Updated: image from containers list
                environment={
                    "SOME_EXISTING_ENV": "value",
                    **(extra_env or {})
                },
                logging=ecs.LogDrivers.aws_logs(stream_prefix=self.app_config["name"]),
                port_mappings=[ecs.PortMapping(container_port=port)],  # Updated: port mapping per container
                secrets={
                    "DB_CREDS": ecs.Secret.from_secrets_manager(
                        common_infra.storage.db_creds_secret
                    ),
                },
            )
            self.ecs_containers.append(container)
        # -----------------------------
        # END UPDATED
        # -----------------------------

        # Create the ECS Fargate Service as before
        self.ecs_service = ecs.FargateService(
            self,
            f"{self.app_config['name'].title()}ECSService",
            cluster=common_infra.compute.ecs_cluster,
            task_definition=self.ecs_task_definition,
            vpc_subnets=ec2.SubnetSelection(
                subnets=common_infra.networking.vpc.select_subnets(
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_EGRESS
                ).subnets,
            ),
            security_groups=[common_infra.networking.ecs_sg],
            min_healthy_percent=0,
        )

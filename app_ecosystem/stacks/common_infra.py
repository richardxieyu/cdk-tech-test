from aws_cdk import (
    Stack,
    aws_ec2 as ec2,
    aws_elasticache as elasticache,
)
from constructs import Construct

from app_ecosystem.constructs.common.networking import CommonNetworkingConstruct
from app_ecosystem.constructs.common.storage import CommonStorageConstruct
from app_ecosystem.constructs.common.compute import CommonComputeConstruct


class CommonInfraStack(Stack):
    def __init__(
        self, scope: Construct, construct_id: str, network_config: dict, **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # <-- assign network_config first
        self.network_config = network_config

        # ----------------------------
        # Common Networking
        # ----------------------------
        self.networking = CommonNetworkingConstruct(
            self,
            "CommonNetworking",
            network_config=network_config,            
        )

        # ----------------------------
        # Common Storage
        # ----------------------------
        self.storage = CommonStorageConstruct(
            self,
            "CommonStorage",
            common_networking=self.networking,
        )

        # ----------------------------
        # Common Compute
        # ----------------------------
        self.compute = CommonComputeConstruct(
            self,
            "CommonCompute",
            common_networking=self.networking,
        )

        # ----------------------------
        # Valkey Serverless Cache
        # ----------------------------
        # Create a dedicated security group for Valkey
        self.valkey_sg = ec2.SecurityGroup(
            self,
            "ValkeySecurityGroup",
            vpc=self.networking.vpc,
            description="Security group for Valkey serverless cache",
            allow_all_outbound=True
        )

        # Allow ECS tasks to access Valkey cache on port 6379
        self.valkey_sg.connections.allow_from(
            self.networking.ecs_sg,
            ec2.Port.tcp(self.network_config["valkey_port"]),
            "Allow ECS tasks to connect to Valkey cache"
        )

        # List of private subnet IDs
        private_subnet_ids = [subnet.subnet_id for subnet in self.networking.private_subnets]

        # Create the Valkey serverless cache cluster
        self.valkey_cluster = elasticache.CfnServerlessCache(
            self,
            "ValkeyCluster",
            engine="redis",
            serverless_cache_name="shared-valkey-cache",
            security_group_ids=[self.valkey_sg.security_group_id],
            subnet_ids=private_subnet_ids,
            cache_usage_limits={
                "dataStorage": {"maximum": 10, "unit": "GB"}
            },
        )

        # Expose the endpoint for ECS tasks
        self.valkey_endpoint = self.valkey_cluster.attr_reader_endpoint_address

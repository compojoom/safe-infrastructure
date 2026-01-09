"""
Django management command to set up a test chain configuration for forked networks.
This script is mounted into the safe-config-service container at runtime.
"""

import io
import os

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from PIL import Image

from chains.models import Chain, Feature, GasPrice, Wallet


def create_placeholder_image(color: str = "#B8AAF8") -> ContentFile:
    """Create a simple 64x64 placeholder image."""
    img = Image.new("RGB", (64, 64), color)
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    return ContentFile(buffer.getvalue(), name="currency_logo.png")


# Default Safe contract addresses (canonical deployments on most chains)
SAFE_CONTRACTS = {
    "safe_singleton_address": "0x29fcB43b46531BcA003ddC8FCB67FFE91900C762",  # v1.4.1+L2
    "safe_proxy_factory_address": "0x4e1DCf7AD4e460CfD30791CCC4F9c8a4f820ec67",  # v1.4.1
    "multi_send_address": "0x38869bf66a61cF6bDB996A6aE40D5853Fd43B526",
    "multi_send_call_only_address": "0x9641d764fc13c8B624c04430C7356C1C7C8102e2",
    "fallback_handler_address": "0xfd0732Dc9E303f09fCEf3a7388Ad10A83459Ec99",
    "sign_message_lib_address": "0xd53cd0aB83D845Ac265BE939c57F53AD838012c9",
    "create_call_address": "0x9b35Af71d77eaf8d7e40252370304687390A1A52",
    "simulate_tx_accessor_address": "0x3d4BA2E0884aa488718476ca2FB8Efc291A46199",
    "safe_web_authn_signer_factory_address": "0xF7488fFbe67327ac9f37D5F722d83Fc900852Fbf",
}

# Features commonly enabled for chains
DEFAULT_FEATURES = [
    "CONTRACT_INTERACTION",
    "DOMAIN_LOOKUP",
    "EIP1559",
    "ERC721",
    "SAFE_APPS",
    "SAFE_TX_GAS_OPTIONAL",
    "SPENDING_LIMIT",
    "TX_SIMULATION",
    "DEFAULT_TOKENLIST",
    "RELAYING",
    "RISK_MITIGATION",
    "PROPOSERS",
    "COUNTERFACTUAL",
    "DELETE_TX",
    "SPEED_UP_TX",
]

# Wallets commonly enabled
DEFAULT_WALLETS = [
    "coinbase",
    "injected",
    "keystone",
    "ledger",
    "pk",
    "safeMobile",
    "trezor",
    "walletConnect_v2",
]


class Command(BaseCommand):
    help = "Set up a test chain configuration for forked networks"

    def add_arguments(self, parser):
        parser.add_argument(
            "--chain-id",
            type=int,
            default=None,
            help="Chain ID. Defaults to FORK_CHAIN_ID env var.",
        )
        parser.add_argument(
            "--chain-name",
            type=str,
            default="Test Fork",
            help="Chain display name",
        )
        parser.add_argument(
            "--rpc-url",
            type=str,
            default=None,
            help="RPC URL for the chain. Defaults to http://hardhat:8545",
        )
        parser.add_argument(
            "--txs-url",
            type=str,
            default=None,
            help="Transaction service URL. Defaults to http://nginx:8000/txs/",
        )

    def handle(self, *args, **options):
        chain_id = options["chain_id"] or os.environ.get("FORK_CHAIN_ID")
        if chain_id is None:
            raise CommandError(
                "Chain ID required. Use --chain-id or set FORK_CHAIN_ID env var."
            )
        chain_id = int(chain_id)

        rpc_url = options["rpc_url"] or os.environ.get(
            "TEST_RPC_URL", "http://hardhat:8545"
        )
        txs_url = options["txs_url"] or os.environ.get(
            "TEST_TXS_URL", "http://nginx:8000/txs/"
        )
        chain_name = options["chain_name"]

        self.stdout.write(f"Setting up test chain: {chain_name} (ID: {chain_id})")
        self.stdout.write(f"  RPC URL: {rpc_url}")
        self.stdout.write(f"  TXS URL: {txs_url}")

        # Create or update chain
        chain_defaults = {
            "relevance": 1,  # High priority
            "name": chain_name,
            "short_name": f"test{chain_id}",
            "description": f"Forked test network (chain ID {chain_id})",
            "l2": True,
            "is_testnet": True,
            "zk": False,
            "rpc_authentication": Chain.RpcAuthentication.NO_AUTHENTICATION,
            "rpc_uri": rpc_url,
            "safe_apps_rpc_authentication": Chain.RpcAuthentication.NO_AUTHENTICATION,
            "safe_apps_rpc_uri": rpc_url,
            "public_rpc_authentication": Chain.RpcAuthentication.NO_AUTHENTICATION,
            "public_rpc_uri": rpc_url,
            "block_explorer_uri_address_template": "https://sepolia.etherscan.io/address/{{address}}",
            "block_explorer_uri_tx_hash_template": "https://sepolia.etherscan.io/tx/{{txHash}}",
            "block_explorer_uri_api_template": "https://api-sepolia.etherscan.io/api?module={{module}}&action={{action}}&address={{address}}&apiKey={{apiKey}}",
            "currency_name": "Sepolia Ether",
            "currency_symbol": "ETH",
            "currency_decimals": 18,
            "transaction_service_uri": txs_url,
            "vpc_transaction_service_uri": txs_url,
            "theme_text_color": "#ffffff",
            "theme_background_color": "#B8AAF8",
            "recommended_master_copy_version": "1.4.1",
            "hidden": False,
            # Safe contract addresses
            **SAFE_CONTRACTS,
        }

        chain, created = Chain.objects.update_or_create(
            id=chain_id,
            defaults=chain_defaults,
        )

        # Handle image fields separately (they need special handling)
        if created or not chain.currency_logo_uri:
            chain.currency_logo_uri.save(
                f"chains/{chain_id}/currency_logo.png",
                create_placeholder_image("#B8AAF8"),
                save=True,
            )

        status = "Created" if created else "Updated"
        self.stdout.write(f"  {status} Chain {chain_id}")

        # Create gas price (fixed for test environment)
        gas_price, created = GasPrice.objects.update_or_create(
            chain=chain,
            oracle_uri=None,
            defaults={
                "fixed_wei_value": 1000000000,  # 1 gwei
                "rank": 1,
            },
        )
        status = "Created" if created else "Updated"
        self.stdout.write(f"  {status} GasPrice for chain {chain_id}")

        # Set up features
        self._setup_features(chain)

        # Set up wallets
        self._setup_wallets(chain)

        self.stdout.write(
            self.style.SUCCESS(f"Test chain {chain_name} configured successfully!")
        )

    def _setup_features(self, chain: Chain):
        """Enable default features for the chain."""
        for feature_key in DEFAULT_FEATURES:
            feature, _ = Feature.objects.get_or_create(
                key=feature_key,
                defaults={"description": f"Feature: {feature_key}"},
            )
            feature.chains.add(chain)
        self.stdout.write(f"  Enabled {len(DEFAULT_FEATURES)} features")

    def _setup_wallets(self, chain: Chain):
        """Enable default wallets for the chain."""
        for wallet_key in DEFAULT_WALLETS:
            wallet, _ = Wallet.objects.get_or_create(key=wallet_key)
            wallet.chains.add(chain)
        self.stdout.write(f"  Enabled {len(DEFAULT_WALLETS)} wallets")

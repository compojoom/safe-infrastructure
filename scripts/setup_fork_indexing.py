import os

from django.core.management.base import BaseCommand, CommandError

from safe_transaction_service.history.models import (
    IndexingStatus,
    IndexingStatusType,
    ProxyFactory,
    SafeMasterCopy,
)


SAFE_MASTER_COPIES = [
    # (address, version, l2)
    # v1.3.0
    ("0x3E5c63644E683549055b9Be8653de26E0B4CD36E", "1.3.0+L2", True),
    # v1.4.1
    ("0x29fcB43b46531BcA003ddC8FCB67FFE91900C762", "1.4.1+L2", True),
    # v1.5.0
    ("0xEdd160fEBBD92E350D4D398fb636302fccd67C7e", "1.5.0+L2", True),
]

PROXY_FACTORIES = [
    "0xa6B71E26C5e0845f74c812102Ca7114b6a896AB2",  # v1.3.0
    "0x4e1DCf7AD4e460CfD30791CCC4F9c8a4f820ec67",  # v1.4.1
    "0x14F2982D601c9458F93bd70B218933A6f8165e7b",  # v1.5.0
]


class Command(BaseCommand):
    help = "Configure transaction service to index from a specific fork block"

    def add_arguments(self, parser):
        parser.add_argument(
            "--fork-block",
            type=int,
            default=None,
            help="Block number to start indexing from. Defaults to FORK_BLOCK_NUMBER env var.",
        )
        parser.add_argument(
            "--clear-existing",
            action="store_true",
            help="Clear existing SafeMasterCopy and ProxyFactory entries before setup",
        )

    def handle(self, *args, **options):
        fork_block = options["fork_block"] or os.environ.get("FORK_BLOCK_NUMBER")

        if fork_block is None:
            raise CommandError(
                "Fork block number required. Use --fork-block or set FORK_BLOCK_NUMBER env var."
            )

        fork_block = int(fork_block)
        self.stdout.write(f"Setting up fork indexing from block {fork_block}")

        if options["clear_existing"]:
            self.stdout.write("Clearing existing SafeMasterCopy and ProxyFactory entries...")
            SafeMasterCopy.objects.all().delete()
            ProxyFactory.objects.all().delete()

        self._setup_master_copies(fork_block)
        self._setup_proxy_factories(fork_block)
        self._setup_indexing_status(fork_block)

        self.stdout.write(
            self.style.SUCCESS(f"Fork indexing configured to start at block {fork_block}")
        )

    def _setup_master_copies(self, fork_block: int):
        for address, version, l2 in SAFE_MASTER_COPIES:
            obj, created = SafeMasterCopy.objects.update_or_create(
                address=address,
                defaults={
                    "initial_block_number": fork_block,
                    "tx_block_number": fork_block,
                    "version": version,
                    "l2": l2,
                },
            )
            status = "Created" if created else "Updated"
            self.stdout.write(f"  {status} SafeMasterCopy {version} at {address}")

    def _setup_proxy_factories(self, fork_block: int):
        for address in PROXY_FACTORIES:
            obj, created = ProxyFactory.objects.update_or_create(
                address=address,
                defaults={
                    "initial_block_number": fork_block,
                    "tx_block_number": fork_block,
                },
            )
            status = "Created" if created else "Updated"
            self.stdout.write(f"  {status} ProxyFactory at {address}")

    def _setup_indexing_status(self, fork_block: int):
        obj, created = IndexingStatus.objects.update_or_create(
            indexing_type=IndexingStatusType.ERC20_721_EVENTS.value,
            defaults={"block_number": fork_block},
        )
        status = "Created" if created else "Updated"
        self.stdout.write(f"  {status} ERC20/721 IndexingStatus at block {fork_block}")

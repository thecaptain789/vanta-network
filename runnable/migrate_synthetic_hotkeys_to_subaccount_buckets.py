#!/usr/bin/env python3
"""
Migrate existing synthetic hotkeys from old buckets to new subaccount buckets.

Migration mapping:
- CHALLENGE → SUBACCOUNT_CHALLENGE
- PROBATION → SUBACCOUNT_FUNDED
- MAINCOMP → SUBACCOUNT_FUNDED

No synthetic hotkeys are migrated to SUBACCOUNT_ALPHA initially.

Usage:
    python runnable/migrate_synthetic_hotkeys_to_subaccount_buckets.py            # Perform migration
    python runnable/migrate_synthetic_hotkeys_to_subaccount_buckets.py --dry-run  # Preview only
"""

import sys
import bittensor as bt
from entity_management.entity_utils import is_synthetic_hotkey
from vali_objects.challenge_period.challengeperiod_client import ChallengePeriodClient
from vali_objects.enums.miner_bucket_enum import MinerBucket
from vali_objects.vali_config import ValiConfig, RPCConnectionMode


def migrate_synthetic_hotkeys(dry_run: bool = False):
    """
    Migrate synthetic hotkeys to new subaccount buckets.

    Args:
        dry_run: If True, only print what would be migrated without making changes
    """
    mode_str = "DRY RUN MODE" if dry_run else "LIVE MIGRATION"
    bt.logging.info(f"Starting synthetic hotkey migration - {mode_str}")
    bt.logging.info("=" * 80)

    client = ChallengePeriodClient(
        running_unit_tests=False,
        connection_mode=RPCConnectionMode.RPC
    )

    # Get all miners from old buckets
    challenge_miners = client.get_hotkeys_by_bucket(MinerBucket.CHALLENGE)
    probation_miners = client.get_hotkeys_by_bucket(MinerBucket.PROBATION)
    maincomp_miners = client.get_hotkeys_by_bucket(MinerBucket.MAINCOMP)

    migrations = []

    # CHALLENGE → SUBACCOUNT_CHALLENGE
    for hotkey in challenge_miners:
        if is_synthetic_hotkey(hotkey):
            migrations.append((hotkey, MinerBucket.CHALLENGE, MinerBucket.SUBACCOUNT_CHALLENGE))

    # PROBATION → SUBACCOUNT_FUNDED
    for hotkey in probation_miners:
        if is_synthetic_hotkey(hotkey):
            migrations.append((hotkey, MinerBucket.PROBATION, MinerBucket.SUBACCOUNT_FUNDED))

    # MAINCOMP → SUBACCOUNT_FUNDED
    for hotkey in maincomp_miners:
        if is_synthetic_hotkey(hotkey):
            migrations.append((hotkey, MinerBucket.MAINCOMP, MinerBucket.SUBACCOUNT_FUNDED))

    # Print summary
    bt.logging.info(f"Found {len(migrations)} synthetic hotkeys to migrate:")
    bt.logging.info(f"  - CHALLENGE → SUBACCOUNT_CHALLENGE: {sum(1 for _, old, _ in migrations if old == MinerBucket.CHALLENGE)}")
    bt.logging.info(f"  - PROBATION → SUBACCOUNT_FUNDED: {sum(1 for _, old, _ in migrations if old == MinerBucket.PROBATION)}")
    bt.logging.info(f"  - MAINCOMP → SUBACCOUNT_FUNDED: {sum(1 for _, old, _ in migrations if old == MinerBucket.MAINCOMP)}")
    bt.logging.info("=" * 80)

    if len(migrations) == 0:
        bt.logging.info("No synthetic hotkeys to migrate. Migration complete.")
        return

    # Perform migrations (or preview in dry-run mode)
    for i, (hotkey, old_bucket, new_bucket) in enumerate(migrations, 1):
        start_time = client.get_miner_start_time(hotkey)

        # Print migration details
        action = "WOULD MIGRATE" if dry_run else "MIGRATING"
        bt.logging.info(
            f"[{i}/{len(migrations)}] {action}: {hotkey}\n"
            f"             Old Bucket: {old_bucket.value}\n"
            f"             New Bucket: {new_bucket.value}\n"
            f"             Start Time: {start_time}"
        )

        # Only perform actual migration if not dry-run
        if not dry_run:
            client.set_miner_bucket(hotkey, new_bucket, start_time)

    bt.logging.info("=" * 80)
    if dry_run:
        bt.logging.info(f"DRY RUN COMPLETE: Would migrate {len(migrations)} synthetic hotkeys")
        bt.logging.info("Run without --dry-run to perform actual migration")
    else:
        client.write_challengeperiod_from_memory_to_disk()
        bt.logging.info(f"MIGRATION COMPLETE: Successfully migrated {len(migrations)} synthetic hotkeys")


if __name__ == "__main__":
    # Check for --dry-run flag
    dry_run = "--dry-run" in sys.argv
    migrate_synthetic_hotkeys(dry_run=dry_run)

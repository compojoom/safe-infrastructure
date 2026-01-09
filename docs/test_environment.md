# Safe Test Environment with Forked Chain

This setup allows you to run the Safe wallet infrastructure against a forked blockchain (e.g., Sepolia), starting indexing from the fork block.

## Prerequisites

- Docker and Docker Compose
- An RPC URL for the chain you want to fork (e.g., Infura, Alchemy)

## Quick Start

### Option 1: Using .env.test file (recommended)

```bash
# Copy the template
cp env.test.template .env.test

# Edit with your values
nano .env.test  # or your preferred editor

# Start the test environment
./scripts/run_test_env.sh
```

### Option 2: Export environment variables

```bash
export FORK_RPC_URL=https://sepolia.infura.io/v3/YOUR_API_KEY
export FORK_BLOCK_NUMBER=7500000

./scripts/run_test_env.sh
```

### Clean start (removes previous data)

```bash
./scripts/run_test_env.sh --clean
```

## Environment Variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `FORK_RPC_URL` | Yes | - | RPC URL to fork from |
| `FORK_BLOCK_NUMBER` | Yes | - | Block number to fork at |
| `FORK_CHAIN_ID` | No | 11155111 | Chain ID (Sepolia) |
| `TXS_VERSION` | No | latest | Transaction service version |
| `CFG_VERSION` | No | latest | Config service version |
| `CGW_VERSION` | No | latest | Client gateway version |
| `UI_VERSION` | No | latest | Wallet UI version |
| `EVENTS_VERSION` | No | latest | Events service version |
| `REVERSE_PROXY_PORT` | No | 8000 | Port for the API |

## How It Works

1. **Hardhat Node**: Forks the specified chain at `FORK_BLOCK_NUMBER`
2. **Init Container**: Runs migrations and configures the transaction service to:
   - Register Safe v1.3.0, v1.4.1, and v1.5.0 contracts
   - Set indexing to start from `FORK_BLOCK_NUMBER`
3. **Indexers**: Start watching for new Safe deployments from the fork block

## Registered Contracts

The following contracts are pre-registered:

### Safe Master Copies (L2)
| Version | Address |
|---------|---------|
| 1.3.0 | `0x3E5c63644E683549055b9Be8653de26E0B4CD36E` |
| 1.4.1 | `0x29fcB43b46531BcA003ddC8FCB67FFE91900C762` |
| 1.5.0 | `0xEdd160fEBBD92E350D4D398fb636302fccd67C7e` |

### Proxy Factories
| Version | Address |
|---------|---------|
| 1.3.0 | `0xa6B71E26C5e0845f74c812102Ca7114b6a896AB2` |
| 1.4.1 | `0x4e1DCf7AD4e460CfD30791CCC4F9c8a4f820ec67` |
| 1.5.0 | `0x14F2982D601c9458F93bd70B218933A6f8165e7b` |

## Accessing Services

Once running:
- **API**: http://localhost:8000/txs/
- **Wallet UI**: http://localhost:8080

## Funding Test Accounts

You can fund accounts using Hardhat's JSON-RPC methods:

```bash
# Fund an address with 100 ETH
curl -X POST http://localhost:8545 \
  -H "Content-Type: application/json" \
  -d '{
    "jsonrpc": "2.0",
    "method": "hardhat_setBalance",
    "params": ["0xYourAddress", "0x56BC75E2D63100000"],
    "id": 1
  }'
```

## Monitoring

```bash
# View all logs
docker compose -f docker-compose.test.yml logs -f

# View specific service logs
docker compose -f docker-compose.test.yml logs -f txs-worker-indexer

# Check indexing status
curl http://localhost:8000/txs/api/v1/about/indexing/
```

## Stopping

```bash
docker compose -f docker-compose.test.yml down

# To also remove volumes and data
docker compose -f docker-compose.test.yml down -v
rm -rf ./data
```

## Troubleshooting

### Hardhat node not starting
Check that `FORK_RPC_URL` is valid and accessible:
```bash
curl $FORK_RPC_URL -X POST -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","method":"eth_blockNumber","params":[],"id":1}'
```

### Indexer not finding new Safes
1. Check the indexer logs for errors
2. Verify the proxy factory addresses are correct for your chain
3. Ensure `FORK_BLOCK_NUMBER` is set correctly

#!/bin/bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

# Load .env.test if it exists (won't override already-set env vars)
if [ -f ".env.test" ]; then
    echo "Loading environment from .env.test"
    set -a
    source .env.test
    set +a
fi

# Check required environment variables
if [ -z "$FORK_RPC_URL" ]; then
    echo "Error: FORK_RPC_URL is required"
    echo ""
    echo "Option 1: Create .env.test file:"
    echo "  cp env.test.template .env.test"
    echo "  # Edit .env.test with your values"
    echo ""
    echo "Option 2: Export directly:"
    echo "  export FORK_RPC_URL=https://sepolia.infura.io/v3/YOUR_KEY"
    echo "  export FORK_BLOCK_NUMBER=7500000"
    exit 1
fi

if [ -z "$FORK_BLOCK_NUMBER" ]; then
    echo "Error: FORK_BLOCK_NUMBER is required"
    echo "Example: export FORK_BLOCK_NUMBER=7500000"
    exit 1
fi

# Set defaults
export FORK_CHAIN_ID=${FORK_CHAIN_ID:-11155111}
export TXS_VERSION=${TXS_VERSION:-latest}
export CFG_VERSION=${CFG_VERSION:-latest}
export CGW_VERSION=${CGW_VERSION:-latest}
export UI_VERSION=${UI_VERSION:-latest}
export EVENTS_VERSION=${EVENTS_VERSION:-latest}
export REVERSE_PROXY_PORT=${REVERSE_PROXY_PORT:-8000}

echo "=========================================="
echo "Safe Test Environment"
echo "=========================================="
echo "Fork RPC:      $FORK_RPC_URL"
echo "Fork Block:    $FORK_BLOCK_NUMBER"
echo "Chain ID:      $FORK_CHAIN_ID"
echo "=========================================="

# Clean up previous data if requested
if [ "$1" == "--clean" ]; then
    echo "Cleaning up previous data..."
    rm -rf ./data
    docker compose -f docker-compose.test.yml down -v
fi

# Build the hardhat image
echo "Building Hardhat fork node..."
docker compose -f docker-compose.test.yml build hardhat

# Start services
echo "Starting services..."
docker compose -f docker-compose.test.yml up -d

echo ""
echo "=========================================="
echo "Services starting..."
echo "=========================================="
echo ""
echo "Monitor logs with:"
echo "  docker compose -f docker-compose.test.yml logs -f"
echo ""
echo "Once ready, access:"
echo "  - API:    http://localhost:$REVERSE_PROXY_PORT/txs/"
echo "  - Wallet: http://localhost:8080"
echo ""
echo "To stop:"
echo "  docker compose -f docker-compose.test.yml down"
echo ""

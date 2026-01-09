/** @type import('hardhat/config').HardhatUserConfig */
module.exports = {
  networks: {
    hardhat: {
      chainId: parseInt(process.env.FORK_CHAIN_ID || "11155111"),
      forking: {
        url: process.env.FORK_RPC_URL,
        blockNumber: process.env.FORK_BLOCK_NUMBER 
          ? parseInt(process.env.FORK_BLOCK_NUMBER) 
          : undefined,
      },
      mining: {
        auto: true,
        interval: 5000,
      },
    },
  },
};

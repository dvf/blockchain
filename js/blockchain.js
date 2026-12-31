const crypto = require("crypto");


class Blockchain {
    constructor() {
        this.chain = [];
        this.pendingTransactions = [];
        this.newBlock();
        this.peers = new Set();
    }

    /**
     * Adds a node to our peer table
     */
    addPeer(host) {
        this.peers.add(host);
    }

    /**
     * Adds a node to our peer table
     */
    getPeers() {
        return Array.from(this.peers);
    }

    /**
     * Adds a transaction to be included in the next block
     */
    addTransaction(transaction) {
        this.pendingTransactions.push(transaction);
        return transaction;
    }

    /**
     * Creates a new block containing any outstanding transactions
     */
    newBlock(nonce = null) {
        let block = {
            index: this.chain.length,
            timestamp: new Date().toISOString(),
            transactions: this.pendingTransactions,
            previousHash: this.chain.length ? this.lastBlock().hash : null,
            nonce
        };

        block.hash = Blockchain.hash(block);

        console.log(`Created block ${block.index}`);

        // Add the new block to the blockchain
        this.chain.push(block);

        // Reset pending transactions
        this.pendingTransactions = [];

        return block;
    }

    /**
     * Generates a SHA-256 hash of the block, excluding its own "hash" field
     */
    static hash(block) {
        const {hash, ...contents} = block;
        // Sort keys at every level, so equal blocks always hash the same
        const blockString = JSON.stringify(contents, (_, value) =>
            value && typeof value === "object" && !Array.isArray(value)
                ? Object.fromEntries(Object.keys(value).sort().map(key => [key, value[key]]))
                : value
        );
        return crypto.createHash("sha256").update(blockString).digest("hex");
    }

    /**
     * Returns the last block in the chain
     */
    lastBlock() {
        return this.chain.length && this.chain[this.chain.length - 1];
    }

    /**
     * Determines if a hash begins with a "difficulty" number of 0s
     *
     * @param hashOfBlock: the hash of the block (hex string)
     * @param difficulty: an integer defining the difficulty
     */
    static powIsAcceptable(hashOfBlock, difficulty) {
        return hashOfBlock.slice(0, difficulty) === "0".repeat(difficulty);
    }

    /**
     * Generates a random 32 byte string
     */
    static nonce() {
        return crypto.createHash("sha256").update(crypto.randomBytes(32)).digest("hex");
    }

    /**
     * Proof of Work mining algorithm
     *
     * We create a new block and hash it with random string until the hash
     * begins with a "difficulty" number of 0s. Existing blocks are never mined,
     * since changing their hash would break the link from the next block.
     */
    mine(difficulty = 4) {
        const block = this.newBlock();

        while (true) {
            block.nonce = Blockchain.nonce();
            block.hash = Blockchain.hash(block);
            if (Blockchain.powIsAcceptable(block.hash, difficulty)) {
                console.log("We mined a block!")
                console.log(` - Block hash: ${block.hash}`);
                console.log(` - nonce:      ${block.nonce}`);
                return block;
            }
        }
    }
}

module.exports = Blockchain;

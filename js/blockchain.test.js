const assert = require("node:assert");
const http = require("node:http");
const {after, before, test} = require("node:test");
const {serve} = require("micro");
const Blockchain = require("./blockchain");
const handler = require("./index");

const transaction = {sender: "alice", recipient: "bob", amount: 5};

test("blocks link to the previous block's hash", () => {
    const blockchain = new Blockchain();
    blockchain.newBlock();
    blockchain.mine(1);
    blockchain.newBlock();

    const {chain} = blockchain;
    assert.strictEqual(chain.length, 4);
    assert.strictEqual(chain[0].previousHash, null);
    chain.forEach((block, i) => {
        assert.strictEqual(block.hash, Blockchain.hash(block));
        if (i) assert.strictEqual(block.previousHash, chain[i - 1].hash);
    });
});

test("hash covers transaction contents, regardless of key order", () => {
    const hash = tx => Blockchain.hash({index: 1, transactions: [tx]});

    assert.notStrictEqual(hash(transaction), hash({...transaction, amount: 6}));
    assert.strictEqual(hash(transaction), hash({amount: 5, recipient: "bob", sender: "alice"}));
});

test("mining puts pending transactions in a block that meets the difficulty", () => {
    const blockchain = new Blockchain();
    blockchain.addTransaction(transaction);
    const block = blockchain.mine(2);

    assert.strictEqual(block, blockchain.lastBlock());
    assert.deepStrictEqual(block.transactions, [transaction]);
    assert.deepStrictEqual(blockchain.pendingTransactions, []);
    assert.strictEqual(block.hash, Blockchain.hash(block));
    assert.ok(Blockchain.powIsAcceptable(block.hash, 2));
});

const server = http.createServer(serve(handler));
let url;

before(() => new Promise(resolve => server.listen(0, "127.0.0.1", () => {
    url = `http://127.0.0.1:${server.address().port}`;
    resolve();
})));
after(() => server.close());

const submit = body => fetch(`${url}/submit_transaction`, {method: "POST", body});

test("a submitted transaction ends up in the mined block", async () => {
    const response = await submit(JSON.stringify(transaction));
    assert.strictEqual(response.status, 200);
    assert.deepStrictEqual(await response.json(), transaction);

    const block = await (await fetch(`${url}/mine`)).json();
    assert.deepStrictEqual(block.transactions, [transaction]);
    assert.ok(Blockchain.powIsAcceptable(block.hash, 4));

    const next = await (await fetch(`${url}/new_block`)).json();
    assert.strictEqual(next.previousHash, block.hash);
});

test("invalid submissions are rejected", async () => {
    for (const body of ["{oops", "", "null", "[]", "5", '{"sender": "alice", "recipient": "bob"}']) {
        assert.strictEqual((await submit(body)).status, 400, body);
    }
    assert.strictEqual((await fetch(`${url}/submit_transaction`)).status, 405);
});

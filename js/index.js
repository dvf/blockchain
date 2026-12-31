const Blockchain = require("./blockchain");
const {json, send} = require("micro");

const blockchain = new Blockchain();


module.exports = async (request, response) => {
    const route = request.url;

    // Keep track of the peers that have contacted us
    blockchain.addPeer(request.headers.host);

    let output;

    switch (route) {
        case "/new_block":
            output = blockchain.newBlock();
            break;

        case "/mine":
            output = blockchain.mine();
            break;

        case "/last_block":
            output = blockchain.lastBlock();
            break;

        case "/get_peers":
            output = blockchain.getPeers();
            break;

        case "/submit_transaction": {
            if (request.method !== "POST") {
                response.setHeader("Allow", "POST");
                return send(response, 405, "Method not allowed");
            }

            // micro responds with a 400 if the body isn't valid JSON
            const {sender, recipient, amount} = (await json(request)) || {};
            if ([sender, recipient, amount].some(value => value == null)) {
                return send(response, 400, "sender, recipient and amount are required");
            }

            output = blockchain.addTransaction({sender, recipient, amount});
            break;
        }

        default:
            output = blockchain.lastBlock();

    }
    send(response, 200, output);
};

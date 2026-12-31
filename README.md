# Are you looking for the source code for my book?

Please find it here: https://github.com/dvf/blockchain-book

The book is available on Amazon: https://www.amazon.com/Learn-Blockchain-Building-Understanding-Cryptocurrencies/dp/1484251709

# Learn Blockchains by Building One

[![CI](https://github.com/dvf/blockchain/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/dvf/blockchain/actions/workflows/ci.yml)

This is the source code for my post on [Building a Blockchain](https://medium.com/p/117428612f46).

It is a small blockchain with proof of work, transactions and a consensus algorithm, controlled over HTTP. The main implementation is in Python, with JavaScript and C# versions alongside it.

## Python

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/). It will fetch Python 3.12+ for you if needed.
2. Install the requirements:

```
$ uv sync
```

3. Run the server:
    * `$ uv run blockchain.py`
    * `$ uv run blockchain.py -p 5001`
    * `$ uv run blockchain.py --port 5002`

4. Run the tests: `$ uv run python -m unittest`

### Endpoints

| Method | Route | Purpose |
| --- | --- | --- |
| GET | `/mine` | Mine a new block |
| POST | `/transactions/new` | Add a transaction (`sender`, `recipient`, `amount`) to the next block |
| GET | `/chain` | Return the full chain and its length |
| POST | `/nodes/register` | Register other nodes, given a list of addresses in `nodes` |
| GET | `/nodes/resolve` | Replace the chain with the longest valid one among the registered nodes |

For example:

```
$ curl -X POST -H "Content-Type: application/json" -d '{"sender": "alice", "recipient": "bob", "amount": 5}' http://localhost:5000/transactions/new
```

## Docker

You can also run the Python version in Docker:

1. Clone this repository.
2. Build the image:

```
$ docker build -t blockchain .
```

3. Run the container:

```
$ docker run --rm -p 80:5000 blockchain
```

4. To add more instances, vary the public port number before the colon:

```
$ docker run --rm -p 81:5000 blockchain
$ docker run --rm -p 82:5000 blockchain
$ docker run --rm -p 83:5000 blockchain
```

## JavaScript

1. Install [Node.js](https://nodejs.org/).
2. Install the requirements:

```
$ cd js
$ npm install
```

3. Run the server (on port 3000): `$ npm run server`
4. Run the tests: `$ npm test`

The server responds to `/mine`, `/new_block`, `/last_block` and `/get_peers`. To add a transaction, `POST` JSON with a `sender`, `recipient` and `amount` to `/submit_transaction`.

## C#

1. Install a free copy of Visual Studio IDE (Community Edition):
https://www.visualstudio.com/vs/

2. Once installed, open the solution file (BlockChain.sln) using the File > Open > Project/Solution menu options within Visual Studio.

3. From within the "Solution Explorer", right click the BlockChain.Console project and select the "Set As Startup Project" option.

4. Click the "Start" button, or hit F5 to run. The program executes in a console window, and is controlled via HTTP with the same commands as the Python version.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

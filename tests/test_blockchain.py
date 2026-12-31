import hashlib
import json
from typing import Any
from unittest import TestCase
from unittest.mock import Mock, patch

import requests

import blockchain as node
from blockchain import Blockchain


class BlockchainTestCase(TestCase):

    def setUp(self) -> None:
        self.blockchain = Blockchain()

    def create_block(self, proof: int = 123, previous_hash: str = 'abc') -> None:
        self.blockchain.new_block(proof, previous_hash)

    def create_transaction(self, sender: str = 'a', recipient: str = 'b', amount: float = 1) -> None:
        self.blockchain.new_transaction(
            sender=sender,
            recipient=recipient,
            amount=amount
        )


class TestRegisterNodes(BlockchainTestCase):

    def test_valid_nodes(self) -> None:
        blockchain = Blockchain()

        blockchain.register_node('http://192.168.0.1:5000')

        self.assertIn('192.168.0.1:5000', blockchain.nodes)

    def test_malformed_nodes(self) -> None:
        blockchain = Blockchain()

        blockchain.register_node('http//192.168.0.1:5000')

        self.assertNotIn('192.168.0.1:5000', blockchain.nodes)

    def test_idempotency(self) -> None:
        blockchain = Blockchain()

        blockchain.register_node('http://192.168.0.1:5000')
        blockchain.register_node('http://192.168.0.1:5000')

        assert len(blockchain.nodes) == 1


class TestBlocksAndTransactions(BlockchainTestCase):

    def test_block_creation(self) -> None:
        self.create_block()

        latest_block = self.blockchain.last_block

        # The genesis block is create at initialization, so the length should be 2
        assert len(self.blockchain.chain) == 2
        assert latest_block['index'] == 2
        assert latest_block['timestamp'] is not None
        assert latest_block['proof'] == 123
        assert latest_block['previous_hash'] == 'abc'

    def test_create_transaction(self) -> None:
        self.create_transaction()

        transaction = self.blockchain.current_transactions[-1]

        assert transaction
        assert transaction['sender'] == 'a'
        assert transaction['recipient'] == 'b'
        assert transaction['amount'] == 1

    def test_block_resets_transactions(self) -> None:
        self.create_transaction()

        initial_length = len(self.blockchain.current_transactions)

        self.create_block()

        current_length = len(self.blockchain.current_transactions)

        assert initial_length == 1
        assert current_length == 0

    def test_return_last_block(self) -> None:
        self.create_block()

        created_block = self.blockchain.last_block

        assert len(self.blockchain.chain) == 2
        assert created_block is self.blockchain.chain[-1]


class TestHashingAndProofs(BlockchainTestCase):

    def test_hash_is_correct(self) -> None:
        self.create_block()

        new_block = self.blockchain.last_block
        new_block_json = json.dumps(self.blockchain.last_block, sort_keys=True).encode()
        new_hash = hashlib.sha256(new_block_json).hexdigest()

        assert len(new_hash) == 64
        assert new_hash == self.blockchain.hash(new_block)


def mine_blocks(blockchain: Blockchain, count: int) -> None:
    for _ in range(count):
        blockchain.new_block(blockchain.proof_of_work(blockchain.last_block), None)


class TestValidChain(BlockchainTestCase):

    def setUp(self) -> None:
        super().setUp()
        self.create_transaction()
        mine_blocks(self.blockchain, 2)

    def test_valid_chain(self) -> None:
        assert self.blockchain.valid_chain(self.blockchain.chain)

    def test_tampered_transaction(self) -> None:
        self.blockchain.chain[1]['transactions'][0]['amount'] = 100

        assert not self.blockchain.valid_chain(self.blockchain.chain)

    def test_bad_proof(self) -> None:
        # Only the last block, so that every previous_hash still matches
        last_block = self.blockchain.last_block
        previous_block = self.blockchain.chain[-2]
        while self.blockchain.valid_proof(
                previous_block['proof'], last_block['proof'], last_block['previous_hash']):
            last_block['proof'] += 1

        assert not self.blockchain.valid_chain(self.blockchain.chain)

    def test_malformed_chains(self) -> None:
        genesis, second, third = self.blockchain.chain
        without_index = {k: v for k, v in third.items() if k != 'index'}

        chain: Any
        for chain in (None, {}, [], 'abc', [None], [{}], [genesis, 1], [genesis, {}],
                      [genesis, second, without_index],
                      [genesis, second, {**third, 'index': 'x'}],
                      [genesis, second, {**third, 'proof': str(third['proof'])}]):
            with self.subTest(chain=chain):
                assert not self.blockchain.valid_chain(chain)


class TestResolveConflicts(BlockchainTestCase):

    def setUp(self) -> None:
        super().setUp()
        mine_blocks(self.blockchain, 1)
        self.original_chain = self.blockchain.chain

        peer = Blockchain()
        mine_blocks(peer, 2)
        self.longer_chain = peer.chain

    def resolve(self, *peers: Any) -> bool:
        """Resolve against peers that each return a JSON payload, or raise an exception"""
        responses = [
            peer if isinstance(peer, Exception)
            else Mock(status_code=200, json=Mock(return_value=peer))
            for peer in peers
        ]
        self.blockchain.nodes = {f'peer{i}:5000' for i in range(len(peers))}

        # Responses are handed out in call order, whatever order the set of nodes has
        with patch('blockchain.requests.get', side_effect=responses) as get:
            replaced = self.blockchain.resolve_conflicts()

        assert get.call_count == len(peers)
        assert all(call.kwargs['timeout'] for call in get.call_args_list)
        return replaced

    def test_longer_valid_chain_is_adopted(self) -> None:
        assert self.resolve({'chain': self.longer_chain, 'length': 3})
        assert self.blockchain.chain == self.longer_chain

    def test_shorter_chain_is_ignored(self) -> None:
        # The peer lies about its length
        assert not self.resolve({'chain': self.longer_chain[:1], 'length': 99})
        assert self.blockchain.chain is self.original_chain

    def test_invalid_chain_is_ignored(self) -> None:
        self.longer_chain[1]['timestamp'] = 0

        assert not self.resolve({'chain': self.longer_chain, 'length': 3})
        assert self.blockchain.chain is self.original_chain

    def test_bad_peers_are_skipped(self) -> None:
        good_peer = {'chain': self.longer_chain, 'length': 3}

        bad_peer: Any
        for bad_peer in (requests.ConnectionError(), requests.Timeout(),
                         None, [], 'abc', {}, {'length': 99},
                         {'chain': None, 'length': 99}, {'chain': 5, 'length': 99},
                         {'chain': 'abcdef', 'length': 99}, {'chain': [{}] * 5, 'length': 5},
                         {'chain': [None] * 5, 'length': 5}):
            with self.subTest(bad_peer=bad_peer):
                self.blockchain.chain = self.original_chain

                assert not self.resolve(bad_peer)
                assert self.blockchain.chain is self.original_chain

                assert self.resolve(bad_peer, good_peer)
                assert self.blockchain.chain == self.longer_chain

    def test_unparseable_bodies_are_skipped(self) -> None:
        for body in (b'<html>', b'[' * 200000):
            with self.subTest(body=body[:10]):
                response = requests.Response()
                response.status_code = 200
                response._content = body
                self.blockchain.nodes = {'peer:5000'}

                with patch('blockchain.requests.get', return_value=response):
                    assert not self.blockchain.resolve_conflicts()

    def test_error_status_is_ignored(self) -> None:
        self.blockchain.nodes = {'peer:5000'}
        response = Mock(status_code=500, json=Mock(return_value={'chain': self.longer_chain}))

        with patch('blockchain.requests.get', return_value=response):
            assert not self.blockchain.resolve_conflicts()


class TestRoutes(BlockchainTestCase):

    def setUp(self) -> None:
        super().setUp()
        # The routes use the module-level blockchain, so give each test its own
        patcher = patch.object(node, 'blockchain', self.blockchain)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.client = node.app.test_client()

    def test_mine(self) -> None:
        self.create_transaction()

        response = self.client.get('/mine')

        assert response.status_code == 200
        assert response.get_json()['message'] == 'New Block Forged'
        assert response.get_json()['index'] == 2
        assert response.get_json()['transactions'] == [
            {'sender': 'a', 'recipient': 'b', 'amount': 1},
            {'sender': '0', 'recipient': node.node_identifier, 'amount': 1},
        ]
        assert self.blockchain.valid_chain(self.blockchain.chain)

    def test_new_transaction(self) -> None:
        transaction = {'sender': 'a', 'recipient': 'b', 'amount': 1}

        response = self.client.post('/transactions/new', json=transaction)

        assert response.status_code == 201
        assert response.json == {'message': 'Transaction will be added to Block 2'}
        assert self.blockchain.current_transactions == [transaction]

    def test_new_transaction_rejects_bad_bodies(self) -> None:
        for body in ('null', '5', '"abc"', '["sender", "recipient", "amount"]', '{"sender": "a"}'):
            with self.subTest(body=body):
                response = self.client.post(
                    '/transactions/new', data=body, content_type='application/json')

                assert response.status_code == 400
                assert response.text == 'Missing values'
                assert self.blockchain.current_transactions == []

    def test_chain(self) -> None:
        response = self.client.get('/chain')

        assert response.status_code == 200
        assert response.json == {'chain': self.blockchain.chain, 'length': 1}

    def test_register_nodes(self) -> None:
        self.blockchain.register_node('http://192.168.0.1:5000')

        response = self.client.post('/nodes/register', json={'nodes': ['http://192.168.0.2:5000']})

        assert response.status_code == 201
        assert response.get_json()['message'] == 'New nodes have been added'
        self.assertCountEqual(
            response.get_json()['total_nodes'], ['192.168.0.1:5000', '192.168.0.2:5000'])

    def test_register_nodes_rejects_bad_bodies(self) -> None:
        for body in ('null', '[]', '5', '{}', '{"nodes": null}', '{"nodes": "abc"}',
                     '{"nodes": {"a": 1}}', '{"nodes": ["http://a:5000", 1]}',
                     '{"nodes": ["http://a:5000", ""]}', '{"nodes": ["http://a:5000", "http://["]}'):
            with self.subTest(body=body):
                response = self.client.post(
                    '/nodes/register', data=body, content_type='application/json')

                assert response.status_code == 400
                assert response.text == 'Error: Please supply a valid list of nodes'
                assert self.blockchain.nodes == set()

    def test_resolve_keeps_our_chain(self) -> None:
        response = self.client.get('/nodes/resolve')

        assert response.status_code == 200
        assert response.json == {
            'message': 'Our chain is authoritative',
            'chain': self.blockchain.chain,
        }

    def test_resolve_replaces_our_chain(self) -> None:
        peer = Blockchain()
        mine_blocks(peer, 1)
        self.blockchain.register_node('http://peer:5000')
        peer_response = Mock(status_code=200, json=Mock(return_value={'chain': peer.chain}))

        with patch('blockchain.requests.get', return_value=peer_response):
            response = self.client.get('/nodes/resolve')

        assert response.status_code == 200
        assert response.json == {'message': 'Our chain was replaced', 'new_chain': peer.chain}

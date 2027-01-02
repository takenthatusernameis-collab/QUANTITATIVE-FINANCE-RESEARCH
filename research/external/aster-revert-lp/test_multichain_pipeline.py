import unittest
from multichain_pipeline import (
    POOL_CREATED_TOPIC, SWAP_TOPIC, decode_string, fee_and_swap_summary,
    topic_address, validate_deployments, validate_identity_registry, word,
)

class MultiChainTests(unittest.TestCase):
    def test_pool_created_topic_is_canonical(self):
        self.assertEqual(POOL_CREATED_TOPIC, "0x783cca1c0412dd0d695e784568c96c2d" + "0"*32)

    def test_decode_abi_words(self):
        self.assertEqual(word("0x"+"0"*63+"a"),10)
        self.assertEqual(topic_address("0x"+"0"*24+"a"*40),"0x"+"a"*40)

    def test_identity_registry_requires_explicit_human_approval_and_provenance(self):
        row={"chain":"ethereum","chain_id":1,"aster_base_asset":"BTC",
             "token_address":"0x"+"a"*40,"expected_decimals":8,
             "identity_approved":True,"canonical_asset_id":"bitcoin",
             "source_url":"https://example.org/token","verified_at":"2027-01-02",
             "reviewed_by":"researcher"}
        self.assertEqual(len(validate_identity_registry({"version":1,"mappings":[row]})),1)
        row["identity_approved"]=False
        with self.assertRaises(ValueError):
            validate_identity_registry({"version":1,"mappings":[row]})

    def test_deployments_validate_chain_and_factory(self):
        row={"chain":"ethereum","chain_id":1,"protocol":"uniswap-v3",
             "kind":"uniswap_v3_factory","factory":"0x"+"a"*40}
        self.assertEqual(validate_deployments({"version":1,"deployments":[row]})[0]["chain_id"],1)
        row["factory"]="not-an-address"
        with self.assertRaises(ValueError):
            validate_deployments({"version":1,"deployments":[row]})

if __name__=="__main__":
    unittest.main()

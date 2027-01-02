import json
import unittest
from pathlib import Path
from unittest.mock import patch
from multichain_pipeline import POOL_CREATED_TOPIC, SWAP_TOPIC, candidate_pool_intersections, candidate_v4_pool_intersections, decode_created, decode_v4_initialized, discover, fee_window_start, identity_candidate_rows, resolve_rpc, signed_word, validate_deployments, V4_INITIALIZE_TOPIC, scan_swaps, topic_addr, validate_deployments, validate_registry, word

class MultiChainTests(unittest.TestCase):
    def test_event_topics_are_full_keccak_hashes(self):
        self.assertEqual(len(POOL_CREATED_TOPIC),66)
        self.assertEqual(POOL_CREATED_TOPIC,"0x783cca1c0412dd0d695e784568c96da2e9c22ff989357a2e8b1d9b2b4e6b7118")
        self.assertEqual(len(SWAP_TOPIC),66)
    def test_pool_created_indexed_fee_and_data_layout(self):
        t0="0x"+"1"*40; t1="0x"+"2"*40; pool="0x"+"3"*40
        topic=lambda a:"0x"+"0"*24+a[2:]
        log={"topics":[POOL_CREATED_TOPIC,topic(t0),topic(t1),"0x"+"0"*60+"0bb8"],
             "data":"0x"+"0"*60+"000a"+"0"*24+pool[2:],"blockNumber":"0x10"}
        d={"chain":"ethereum","chain_id":1,"protocol":"uniswap-v3","factory":"0x"+"4"*40}
        row=decode_created(log,d)
        self.assertEqual((row["token0"],row["token1"]),(t0,t1))
        self.assertEqual((row["fee_tier"],row["tick_spacing"],row["pool_address"],row["created_block"]),(3000,10,pool,16))
    def test_swap_fee_aggregation_and_protocol_split_mode(self):
        amount0=1_000_000
        amount1=(1<<256)-500_000
        data="0x"+f"{amount0:064x}"+f"{amount1:064x}"
        fake_log={"data":data}
        with patch("multichain_pipeline.rpc",return_value=[fake_log]):
            count,gross0,gross1,lp0,lp1,chunks=scan_swaps(
                "rpc","0x"+"a"*40,3000,4,10,10,100,SWAP_TOPIC,"uniswap_v3_divisor_latest")
        self.assertEqual((count,gross0,gross1,lp0,lp1,chunks),(1,3000,0,2250,0,1))
        with patch("multichain_pipeline.rpc",return_value=[fake_log]):
            count,gross0,gross1,lp0,lp1,chunks=scan_swaps(
                "rpc","0x"+"a"*40,3000,4,10,10,100,SWAP_TOPIC,"unknown")
        self.assertEqual((gross0,lp0),(3000,0))
    def test_word_and_topic_address(self):
        self.assertEqual(word("0x"+"0"*63+"a"),10)
        self.assertEqual(topic_addr("0x"+"0"*24+"a"*40),"0x"+"a"*40)
    def test_symbol_candidates_are_unapproved_and_exact_address_scoped(self):
        coins=[{"id":"asset-one","symbol":"abc","name":"ABC One",
                "platforms":{"ethereum":"0x"+"1"*40,"base":"0x"+"2"*40}},
               {"id":"asset-two","symbol":"abc","name":"ABC Two",
                "platforms":{"ethereum":"0x"+"3"*40}},
               {"id":"unrelated","symbol":"xyz","name":"Other",
                "platforms":{"ethereum":"0x"+"4"*40}}]
        rows=identity_candidate_rows({"ABC"},coins)
        self.assertEqual(len(rows),3)
        self.assertTrue(all(x["status"]=="REVIEW_REQUIRED_SYMBOL_ONLY_CANDIDATE" for x in rows))
        self.assertTrue(all(x["approved_for_matching"] is False for x in rows))
        self.assertTrue(all(x["token_address"].startswith("0x") and len(x["token_address"])==42 for x in rows))
    def test_public_rpc_fallback_is_opt_in_and_explicit(self):
        d={"chain":"ethereum","rpc_env":"RPC_ETHEREUM_URL"}
        with patch.dict("os.environ",{"RPC_ETHEREUM_URL":""},clear=False):
            self.assertEqual(resolve_rpc(d,False),("","unavailable"))
            self.assertEqual(resolve_rpc(d,True),("https://eth.drpc.org","public_shared_fallback"))
        for chain,endpoint in {
            "optimism":"https://mainnet.optimism.io",
            "bsc":"https://bsc-rpc.blockreq.com/v1/rpc/public",
            "linea":"https://linea.drpc.org",
            "unichain":"https://mainnet.unichain.org",
            "robinhood":"https://rpc.mainnet.chain.robinhood.com",
        }.items():
            self.assertEqual(resolve_rpc({"chain":chain,"rpc_env":"MISSING_"+chain.upper()},True),(endpoint,"public_shared_fallback"))
        with patch.dict("os.environ",{"RPC_ETHEREUM_URL":"https://private.example/rpc"},clear=False):
            self.assertEqual(resolve_rpc(d,True),("https://private.example/rpc","repository_secret"))

    def test_recent_window_discovery_records_actual_start_block(self):
        d={"chain":"ethereum","chain_id":1,"protocol":"uniswap-v3","factory":"0x"+"4"*40,
           "deployment_block":0,"max_log_range":5000}
        with patch("multichain_pipeline.rpc",side_effect=["0x1","0x3e8",[]]):
            pools,meta=discover("rpc",d,start_override=900)
        self.assertEqual(pools,[])
        self.assertEqual(meta["start_block"],900)
        self.assertEqual(meta["latest_block"],1000)
        self.assertEqual(meta["blocks_scanned"],101)

    def test_candidate_pool_intersections_remain_unapproved(self):
        token="0x"+"1"*40
        pool={"chain":"ethereum","chain_id":1,"protocol":"uniswap-v3","factory":"0x"+"2"*40,
              "pool_address":"0x"+"3"*40,"token0":token,"token1":"0x"+"4"*40,"fee_tier":3000}
        candidate={"chain":"ethereum","chain_id":1,"token_address":token,"aster_base_asset":"AAA",
                   "candidate_symbol":"AAA","candidate_name":"Asset AAA","canonical_asset_id_candidate":"asset-aaa",
                   "source_url":"https://example.org/asset-aaa","approved_for_matching":False}
        rows=candidate_pool_intersections([pool],[candidate])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["candidate_aster_base_asset"],"AAA")
        self.assertEqual(rows[0]["matched_token_address"],token)
        self.assertFalse(rows[0]["approved_for_matching"])
        self.assertEqual(rows[0]["identity_approval_status"],"UNAPPROVED_SYMBOL_ONLY_CANDIDATE")

    def test_signed_abi_int24_decoding(self):
        negative=(2**256-123).to_bytes(32,"big").hex()
        positive=(123).to_bytes(32,"big").hex()
        self.assertEqual(signed_word("0x"+negative,0,24),-123)
        self.assertEqual(signed_word("0x"+positive,0,24),123)

    def test_fee_window_is_recent_and_respects_pool_creation(self):
        self.assertEqual(fee_window_start(100,950,10000,1000),9001)
        self.assertEqual(fee_window_start(100,9950,10000,1000),9950)
        self.assertEqual(fee_window_start(9900,9950,10000,1000),9950)
        with self.assertRaises(ValueError):
            fee_window_start(0,0,100,0)

    def test_bsc_public_history_window_has_sliding_headroom(self):
        config=json.loads((Path(__file__).parent/"deployments.json").read_text())
        bsc=[x for x in config["deployments"] if x["chain"]=="bsc"]
        self.assertTrue(bsc)
        self.assertTrue(all(x["recent_block_window"]==8000 for x in bsc))

    def test_v4_initialize_event_decode_and_pool_id(self):
        pool_id="0x"+"a"*64
        token0="0x"+"1"*40; token1="0x"+"2"*40
        topics=[V4_INITIALIZE_TOPIC,pool_id,"0x"+"0"*24+token0[2:],"0x"+"0"*24+token1[2:]]
        words=[500,2**256-60,int("3"*40,16),123456,2**256-77]
        data="0x"+"".join(f"{x:064x}" for x in words)
        d={"chain":"ethereum","chain_id":1,"manager":"0x"+"4"*40}
        row=decode_v4_initialized({"topics":topics,"data":data,"blockNumber":"0x10"},d)
        self.assertEqual(row["pool_id"],pool_id)
        self.assertEqual(row["token0"],token0)
        self.assertEqual(row["token1"],token1)
        self.assertEqual(row["tick_spacing"],-60)
        self.assertEqual(row["initialized_tick"],-77)

    def test_v4_candidate_pool_hits_remain_unapproved(self):
        token="0x"+"1"*40
        pool={"chain":"ethereum","chain_id":1,"protocol":"uniswap-v4","manager":"0x"+"4"*40,
              "pool_id":"0x"+"a"*64,"token0":token,"token1":"0x"+"2"*40,"fee_tier":3000,"tick_spacing":60,"hooks":"0x"+"0"*40}
        candidate={"chain_id":1,"token_address":token,"aster_base_asset":"AAA","candidate_symbol":"AAA",
                   "candidate_name":"Asset AAA","canonical_asset_id_candidate":"asset-aaa","source_url":"https://example.org"}
        rows=candidate_v4_pool_intersections([pool],[candidate])
        self.assertEqual(len(rows),1)
        self.assertFalse(rows[0]["approved_for_matching"])
        self.assertEqual(rows[0]["identity_approval_status"],"UNAPPROVED_SYMBOL_ONLY_CANDIDATE")

    def test_v4_deployment_adapter_validates_manager_and_state_view(self):
        cfg={"version":1,"deployments":[{"chain":"ethereum","chain_id":1,"protocol":"uniswap-v4",
            "kind":"uniswap_v4_pool_manager","manager":"0x"+"1"*40,"state_view":"0x"+"2"*40,
            "rpc_env":"RPC_ETHEREUM_URL"}]}
        self.assertEqual(validate_deployments(cfg)[0]["manager"],"0x"+"1"*40)

    def test_registry_requires_approval_and_provenance(self):
        row={"chain":"ethereum","chain_id":1,"aster_base_asset":"BTC","token_address":"0x"+"a"*40,
             "expected_decimals":8,"identity_approved":True,"canonical_asset_id":"bitcoin",
             "source_url":"https://example.org/token","verified_at":"2027-01-02","reviewed_by":"researcher"}
        self.assertEqual(len(validate_registry({"version":1,"mappings":[row]})),1)
        row["identity_approved"]=False
        with self.assertRaises(ValueError): validate_registry({"version":1,"mappings":[row]})
    def test_deployments_validate_factory(self):
        row={"chain":"ethereum","chain_id":1,"protocol":"uniswap-v3","kind":"uniswap_v3_factory","factory":"0x"+"a"*40}
        self.assertEqual(validate_deployments({"version":1,"deployments":[row]})[0]["chain_id"],1)
        row["factory"]="invalid"
        with self.assertRaises(ValueError): validate_deployments({"version":1,"deployments":[row]})

if __name__=="__main__": unittest.main()

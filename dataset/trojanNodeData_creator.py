import copy
import random
import numpy
import torch
import torch_geometric.utils
from sklearn.preprocessing import MinMaxScaler
from torch_geometric.data import Data
from torch_geometric.data import InMemoryDataset
import os
from util import parseNetlist

# from NET4RNT.RL import enviriment
# import parseBench

# dataset3: switching activity added to the dataset for the new aggregation algorithm
# Dataset root directory. Setting TND_ROOT writes rebuilt datasets to a separate directory to avoid overwriting the original data.
_PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_NL_ROOT = os.environ.get("TND_NETLIST_ROOT", os.path.join(_PROJ, "data", "netlists"))
path = os.environ.get("TND_ROOT", os.path.join(_PROJ, "data", "pyg"))
if not path.endswith("/"):
    path += "/"

# ---- release: test/benign netlists switched to in-package relative paths ----
# On the original development machine, test netlists were scattered under absolute paths such as /home/xzj/GNN_xzj/...; the release package gathers them into
# data/netlists/test/（TRIT-TC、TRIT-TS、Attrition、RS232、ISCAS_IWLS_dc、
# ISCAS_EFPL_dc and aes_final_set1). If the in-package directory exists it is preferred, allowing reviewers to rebuild the
# PyG dataset from netlists alone; if missing in-package, fall back to the original absolute paths (development-machine behavior unchanged).
_TEST_NL_ROOT = os.environ.get("TND_TEST_NETLIST_ROOT",
                               os.path.join(_NL_ROOT, "test"))
_TEST_NL_SUB = {
    "DynamicHT_TC_c2670": "TRIT-TC/C2670",
    "DynamicHT_TC_c3540": "TRIT-TC/c3540",
    "DynamicHT_TC_c5315": "TRIT-TC/c5315",
    "DynamicHT_TC_c6288": "TRIT-TC/c6288",
    "DynamicHT_TC_s13207": "TRIT-TC/s13207",
    "DynamicHT_TC_s1423": "TRIT-TC/s1423",
    "DynamicHT_TC_s15850": "TRIT-TC/s15850",
    "DynamicHT_TC_s35932": "TRIT-TC/s35932",
    "DynamicHT_TS_s13207": "TRIT-TS/s13207",
    "DynamicHT_TS_s1423": "TRIT-TS/s1423",
    "DynamicHT_TS_s15850": "TRIT-TS/s15850",
    "DynamicHT_TS_s35932": "TRIT-TS/s35932",
    "DynamicHT_Attrition_s15850": "Attrition/s15850",
    "DynamicHT_Attrition_s13207": "Attrition/s13207",
    "DynamicHT_Attrition_c6288": "Attrition/c6288",
    "DynamicHT_Attrition_c7552": "Attrition/c7552",
    "DynamicHT_Attrition_aes": "aes_final_set1",
    "DynamicHT_RS232": "RS232",
    "DynamicHT_ISCAS_IWLS_dc": "ISCAS_IWLS_dc",
    "DynamicHT_EFPL_dc": "ISCAS_EFPL_dc",
}

# ==================== TS_EMB_CACHE patch (2026-11-12) ====================
_TS_EMB = {'key': None, 'model': None, 'tok': None}
_TS_EMB_MEM = {}          # str -> torch.Tensor(384,), normalized
_TS_EMB_DIRTY = [0]
_TS_EMB_LOADED = [False]


def _ts_noop(*a, **k):
    return None


def _ts_emb_cache_dir():
    return os.environ.get('TS_EMB_CACHE', '')


def _ts_emb_cache_path():
    d = _ts_emb_cache_dir()
    if not d:
        return None
    if not os.path.isdir(d):
        os.makedirs(d, exist_ok=True)
    return os.path.join(d, 'emb_perstr.pt')


def _ts_emb_cache_load():
    if _TS_EMB_LOADED[0]:
        return
    _TS_EMB_LOADED[0] = True
    p = _ts_emb_cache_path()
    if p and os.path.isfile(p):
        try:
            d = torch.load(p, map_location='cpu')
            _TS_EMB_MEM.update(d)
            print('[emb] cache loaded: %d strings from %s' % (len(_TS_EMB_MEM), p))
        except Exception as e:
            print('[emb] cache load failed:', e)


def _ts_emb_cache_flush(force=False):
    p = _ts_emb_cache_path()
    if not p:
        _TS_EMB_DIRTY[0] = 0
        return
    if _TS_EMB_DIRTY[0] <= 0 and not force:
        return
    try:
        tmp = p + '.tmp'
        torch.save(_TS_EMB_MEM, tmp)
        os.replace(tmp, p)
        _TS_EMB_DIRTY[0] = 0
    except Exception as e:
        print('[emb] cache flush failed:', e)


def _ts_emb_model(device):
    from transformers import AutoTokenizer, AutoModel
    key = str(device)
    if _TS_EMB['key'] != key:
        mp = os.environ.get('TS_LLM_MODEL_DIR',
                            os.path.join(_PROJ, 'data', 'models', 'minilm'))
        m = AutoModel.from_pretrained(mp, local_files_only=True).to(device)
        if os.environ.get('TS_EMB_EVAL', '1') != '0':
            m.eval()   # Disable dropout so that the embedding is a deterministic function of the string
        t = AutoTokenizer.from_pretrained(mp, local_files_only=True)
        _TS_EMB['key'] = key
        _TS_EMB['model'] = m
        _TS_EMB['tok'] = t
        print('[emb] model loaded once on %s (eval=%s)' % (
            key, os.environ.get('TS_EMB_EVAL', '1') != '0'))
    return _TS_EMB['model'], _TS_EMB['tok']


def _ts_emb_perstr(gateStr, raw_fn):
    """Cache embeddings by unique string, then reassemble in the original order; reusable across graphs/conventions."""
    gs = list(gateStr)
    _ts_emb_cache_load()
    keys = list(dict.fromkeys(gs))
    miss = [k for k in keys if k not in _TS_EMB_MEM]
    if miss:
        out = raw_fn(miss)
        for k, v in zip(miss, out):
            _TS_EMB_MEM[k] = v.detach().to('cpu').clone()
        _TS_EMB_DIRTY[0] += len(miss)
        if _TS_EMB_DIRTY[0] >= 2000:
            _ts_emb_cache_flush()
    return torch.stack([_TS_EMB_MEM[k] for k in gs], dim=0)

# ==================== TS_EMB_CACHE patch (2026-11-12) ====================
# A dataset's name is identical to the name of the original circuit set that generated it


new_dataPath = {
    90: "INJ_featprobe",
    # 0: "HT_combine",
    1: "HT_trusthub",
    2: "HT_rnt",
    3: "HT_TC_c2670",
    4: "HT_TC_c3540",
    5: "HT_TC_c5315",
    6: "HT_TC_c6288",
    7: "HT_TC_s13207",
    8: "HT_TC_s1423",
    9: "HT_TC_s15850",
    10: "HT_TC_s35932",
    11: "HT_TS_s13207",
    12: "HT_TS_s1423",
    13: "HT_TS_s15850",
    14: "HT_TS_s35932",
    15: "HT_RS232",
    16: "HT_Attrition_s15850",
    17: "HT_Attrition_s13207",
    18: "HT_Attrition_c6288",
    19: "HT_Attrition_c7552",
    20: "HT_ISCAS_IWLS_dc",
    21: "HT_EFPL_dc",

    31: "newHT_trusthub",
    32: "newHT_rnt",
    33: "newHT_TC_c2670",
    34: "newHT_TC_c3540",
    35: "newHT_TC_c5315",
    36: "newHT_TC_c6288",
    37: "newHT_TC_s13207",
    38: "newHT_TC_s1423",
    39: "newHT_TC_s15850",
    40: "newHT_TC_s35932",
    41: "newHT_TS_s13207",
    42: "newHT_TS_s1423",
    43: "newHT_TS_s15850",
    44: "newHT_TS_s35932",
    45: "newHT_RS232",
    46: "newHT_Attrition_s15850",
    47: "newHT_Attrition_s13207",
    48: "newHT_Attrition_c6288",
    49: "newHT_Attrition_c7552",
    50: "newHT_ISCAS_IWLS_dc",
    51: "newHT_EFPL_dc",

    131: "DynamicHT_noText_trusthub",
    132: "DynamicHT_noText_rnt",
    133: "DynamicHT_noText_TC_c2670",
    134: "DynamicHT_noText_TC_c3540",
    135: "DynamicHT_noText_TC_c5315",
    136: "DynamicHT_noText_TC_c6288",
    137: "DynamicHT_noText_TC_s13207",
    138: "DynamicHT_noText_TC_s1423",
    139: "DynamicHT_noText_TC_s15850",
    140: "DynamicHT_noText_TC_s35932",
    141: "DynamicHT_noText_TS_s13207",
    142: "DynamicHT_noText_TS_s1423",
    143: "DynamicHT_noText_TS_s15850",
    144: "DynamicHT_noText_TS_s35932",
    145: "DynamicHT_noText_RS232",
    146: "DynamicHT_noText_Attrition_s15850",
    147: "DynamicHT_noText_Attrition_s13207",
    148: "DynamicHT_noText_Attrition_c6288",
    149: "DynamicHT_noText_Attrition_c7552",
    150: "DynamicHT_noText_ISCAS_IWLS_dc",
    151: "DynamicHT_noText_EFPL_dc",

    229: "DynamicHTall_rnt_insertThreshold(0.15_0.25)",
    230: "DynamicHTall_old_insertThreshold(0.15_0.25)",
    231: "DynamicHT_trusthub",
    232: "DynamicHT_rnt",
    233: "DynamicHT_TC_c2670",
    234: "DynamicHT_TC_c3540",
    235: "DynamicHT_TC_c5315",
    236: "DynamicHT_TC_c6288",
    237: "DynamicHT_TC_s13207",
    238: "DynamicHT_TC_s1423",
    239: "DynamicHT_TC_s15850",
    240: "DynamicHT_TC_s35932",
    241: "DynamicHT_TS_s13207",
    242: "DynamicHT_TS_s1423",
    243: "DynamicHT_TS_s15850",
    244: "DynamicHT_TS_s35932",
    245: "DynamicHT_RS232",
    246: "DynamicHT_Attrition_s15850",
    247: "DynamicHT_Attrition_s13207",
    248: "DynamicHT_Attrition_c6288",
    249: "DynamicHT_Attrition_c7552",
    250: "DynamicHT_Attrition_aes",
    251: "DynamicHT_ISCAS_IWLS_dc",
    252: "DynamicHT_EFPL_dc",
    253: "DynamicHT_oc_new",
    254: "DynamicHT_rnt3_s085_100",
    255: "DynamicHT_oc30_multi",
    256: "DynamicHT_itc99_mixed",
    257: "DynamicHT_rnt3_i05_15",
    258: "DynamicHT_rnt3_i15_25",
    259: "DynamicHT_rnt3_i25_35",
    260: "DynamicHT_benign_host",
    261: "DynamicHT_benign_itc99",
    262: "DynamicHT_ocbig_p095",
    263: "DynamicHT_oc_aug_s2",
    264: "DynamicHT_ocbig2sel",
    265: "DynamicHT_syn_arith",
    266: "DynamicHT_oc_aug_s3",
    267: "DynamicHT_oc_aug_s4",
    268: "DynamicHT_st085_100",
    269: "DynamicHT_st075_085",
    270: "DynamicHT_st065_075",   # St insertion band [0.65,0.75) (PEND-20 additional band)
    274: "DynamicHT_st075_085_regen",  # Regenerated with today's parser convention [0.75,0.85) (paired control)
    275: "DynamicHT_st085_100_mix",  # PEND-21 normal mixing arm ([0.85,1.0) + p in (0.15,0.25])
    276: "DynamicHT_st075_085_mix",  # PEND-21 normal mixing arm ([0.75,0.85) + p in (0.15,0.25])
    277: "DynamicHT_timebomb",  # timebomb family (unseen hosts: TjFree scan versions of s13207/s1423/s35932)
    278: "DynamicHT_final",  # R1-1(a) delivery set: merge of 231/232/253/263/266 + removal of 8 evaluation-overlapping parents (1382 graphs / 25 parents)
    282: "DynamicHT_timebomb_cst_hi",  # R1-1(b) regenerated with current code St in [0.85,1) (strictly paired with 283)
    283: "DynamicHT_timebomb_cst_lo",  # R1-1(b) regenerated with current code St in [0.75,0.85) (strictly paired with 282)
    272: "DynamicHT_repl_tmp",
    273: "DynamicHT_alu_ht",
    280: "train33_st085_100",   # TS_TRAIN33_DID patch
    281: "train33_st075_085",   # TS_TRAIN33_DID patch

    # ---- R1-2/R2-2/R3-c text-ablation datasets (2026-11-13; train 284-287 / test 300-379) ----
    284: "DynamicHT_st075_085_txtopo",
    285: "DynamicHT_st075_085_txperm",
    286: "DynamicHT_st075_085_txnoid",
    287: "DynamicHT_st075_085_txidonly",
    288: "DynamicHT_st085_100_mix_txperm",  # Identifier-permuted version of 275 (st085_100_mix), the second training pool for text ablation
    289: "DynamicHT_st085_100_randhalf",  # randhalf full mixed set (2026-11-14, base 275)
    290: "DynamicHT_st085_100_mixI",  # Fixed-point version of 275's insertion band (2026-11-18, only the pool-construction probability convention changed)
    291: "DynamicHT_st085_100_mixS1471",  # S-prime paired control: same graph set as 290, probabilities from a single-pass S
    293: "DynamicHT_st090_100_mix",
    294: "DynamicHT_st075_100_mix",
    292: "DynamicHT_trusthub_RS232S",  # trusthub's RS232(7) + s-series(10), replacing the original RS232 test-set slot
    360: "DynamicHT_TC_c2670_txtopo",
    361: "DynamicHT_TC_c3540_txtopo",
    362: "DynamicHT_TC_c5315_txtopo",
    363: "DynamicHT_TC_c6288_txtopo",
    364: "DynamicHT_TC_s13207_txtopo",
    365: "DynamicHT_TC_s1423_txtopo",
    366: "DynamicHT_TC_s15850_txtopo",
    367: "DynamicHT_TC_s35932_txtopo",
    368: "DynamicHT_TS_s13207_txtopo",
    369: "DynamicHT_TS_s1423_txtopo",
    370: "DynamicHT_TS_s15850_txtopo",
    371: "DynamicHT_TS_s35932_txtopo",
    372: "DynamicHT_RS232_txtopo",
    373: "DynamicHT_Attrition_s15850_txtopo",
    374: "DynamicHT_Attrition_s13207_txtopo",
    375: "DynamicHT_Attrition_c6288_txtopo",
    376: "DynamicHT_Attrition_c7552_txtopo",
    377: "DynamicHT_Attrition_aes_txtopo",
    378: "DynamicHT_ISCAS_IWLS_dc_txtopo",
    379: "DynamicHT_EFPL_dc_txtopo",
    380: "DynamicHT_OOB_st065_075",  # R1-1(b) out-of-band test set: 20 graphs each from TRIT-TC/TS stripped and re-injected at St[0.65,0.75)
    300: "DynamicHT_TC_c2670_txperm",
    301: "DynamicHT_TC_c3540_txperm",
    302: "DynamicHT_TC_c5315_txperm",
    303: "DynamicHT_TC_c6288_txperm",
    304: "DynamicHT_TC_s13207_txperm",
    305: "DynamicHT_TC_s1423_txperm",
    306: "DynamicHT_TC_s15850_txperm",
    307: "DynamicHT_TC_s35932_txperm",
    308: "DynamicHT_TS_s13207_txperm",
    309: "DynamicHT_TS_s1423_txperm",
    310: "DynamicHT_TS_s15850_txperm",
    311: "DynamicHT_TS_s35932_txperm",
    312: "DynamicHT_RS232_txperm",
    313: "DynamicHT_Attrition_s15850_txperm",
    314: "DynamicHT_Attrition_s13207_txperm",
    315: "DynamicHT_Attrition_c6288_txperm",
    316: "DynamicHT_Attrition_c7552_txperm",
    317: "DynamicHT_Attrition_aes_txperm",
    318: "DynamicHT_ISCAS_IWLS_dc_txperm",
    319: "DynamicHT_EFPL_dc_txperm",
    320: "DynamicHT_TC_c2670_txnoid",
    321: "DynamicHT_TC_c3540_txnoid",
    322: "DynamicHT_TC_c5315_txnoid",
    323: "DynamicHT_TC_c6288_txnoid",
    324: "DynamicHT_TC_s13207_txnoid",
    325: "DynamicHT_TC_s1423_txnoid",
    326: "DynamicHT_TC_s15850_txnoid",
    327: "DynamicHT_TC_s35932_txnoid",
    328: "DynamicHT_TS_s13207_txnoid",
    329: "DynamicHT_TS_s1423_txnoid",
    330: "DynamicHT_TS_s15850_txnoid",
    331: "DynamicHT_TS_s35932_txnoid",
    332: "DynamicHT_RS232_txnoid",
    333: "DynamicHT_Attrition_s15850_txnoid",
    334: "DynamicHT_Attrition_s13207_txnoid",
    335: "DynamicHT_Attrition_c6288_txnoid",
    336: "DynamicHT_Attrition_c7552_txnoid",
    337: "DynamicHT_Attrition_aes_txnoid",
    338: "DynamicHT_ISCAS_IWLS_dc_txnoid",
    339: "DynamicHT_EFPL_dc_txnoid",
    340: "DynamicHT_TC_c2670_txidonly",
    341: "DynamicHT_TC_c3540_txidonly",
    342: "DynamicHT_TC_c5315_txidonly",
    343: "DynamicHT_TC_c6288_txidonly",
    344: "DynamicHT_TC_s13207_txidonly",
    345: "DynamicHT_TC_s1423_txidonly",
    346: "DynamicHT_TC_s15850_txidonly",
    347: "DynamicHT_TC_s35932_txidonly",
    348: "DynamicHT_TS_s13207_txidonly",
    349: "DynamicHT_TS_s1423_txidonly",
    350: "DynamicHT_TS_s15850_txidonly",
    351: "DynamicHT_TS_s35932_txidonly",
    352: "DynamicHT_RS232_txidonly",
    353: "DynamicHT_Attrition_s15850_txidonly",
    354: "DynamicHT_Attrition_s13207_txidonly",
    355: "DynamicHT_Attrition_c6288_txidonly",
    356: "DynamicHT_Attrition_c7552_txidonly",
    357: "DynamicHT_Attrition_aes_txidonly",
    358: "DynamicHT_ISCAS_IWLS_dc_txidonly",
    359: "DynamicHT_EFPL_dc_txidonly",

}


class gateNetlistDataset(InMemoryDataset):
    def __init__(self, root: int, transform=None, pre_transform=None):
        super(gateNetlistDataset, self).__init__(path + new_dataPath[root], transform,
                                                 pre_transform)  # transform is data augmentation and is applied to every sample
        self.data, self.slices = torch.load(self.processed_paths[0])
        print(new_dataPath[root])

    # self.slices: a slicing dict used to reconstruct a single example from this object
    # Check whether every file returned by raw_file_names() exists under self.raw_dir; if any is missing, call download()
    @property
    def raw_file_names(self):
        return ['file_1', 'file_2']

    # Check whether all files returned by self.processed_file_name exist under self.processed_dir; if not, process() is run
    @property
    def processed_file_names(self):
        return ["VerilogDataSet.dataset"]

    def download(self):
        pass

    # xzjGraphDataset0_14_16
    def process(self):
        data_list = []
        # ---- shard build switch: TS_SHARD_N>1 enables it, 0 = off (bit-identical) ----
        _shard_n = int(os.environ.get("TS_SHARD_N", "0") or 0)
        _shard_id = int(os.environ.get("TS_SHARD_ID", "0") or 0)
        _shard_k = [0]
        # filePath = {
        #     path + "NET_rnt": "/home/xzj/GNN_xzj/NET4RNT/data/newRareHT",
        #     # path + "NET_rnt_repeat": "/home/xzj/GNN_xzj/NET4RNT/data/rareHT_repeat",
        #     path + "NET_trusthubHT": "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT_s38417",
        #     path + "NET_Attrition_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
        #     path + "NET_Attrition_c7552": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
        #     path + "NET_Attrition_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
        #     path + "NET_Attrition_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
        #     path + "NET_TC_c2670": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
        #     path + "NET_TC_c3540": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
        #     path + "NET_TC_c5315": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
        #     path + "NET_TC_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
        #     path + "NET_TC_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
        #     path + "NET_TC_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
        #     path + "NET_TC_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
        #     path + "NET_TC_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
        #     path + "NET_TS_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
        #     path + "NET_TS_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
        #     path + "NET_TS_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
        #     path + "NET_TS_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
        #     path + "NET_RS232": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
        #     path + "NET_S": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/S",
        #     path + "NET_B": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/B15&19",
        #     path + "NET_ISCAS_IWLS_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
        #     path + "NET_ITC99": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ITC99",
        #     path + "NET_OPENCORES": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/OPENCORES",
        #     path + "NET_EFPL_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
        #     path + "NET_ISCAS_IWLS": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS",
        #
        #     path + "NET2_noTrj_combine": "/home/xzj/GNN_xzj/NET4RNT/data/newRareHT/combine",
        #
        #     path + "NET3_noTrj_trusthub_s38417_combine": "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT_s38417/small",
        #     path + "NET3_noTrj_trusthub_s38417_sequence": "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT_s38417/combine",
        #     path + "NET3_noTrj_trusthub_small": "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT",
        #
        #     path + "NET3_noTrj_trusthub": "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT2",
        #     path + "NET3_noTrj_rnt": "/home/xzj/GNN_xzj/NET4RNT/data/newRareHT",
        #     path + "NET3_noTrj_ISCAS_IWLS_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
        #     path + "NET3_noTrj_EFPL_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
        #     path + "NET3_noTrj_Attrition_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
        #     path + "NET3_noTrj_Attrition_c7552": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
        #     path + "NET3_noTrj_Attrition_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
        #     path + "NET3_noTrj_Attrition_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
        #     path + "NET3_noTrj_TC_c2670": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
        #     path + "NET3_noTrj_TC_c3540": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
        #     path + "NET3_noTrj_TC_c5315": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
        #     path + "NET3_noTrj_TC_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
        #     path + "NET3_noTrj_TC_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
        #     path + "NET3_noTrj_TC_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
        #     path + "NET3_noTrj_TC_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
        #     path + "NET3_noTrj_TC_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
        #     path + "NET3_noTrj_TS_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
        #     path + "NET3_noTrj_TS_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
        #     path + "NET3_noTrj_TS_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
        #     path + "NET3_noTrj_TS_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
        #     path + "NET3_noTrj_RS232": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
        #     path + "NET3_noTrj_S": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/S",
        #
        #     path + "NET6_noTrj_combine": "/home/xzj/GNN_xzj/NET4RNT/data/newRareHT/combine",
        #     path + "NET6_noTrj_trusthub": "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT2",
        #     path + "NET6_noTrj_rnt": "/home/xzj/GNN_xzj/NET4RNT/data/newRareHT/1/",
        #     path + "NET6_noTrj_ISCAS_IWLS_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
        #     path + "NET6_noTrj_EFPL_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
        #     path + "NET6_noTrj_Attrition_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
        #     path + "NET6_noTrj_Attrition_c7552": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
        #     path + "NET6_noTrj_Attrition_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
        #     path + "NET6_noTrj_Attrition_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
        #     path + "NET6_noTrj_TC_c2670": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
        #     path + "NET6_noTrj_TC_c3540": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
        #     path + "NET6_noTrj_TC_c5315": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
        #     path + "NET6_noTrj_TC_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
        #     path + "NET6_noTrj_TC_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
        #     path + "NET6_noTrj_TC_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
        #     path + "NET6_noTrj_TC_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
        #     path + "NET6_noTrj_TC_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
        #     path + "NET6_noTrj_TS_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
        #     path + "NET6_noTrj_TS_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
        #     path + "NET6_noTrj_TS_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
        #     path + "NET6_noTrj_TS_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
        #     path + "NET6_noTrj_RS232": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
        #
        # }
        new_filePath = {
            90: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/INJ_featprobe",
            "/home/xzj/GNN_xzj/NET4RNT/Dataset/INJ_featprobe": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/INJ_featprobe",
            path + "DynamicHT_repl_tmp": os.environ.get("TND_REPL_DIR", "/tmp/_repl_netlists"),
            272: os.environ.get("TND_REPL_DIR", "/tmp/_repl_netlists"),
            # path + "newHT_combine": "/home/xzj/GNN_xzj/NET4RNT/data/newRareHT/combine",

            path + "HT_trusthub": "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT2",
            path + "HT_rnt": "/home/xzj/GNN_xzj/NET4RNT/data/newRareHT/",
            path + "HT_ISCAS_IWLS_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
            path + "HT_EFPL_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
            path + "HT_Attrition_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
            path + "HT_Attrition_c7552": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
            path + "HT_Attrition_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
            path + "HT_Attrition_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
            path + "HT_TC_c2670": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
            path + "HT_TC_c3540": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
            path + "HT_TC_c5315": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
            path + "HT_TC_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
            path + "HT_TC_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
            path + "HT_TC_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
            path + "HT_TC_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
            path + "HT_TC_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
            path + "HT_TS_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
            path + "HT_TS_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
            path + "HT_TS_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
            path + "HT_TS_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
            path + "HT_RS232": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",

            path + "DynamicHTall_rnt_insertThreshold(0.15_0.25)": "/home/xzj/TrojanScope/data/rnt",
            path + "DynamicHTall_old_insertThreshold(0.15_0.25)": "/home/xzj/TrojanScope/data/old",
            path + "DynamicHT_trusthub": "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT2",
            path + "DynamicHT_rnt": "/home/xzj/GNN_xzj/NET4RNT/data/newRareHT/",
            path + "DynamicHT_ISCAS_IWLS_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
            path + "DynamicHT_EFPL_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
            path + "DynamicHT_oc_new": "/home/xzj/TrojanScope/revision_scr/train_circuit/oc_new",
            path + "DynamicHT_st085_100": os.path.join(_NL_ROOT, "DynamicHT_st085_100"),
            path + "DynamicHT_st075_085": os.path.join(_NL_ROOT, "DynamicHT_st075_085"),
            path + "DynamicHT_st065_075": os.path.join(_NL_ROOT, "DynamicHT_st065_075"),
            270: os.path.join(_NL_ROOT, "DynamicHT_st065_075"),
            path + "DynamicHT_st075_085_regen": os.path.join(_NL_ROOT, "DynamicHT_st075_085_regen"),
            274: os.path.join(_NL_ROOT, "DynamicHT_st075_085_regen"),
            path + "DynamicHT_st085_100_mix": os.path.join(_NL_ROOT, "DynamicHT_st085_100_mix"),
            275: os.path.join(_NL_ROOT, "DynamicHT_st085_100_mix"),
            path + "DynamicHT_st085_100_mixI": os.path.join(_NL_ROOT, "DynamicHT_st085_100_mixI"),
            290: os.path.join(_NL_ROOT, "DynamicHT_st085_100_mixI"),
            # The lookup in process() uses path + directory name (self.root is a string); int keys are a legacy leftover, so both sets must be written
            path + "DynamicHT_st085_100_mixS1471": os.path.join(_NL_ROOT, "DynamicHT_st085_100_mixS1471"),
            291: os.path.join(_NL_ROOT, "DynamicHT_st085_100_mixS1471"),
            path + "DynamicHT_st090_100_mix": os.path.join(_NL_ROOT, "DynamicHT_st090_100_mix"),
            293: os.path.join(_NL_ROOT, "DynamicHT_st090_100_mix"),
            path + "DynamicHT_st075_100_mix": os.path.join(_NL_ROOT, "DynamicHT_st075_100_mix"),
            294: os.path.join(_NL_ROOT, "DynamicHT_st075_100_mix"),
            path + "DynamicHT_trusthub_RS232S": os.path.join(_NL_ROOT, "trusthub"),
            292: os.path.join(_NL_ROOT, "trusthub"),
            path + "DynamicHT_st085_100_randhalf": os.path.join(_NL_ROOT, "DynamicHT_st085_100_randhalf"),
            289: os.path.join(_NL_ROOT, "DynamicHT_st085_100_randhalf"),
            path + "DynamicHT_st075_085_mix": os.path.join(_NL_ROOT, "DynamicHT_st075_085_mix"),
            276: os.path.join(_NL_ROOT, "DynamicHT_st075_085_mix"),
            path + "DynamicHT_timebomb": os.path.join(_NL_ROOT, "DynamicHT_timebomb"),
            277: os.path.join(_NL_ROOT, "DynamicHT_timebomb"),
            path + "DynamicHT_final": os.path.join(_NL_ROOT, "DynamicHT_final"),
            278: os.path.join(_NL_ROOT, "DynamicHT_final"),
            path + "DynamicHT_timebomb_cst_hi": os.path.join(_NL_ROOT, "DynamicHT_timebomb_cst_hi"),
            282: os.path.join(_NL_ROOT, "DynamicHT_timebomb_cst_hi"),
            path + "DynamicHT_timebomb_cst_lo": os.path.join(_NL_ROOT, "DynamicHT_timebomb_cst_lo"),
            283: os.path.join(_NL_ROOT, "DynamicHT_timebomb_cst_lo"),
            path + "DynamicHT_OOB_st065_075": os.path.join(_NL_ROOT, "DynamicHT_OOB_st065_075"),
            380: os.path.join(_NL_ROOT, "DynamicHT_OOB_st065_075"),
            path + "train33_st085_100": "/home/xzj/TrojanScope/revision_scr/train_circuit/train33/st085_100",
            path + "train33_st075_085": "/home/xzj/TrojanScope/revision_scr/train_circuit/train33/st075_085",
            280: "/home/xzj/TrojanScope/revision_scr/train_circuit/train33/st085_100",
            281: "/home/xzj/TrojanScope/revision_scr/train_circuit/train33/st075_085",
            path + "DynamicHT_Attrition_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
            path + "DynamicHT_Attrition_c7552": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
            path + "DynamicHT_Attrition_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
            path + "DynamicHT_Attrition_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
            path + "DynamicHT_Attrition_aes": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/aes_final_set1",
            path + "DynamicHT_TC_c2670": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
            path + "DynamicHT_TC_c3540": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
            path + "DynamicHT_TC_c5315": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
            path + "DynamicHT_TC_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
            path + "DynamicHT_TC_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
            path + "DynamicHT_TC_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
            path + "DynamicHT_TC_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
            path + "DynamicHT_TC_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
            path + "DynamicHT_TS_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
            path + "DynamicHT_TS_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
            path + "DynamicHT_TS_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
            path + "DynamicHT_TS_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
            path + "DynamicHT_RS232": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",

            path + "newHT_trusthub": "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT2",
            path + "newHT_rnt": "/home/xzj/GNN_xzj/NET4RNT/data/newRareHT/",
            path + "newHT_ISCAS_IWLS_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
            path + "newHT_EFPL_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
            path + "newHT_Attrition_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
            path + "newHT_Attrition_c7552": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
            path + "newHT_Attrition_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
            path + "newHT_Attrition_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
            path + "newHT_TC_c2670": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
            path + "newHT_TC_c3540": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
            path + "newHT_TC_c5315": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
            path + "newHT_TC_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
            path + "newHT_TC_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
            path + "newHT_TC_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
            path + "newHT_TC_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
            path + "newHT_TC_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
            path + "newHT_TS_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
            path + "newHT_TS_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
            path + "newHT_TS_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
            path + "newHT_TS_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
            path + "newHT_RS232": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",

            path + "DynamicHT_noText_trusthub": "/home/xzj/GNN_xzj/NET4RNT/data/trusthubHT2",
            path + "DynamicHT_noText_rnt": "/home/xzj/GNN_xzj/NET4RNT/data/newRareHT/",
            path + "DynamicHT_noText_ISCAS_IWLS_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
            path + "DynamicHT_noText_EFPL_dc": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
            path + "DynamicHT_noText_Attrition_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
            path + "DynamicHT_noText_Attrition_c7552": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
            path + "DynamicHT_noText_Attrition_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
            path + "DynamicHT_noText_Attrition_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
            path + "DynamicHT_noText_TC_c2670": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
            path + "DynamicHT_noText_TC_c3540": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
            path + "DynamicHT_noText_TC_c5315": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
            path + "DynamicHT_noText_TC_c6288": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
            path + "DynamicHT_noText_TC_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
            path + "DynamicHT_noText_TC_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
            path + "DynamicHT_noText_TC_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
            path + "DynamicHT_noText_TC_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
            path + "DynamicHT_noText_TS_s13207": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
            path + "DynamicHT_noText_TS_s1423": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
            path + "DynamicHT_noText_TS_s15850": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
            path + "DynamicHT_noText_TS_s35932": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
            path + "DynamicHT_noText_RS232": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
            path + "DynamicHT_syn_arith": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/SYNTH_ARITH/",
            path + "DynamicHT_alu_ht": "/home/xzj/TrojanScope/HT_Detection/data/alu/alu_ht/",
            # ---- R1-2/R2-2/R3-c text ablation: same netlist source as the base, only the PyG output directory differs ----
            path + "DynamicHT_st075_085_txtopo": os.path.join(_NL_ROOT, "DynamicHT_st075_085"),
            284: os.path.join(_NL_ROOT, "DynamicHT_st075_085"),
            path + "DynamicHT_st075_085_txperm": os.path.join(_NL_ROOT, "DynamicHT_st075_085"),
            path + "DynamicHT_st085_100_mix_txperm": os.path.join(_NL_ROOT, "DynamicHT_st085_100_mix"),
            288: os.path.join(_NL_ROOT, "DynamicHT_st085_100_mix"),
            285: os.path.join(_NL_ROOT, "DynamicHT_st075_085"),
            path + "DynamicHT_st075_085_txnoid": os.path.join(_NL_ROOT, "DynamicHT_st075_085"),
            286: os.path.join(_NL_ROOT, "DynamicHT_st075_085"),
            path + "DynamicHT_st075_085_txidonly": os.path.join(_NL_ROOT, "DynamicHT_st075_085"),
            287: os.path.join(_NL_ROOT, "DynamicHT_st075_085"),
            path + "DynamicHT_TC_c2670_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
            360: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
            path + "DynamicHT_TC_c3540_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
            361: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
            path + "DynamicHT_TC_c5315_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
            362: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
            path + "DynamicHT_TC_c6288_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
            363: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
            path + "DynamicHT_TC_s13207_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
            364: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
            path + "DynamicHT_TC_s1423_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
            365: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
            path + "DynamicHT_TC_s15850_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
            366: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
            path + "DynamicHT_TC_s35932_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
            367: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
            path + "DynamicHT_TS_s13207_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
            368: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
            path + "DynamicHT_TS_s1423_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
            369: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
            path + "DynamicHT_TS_s15850_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
            370: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
            path + "DynamicHT_TS_s35932_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
            371: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
            path + "DynamicHT_RS232_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
            372: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
            path + "DynamicHT_Attrition_s15850_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
            373: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
            path + "DynamicHT_Attrition_s13207_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
            374: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
            path + "DynamicHT_Attrition_c6288_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
            375: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
            path + "DynamicHT_Attrition_c7552_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
            376: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
            path + "DynamicHT_Attrition_aes_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/aes_final_set1",
            377: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/aes_final_set1",
            path + "DynamicHT_ISCAS_IWLS_dc_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
            378: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
            path + "DynamicHT_EFPL_dc_txtopo": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
            379: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
            path + "DynamicHT_TC_c2670_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
            300: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
            path + "DynamicHT_TC_c3540_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
            301: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
            path + "DynamicHT_TC_c5315_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
            302: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
            path + "DynamicHT_TC_c6288_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
            303: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
            path + "DynamicHT_TC_s13207_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
            304: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
            path + "DynamicHT_TC_s1423_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
            305: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
            path + "DynamicHT_TC_s15850_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
            306: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
            path + "DynamicHT_TC_s35932_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
            307: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
            path + "DynamicHT_TS_s13207_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
            308: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
            path + "DynamicHT_TS_s1423_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
            309: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
            path + "DynamicHT_TS_s15850_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
            310: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
            path + "DynamicHT_TS_s35932_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
            311: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
            path + "DynamicHT_RS232_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
            312: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
            path + "DynamicHT_Attrition_s15850_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
            313: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
            path + "DynamicHT_Attrition_s13207_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
            314: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
            path + "DynamicHT_Attrition_c6288_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
            315: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
            path + "DynamicHT_Attrition_c7552_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
            316: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
            path + "DynamicHT_Attrition_aes_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/aes_final_set1",
            317: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/aes_final_set1",
            path + "DynamicHT_ISCAS_IWLS_dc_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
            318: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
            path + "DynamicHT_EFPL_dc_txperm": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
            319: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
            path + "DynamicHT_TC_c2670_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
            320: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
            path + "DynamicHT_TC_c3540_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
            321: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
            path + "DynamicHT_TC_c5315_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
            322: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
            path + "DynamicHT_TC_c6288_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
            323: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
            path + "DynamicHT_TC_s13207_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
            324: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
            path + "DynamicHT_TC_s1423_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
            325: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
            path + "DynamicHT_TC_s15850_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
            326: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
            path + "DynamicHT_TC_s35932_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
            327: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
            path + "DynamicHT_TS_s13207_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
            328: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
            path + "DynamicHT_TS_s1423_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
            329: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
            path + "DynamicHT_TS_s15850_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
            330: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
            path + "DynamicHT_TS_s35932_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
            331: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
            path + "DynamicHT_RS232_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
            332: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
            path + "DynamicHT_Attrition_s15850_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
            333: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
            path + "DynamicHT_Attrition_s13207_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
            334: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
            path + "DynamicHT_Attrition_c6288_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
            335: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
            path + "DynamicHT_Attrition_c7552_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
            336: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
            path + "DynamicHT_Attrition_aes_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/aes_final_set1",
            337: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/aes_final_set1",
            path + "DynamicHT_ISCAS_IWLS_dc_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
            338: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
            path + "DynamicHT_EFPL_dc_txnoid": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
            339: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
            path + "DynamicHT_TC_c2670_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
            340: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/C2670",
            path + "DynamicHT_TC_c3540_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
            341: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c3540",
            path + "DynamicHT_TC_c5315_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
            342: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c5315",
            path + "DynamicHT_TC_c6288_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
            343: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/c6288",
            path + "DynamicHT_TC_s13207_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
            344: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s13207",
            path + "DynamicHT_TC_s1423_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
            345: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s1423",
            path + "DynamicHT_TC_s15850_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
            346: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s15850",
            path + "DynamicHT_TC_s35932_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
            347: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TC/s35932",
            path + "DynamicHT_TS_s13207_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
            348: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s13207",
            path + "DynamicHT_TS_s1423_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
            349: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s1423",
            path + "DynamicHT_TS_s15850_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
            350: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s15850",
            path + "DynamicHT_TS_s35932_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
            351: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/TRIT-TS/s35932",
            path + "DynamicHT_RS232_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
            352: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/RS232",
            path + "DynamicHT_Attrition_s15850_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
            353: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s15850",
            path + "DynamicHT_Attrition_s13207_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
            354: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/s13207",
            path + "DynamicHT_Attrition_c6288_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
            355: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c6288",
            path + "DynamicHT_Attrition_c7552_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
            356: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/Attrition/c7552",
            path + "DynamicHT_Attrition_aes_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/aes_final_set1",
            357: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/aes_final_set1",
            path + "DynamicHT_ISCAS_IWLS_dc_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
            358: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_IWLS_dc",
            path + "DynamicHT_EFPL_dc_txidonly": "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",
            359: "/home/xzj/GNN_xzj/NET4RNT/trojan_netlist/ISCAS_EFPL_dc",

        }
        # ---- release: point the test-set family to in-package data/netlists/test/ (preferred when present) ----
        for _n, _sub in _TEST_NL_SUB.items():
            _k = path + _n
            _p = os.path.join(_TEST_NL_ROOT, _sub)
            if os.path.isdir(_p):
                new_filePath[_k] = _p
        random.seed(123456)
        for root, dirs, files in os.walk(new_filePath[self.root]):
            if _shard_n > 1:
                # deterministic descent order: os.walk yields dirs in fs order,
                # which need not agree across processes -> could duplicate/drop
                # graphs when sharding.  Inactive (byte-identical) when N<=1.
                dirs.sort()
            random.shuffle(files)
            # Iterate over each file
            for file in files:
                # Reproduce the de-leakage experiment of review comments R1-2/R2-2/R3-C: skip all netlists of the c7552 parent
                if os.environ.get("TS_EXCLUDE_C7552") == "1" and "c7552" in file.lower():
                    continue
                print(file)
                # Get the file extension
                ext = os.path.splitext(file)[1]
                # Check whether it is a Verilog program
                if ext in ['.v', '.sv']:
                    # shard filter: keep graphs whose global index % N == SHARD_ID
                    if _shard_n > 1:
                        _take = (_shard_k[0] % _shard_n) == _shard_id
                        _shard_k[0] += 1
                        if not _take:
                            continue
                    # Concatenate the full file path
                    filepath = os.path.join(root, file)
                    print("------->", filepath)

                    def kOrderMatrix(edge, edge_feature, index_edge, node_embedding):
                        from scipy.sparse import coo_matrix, csr_matrix, csc_matrix
                        from torch_geometric.utils import from_scipy_sparse_matrix, add_self_loops
                        node_size = len(node_embedding)
                        edge_feature = edge_feature.tolist()
                        edge_set = edge.t().tolist()
                        # Build a k-order reachability matrix; the original first-order adjacency matrix is the basis and the others serve as positional encodings
                        # Build the new edge_index here; features of the newly added edges are initialized to all zeros
                        value = torch.ones(len(edge[0])).numpy()
                        row_array, col_array = edge.cpu().numpy()  # Convert tensor to a NumPy array
                        adj_csr_matrix = csr_matrix((value, (row_array, col_array)), shape=(node_size, node_size))
                        # print("******************************************")
                        k_adj_matrix = (adj_csr_matrix ** 3).transpose()
                        k_edge, _ = from_scipy_sparse_matrix(k_adj_matrix)
                        k_edge = k_edge.t().tolist()
                        new_edge = []
                        for e in k_edge:
                            if e not in edge_set:
                                new_edge.append(e)
                                edge_feature.append(
                                    node_embedding[e[0]][:5].tolist() + [0 for j in range(len(edge_feature[0]) - 10)] +
                                    node_embedding[e[1]][:5].tolist())
                                index_edge.append(f'{e[0]}_{e[1]}')
                                # print(e, len(edge_feature[-1]), index_edge[-1], edge_feature[-1])
                        # print("Newly added edges:", len(new_edge))
                        edge_set = edge_set + new_edge

                        # for j in range(3, 4):
                        #     # print("******************************************")
                        #     k_adj_matrix = (adj_csr_matrix ** j).transpose()
                        #     k_edge, _ = from_scipy_sparse_matrix(k_adj_matrix)
                        #     k_edge = k_edge.t().tolist()
                        #     new_edge = []
                        #     for e in k_edge:
                        #         if e not in edge_set:
                        #             new_edge.append(e)
                        #             edge_feature.append(
                        #                 node_embedding[e[0]][:5].tolist() + [0 for j in
                        #                                                      range(len(edge_feature[0]) - 10)] +
                        #                 node_embedding[
                        #                     e[1]][:5].tolist())
                        #             index_edge.append(f'{e[0]}_{e[1]}')
                        #             # print(e, len(edge_feature[-1]), index_edge[-1], edge_feature[-1])
                        #     # print("Newly added edges:", len(new_edge))
                        #     edge_set = edge_set + new_edge
                        #     # edge_embedding = edge_embedding + new_edg_embedding
                        #     # print(f'Number of graph edges at order {i}:', len(k_edge))

                        # print(len(edge_set), len(edge_feature))
                        edge_set = torch.tensor(edge_set, dtype=torch.long)
                        edge_feature = torch.tensor(edge_feature, dtype=torch.float)
                        return edge_set.t(), edge_feature

                    def _text2Embedding_raw(gateStr):
                        from transformers import AutoTokenizer, AutoModel
                        import torch
                        import torch.nn.functional as F
                        # Mean Pooling - Take attention mask into account for correct averaging
                        def mean_pooling(model_output, attention_mask):
                            token_embeddings = model_output[
                                0]  # First element of model_output contains all token embeddings
                            input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
                            return torch.sum(token_embeddings * input_mask_expanded, 1) / torch.clamp(
                                input_mask_expanded.sum(1), min=1e-9)

                        # Load model from HuggingFace Hub
                        # tokenizer = AutoTokenizer.from_pretrained("microsoft/harrier-oss-v1-0.6b")
                        # model = AutoModel.from_pretrained("microsoft/harrier-oss-v1-0.6b")
                        try:

                            device = torch.device(os.environ.get("TS_LLM_DEVICE", "cuda:6"))
                            model, tokenizer = _ts_emb_model(device)

                            # Specify the model name
                            # model_name = "microsoft/harrier-oss-v1-0.6b"
                            # # # Load the tokenizer and model
                            # tokenizer = AutoTokenizer.from_pretrained(model_name)
                            # model = AutoModel.from_pretrained(model_name).to(device)

                            # Batched forward (on by default). One-by-one forward on an 800-node graph requires 800
                            # forward passes, the main cost of construction; with batching, attention_mask still applies per sample,
                            # and mean_pooling sums only valid tokens, giving results consistent with one-by-one (differences at float-noise level).
                            # TS_EMBED_BATCH=0 restores the original one-by-one implementation.
                            if os.environ.get("TS_EMBED_BATCH", "1") == "0":
                                result = []
                                for gate in gateStr:
                                    encoded_input = tokenizer(gate, padding=True, truncation=True,
                                                              return_tensors='pt').to(device)
                                    with torch.no_grad():
                                        model_output = model(**encoded_input)
                                    sentence_embeddings = mean_pooling(model_output,
                                                                       encoded_input['attention_mask'])
                                    result.append(sentence_embeddings)
                                sentence_embeddings = torch.cat(tuple(result), dim=0)
                            else:
                                _bs = int(os.environ.get("TS_EMBED_BS", "256"))
                                _chunks = []
                                for _i in range(0, len(gateStr), _bs):
                                    _enc = tokenizer(gateStr[_i:_i + _bs], padding=True, truncation=True,
                                                     return_tensors='pt').to(device)
                                    with torch.no_grad():
                                        _out = model(**_enc)
                                    _chunks.append(mean_pooling(_out, _enc['attention_mask']))
                                sentence_embeddings = torch.cat(_chunks, dim=0)
                            # Normalize embeddings
                            sentence_embeddings = F.normalize(sentence_embeddings, p=2, dim=1)

                            # Set PyTorch print options so output is not truncated
                            # torch.set_printoptions(threshold=float('inf'))
                            # print("Sentence embeddings:")
                            _ts_noop(sentence_embeddings)
                            return sentence_embeddings.to("cpu")
                        except Exception as e:
                            print(f'{file}An error occurred:{e}; using CPU')
                            model_save_path = os.environ.get(
                                'TS_LLM_MODEL_DIR',
                                os.path.join(_PROJ, 'data', 'models', 'minilm'))
                            model = AutoModel.from_pretrained(model_save_path, local_files_only=True)
                            tokenizer = AutoTokenizer.from_pretrained(model_save_path, local_files_only=True)
                            # Tokenize sentences
                            encoded_input = tokenizer(gateStr, padding=True, truncation=True, return_tensors='pt')
                            # Compute token embeddings
                            with torch.no_grad():
                                model_output = model(**encoded_input)
                            # Perform pooling
                            sentence_embeddings = mean_pooling(model_output, encoded_input['attention_mask'])
                            # Normalize embeddings
                            sentence_embeddings = F.normalize(sentence_embeddings, p=2, dim=1)
                            _ts_noop(sentence_embeddings)
                            return sentence_embeddings.to("cpu")

                    def text2Embedding(gateStr):
                        if os.environ.get('TS_EMB_PERSTR', '1') == '0':
                            return _text2Embedding_raw(gateStr)
                        try:
                            return _ts_emb_perstr(gateStr, _text2Embedding_raw)
                        except Exception as e:
                            print('[emb] perstr failed, fallback raw:', e)
                            return _text2Embedding_raw(gateStr)


                    def creat_nodeEdgeData2():
                        # Function that creates the mask
                        def create_mask(levels):
                            num_nodes = levels.size(0)
                            level_matrix = levels.unsqueeze(0).repeat(num_nodes, 1)
                            mask = (level_matrix > level_matrix.t()) | (level_matrix < level_matrix.t()) | torch.eye(
                                num_nodes, dtype=torch.bool)
                            return mask

                        edge_index, node_feature, edge_feature, label, level, indexHashGate, indexHashEdge, edge_y, switchFreq, gateStrList = (
                            parseNetlist.circuitParser2(filepath))
                        # circuitEnv = enviriment.circuit_env(filepath)
                        # circuitEnv.parseNetlist()
                        # edge_index = circuitEnv.sparse_adj
                        # node_feature = circuitEnv.node_feature
                        # edge_feature = circuitEnv.edge_feature
                        # label = circuitEnv.label
                        # level = circuitEnv.level
                        # indexHashGate = circuitEnv.indexHashGate
                        # indexHashEdge = circuitEnv.indexHashEdge
                        # edge_y = circuitEnv.edge_label
                        # switchFreq = circuitEnv.switch_factor
                        # gateStrList = circuitEnv.text_instance
                        # edge_adj = circuitEnv.edge_adj

                        graph_label = [0]
                        if sum(label) > 0:
                            graph_label = [1]
                        graph_label = torch.tensor(graph_label, dtype=torch.long)
                        edge_index = torch.tensor(edge_index, dtype=torch.long)
                        # edge_adj = torch.tensor(edge_adj,dtype=torch.long)
                        x = torch.tensor(node_feature, dtype=torch.float)
                        y = torch.tensor(label, dtype=torch.long)
                        switchFreq = torch.tensor(switchFreq, dtype=torch.float)
                        level = torch.tensor(level, dtype=torch.long)
                        # text_label = torch.tensor(text_label, dtype=torch.long)
                        # x = add_positional_encoding(x, level)
                        edge_feature = torch.tensor(edge_feature, dtype=torch.float)
                        x = torch.nan_to_num(x, nan=0.0, posinf=1.0, neginf=-1.0)
                        edge_feature = torch.nan_to_num(edge_feature, nan=0.0, posinf=1.0, neginf=-1.0)
                        edge_y = torch.tensor(edge_y, dtype=torch.long)
                        print("Number of Trojan nets:", sum(edge_y))

                        # attention_mask = create_mask(level)
                        # print(len(x), len(attention_mask), len(y), attention_mask.size())

                        # print(attention_mask)
                        NodeEdge_data = Data(x=x, edge_index=edge_index, y=y, edge_attr=edge_feature)
                        NodeEdge_data.file = filepath  # Add the current file name to the data
                        NodeEdge_data.level = level
                        NodeEdge_data.graph_y = graph_label
                        # NodeEdge_data.attention_mask = attention_mask
                        NodeEdge_data.edge_y = edge_y
                        NodeEdge_data.indexHashGate = indexHashGate
                        NodeEdge_data.indexHashEdge = indexHashEdge
                        NodeEdge_data.switchFreq = switchFreq

                        NodeEdge_data.gateText = text2Embedding(gateStrList)

                        # NodeEdge_data.edge_adj = edge_adj
                        data_list.append(NodeEdge_data)
                        random.shuffle(data_list)

                    def creat_NETData():
                        edge_index, node_feature, edge_feature, label, level, indexHashGate, indexHashEdge, edge_y, switchFreq, gateStrList = parseNetlist.circuitParser2(
                            filepath)
                        # print(node_feature)
                        graph_label = [0]
                        if sum(label) > 0:
                            graph_label = [1]
                        graph_label = torch.tensor(graph_label, dtype=torch.long)
                        edge_index = torch.tensor(edge_index, dtype=torch.long)
                        x = torch.tensor(node_feature, dtype=torch.float)
                        y = torch.tensor(label, dtype=torch.long)
                        switchFreq = torch.tensor(switchFreq, dtype=torch.float)
                        level = torch.tensor(level, dtype=torch.long)
                        # text_label = torch.tensor(text_label, dtype=torch.long)
                        # x = add_positional_encoding(x, level)
                        edge_feature = torch.tensor(edge_feature, dtype=torch.float)
                        x = torch.nan_to_num(x, nan=0.0, posinf=1.0, neginf=-1.0)
                        edge_feature = torch.nan_to_num(edge_feature, nan=0.0, posinf=1.0, neginf=-1.0)
                        edge_y = torch.tensor(edge_y, dtype=torch.long)
                        print("Number of Trojan nets:", sum(edge_y))
                        # attention_mask = create_mask(level)
                        # print(len(x), len(attention_mask), len(y), attention_mask.size())
                        # print(attention_mask)
                        NodeEdge_data = Data(x=x, edge_index=edge_index, y=y, edge_attr=edge_feature)
                        NodeEdge_data.file = filepath  # Add the current file name to the data
                        NodeEdge_data.level = level
                        NodeEdge_data.graph_y = graph_label
                        # NodeEdge_data.attention_mask = attention_mask
                        NodeEdge_data.edge_y = edge_y
                        NodeEdge_data.indexHashGate = indexHashGate
                        NodeEdge_data.indexHashEdge = indexHashEdge
                        NodeEdge_data.switchFreq = switchFreq

                        NodeEdge_data.gateText = text2Embedding(gateStrList)
                        # NodeEdge_data.textLabel = text_label
                        data_list.append(NodeEdge_data)
                        random.shuffle(data_list)

                    creat_nodeEdgeData2()
        data, slices = self.collate(data_list)
        torch.save((data, slices), self.processed_paths[0])


if __name__ == "__main__":
    train_dataset = gateNetlistDataset(250)
    print(len(train_dataset), train_dataset[2].x)
    indexHashGate = train_dataset.indexHashGate
    y = train_dataset.y.tolist()
    print(len(indexHashGate[0]))
    print(len(y[0]), float(len(y[0])/len(indexHashGate[0])))

    # for i in list(range(229, 253)):
    #     train_dataset = gateNetlistDataset(i)
    #     print(len(train_dataset), train_dataset, len(train_dataset.x[1]), train_dataset.x[1])
    #     for j in range(len(train_dataset)):
    #         print(train_dataset.x[j])
        #     print(train_dataset[j].file)
        # print(train_dataset[100].x)
        # indexHashGate = train_dataset.indexHashGate
        # y = train_dataset.y.tolist()
        # for j in range(len(y)):
        #     if y[j] == 1:
        #         print(indexHashGate[j])
        # print(train_dataset[1])
        # print(train_dataset[100].file)
        # data1 = gateNetlistDataset(4)
        # print(train_dataset[1].x,data1[1].x)
        # print(train_dataset)
        # print(train_dataset.graph_y)
        # print(train_dataset, len(train_dataset[1].switchFreq), len(train_dataset[1].x[1]), len(train_dataset[1].edge_y))
    # dataset = gateNetlistDataset(1)
    # print(len(dataset))
    # data = dataset[10]
    # print(data.edge_attr[0])
    # print(len(data.x), data.x)
    # print(sum(data.edge_y))
    # print(len(data.level), data.level)
    # data = gateNetlistDataset(96)
    # print(data)
    # print(data[10])
    # print(sum(data[40].edge_y))
    # data = gateNetlistDataset(266)
    # print(data[10])
    # print(sum(data[40].edge_y))
    # for data in gateNetlistDataset(261):
    #     print(data.y.tolist().count(1),data)
    # data2 = gateNetlistDataset(16)
    # print(data2[0].y.tolist().count(2))


# ==================== Dataset merging (sole implementation, migrated from trojanDection_util) ====================
class MergedDataset(InMemoryDataset):
    """Merge multiple gateNetlistDataset objects into one dataset and cache it in the merge directory."""

    def __init__(self, datasets, root, transform=None, pre_transform=None):
        self.datasets = datasets
        super().__init__(root, transform, pre_transform)
        self.data, self.slices = torch.load(self.processed_paths[0])
        print(root)

    @property
    def raw_file_names(self):
        return []

    @property
    def processed_file_names(self):
        return ['merged_data.pt']

    def download(self):
        pass

    def process(self):
        data_list = []
        for dataset in self.datasets:
            data_list.extend(dataset)
        random.shuffle(data_list)
        self.data, self.slices = self.collate(data_list)
        torch.save((self.data, self.slices), self.processed_paths[0])


class LazyConcatDataset(torch.utils.data.Dataset):
    """Zero-copy concatenation view: no disk write, no collate; only forwards global indices to the child datasets.

    The only difference from MergedDataset is storage: MergedDataset collates all graphs into a single
    merged_data.pt (one full copy per arm), whereas this class only holds child-dataset objects, with order
    determined by the permutation from shuffle(). The training code uses only len() / __getitem__ / shuffle() /
    num_features / num_classes, whose semantics are identical to MergedDataset.
    """

    def __init__(self, datasets):
        self.datasets = list(datasets)
        if len(self.datasets) < 2:
            raise ValueError("For a single dataset, return the gateNetlistDataset directly without concatenation")
        self._lens = [len(d) for d in self.datasets]
        cum, s = [], 0
        for n in self._lens:
            s += n
            cum.append(s)
        self._cum = cum
        self._perm = None

    # ---- Four interfaces required by the training code ----
    def __len__(self):
        return self._cum[-1]

    def __getitem__(self, idx):
        if self._perm is not None:
            idx = self._perm[idx]
        if idx < 0:
            idx += len(self)
        lo = 0
        for k, hi in enumerate(self._cum):
            if idx < hi:
                return self.datasets[k][idx - lo]
            lo = hi
        raise IndexError(idx)

    def shuffle(self, seed=None):
        if seed is None:
            seed = int(os.environ.get("TND_MERGE_SEED", "0"))
        g = torch.Generator()
        g.manual_seed(seed)
        self._perm = torch.randperm(len(self), generator=g).tolist()

    @property
    def num_features(self):
        return self.datasets[0].num_features

    @property
    def num_classes(self):
        return self.datasets[0].num_classes

    def __repr__(self):
        return ("LazyConcatDataset(n=%d, parts=%s)"
                % (len(self), [len(d) for d in self.datasets]))


def get_mergeData(merge_list: list, merge_path=None,
                  label="_meg"):
    if merge_path is None:
        merge_path = os.environ.get("TND_MERGE_ROOT",
                                    os.path.join(_PROJ, "data", "merge") + "/")
    mergeData_list = []
    merge = ""
    for index in merge_list:
        mergeData_list.append(gateNetlistDataset(index))
        merge += new_dataPath[index] + "+"
    merge_path += merge[:-1]
    # TND_MERGE_MODE=lazy: zero-copy concatenation, no disk write (default cache = original path, unchanged verbatim)
    mode = os.environ.get("TND_MERGE_MODE", "cache").strip().lower()
    if mode == "lazy":
        if len(mergeData_list) == 1:
            print("[merge] lazy: single dataset returned directly, no disk write ->", merge_path)
            return mergeData_list[0], merge_path
        print("[merge] lazy: %d sub-datasets concatenated with zero copy (no disk write) -> %s"
              % (len(mergeData_list), merge_path))
        return LazyConcatDataset(mergeData_list), merge_path
    return MergedDataset(datasets=mergeData_list, root=merge_path + label), merge_path

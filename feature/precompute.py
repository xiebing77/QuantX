"""
手工特征预计算：
  1. 解析 config 参数空间，展开成所有变体
  2. 每个变体计算一列特征，存成宽表 parquet
  3. 保存 meta.json（列名 → 特征名 + 参数）
  4. Optuna 只从宽表里选列，不重算特征
"""

import os
import json
import itertools
import numpy as np
import pandas as pd
import talib


# ============================================================
# 1. 参数空间展开
# ============================================================

def expand_config_to_variants(features_cfg):
    """
    把 config['features'] 展开成 {feature_name: [params, params, ...]}。
    
    支持的 config 格式：
      {}                              → [None]                无参数
      {"range": [7, 28, 7]}           → [7, 14, 21, 28]       单周期
      {"fast_range": [...], "k_range": [...]} → [(fast,slow), ...]  双周期（k 已展开）
      [[5,3,0,3,0], [14,3,0,3,0]]     → [(5,3,0,3,0), ...]    直接组合
    """
    variants = {}
    
    for name, cfg in features_cfg.items():
        # 跳过未启用（前面带空格）和占位
        if name.startswith(' ') or name == '-':
            continue
        
        # 直接组合（list of list）
        if isinstance(cfg, list) and cfg:
            if isinstance(cfg[0], list):
                variants[name] = [tuple(p) for p in cfg]
            else:
                variants[name] = [p for p in cfg]
            continue
        
        # 无参数
        if cfg == {} or cfg is None:
            variants[name] = [None]
            continue
        
        # 单周期 range
        if 'range' in cfg:
            start, stop, step = cfg['range']
            variants[name] = list(range(int(start), int(stop) + 1, int(step)))
            continue
        
        # fast_range + k_range → 展开为实际 (fast, slow)
        if 'fast_range' in cfg:
            fs, fstop, fstep = cfg['fast_range']
            ks, kstop, kstep = cfg['k_range']
            
            fasts = list(range(int(fs), int(fstop) + 1, int(fstep)))
            
            if isinstance(kstep, float):
                n = int(round((kstop - ks) / kstep)) + 1
                ks_list = [round(ks + i * kstep, 2) for i in range(n)]
            else:
                ks_list = list(range(int(ks), int(kstop) + 1, int(kstep)))
            
            pairs = []
            for fast, k in itertools.product(fasts, ks_list):
                slow = int(round(fast * k))
                if slow > fast:            # 慢周期必须严格大于快周期
                    pairs.append((fast, slow))
            variants[name] = pairs
            continue
    
    return variants


# ============================================================
# 2. 列名生成与反查
# ============================================================

def _fmt_num(v):
    """数值转字符串：2.0 → '2'，1.5 → '1.5'"""
    if isinstance(v, (int, np.integer)):
        return str(int(v))
    if isinstance(v, (float, np.floating)):
        if v == int(v):
            return str(int(v))
        return str(v).rstrip('0').rstrip('.')
    return str(v)


def make_col_name(name, params):
    """生成列名：RSI_14 / ADOSC_5_10 / STOCH_5_3_0_3_0 / BOP"""
    if params is None:
        return name
    if isinstance(params, (list, tuple)):
        return f"{name}_" + "_".join(_fmt_num(p) for p in params)
    return f"{name}_{_fmt_num(params)}"


def parse_col_name(col_name, feature_names):
    """从列名反查 (feature_name, params)"""
    for fname in sorted(feature_names, key=len, reverse=True):
        if col_name == fname:
            return fname, None
        if col_name.startswith(fname + '_'):
            param_str = col_name[len(fname) + 1:]
            params = []
            for p in param_str.split('_'):
                try:
                    params.append(int(p))
                except ValueError:
                    params.append(float(p))
            return fname, (params if len(params) > 1 else params[0])
    return col_name, None


# ============================================================
# 4. 预计算主流程
# ============================================================

def precompute_feature_pool(df, feature_keys, features_cfg, calc_funcs=None, dt_col='datetime'):
    """
    预计算所有手工特征的变体。
    
    :param df:          原始行情 DataFrame，需含 open/high/low/close/volume
    :param features_cfg: config['features'] 部分
    :param calc_funcs:  自定义计算函数映射，默认用 CALC_FUNCS
    :return:            特征宽表 DataFrame
    """    
    variants = expand_config_to_variants(features_cfg)
    
    pool = {}
    meta = {}
    skipped = []
    
    for name, variant_list in variants.items():
        if name not in calc_funcs:
            skipped.append(name)
            continue
        
        calc = calc_funcs[name]
        for params in variant_list:
            col_name = make_col_name(name, params)
            if col_name in pool:
                continue
            try:
                series = calc(feature_keys, df, params)
                if not isinstance(series, pd.Series):
                    series = pd.Series(series, index=df.index)
                pool[col_name] = series
                meta[col_name] = {'feature': name, 'params': params}
            except Exception as e:
                print(f"  ✗ {col_name}: {e}")
                continue
    
    pool_df = pd.DataFrame(pool, index=df.index)
    if dt_col is not None and dt_col in df.columns:
        pool_df.insert(0, dt_col, df[dt_col].values)
    
    # 统计
    print(f"\n预计算完成")
    print(f"  行数: {pool_df.shape[0]}")
    print(f"  列数: {pool_df.shape[1]}")
    print(f"  特征种类: {len(variants) - len(skipped)}")
    if skipped:
        print(f"  跳过（无计算函数）: {skipped}")
    
    # NaN 概览
    nan_ratio = pool_df.isna().mean()
    high_nan = nan_ratio[nan_ratio > 0.3]
    if len(high_nan) > 0:
        print(f"  NaN>30% 的列: {len(high_nan)} 个")
        for col in high_nan.index[:5]:
            print(f"    {col}: {high_nan[col]:.1%}")
    
    print(f"  前 10 列: {list(pool_df.columns[:10])}")    
    return pool_df


# ============================================================
# 5. 使用示例
# ============================================================

if __name__ == '__main__':
    # 示例 config
    features_cfg = {
        "RSI":      {"range": [7, 28, 7]},                       # RSI_7/14/21/28
        "ADX":      {"range": [7, 21, 7]},                       # ADX_7/14/21
        "ATR_C":    {"range": [7, 21, 7]},                       # ATR_C_7/14/21
        "NATR":     {"range": [7, 28, 7]},                       # NATR_7/14/21/28
        "CMF":      {"range": [14, 49, 7]},                      # CMF_14/21/.../49
        "STOCH":    [                                            # 组合参数
            [5, 3, 0, 3, 0],
            [14, 3, 0, 3, 0],
            [20, 5, 0, 5, 0],
        ],
        "STOCHRSI": [
            [7, 3, 3, 0],
            [14, 5, 3, 0],
            [21, 5, 5, 0],
        ],
        "ADOSC":    {"fast_range": [5, 5, 1], "k_range": [2, 3, 1]},   # ADOSC_5_10, ADOSC_5_15
        "ATR_M":    {"fast_range": [7, 21, 7], "k_range": [2, 2, 1]},  # ATR_M_7_14, ATR_M_14_28, ATR_M_21_42
        "ma-slope": [
            [10, 1], [20, 3], [40, 5], [60, 5],
        ],
        "ret":      {"range": [1, 10, 1]},                       # ret_1 ~ ret_10
        "ULTOSC":   {"range": [5, 10, 5]},                       # ULTOSC_5, ULTOSC_10
        "BOP":      {},                                          # BOP
        "CLV":      {},                                          # CLV
    }
    
    # 加载行情数据
    # df = load_your_data()
    # pool = precompute_feature_pool(df, features_cfg)
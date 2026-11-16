from datetime import datetime
import pandas as pd
import numpy as np
from tsfresh import extract_features
from tsfresh.feature_extraction import EfficientFCParameters
from tsfresh.utilities.dataframe_functions import impute


def tsfresh_filtered_global(filtered_colss):
    # 2. 跨 symbol 取交集
    common_sets = [set(cols) for cols in filtered_colss.values()]
    global_cols = set.intersection(*common_sets)
    
    # 保持稳定顺序：以第一个 symbol 的顺序为基准
    first_cols = list(filtered_colss.values())[0]
    global_cols = [c for c in first_cols if c in global_cols]
    
    print(f"各 symbol 特征数: {[len(c) for c in filtered_colss.values()]}")
    print(f"跨 symbol 交集: {len(global_cols)}")
    
    #with open(f'tsfresh_cols_global.txt', 'w') as f:
    #    f.write('\n'.join(global_cols))
    return global_cols


def tsfresh_trial(cols, trial):
    key_xs_ts = []
    for col in cols:
        use_switch = trial.suggest_categorical('use_ts_'+col, [True, False])
        if use_switch:
            key_xs_ts.append(col)
    return key_xs_ts


def tsfresh_filtered(data_key, extracted, df_with_labels, key_y_buy, key_y_sell, fdr_level=0.1):
    cost_start = datetime.now()
    
    # 1. extracted 展开索引
    extracted = extracted.reset_index()
    extracted.columns = ['id', 'datetime'] + list(extracted.columns[2:])
    
    # 2. 和标签合并
    labels = df_with_labels[['datetime', key_y_buy, key_y_sell]]
    merged = extracted.merge(labels, on='datetime', how='inner')
    merged = merged.dropna(subset=[key_y_buy, key_y_sell])
    
    # 3. X / y 分开
    feature_cols = [c for c in extracted.columns if c not in ['id', 'datetime']]
    X = merged[feature_cols]
    y_buy = merged[key_y_buy]
    y_sell = merged[key_y_sell]
    
    # 4. 筛选
    from tsfresh import select_features
    filtered_buy = select_features(X, y_buy, fdr_level=fdr_level)
    filtered_sell = select_features(X, y_sell, fdr_level=fdr_level)
    
    # 5. 交集
    buy_cols = set(filtered_buy.columns)
    sell_cols = set(filtered_sell.columns)
    common_cols = [c for c in feature_cols if c in (buy_cols & sell_cols)]

    print(f'{"-"*20}  {data_key}')
    print(f"buy 特征: {len(buy_cols)}")
    print(f"sell 特征: {len(sell_cols)}")
    print(f"交集: {len(common_cols)}")
    print(f'cost: {datetime.now()-cost_start}')
    
    '''
    # 6. 保存
    f_name = f'tsfresh_features_{data_key}_common.parquet'
    cols_name = f'tsfresh_cols_{data_key}_common.txt'
    filtered = merged[['datetime'] + common_cols].copy()
    filtered.to_parquet(f_name)
    with open(cols_name, 'w') as f:
        f.write('\n'.join(common_cols))
    '''
    print(f'cost: {datetime.now()-cost_start}')

    return common_cols


def long_to_df(ext, cols=None):
    if ext is None or ext.empty:
        return

    ext = ext.copy()
    # 展开 MultiIndex (id, datetime)
    if isinstance(ext.index, pd.MultiIndex):
        ext = ext.reset_index()
        # 列名可能是 level_0, level_1 或 id, datetime
        if ext.columns[0] not in ('id', 'datetime'):
            ext.columns = ['id', 'datetime'] + list(ext.columns[2:])
    elif 'datetime' not in ext.columns:
        # 索引是普通 Index，可能只有 datetime
        ext = ext.reset_index()
        if 'datetime' not in ext.columns and 'index' in ext.columns:
            ext = ext.rename(columns={'index': 'datetime'})

    # 只保留指定列
    if cols is not None:
        keep = ['datetime'] + [c for c in cols if c in ext.columns]
        ext = ext[keep]

    # 加 symbol 标识
    ext = ext.drop(columns=['id'], errors='ignore')
    return ext


def concat_extracted(extractedes, data_keys, cols=None):
    """
    合并多个主力合约的 tsfresh 提取结果，转为普通 DataFrame。
    
    :param symbols: 合约列表，如 ['2601', '2605', '2609']
    :param cols:    要保留的特征列，None 表示全部保留
    :return:        合并后的 DataFrame，列为 [id, datetime, 特征...]
    """
    frames = []
    
    for data_key in data_keys:
        if data_key not in extractedes:
            continue
        
        ext = extractedes[data_key]
        df = long_to_df(ext)
        df['id'] = data_key
        
        frames.append(df)
    
    if not frames:
        return pd.DataFrame()
    
    merged = pd.concat(frames, ignore_index=True)
    
    # 列顺序：id, datetime 在前，特征在后
    feature_cols = [c for c in merged.columns if c not in ('id', 'datetime')]
    ordered = ['id', 'datetime'] + feature_cols
    
    return merged[ordered]

# 1、抽取特征，长格式
def tsfresh_extracted(data_key, df, value_cols, max_timeshift=48, min_timeshift=12):
    from QuantX.setup import cache_path
    sid = f'{data_key}_{max_timeshift}_{min_timeshift}'
    f_name = f'{cache_path}/tsfresh_features_{sid}.parquet'
    cols_name = f'{cache_path}/tsfresh_cols_{sid}.txt'
    
    # 有缓存直接读
    import os
    if os.path.exists(f_name):
        extracted = pd.read_parquet(f_name)
        return extracted
    
    from tsfresh import extract_features
    from tsfresh.utilities.dataframe_functions import roll_time_series, impute
    from tsfresh.feature_extraction import EfficientFCParameters
    
    # 转长格式
    df = df.copy()
    df['id'] = str(data_key)

    # 诊断
    print(f"[tsfresh] NaN 统计:")
    for col in value_cols:
        n = df[col].isna().sum()
        if n > 0:
            print(f"  {col}: {n} ({n/len(df):.2%})")
    # 处理 NaN
    for col in value_cols:
        df[col] = df[col].ffill()
    # 兜底
    df = df.dropna(subset=value_cols)

    df_long = df.melt(
        id_vars=['id', 'datetime'],
        value_vars=value_cols,
        var_name='kind',
        value_name='value'
    )

    # 滚动窗口
    df_rolled = roll_time_series(
        df_long,
        column_id='id',
        column_sort='datetime',
        column_kind='kind',
        rolling_direction=1,
        max_timeshift=max_timeshift,
        min_timeshift=min_timeshift,
        n_jobs=1
    )

    # 提取
    extracted = extract_features(
        df_rolled,
        column_id='id',
        column_sort='datetime',
        column_kind='kind',
        column_value='value',
        default_fc_parameters=EfficientFCParameters(),
        n_jobs=4
    )
    extracted = impute(extracted)

    # 2. 删掉 NaN 比例过高的列
    nan_ratio = extracted.isna().mean()
    extracted = extracted.loc[:, nan_ratio < 0.5]

    # 3. impute 剩余 NaN
    extracted = impute(extracted)

    # 4. 删掉常数特征
    std = extracted.std()
    extracted = extracted.loc[:, std > 1e-8]

    # 保存
    extracted.to_parquet(f_name)
    with open(cols_name, 'w') as f:
        for col in extracted.columns:
            f.write(col + '\n')

    return extracted


# 2、截掉多余头部，输入输出格式一致
def trim_extracted(extracted, start_ts):
    if isinstance(extracted.index, pd.MultiIndex):
        times = extracted.index.get_level_values(1)
        return extracted[times >= start_ts]
    else:
        return extracted[extracted['datetime'] >= start_ts]


def trim_extracted2(extracted, start_time):
    """
    截掉 extracted 头部，只保留 start_time 及之后的数据。

    :param extracted: tsfresh 提取结果，MultiIndex (id, datetime) 或已展开的 DataFrame
    :param start_time: 起始时间，字符串或 pd.Timestamp
    :return: 截取后的 DataFrame
    """
    start_time = pd.Timestamp(start_time)

    ext = extracted.copy()

    # 展开 MultiIndex
    if isinstance(ext.index, pd.MultiIndex):
        ext = ext.reset_index()
        ext.columns = ['id', 'datetime'] + list(ext.columns[2:])

    # 确保 datetime 是时间类型
    ext['datetime'] = pd.to_datetime(ext['datetime'])

    # 截取
    ext = ext[ext['datetime'] >= start_time].reset_index(drop=True)
    return ext


from collections import OrderedDict
class IncrementalTsfreshExtractor:
    """
    固定窗口 tsfresh 特征提取器（实盘用）。
    每根 K 线在 window_size 窗口上重算，只返回最新一行。
    """

    def __init__(self, kind_to_fc, window_size=300, n_jobs=1):
        self.kind_to_fc = kind_to_fc
        self.window_size = window_size
        self.n_jobs = n_jobs

        self._window = OrderedDict()     # datetime -> pd.Series（一行）
        self._value_cols = None          # 缓存列名，避免每帧重建
        self._last_features = pd.DataFrame()

    def update(self, df: pd.DataFrame) -> pd.DataFrame:
        if df is None or df.empty:
            return self._last_features

        df = df.copy()
        df['datetime'] = pd.to_datetime(df['datetime'])

        # 1. 增量维护窗口（按 datetime 去重，最新值覆盖旧值）
        #    每根 K 线通常只有 1~2 行，iterrows 足够快
        for _, row in df.iterrows():
            dt = row['datetime']
            if dt in self._window:
                del self._window[dt]      # 删旧值 → 重新插入到末尾
            self._window[dt] = row
        while len(self._window) > self.window_size:
            self._window.popitem(last=False)

        # 2. 数据不足
        if len(self._window) < self.window_size:
            self._last_features = pd.DataFrame()
            return self._last_features

        # 3. 构建窗口 DataFrame（OrderedDict 已按时间有序，无需再 sort）
        window_df = pd.DataFrame(list(self._window.values())).reset_index(drop=True)

        # 4. 缓存列名
        if self._value_cols is None:
            self._value_cols = [c for c in window_df.columns if c != 'datetime']

        # 5. 宽表 → long（tsfresh 要求）
        df_long = window_df.melt(
            id_vars=['datetime'],
            value_vars=self._value_cols,
            var_name='kind',
            value_name='value',
        )
        df_long['id'] = 'live'

        # 6. 只算指定特征
        extracted = extract_features(
            df_long,
            column_id='id',
            column_sort='datetime',
            column_kind='kind',
            column_value='value',
            kind_to_fc_parameters=self.kind_to_fc,   # ← 关键
            n_jobs=self.n_jobs,
            disable_progressbar=True,
            show_warnings=False,
        )
        # 注意：不要再用 extracted.std() 过滤（单行 std 全 NaN，会删光所有列）
        extracted = extracted.copy()
        extracted['datetime'] = window_df['datetime'].iloc[-1]
        self._last_features = extracted
        return extracted

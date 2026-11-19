from datetime import datetime
import os
import pandas as pd
import numpy as np
from tsfresh import extract_features, select_features
from tsfresh.feature_extraction import EfficientFCParameters
from tsfresh.utilities.dataframe_functions import impute, roll_time_series
from tsfresh.feature_extraction.settings import from_columns
from collections import OrderedDict

MAX_TIMESHIFT = 48      # 默认值，外部可覆盖
MIN_TIMESHIFT = 12


# ============================================================
# 原有函数保持不变
# ============================================================
def tsfresh_filtered_global(filtered_colss):
    common_sets = [set(cols) for cols in filtered_colss.values()]
    global_cols = set.intersection(*common_sets)
    first_cols = list(filtered_colss.values())[0]
    global_cols = [c for c in first_cols if c in global_cols]
    print(f"各 symbol 特征数: {[len(c) for c in filtered_colss.values()]}")
    print(f"跨 symbol 交集: {len(global_cols)}")
    return global_cols


def tsfresh_trial(cols, trial):
    key_xs_ts = []
    for col in cols:
        use_switch = trial.suggest_categorical('use_ts_' + col, [True, False])
        if use_switch:
            key_xs_ts.append(col)
    return key_xs_ts


def tsfresh_filtered(data_key, extracted, df_with_labels,
                     key_y_buy, key_y_sell, fdr_level=0.1):
    cost_start = datetime.now()

    if isinstance(extracted.index, pd.MultiIndex):
        extracted = extracted.reset_index()
        if extracted.columns[0] not in ('id', 'datetime'):
            extracted.columns = ['id', 'datetime'] + list(extracted.columns[2:])
    elif 'datetime' not in extracted.columns:
        extracted = extracted.reset_index()

    labels = df_with_labels[['datetime', key_y_buy, key_y_sell]]
    merged = extracted.merge(labels, on='datetime', how='inner')
    merged = merged.dropna(subset=[key_y_buy, key_y_sell])

    feature_cols = [c for c in extracted.columns if c not in ['id', 'datetime']]
    X = merged[feature_cols]
    y_buy = merged[key_y_buy]
    y_sell = merged[key_y_sell]

    filtered_buy = select_features(X, y_buy, fdr_level=fdr_level)
    filtered_sell = select_features(X, y_sell, fdr_level=fdr_level)

    buy_cols = set(filtered_buy.columns)
    sell_cols = set(filtered_sell.columns)
    common_cols = [c for c in feature_cols if c in (buy_cols & sell_cols)]

    print(f'{"-"*20}  {data_key}')
    print(f"buy 特征: {len(buy_cols)}")
    print(f"sell 特征: {len(sell_cols)}")
    print(f"交集: {len(common_cols)}")
    print(f'cost: {datetime.now()-cost_start}')
    return common_cols


def long_to_df(ext, cols=None):
    if ext is None or ext.empty:
        return
    ext = ext.copy()
    if isinstance(ext.index, pd.MultiIndex):
        ext = ext.reset_index()
        if ext.columns[0] not in ('id', 'datetime'):
            ext.columns = ['id', 'datetime'] + list(ext.columns[2:])
    elif 'datetime' not in ext.columns:
        ext = ext.reset_index()
        if 'datetime' not in ext.columns and 'index' in ext.columns:
            ext = ext.rename(columns={'index': 'datetime'})
    if cols is not None:
        keep = ['datetime'] + [c for c in cols if c in ext.columns]
        ext = ext[keep]
    ext = ext.drop(columns=['id'], errors='ignore')
    return ext


def concat_extracted(extractedes, data_keys, cols=None):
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
    feature_cols = [c for c in merged.columns if c not in ('id', 'datetime')]
    return merged[['id', 'datetime'] + feature_cols]


def trim_extracted(extracted, start_ts):
    if isinstance(extracted.index, pd.MultiIndex):
        times = extracted.index.get_level_values(1)
        return extracted[times >= start_ts]
    return extracted[extracted['datetime'] >= start_ts]


def trim_extracted2(extracted, start_time):
    start_time = pd.Timestamp(start_time)
    ext = extracted.copy()
    if isinstance(ext.index, pd.MultiIndex):
        ext = ext.reset_index()
        ext.columns = ['id', 'datetime'] + list(ext.columns[2:])
    ext['datetime'] = pd.to_datetime(ext['datetime'])
    return ext[ext['datetime'] >= start_time].reset_index(drop=True)


# ============================================================
# 训练侧：特征提取
# ============================================================
def tsfresh_extracted(data_key, df, value_cols,
                      max_timeshift=MAX_TIMESHIFT,
                      min_timeshift=MIN_TIMESHIFT):
    from QuantX.setup import cache_path
    sid = f'{data_key}_{max_timeshift}_{min_timeshift}'
    f_name = f'{cache_path}/tsfresh_features_{sid}.parquet'
    cols_name = f'{cache_path}/tsfresh_cols_{sid}.txt'
    medians_name = f'{cache_path}/tsfresh_impute_medians_{sid}.parquet'

    if os.path.exists(f_name):
        return pd.read_parquet(f_name)

    df = df.copy()
    df['id'] = str(data_key)

    for col in value_cols:
        df[col] = df[col].ffill()
    df = df.dropna(subset=value_cols)

    df_long = df.melt(
        id_vars=['id', 'datetime'],
        value_vars=value_cols,
        var_name='kind', value_name='value'
    )

    df_rolled = roll_time_series(
        df_long,
        column_id='id', column_sort='datetime', column_kind='kind',
        rolling_direction=-1,
        max_timeshift=max_timeshift, min_timeshift=min_timeshift,
        n_jobs=1
    )

    extracted = extract_features(
        df_rolled,
        column_id='id', column_sort='datetime',
        column_kind='kind', column_value='value',
        default_fc_parameters=EfficientFCParameters(),
        n_jobs=4
    )

    # ★ 1. 先算 NaN 比例（基于原始输出），删高 NaN 列
    nan_ratio = extracted.isna().mean()
    extracted = extracted.loc[:, nan_ratio < 0.5]

    # ★ 2. 保存中位数（基于筛选后的列，impute 之前）
    impute_medians = extracted.median()

    # ★ 3. impute
    extracted = impute(extracted)

    # ★ 4. 删常数
    std = extracted.std()
    extracted = extracted.loc[:, std > 1e-8]

    # ★ 5. 中位数对齐最终列
    impute_medians = impute_medians.reindex(extracted.columns).fillna(0.0)

    extracted.to_parquet(f_name)
    with open(cols_name, 'w') as f:
        for col in extracted.columns:
            f.write(col + '\n')
    impute_medians.to_frame('median').to_parquet(medians_name)

    print(f"[tsfresh] saved: {len(extracted)} rows, {len(extracted.columns)} cols")
    return extracted


# ============================================================
# 实盘辅助：加载训练产物（bundle，含窗口参数）
# ============================================================
def load_tsfresh_artifacts(data_key,
                           max_timeshift=MAX_TIMESHIFT,
                           min_timeshift=MIN_TIMESHIFT):
    """
    加载训练侧保存的全部产物，返回可以直接 ** 展开给 IncrementalTsfreshExtractor 的 dict。
    """
    from QuantX.setup import cache_path
    sid = f'{data_key}_{max_timeshift}_{min_timeshift}'
    cols_name = f'{cache_path}/tsfresh_cols_{sid}.txt'
    medians_name = f'{cache_path}/tsfresh_impute_medians_{sid}.parquet'

    with open(cols_name) as f:
        feature_cols = [line.strip() for line in f if line.strip()]

    kind_to_fc = from_columns(pd.DataFrame([{c: True for c in feature_cols}]))
    #kind_to_fc = from_columns(pd.DataFrame(columns=feature_cols))
    impute_medians = pd.read_parquet(medians_name)['median']
    impute_medians = impute_medians.reindex(feature_cols).fillna(0.0)

    return {
        'kind_to_fc': kind_to_fc,
        'feature_cols': feature_cols,
        'impute_medians': impute_medians,
        'max_timeshift': max_timeshift,     # ★ 一起带回来，保证配对
        'min_timeshift': min_timeshift,
    }


# ============================================================
# 实盘：增量提取器
# ============================================================
class IncrementalTsfreshExtractor:
    """
    与训练 tsfresh_extracted 严格对齐：
    - 窗口 = [t-max_timeshift, t]，点数 ∈ [min_timeshift, max_timeshift+1]
    - ffill → dropna → extract → reindex 训练列 → fillna(训练 median)

    约定：传入 df 是数据缓冲区（长度 ≥ max_timeshift+1 即可）
    """

    def __init__(self, kind_to_fc,
                 feature_cols=None,
                 impute_medians=None,
                 max_timeshift=MAX_TIMESHIFT,     # ★ 保留参数，支持多套窗口
                 min_timeshift=MIN_TIMESHIFT,
                 n_jobs=1,
                 cache_size=None):
        self.kind_to_fc = kind_to_fc
        self.max_timeshift = max_timeshift
        self.min_timeshift = min_timeshift
        self.n_jobs = n_jobs
        self.cache_size = cache_size or max(max_timeshift + 1, 300)

        self._feature_cols = list(feature_cols) if feature_cols is not None else None
        self.impute_medians = impute_medians

        self._cache = OrderedDict()

    def update(self, df: pd.DataFrame) -> pd.DataFrame:
        if df is None or df.empty:
            return pd.DataFrame()

        df = df.copy()
        df['datetime'] = pd.to_datetime(df['datetime'])
        df = (df.drop_duplicates(subset=['datetime'], keep='last')
                .sort_values('datetime')
                .reset_index(drop=True))

        for i, dt in enumerate(df['datetime']):
            if dt in self._cache:
                continue

            start = max(0, i - self.max_timeshift)
            window = df.iloc[start:i + 1].copy()

            value_cols = [c for c in window.columns
                          if c != 'datetime' and c in self.kind_to_fc]
            if not value_cols:
                self._cache[dt] = None
                continue

            # 与训练一致：ffill → dropna
            for c in value_cols:
                window[c] = window[c].ffill()
            window = window.dropna(subset=value_cols)

            if len(window) < self.min_timeshift:
                self._cache[dt] = None
                continue

            feat = self._extract_one(window, dt)
            self._cache[dt] = (
                None if feat.empty
                else feat.iloc[0].drop(labels=['datetime'], errors='ignore')
            )

        while len(self._cache) > self.cache_size:
            self._cache.popitem(last=False)

        return self._assemble(df['datetime'])

    def get_cache(self) -> pd.DataFrame:
        if not self._cache:
            return pd.DataFrame()
        return self._assemble(list(self._cache.keys()))

    def _assemble(self, dts):
        if self._feature_cols is None:
            seen, cols = set(), []
            for s in self._cache.values():
                if s is None:
                    continue
                for c in s.index:
                    if c not in seen:
                        seen.add(c)
                        cols.append(c)
            if cols:
                self._feature_cols = cols

        cols = self._feature_cols or []
        if not cols:
            return pd.DataFrame({'datetime': list(dts)})

        data = []
        for dt in dts:
            s = self._cache.get(dt)
            data.append([np.nan] * len(cols) if s is None
                        else [s.get(c, np.nan) for c in cols])

        out = pd.DataFrame(data, columns=cols)
        out.insert(0, 'datetime', list(dts))
        return out

    def _extract_one(self, window_df, dt):
        value_cols = [c for c in window_df.columns
                      if c != 'datetime' and c in self.kind_to_fc]
        if not value_cols:
            return pd.DataFrame()

        window_df = window_df[['datetime'] + value_cols].copy()
        df_long = window_df.melt(id_vars=['datetime'], value_vars=value_cols,
                                 var_name='kind', value_name='value')
        df_long['id'] = 'live'

        try:
            extracted = extract_features(
                df_long, column_id='id', column_sort='datetime',
                column_kind='kind', column_value='value',
                kind_to_fc_parameters=self.kind_to_fc,
                n_jobs=self.n_jobs,
                disable_progressbar=True, show_warnings=False,
            ).reset_index(drop=True)
        except Exception:
            return pd.DataFrame()

        if self._feature_cols is not None:
            extracted = extracted.reindex(columns=self._feature_cols)

        if self.impute_medians is not None:
            extracted = extracted.fillna(self.impute_medians)

        extracted['datetime'] = dt
        return extracted

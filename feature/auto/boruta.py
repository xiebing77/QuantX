import os
import json
from boruta import BorutaPy


def boruta_final_auto(X_train, y_train, max_depth):
    from sklearn.ensemble import RandomForestRegressor
    rf = RandomForestRegressor(n_jobs=4, max_depth=max_depth)
    boruta = BorutaPy(rf, n_estimators='auto', random_state=42, verbose=1)
    boruta.fit(X_train.values, y_train.values)

    final_cols = X_train.columns[boruta.support_].tolist()
    # 100 个 → 30 个
    return final_cols


def boruta_final_common_auto(X_train, y_train_buy, y_train_sell, train_data_id, max_depth=5):
    from QuantX.setup import cache_path
    cache_key = f'boruta_{train_data_id}_{max_depth}_auto_{len(X_train.columns)}cols'
    cache_file = f'{cache_path}/{cache_key}.json'

    if os.path.exists(cache_file):
        with open(cache_file) as f:
            common_cols = json.load(f)
    else:
        print(f'{cache_file} not exists, so boruta_final_common_auto ...')
        boruta_final_cols_buy  = boruta_final_auto(X_train, y_train_buy,  max_depth)
        boruta_final_cols_sell = boruta_final_auto(X_train, y_train_sell, max_depth)
        # 取交集，保持 X_train 的列顺序
        buy_set = set(boruta_final_cols_buy)
        sell_set = set(boruta_final_cols_sell)
        common_cols = [c for c in X_train.columns if c in (buy_set & sell_set)]
        with open(cache_file, 'w') as f:
            json.dump(common_cols, f)

        print(f"buy 选出:  {len(buy_set)}")
        print(f"sell 选出: {len(sell_set)}")
    print(f"交集:      {len(common_cols)}")
    return common_cols


def boruta_final(X_train, y_train, max_depth, max_iter, n_estimators):
    from sklearn.ensemble import RandomForestRegressor
    
    rf = RandomForestRegressor(
        n_jobs=4,
        max_depth=max_depth,
        random_state=42
    )
    boruta = BorutaPy(
        rf, 
        n_estimators=n_estimators,   # 不用 'auto'，太慢
        max_iter=max_iter,           # 限制迭代
        random_state=42, 
        verbose=1
    )
    boruta.fit(X_train.values, y_train.values)
    return X_train.columns[boruta.support_].tolist()


def boruta_final_common(X_train, y_train_buy, y_train_sell, train_data_id,
                        max_depth=7, max_iter=100, n_estimators=100):
    """
    cache_key: 用于区分不同实验的缓存标识，比如 'ts_boruta_v1'
               建议包含：数据集名、特征版本、时间范围
    """
    
    cache_key = f'boruta_{train_data_id}_{max_depth}_{max_iter}_{n_estimators}_{len(X_train.columns)}cols'
    cache_file = f'{cache_key}.json'
    
    # 缓存命中
    if os.path.exists(cache_file):
        with open(cache_file) as f:
            common_cols = json.load(f)
        print(f"[缓存] 加载 {cache_file}: {len(common_cols)} 个特征")
        return common_cols
    
    # 缓存未命中，重新计算
    boruta_final_cols_buy  = boruta_final(X_train, y_train_buy,  max_depth, max_iter, n_estimators)
    boruta_final_cols_sell = boruta_final(X_train, y_train_sell, max_depth, max_iter, n_estimators)
    
    buy_set = set(boruta_final_cols_buy)
    sell_set = set(boruta_final_cols_sell)
    common_cols = [c for c in X_train.columns if c in (buy_set & sell_set)]
    
    print(f"buy 选出:  {len(buy_set)}")
    print(f"sell 选出: {len(sell_set)}")
    print(f"交集:      {len(common_cols)}")
    
    if len(common_cols) < 10:
        print(f"⚠️ 交集只有 {len(common_cols)} 个，考虑改用并集或放宽 boruta 参数")
    
    # 保存缓存
    with open(cache_file, 'w') as f:
        json.dump(common_cols, f)
    
    return common_cols

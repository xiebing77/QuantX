import talib
from . import *


def calc_size_imb(feature_keys, df, params=[]):
    #print(feature_keys.bid, feature_keys.bid_size, feature_keys.ask, feature_keys.ask_size)

    bid_size =  df[feature_keys.bid_size]
    bid_price = df[feature_keys.bid]
    ask_size =  df[feature_keys.ask_size]
    ask_price = df[feature_keys.ask]

    size_diff = (bid_size - ask_size) / (bid_size + ask_size)
    price_diff = (ask_price - bid_price) / (bid_price + ask_price)
    return size_diff / price_diff


def calc_WPR(feature_keys, df, params=[]):
    return WPR(df[feature_keys.bid], df[feature_keys.bid_size], df[feature_keys.ask], df[feature_keys.ask_size])

def calc_WPR_EMA(feature_keys, df, params):
    wpr = calc_WPR(feature_keys, df)
    n = params
    return 1 - EMA(wpr, n)/wpr

def calc_WPR_robust(feature_keys, df, params=[]):
    return WPR_robust(df[feature_keys.bid], df[feature_keys.bid_size], df[feature_keys.ask], df[feature_keys.ask_size])

def calc_spread(feature_keys, df, params=[]):
    return df[feature_keys.ask] - df[feature_keys.bid]

def calc_spread_radio(feature_keys, df, params=[]):
    spread  = calc_spread(feature_keys, df)
    wpr = calc_WPR(feature_keys, df)
    return spread / wpr

def calc_size_r(feature_keys, df, params=[]):
    return df[feature_keys.ask_size] / df[feature_keys.bid_size]

def calc_depth_imbalance(feature_keys, df, params=[]):
    return (df[feature_keys.bid_size] - df[feature_keys.ask_size]) / (df[feature_keys.bid_size] + df[feature_keys.ask_size])


CALC_BOOK_FUNCS = {
    'size.imb': calc_size_imb,
    'WPR': calc_WPR,
    'wpr.ema': calc_WPR_EMA,
    'WPR_robust': calc_WPR_robust,
    'spread': calc_spread,
    'spread_radio': calc_spread_radio,
    'size.r': calc_size_r,
    'depth_imbalance': calc_depth_imbalance
}

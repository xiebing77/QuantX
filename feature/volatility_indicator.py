import talib
from . import *


def calc_ATR(feature_keys, df, params):
    return talib.ATR(df[feature_keys.high], df[feature_keys.low],
                     df[feature_keys.close], timeperiod=int(params))

def calc_NATR(feature_keys, df, params):
    return talib.NATR(df[feature_keys.high], df[feature_keys.low],
                     df[feature_keys.close], timeperiod=int(params))

def calc_ATR_C(feature_keys, df, params):
    atr = calc_ATR(feature_keys, df, params)
    return atr / df[feature_keys.close] * 1000

def calc_atr_accel(feature_keys, df, params):
    """
    params: (atr_period, change_period)
    波动率变化率：当前ATR相对 change_period 前的ATR
    """
    atr_period, change_period = params
    atr_c = calc_ATR_C(feature_keys, df, atr_period)
    ratio = atr_c / atr_c.shift(int(change_period)) - 1
    return ratio.replace([np.inf, -np.inf], np.nan)

def calc_atr_rel(feature_keys, df, params):
    """
    波动率相对强度: 当前 ATR / 过去 base_period 的平均 ATR - 1
    """
    atr_period, base_period = params
    atr = calc_ATR(feature_keys, df, atr_period)
    base = atr.rolling(int(base_period)).mean().shift(1)
    return (atr / base - 1).replace([np.inf, -np.inf], np.nan)


CALC_VOLATILITY_FUNCS = {
    'ATR': calc_ATR,
    'NATR': calc_NATR,

    'ATR_C': calc_ATR_C,
    'atr_accel': calc_atr_accel,
    'atr_rel': calc_atr_rel,
}

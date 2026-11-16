import talib
from . import *


def calc_BBANDS(feature_keys, df, params):
    tp = params
    upperband, middleband, lowerband = talib.BBANDS(df[feature_keys.close], timeperiod=tp)
    return (upperband - lowerband) / middleband

def calc_BBANDS_C(feature_keys, df, params):
    tp = params
    upperband, middleband, lowerband = talib.BBANDS(df[feature_keys.close], timeperiod=tp)
    return (df[feature_keys.close] - lowerband) / (upperband - lowerband)


CALC_OVERLOAD_FUNCS = {
    'BBANDS':   calc_BBANDS,
    'BBANDS-C': calc_BBANDS_C,
}

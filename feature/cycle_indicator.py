import talib
from . import *


def calc_HT_DCPERIOD(feature_keys, df, params):
    return talib.HT_DCPERIOD(df[feature_keys.close])

def calc_HT_DCPHASE(feature_keys, df, params):
    return talib.HT_DCPHASE(df[feature_keys.close])

def calc_HT_PHASOR(feature_keys, df, params):
    return talib.HT_PHASOR(df[feature_keys.close])

def calc_HT_SINE(feature_keys, df, params):
    return talib.HT_SINE(df[feature_keys.close])

def calc_HT_TRENDMODE(feature_keys, df, params):
    return talib.HT_TRENDMODE(df[feature_keys.close])

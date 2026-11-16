import talib
from . import *


def calc_ret(feature_keys, df, params):
    shift = int(params)
    return (df[feature_keys.close] / df[feature_keys.close].shift(shift) - 1) * 10000


def calc_ma_slope(feature_keys, df, params):
    window, shift = params
    ma = df[feature_keys.close].rolling(int(window)).mean()
    pre_ma = ma.shift(int(shift))
    return (ma - pre_ma) / pre_ma / int(shift) * 10000


def calc_CLV(feature_keys, df, params):
    return CLV(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close])


def calc_CV(feature_keys, df, params):
    n = int(params)
    return CV(df[feature_keys.high], df[feature_keys.low], n)


def calc_DBCD(feature_keys, df, params):
    return DBCD(df[feature_keys.close])


def calc_PB(feature_keys, df, params):
    n = int(params)
    return PB(df[feature_keys.close], n)


def calc_BW(feature_keys, df, params):
    n = int(params)
    return BW(df[feature_keys.close], n)


def calc_KDJ(feature_keys, df, params):
    n = int(params)
    k, d, j = KDJ(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], n)
    return j


def calc_CMF(feature_keys, df, params):
    n = int(params)
    return CMF(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close],
               df[feature_keys.volume], n)


def calc_CMF_intraday(feature_keys, df, params):
    n = int(params)
    return CMF_intraday(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close],
                        df[feature_keys.volume], n)


def calc_CR(feature_keys, df, params):
    n = int(params)
    return CR(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], n)


def calc_MassIndex(feature_keys, df, params):
    n = int(params)
    return MassIndex(df[feature_keys.high], df[feature_keys.low], n)


def calc_MassIndex_intraday(feature_keys, df, params):
    n = int(params)
    return MassIndex_intraday(df[feature_keys.high], df[feature_keys.low], n)


def calc_ElderPowerRatio(feature_keys, df, params):
    n = int(params)
    return ElderPowerRatio(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], n)


def calc_BarAmplitude(feature_keys, df, params):
    return BarAmplitude(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close])


def calc_UOS(feature_keys, df, params):
    return UOS(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close],
               M=7, N=14, O=28)


def calc_UOS_intraday(feature_keys, df, params):
    return UOS_intraday(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close],
                        M=7, N=14, O=28)


def calc_ASIR(feature_keys, df, params):
    n = int(params)
    return ASIR(df[feature_keys.open], df[feature_keys.high], df[feature_keys.low],
                df[feature_keys.close], n)


def calc_ASIR_intraday(feature_keys, df, params):
    n = int(params)
    return ASIR_intraday(df[feature_keys.open], df[feature_keys.high], df[feature_keys.low],
                         df[feature_keys.close], n)


def calc_UI(feature_keys, df, params):
    n = int(params)
    return UI(df[feature_keys.close], n)


def calc_Hurst(feature_keys, df, params):
    n = int(params)
    return Hurst(df[feature_keys.close], n)


def calc_BIAS_C(feature_keys, df, params):
    n = int(params)
    return BIAS(df[feature_keys.close], n)


def calc_BIAS_V(feature_keys, df, params):
    n = int(params)
    return BIAS(df[feature_keys.volume], n)


def calc_BIAS_E_C(feature_keys, df, params):
    n = int(params)
    return BIAS_E(df[feature_keys.close], n)


def calc_BIAS_E_V(feature_keys, df, params):
    n = int(params)
    return BIAS_E(df[feature_keys.volume], n)


def calc_nmBIAS_C(feature_keys, df, params):
    n, m = params
    return nmBIAS(df[feature_keys.close], n, m)


def calc_nmBIAS_V(feature_keys, df, params):
    n, m = params
    return nmBIAS(df[feature_keys.volume], n, m)


def calc_nmBIAS_E_C(feature_keys, df, params):
    n, m = params
    return nmBIAS_E(df[feature_keys.close], n, m)


def calc_nmBIAS_E_V(feature_keys, df, params):
    n, m = params
    return nmBIAS_E(df[feature_keys.volume], n, m)


def calc_OI_diff_ratio(feature_keys, df, params):
    n = int(params)
    return OI_diff_ratio(df[feature_keys.oi], n)


def calc_OI_diff_ratio_intraday(feature_keys, df, params):
    n = int(params)
    return OI_diff_ratio_intraday(df[feature_keys.oi], n)


def calc_OI_diff_ratio_atr(feature_keys, df, params):
    n = int(params)
    return OI_diff_ratio_atr(df[feature_keys.oi], df[feature_keys.high],
                             df[feature_keys.low], n)


def calc_OIV(feature_keys, df, params=None):
    return OIV(df[feature_keys.volume], df[feature_keys.oi])


def calc_VOI(feature_keys, df, params=None):
    return VOI(df[feature_keys.volume], df[feature_keys.oi])


def calc_MA_E(feature_keys, df, params):
    tp = int(params)
    a = talib.MA(df[feature_keys.close], timeperiod=tp)
    b = talib.EMA(df[feature_keys.close], timeperiod=tp)
    return a / b - 1


def calc_KAMA_E(feature_keys, df, params):
    tp = int(params)
    a = talib.KAMA(df[feature_keys.close], timeperiod=tp)
    b = talib.EMA(df[feature_keys.close], timeperiod=tp)
    return a / b - 1


def calc_WMA_E(feature_keys, df, params):
    tp = int(params)
    a = talib.WMA(df[feature_keys.close], timeperiod=tp)
    b = talib.EMA(df[feature_keys.close], timeperiod=tp)
    return a / b - 1


CALC_OTHER_FUNCS = {
    'ret':              calc_ret,
    'ma-slope':         calc_ma_slope,
    'CLV':              calc_CLV,
    'CV':               calc_CV,
    'DBCD':             calc_DBCD,
    'PB':               calc_PB,
    'BW':               calc_BW,
    'KDJ':              calc_KDJ,
    'CMF':              calc_CMF,
    'CMF_intraday':     calc_CMF_intraday,
    'CR':               calc_CR,
    'MassIndex':        calc_MassIndex,
    'MassIndex_intraday': calc_MassIndex_intraday,
    'ElderPowerRatio':  calc_ElderPowerRatio,
    'BarAmplitude':     calc_BarAmplitude,
    'UOS':              calc_UOS,
    'UOS_intraday':     calc_UOS_intraday,
    'ASIR':             calc_ASIR,
    'ASIR_intraday':    calc_ASIR_intraday,
    'UI':               calc_UI,
    'Hurst':            calc_Hurst,
    'BIAS_C':           calc_BIAS_C,
    'BIAS_V':           calc_BIAS_V,
    'BIAS_E_C':         calc_BIAS_E_C,
    'BIAS_E_V':         calc_BIAS_E_V,
    'nmBIAS_C':         calc_nmBIAS_C,
    'nmBIAS_V':         calc_nmBIAS_V,
    'nmBIAS_E_C':       calc_nmBIAS_E_C,
    'nmBIAS_E_V':       calc_nmBIAS_E_V,
    'OI_diff_ratio':    calc_OI_diff_ratio,
    'OI_diff_ratio_intraday': calc_OI_diff_ratio_intraday,
    'OI_diff_ratio_atr': calc_OI_diff_ratio_atr,
    'OIV':              calc_OIV,
    'VOI':              calc_VOI,
    'MA-EMA':           calc_MA_E,
    'KAMA-EMA':         calc_KAMA_E,
    'WMA-EMA':          calc_WMA_E,
}

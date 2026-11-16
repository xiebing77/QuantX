import talib
from . import *


def calc_AD(feature_keys, df, params):
    return talib.AD(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], df[feature_keys.volume])

def calc_ADOSC(feature_keys, df, params):
    fp, sp = params
    return talib.ADOSC(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], df[feature_keys.volume],
                        fastperiod=fp, slowperiod=sp)

def calc_OBV(feature_keys, df, params):
    return talib.OBV(df[feature_keys.close], df[feature_keys.volume])

def calc_EMV(feature_keys, df, params):
    n = params
    return EMV(df[feature_keys.high], df[feature_keys.low], df[feature_keys.volume], n)

def calc_EMV_intraday(feature_keys, df, params):
    n = params
    return EMV_intraday(df[feature_keys.high], df[feature_keys.low], df[feature_keys.volume], n)

def calc_WVAD(feature_keys, df, params):
    n = params
    return WVAD(df[feature_keys.open], df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], df[feature_keys.volume], n)

def calc_WVAD_intraday(feature_keys, df, params):
    n = params
    return WVAD_intraday(df[feature_keys.open], df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], df[feature_keys.volume], n)

def calc_WVADR(feature_keys, df, params):
    n, m = params
    return WVADR(df[feature_keys.open], df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], df[feature_keys.volume], n, m)

def calc_WVADR_intraday(feature_keys, df, params):
    n, m = params
    return WVADR_intraday(df[feature_keys.open], df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], df[feature_keys.volume], n, m)

def calc_VOLR(feature_keys, df, params):
    n = params
    return df[feature_keys.volume] / df[feature_keys.volume].rolling(n).mean()

def calc_vol_accel(feature_keys, df, params):
    # 成交量放大
    n = int(params)
    vol_ma = df[feature_keys.volume].rolling(n).mean()
    ratio = df[feature_keys.volume] / vol_ma - 1
    return ratio.replace([np.inf, -np.inf], np.nan)

def calc_ADER(feature_keys, df, params):
    AD = calc_AD(feature_keys, df, params)
    n = params
    return AD / EMA(AD, n) - 1

def calc_OBVER(feature_keys, df, params):
    OBV = calc_OBV(feature_keys, df, params)
    n = params
    return OBV / EMA(OBV, n) - 1


CALC_VOLUME_FUNCS = {
    'AD':    calc_AD,
    'ADOSC': calc_ADOSC,
    'OBV':   calc_OBV,
    'EMV':            calc_EMV,
    'EMV_intraday':   calc_EMV_intraday,
    'WVAD':           calc_WVAD,
    'WVAD_intraday':  calc_WVAD_intraday,
    'WVADR':          calc_WVADR,
    'WVADR_intraday': calc_WVADR_intraday,
    'VOLR':           calc_VOLR,
    'vol_accel':      calc_vol_accel,

    'ADER':  calc_ADER,
    'OBVER': calc_OBVER
}

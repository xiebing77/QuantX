import talib
from . import *


def calc_ADX(feature_keys, df, params):
    return talib.ADX(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], timeperiod=int(params))


def calc_DI_diff(feature_keys, df, params):
    return DI_diff(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], period=int(params))


def calc_ADXR(feature_keys, df, params):
    return talib.ADXR(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], timeperiod=int(params))


def calc_APO(feature_keys, df, params):
    fp, sp = params
    return talib.APO(df[feature_keys.close], fastperiod=int(fp), slowperiod=int(sp), matype=0)


def calc_AROONOSC(feature_keys, df, params):
    return talib.AROONOSC(df[feature_keys.high], df[feature_keys.low], timeperiod=int(params))


def calc_BOP(feature_keys, df, params):
    return talib.BOP(df[feature_keys.open], df[feature_keys.high], df[feature_keys.low], df[feature_keys.close])


def calc_CCI(feature_keys, df, params):
    return talib.CCI(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], timeperiod=int(params))


def calc_CMO(feature_keys, df, params):
    return talib.CMO(df[feature_keys.close], timeperiod=int(params))


def calc_DX(feature_keys, df, params):
    return talib.DX(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], timeperiod=int(params))


def calc_MFI(feature_keys, df, params):
    return MFI(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], df[feature_keys.volume], int(params))


def calc_MFI_intraday(feature_keys, df, params):
    return MFI_intraday(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], df[feature_keys.volume], int(params))


def calc_MINUS_DI(feature_keys, df, params):
    return talib.MINUS_DI(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], timeperiod=int(params))


def calc_MINUS_DM(feature_keys, df, params):
    return talib.MINUS_DM(df[feature_keys.high], df[feature_keys.low], timeperiod=int(params))


def calc_MOM(feature_keys, df, params):
    return talib.MOM(df[feature_keys.close], timeperiod=int(params))


def calc_PLUS_DI(feature_keys, df, params):
    return talib.PLUS_DI(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], timeperiod=int(params))


def calc_PLUS_DM(feature_keys, df, params):
    return talib.PLUS_DM(df[feature_keys.high], df[feature_keys.low], timeperiod=int(params))


def calc_PPO(feature_keys, df, params):
    fp, sp = params
    return talib.PPO(df[feature_keys.close], fastperiod=int(fp), slowperiod=int(sp), matype=0)


def calc_ROC(feature_keys, df, params):
    return talib.ROC(df[feature_keys.close], timeperiod=int(params))


def calc_ROCP(feature_keys, df, params):
    return talib.ROCP(df[feature_keys.close], timeperiod=int(params))


def calc_ROCR(feature_keys, df, params):
    return talib.ROCR(df[feature_keys.close], timeperiod=int(params))


def calc_ROCR100(feature_keys, df, params):
    return talib.ROCR100(df[feature_keys.close], timeperiod=int(params))


def calc_RSI(feature_keys, df, params):
    return talib.RSI(df[feature_keys.close], timeperiod=int(params))


def calc_STOCH(feature_keys, df, params):
    fk, sk, skm, sd, sdm = params
    k, d = talib.STOCH(
        df[feature_keys.high], df[feature_keys.low], df[feature_keys.close],
        fastk_period=int(fk),
        slowk_period=int(sk), slowk_matype=int(skm),
        slowd_period=int(sd), slowd_matype=int(sdm))
    return k - d


def calc_STOCHF(feature_keys, df, params):
    fk, fd, fdm = params
    k, d = talib.STOCHF(
        df[feature_keys.high], df[feature_keys.low], df[feature_keys.close],
        fastk_period=int(fk),
        fastd_period=int(fd), fastd_matype=int(fdm))
    return k - d


def calc_STOCHRSI(feature_keys, df, params):
    tp, fk, fd, fdm = params
    k, d = talib.STOCHRSI(
        df[feature_keys.close],
        timeperiod=int(tp),
        fastk_period=int(fk),
        fastd_period=int(fd), fastd_matype=int(fdm))
    return k - d


def calc_TRIX(feature_keys, df, params):
    return talib.TRIX(df[feature_keys.close], timeperiod=int(params))


def calc_ULTOSC(feature_keys, df, params):
    tp1, tp2, tp3 = params
    return talib.ULTOSC(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close],
                        timeperiod1=int(tp1), timeperiod2=int(tp2),
                        timeperiod3=int(tp3))


def calc_WILLR(feature_keys, df, params):
    return talib.WILLR(df[feature_keys.high], df[feature_keys.low], df[feature_keys.close], timeperiod=int(params))


CALC_MOMENTUM_FUNCS = {
    'ADX':          calc_ADX,
    'DI_diff':      calc_DI_diff,
    'ADXR':         calc_ADXR,
    'APO':          calc_APO,
    'AROONOSC':     calc_AROONOSC,
    'BOP':          calc_BOP,
    'CCI':          calc_CCI,
    'CMO':          calc_CMO,
    'DX':           calc_DX,
    'MFI':          calc_MFI,
    'MFI_intraday': calc_MFI_intraday,
    'MINUS_DI':     calc_MINUS_DI,
    'MINUS_DM':     calc_MINUS_DM,
    'MOM':          calc_MOM,
    'PLUS_DI':      calc_PLUS_DI,
    'PLUS_DM':      calc_PLUS_DM,
    'PPO':          calc_PPO,
    'ROC':          calc_ROC,
    'ROCP':         calc_ROCP,
    'ROCR':         calc_ROCR,
    'ROCR100':      calc_ROCR100,
    'RSI':          calc_RSI,
    'STOCH':        calc_STOCH,
    'STOCHF':       calc_STOCHF,
    'STOCHRSI':     calc_STOCHRSI,
    'TRIX':         calc_TRIX,
    'ULTOSC':       calc_ULTOSC,
    'WILLR':        calc_WILLR,
}
